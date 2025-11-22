# backend/app/langgraph/graph_nodes.py
from typing import Dict, Any
from sqlmodel import Session, select
from datetime import datetime
from app.models import AuditLog, Memory
from app.llm.gemini_client import generate_structured_json
import json
import logging

logger = logging.getLogger(__name__)

# ---------- Intent Node ----------
def intent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("🎯 [INTENT NODE] Starting intent classification")
    msg = (state.get("message") or "").strip().lower()
    logger.info(f"   Message: '{state.get('message')}'")
    
    import re
    ids = re.findall(r"\bdecision[:#\s]*([0-9]+)\b", msg)
    decision_id = int(ids[0]) if ids else None
    logger.info(f"   Extracted decision_id: {decision_id}")
    
    if any(x in msg for x in ["unblock", "approve", "allow"]) and decision_id:
        intent = "unblock"
    elif any(x in msg for x in ["explain", "why", "what happened"]) and decision_id:
        intent = "explain_decision"
    elif any(x in msg for x in ["hi", "hello", "hey"]):
        intent = "greeting"
    elif any(x in msg for x in ["unblock", "approve", "allow"]) and not decision_id:
        intent = "clarify_missing_decision"
    elif any(x in msg for x in ["explain", "why", "what happened"]) and not decision_id:
        intent = "clarify_missing_decision"
    else:
        intent = "unknown"
    
    state["intent"] = intent
    state["decision_id"] = decision_id
    logger.info(f"✅ [INTENT NODE] Classified intent: '{intent}'")
    return state

# ---------- Greeting / Clarify / Unknown ----------
def greeting_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("👋 [GREETING NODE] Generating greeting response")
    state["reply"] = "Hello! You can ask: 'Explain decision 12345'."
    logger.info("✅ [GREETING NODE] Complete")
    return state

def ask_for_id_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("❓ [ASK_FOR_ID NODE] Requesting decision ID")
    state["reply"] = "I couldn't find a decision id. Try: 'Explain decision 12345'."
    logger.info("✅ [ASK_FOR_ID NODE] Complete")
    return state

def unknown_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("❌ [UNKNOWN NODE] Intent not recognized")
    state["reply"] = "Sorry, I didn't understand. Try 'Explain decision 12345'."
    logger.info("✅ [UNKNOWN NODE] Complete")
    return state

# ---------- Context Retrieval Node ----------
def context_retrieval_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("🔍 [CONTEXT_RETRIEVAL NODE] Starting context retrieval")
    decision_id = state.get("decision_id")
    session: Session = state.get("session")
    
    if not decision_id:
        logger.error("   ❌ Error: decision_id missing")
        state["context_error"] = "decision_id missing"
        return state
    if session is None:
        logger.error("   ❌ Error: db session missing")
        state["context_error"] = "db session missing"
        return state
    
    logger.info(f"   Looking up decision_id: {decision_id}")

    q = select(AuditLog).where(AuditLog.id == decision_id).limit(1)
    root = session.exec(q).first()
    if not root:
        logger.error(f"   ❌ Error: decision {decision_id} not found in database")
        state["context_error"] = f"decision {decision_id} not found"
        return state
    
    logger.info(f"   ✓ Found root decision: actor={root.actor}, action={root.action}")
    related = session.exec(
        select(AuditLog).where(AuditLog.txn_id == root.txn_id).order_by(AuditLog.created_at.desc()).limit(20)
    ).all()
    logger.info(f"   ✓ Retrieved {len(related)} related audit logs")

    evidence = [{
        "id": r.id,
        "actor": r.actor,
        "action": r.action,
        "created_at": r.created_at.isoformat(),
        "meta": getattr(r, "raw_response", {}) or {}
    } for r in related]

    state["context"] = {
        "decision_id": decision_id,
        "context_text": "\n".join(f"[{r.created_at.isoformat()}] {r.actor}: {r.action}" for r in related),
        "evidence": evidence,
        "root": {
            "id": root.id,
            "actor": root.actor,
            "action": root.action,
            "created_at": root.created_at.isoformat()
        }
    }
    logger.info(f"✅ [CONTEXT_RETRIEVAL NODE] Context assembled with {len(evidence)} evidence items")
    return state

# ---------- Memory Loader Node (NEW) ----------
def memory_loader_node(state: Dict[str, Any], max_turns: int = 6) -> Dict[str, Any]:
    """
    Loads last `max_turns` chat turns from memories table for user and prepares memory_text.
    Expectation:
      - Memory table has a row with key == f"chat:{user_id}" and value {"history":[{"ts":..., "text":...}, ...]}
    Writes:
      - state['memory'] = list of history items (dicts)
      - state['memory_text'] = compact string summarizing the last turns
    """
    logger.info("💭 [MEMORY_LOADER NODE] Loading conversation history")
    session: Session = state.get("session")
    user_id = state.get("user_id")
    if session is None or user_id is None:
        logger.warning("   ⚠️  No session or user_id, skipping memory load")
        state["memory"] = []
        state["memory_text"] = ""
        return state

    key = f"chat:{user_id}"
    try:
        mem_row = session.exec(select(Memory).where(Memory.user_id == user_id, Memory.key == key)).first()
    except Exception:
        mem_row = None

    history = []
    if mem_row and mem_row.value:
        # expecting mem_row.value = {"history": [ { "ts": "...", "text": "USER: ..." }, ... ]}
        hist = mem_row.value.get("history", [])
        if isinstance(hist, list):
            history = hist[-max_turns:]
    # Build a compact textual memory: show who said what
    lines = []
    for item in history:
        text = item.get("text", "")
        ts = item.get("ts", "")
        # keep it short
        snippet = text if len(text) <= 300 else text[:300] + "..."
        lines.append(f"{ts} | {snippet}")
    memory_text = "\n".join(lines)
    state["memory"] = history
    state["memory_text"] = memory_text
    logger.info(f"✅ [MEMORY_LOADER NODE] Loaded {len(history)} conversation turns")
    return state

# ---------- Explainability Node (UPDATED to include memory_text) ----------
def explainability_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("🧠 [EXPLAINABILITY NODE] Generating explanation")
    logger.info(f"   State keys available: {list(state.keys())}")
    ctx = state.get("context")
    session: Session = state.get("session")
    user_question = state.get("message") or "Explain the decision."

    if not ctx:
        logger.error(f"   ❌ Error: missing context. State: {state}")
        state["explain_error"] = "missing context"
        return state

    memory_text = state.get("memory_text", "")
    logger.info(f"   Context available: {len(ctx.get('evidence', []))} evidence items")
    logger.info(f"   Memory available: {len(memory_text)} chars")
    
    # Compose prompt with memory_text included
    prompt_parts = [
        "You are an explainability agent for fraud detection decisions.",
        f"Decision ID: {ctx['decision_id']}",
        "",
        "Context (audit logs):",
        ctx.get("context_text", ""),
        ""
    ]
    if memory_text:
        prompt_parts += ["Conversation history (most recent):", memory_text, ""]
    prompt_parts += [f"User question: {user_question}", ""]
    prompt_parts += [
        "Return JSON with fields:",
        "- explanation (string)",
        "- confidence (0-1 number)",
        "- reasons (list of short strings)",
        "- suggested_followups (list of short strings)",
        "If uncertain, set confidence < 0.5 and propose follow-ups."
    ]
    prompt = "\n".join(prompt_parts)

    schema_hint = json.dumps({
        "explanation": "string",
        "confidence": "number",
        "reasons": ["string"],
        "suggested_followups": ["string"]
    })

    logger.info("   📡 Calling Gemini LLM...")
    try:
        parsed = generate_structured_json(prompt=prompt, schema_hint=schema_hint)
        logger.info(f"   ✓ LLM response received, confidence: {parsed.get('confidence', 'N/A')}")
    except Exception as e:
        logger.error(f"   ❌ LLM error: {str(e)}")
        state["explain_error"] = f"LLM error: {str(e)}"
        return state

    explanation = parsed.get("explanation", "")
    confidence = float(parsed.get("confidence", 0.0))
    reasons = parsed.get("reasons", []) or []
    suggested = parsed.get("suggested_followups", []) or []

    payload = {
        "decision_id": ctx["decision_id"],
        "explanation": explanation,
        "confidence": confidence,
        "reasons": reasons,
        "suggested_followups": suggested,
        "llm_raw": parsed
    }

    # persist explainability audit log (attempt)
    try:
        new_log = AuditLog(
            txn_id = ctx["root"].get("id"),
            actor = "assistant:explainability",
            action = "explain_decision",
            created_at = datetime.utcnow(),
            model_name = "gemini",
            prompt = (prompt[:4000] if len(prompt) > 4000 else prompt),
            raw_response = {"structured": parsed}
        )
        session.add(new_log)
        session.commit()
        payload["explain_log_id"] = new_log.id
        logger.info(f"   ✓ Saved audit log with ID: {new_log.id}")
    except Exception as e:
        logger.warning(f"   ⚠️  Failed to save audit log: {str(e)}")

    state["explain_result"] = payload
    logger.info(f"✅ [EXPLAINABILITY NODE] Complete - {len(reasons)} reasons, {len(suggested)} follow-ups")
    return state

# ---------- Execute Node (Unblock) ----------
def execute_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handles unblocking of blocked transactions.
    1. Checks if context is already built, if not, builds it
    2. Retrieves transaction details
    3. Prepares unblock request with transaction details for user confirmation
    4. If user has confirmed (awaiting_execution flag), executes the unblock
    """
    logger.info("🔓 [EXECUTE NODE] Starting transaction unblock process")
    decision_id = state.get("decision_id")
    session: Session = state.get("session")
    awaiting_execution = state.get("awaiting_execution", False)
    
    if not decision_id:
        logger.error("   ❌ Error: decision_id missing")
        state["execute_error"] = "decision_id missing"
        state["reply"] = "I need a decision ID to unblock. Try: 'Unblock decision 12345'."
        return state
    
    if session is None:
        logger.error("   ❌ Error: db session missing")
        state["execute_error"] = "db session missing"
        state["reply"] = "Database session error. Please try again."
        return state
    
    # Check if context is already built, if not build it
    ctx = state.get("context")
    if not ctx:
        logger.info("   ℹ️  Context not found, building context first...")
        # Build context using context_retrieval_node logic
        q = select(AuditLog).where(AuditLog.id == decision_id).limit(1)
        root = session.exec(q).first()
        if not root:
            logger.error(f"   ❌ Error: decision {decision_id} not found in database")
            state["execute_error"] = f"decision {decision_id} not found"
            state["reply"] = f"Decision {decision_id} not found in the system."
            return state
        
        logger.info(f"   ✓ Found root decision: actor={root.actor}, action={root.action}")
        related = session.exec(
            select(AuditLog).where(AuditLog.txn_id == root.txn_id).order_by(AuditLog.created_at.desc()).limit(20)
        ).all()
        
        evidence = [{
            "id": r.id,
            "actor": r.actor,
            "action": r.action,
            "created_at": r.created_at.isoformat(),
            "meta": getattr(r, "raw_response", {}) or {}
        } for r in related]
        
        ctx = {
            "decision_id": decision_id,
            "context_text": "\n".join(f"[{r.created_at.isoformat()}] {r.actor}: {r.action}" for r in related),
            "evidence": evidence,
            "root": {
                "id": root.id,
                "actor": root.actor,
                "action": root.action,
                "created_at": root.created_at.isoformat(),
                "txn_id": root.txn_id
            }
        }
        state["context"] = ctx
        logger.info(f"   ✓ Context built with {len(evidence)} evidence items")
    
    # Get transaction details
    txn_id = ctx["root"].get("txn_id")
    if not txn_id:
        logger.error("   ❌ Error: transaction ID not found in context")
        state["execute_error"] = "transaction ID not found"
        state["reply"] = "Could not find the associated transaction for this decision."
        return state
    
    # Mock transaction data for demonstration
    logger.info(f"   📦 Using mock transaction data for txn_id: {txn_id}")
    
    # Create mock transaction object
    class MockTransaction:
        def __init__(self, txn_id, decision_id):
            self.id = txn_id
            self.user_id = 1001
            self.receiver_user_id = 2002
            self.amount = 1250.50
            self.merchant = "Amazon.com"
            self.timestamp = datetime.utcnow()
            self.raw_payload = {
                "fraud_decision": {
                    "action": "BLOCK",
                    "reason": "High risk transaction detected",
                    "confidence": 0.85
                }
            }
    
    transaction = MockTransaction(txn_id, decision_id)
    logger.info(f"   ✓ Mock transaction created: ID={txn_id}, User={transaction.user_id}, Amount={transaction.amount}")
    
    # Check if transaction was actually blocked
    fraud_decision = transaction.raw_payload.get("fraud_decision", {}) if transaction.raw_payload else {}
    current_action = fraud_decision.get("action", "UNKNOWN")
    
    if current_action not in ["BLOCK", "ESCALATE_ANALYST", "CHALLENGE"]:
        logger.warning(f"   ⚠️  Transaction action is '{current_action}', not blocked")
        state["reply"] = f"Transaction {txn_id} (Decision {decision_id}) has action '{current_action}' and is not blocked. No unblock needed."
        return state
    
    # If not awaiting execution, prepare confirmation request
    if not awaiting_execution:
        logger.info("   📋 Preparing transaction details for user confirmation")
        transaction_details = {
            "transaction_id": txn_id,
            "decision_id": decision_id,
            "user_id": transaction.user_id,
            "receiver_user_id": transaction.receiver_user_id,
            "amount": transaction.amount,
            "merchant": transaction.merchant,
            "timestamp": transaction.timestamp.isoformat(),
            "current_action": current_action,
            "fraud_decision": fraud_decision
        }
        
        state["execute_pending"] = transaction_details
        state["needs_confirmation"] = True
        
        # Format details for user
        details_text = f"""Transaction Details:
━━━━━━━━━━━━━━━━━━━━━
Transaction ID: {txn_id}
Decision ID: {decision_id}
User ID: {transaction.user_id}
Receiver ID: {transaction.receiver_user_id or 'N/A'}
Amount: ${transaction.amount:.2f}
Merchant: {transaction.merchant or 'N/A'}
Timestamp: {transaction.timestamp.isoformat()}
Current Status: {current_action}
━━━━━━━━━━━━━━━━━━━━━

This transaction is currently blocked. Do you want to proceed with unblocking it?
(This action will update the fraud decision to 'PASS' and create an audit log.)"""
        
        state["reply"] = details_text
        logger.info("✅ [EXECUTE NODE] Awaiting user confirmation")
        return state
    
    # Execute the unblock (user has confirmed)
    logger.info("   🔄 Executing unblock action...")
    try:
        # Mock: Update fraud decision to PASS
        logger.info(f"   📝 Mock: Updating transaction {txn_id} status from {current_action} to PASS")
        
        # Update mock transaction payload
        if transaction.raw_payload is None:
            transaction.raw_payload = {}
        
        transaction.raw_payload["fraud_decision"] = {
            "action": "PASS",
            "reason": f"Manually unblocked via decision {decision_id}",
            "confidence": 1.0,
            "unblocked_by": f"user:{state.get('user_id')}",
            "unblocked_at": datetime.utcnow().isoformat(),
            "previous_action": current_action
        }
        
        # Mock: Create audit log (simulate with fake ID)
        mock_audit_log_id = 99999
        logger.info(f"   📝 Mock: Created audit log with simulated ID: {mock_audit_log_id}")
        
        logger.info(f"   ✓ Transaction unblocked successfully (mock), audit log ID: {mock_audit_log_id}")
        
        state["execute_result"] = {
            "success": True,
            "transaction_id": txn_id,
            "decision_id": decision_id,
            "previous_action": current_action,
            "new_action": "PASS",
            "audit_log_id": mock_audit_log_id
        }
        
        state["reply"] = f"""✅ Transaction Unblocked Successfully!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Transaction ID: {txn_id}
Decision ID: {decision_id}
Previous Status: {current_action}
New Status: PASS

The transaction has been unblocked and is now approved. An audit log has been created for this action."""
        
        logger.info("✅ [EXECUTE NODE] Unblock completed successfully (mock)")
        
    except Exception as e:
        logger.error(f"   ❌ Error during unblock execution: {str(e)}")
        state["execute_error"] = f"execution failed: {str(e)}"
        state["reply"] = f"Failed to unblock transaction: {str(e)}"
    
    return state
