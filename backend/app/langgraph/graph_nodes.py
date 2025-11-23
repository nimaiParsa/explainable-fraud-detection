# backend/app/langgraph/graph_nodes.py
from typing import Dict, Any, Optional
from sqlmodel import Session, select
from datetime import datetime
from app.models import AuditLog
from app.llm.gemini_client import generate_structured_json
import json
import logging

logger = logging.getLogger(__name__)

# ---------- Intent Node ----------
def intent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("🎯 [INTENT NODE] Starting intent classification with LLM")
    msg = state.get("message") or ""
    history = state.get("history", [])
    awaiting_execution = state.get("awaiting_execution", False)
    logger.info(f"   Message: '{msg}'")
    logger.info(f"   History length: {len(history)}")
    logger.info(f"   Awaiting Execution: {awaiting_execution}")
    
    # If awaiting execution (user is confirming), skip intent classification
    if awaiting_execution:
        logger.info("   ⚡ Awaiting execution detected - user is confirming unblock")
        
        # Extract decision_id from history (look for execute_pending in last bot message)
        decision_id = state.get("decision_id")
        if not decision_id and history:
            # Search backwards through history for the last execute_pending
            for item in reversed(history):
                if item.get("role") == "assistant" and "execute_pending" in item.get("content", ""):
                    # Try to extract decision_id from the content
                    import re
                    match = re.search(r"Decision ID:\s*(\d+)", item["content"])
                    if match:
                        decision_id = int(match.group(1))
                        logger.info(f"   ✓ Extracted decision_id from history: {decision_id}")
                        break
        
        state["intent"] = "unblock"
        state["decision_id"] = decision_id
        logger.info(f"✅ [INTENT NODE] Skipping classification - intent: 'unblock', decision_id: {decision_id}")
        return state
    
    # Build prompt for intent and decision_id classification
    prompt_parts = [
        "You are an intent classifier for a fraud detection assistant.",
        "Analyze the user's current message and conversation history to:",
        "1. Determine the user's intent",
        "2. Extract the decision ID the user is asking about (if any)",
        "",
        "IMPORTANT: Only extract decision IDs that the USER is asking about in their messages.",
        "Do NOT extract decision IDs mentioned by the assistant in suggestions or examples.",
        "If the user says a number without 'decision', consider it as a decision ID if context is about decisions.",
        "",
        "Available intents:",
        "- greeting: User is greeting or starting conversation",
        "- explain_decision: User wants explanation about a fraud decision",
        "- unblock: User wants to unblock/approve a blocked transaction",
        "- clarify_missing_decision: User wants to explain/unblock but didn't provide decision ID",
        "- unknown: Intent is unclear or doesn't match above categories",
        "",
        f"Current user message: {msg}",
        ""
    ]
    
    schema_hint = json.dumps({
        "intent": "string (one of: greeting, explain_decision, unblock, clarify_missing_decision, unknown)",
        "decision_id": "number or null (the decision ID the USER is asking about, not suggestions from assistant)",
        "reasoning": "string (brief explanation of why this intent and decision_id were chosen)"
    })
    
    prompt = "\n".join(prompt_parts)
    
    logger.info("   📡 Calling LLM for intent and decision_id classification...")
    try:
        parsed = generate_structured_json(prompt=prompt, schema_hint=schema_hint, history=history)
        intent = parsed.get("intent", "unknown")
        decision_id = parsed.get("decision_id")
        reasoning = parsed.get("reasoning", "")
        logger.info(f"   ✓ LLM classified intent: '{intent}'")
        logger.info(f"   ✓ LLM extracted decision_id: {decision_id}")
        logger.info(f"   ✓ Reasoning: {reasoning}")
    except Exception as e:
        logger.error(f"   ❌ LLM error during intent classification: {str(e)}")
        logger.info("   ⚠️  Falling back to rule-based intent classification")
        
        # Fallback: extract decision_id using regex from user message only
        import re
        ids = re.findall(r"\bdecision[:#\s]*([0-9]+)\b", msg.lower())
        if not ids:
            # Also try just numbers in context
            ids = re.findall(r"\b([0-9]{3,})\b", msg)
        decision_id = int(ids[0]) if ids else None
        
        # Fallback to simple rules for intent
        msg_lower = msg.lower()
        if any(x in msg_lower for x in ["hi", "hello", "hey", "greetings"]):
            intent = "greeting"
        elif any(x in msg_lower for x in ["unblock", "approve", "allow", "confirm"]):
            intent = "unblock" if decision_id else "clarify_missing_decision"
        elif any(x in msg_lower for x in ["explain", "why", "what happened", "tell me", "show me"]):
            intent = "explain_decision" if decision_id else "clarify_missing_decision"
        else:
            intent = "unknown"
    
    state["intent"] = intent
    state["decision_id"] = decision_id
    logger.info(f"✅ [INTENT NODE] Final intent: '{intent}', decision_id: {decision_id}")
    return state

# ---------- Greeting / Clarify / Unknown ----------
def greeting_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("👋 [GREETING NODE] Generating greeting response")
    state["reply"] = """Hello! I'm your fraud detection assistant. I can help you with:

• **Explaining fraud decisions**: "Explain decision 12345"
• **Unblocking transactions**: "Unblock decision 12345"

Just provide a decision ID and tell me what you'd like to do!"""
    logger.info("✅ [GREETING NODE] Complete")
    return state

def ask_for_id_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("❓ [ASK_FOR_ID NODE] Requesting decision ID")
    msg = state.get("message", "").lower()
    
    if state.get("intent") == "unblock":
        state["reply"] = "I'd be happy to help unblock a transaction. Please provide the decision ID. For example: 'Unblock decision 12345'"
    elif state.get("intent") == "explain_decision":
        state["reply"] = "I can explain the fraud decision for you. Please provide the decision ID. For example: 'Explain decision 12345'"
    else:
        state["reply"] = "Please provide a decision ID so I can help you. For example: 'Explain decision 12345' or 'Unblock decision 12345'"
    
    logger.info("✅ [ASK_FOR_ID NODE] Complete")
    return state

def unknown_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("❌ [UNKNOWN NODE] Intent not recognized")
    state["reply"] = """I'm here to help with fraud detection decisions. Here's what I can do:

• **Explain a decision**: "Explain decision 12345" or "Why was decision 12345 blocked?"
• **Unblock a transaction**: "Unblock decision 12345" or "Approve decision 12345"

Please provide a decision ID and let me know what you'd like to do."""
    logger.info("✅ [UNKNOWN NODE] Complete")
    return state

# ---------- Context Retrieval Utility ----------
def retrieve_context(state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Utility function to retrieve context for a decision_id.
    Checks if context already exists in state, fetches if needed.
    Returns context dict or None if error. Updates state with error info on failure.
    Automatically stores context in state['contexts'] dict.
    """
    logger.info("🔍 [CONTEXT_RETRIEVAL] Starting context retrieval")
    decision_id = state.get("decision_id")
    session: Session = state.get("session")
    
    if not decision_id:
        logger.error("   ❌ Error: decision_id missing")
        state["context_error"] = "decision_id missing"
        state["reply"] = "I need a decision ID to look up. Please provide the decision ID, for example: 'Decision 12345'"
        return None
    if session is None:
        logger.error("   ❌ Error: db session missing")
        state["context_error"] = "db session missing"
        return None
    
    # Initialize contexts dict if not present
    if "contexts" not in state or state["contexts"] is None:
        state["contexts"] = {}
    
    # Check if we already have context for this decision_id
    if decision_id in state["contexts"]:
        logger.info(f"   ✅ Context for decision {decision_id} already cached")
        return state["contexts"][decision_id]
    
    logger.info(f"   Looking up decision_id: {decision_id}")

    q = select(AuditLog).where(AuditLog.id == decision_id).limit(1)
    root = session.exec(q).first()
    if not root:
        logger.error(f"   ❌ Error: decision {decision_id} not found in database")
        state["context_error"] = f"decision {decision_id} not found"
        state["reply"] = f"Decision {decision_id} was not found in the system. Please verify the decision ID."
        return None
    
    logger.info(f"   ✓ Found root decision: actor={root.actor}, action={root.action}")
    related = session.exec(
        select(AuditLog).where(AuditLog.txn_id == root.txn_id).order_by(AuditLog.created_at.desc()).limit(20)
    ).all()
    logger.info(f"   ✓ Retrieved {len(related)} related audit logs")

    # Build comprehensive evidence from audit logs with all available fields
    evidence = []
    for r in related:
        evidence_item = {
            "id": r.id,
            "actor": r.actor,
            "action": r.action,
            "created_at": r.created_at.isoformat(),
            "model_name": r.model_name,
            "model_score": r.model_score,
            "shap_values": r.shap_values,
            "top_features": r.top_features,
            "explanation": r.explanation,
            "llm_response": r.llm_response,
            "raw_response": r.raw_response or {}
        }
        evidence.append(evidence_item)

    # Build context text with rich information
    context_lines = []
    for r in related:
        line_parts = [f"[{r.created_at.isoformat()}] {r.actor}: {r.action}"]
        
        # Add model score if available
        if r.model_score is not None:
            line_parts.append(f"(FraudScore: {r.model_score:.3f})")
        
        # Add top features if available
        if r.top_features:
            # top_features can be a list of tuples [(feature, value), ...] or a dict
            if isinstance(r.top_features, dict):
                features_list = list(r.top_features.items())[:3]
            else:
                features_list = r.top_features[:3]
            features_str = ", ".join([f"{k}={v:.2f}" for k, v in features_list])
            line_parts.append(f"[TopFeatures: {features_str}]")
        
        # Add explanation if available
        if r.explanation:
            line_parts.append(f"- {r.explanation[:100]}..." if len(r.explanation) > 100 else f"- {r.explanation}")
        
        context_lines.append(" ".join(line_parts))

    context = {
        "decision_id": decision_id,
        "context_text": "\n".join(context_lines),
        "evidence": evidence,
        "root": {
            "id": root.id,
            "actor": root.actor,
            "action": root.action,
            "created_at": root.created_at.isoformat(),
            "txn_id": root.txn_id,
            "model_name": root.model_name,
            "model_score": root.model_score,
            "shap_values": root.shap_values,
            "explanation": root.explanation,
            "llm_response": root.llm_response,
            "raw_response": root.raw_response or {}
        }
    }
    
    # Store in contexts dict
    state["contexts"][decision_id] = context
    logger.info(f"✅ [CONTEXT_RETRIEVAL] Context assembled with {len(evidence)} evidence items")
    logger.info(f"   Total cached contexts: {len(state['contexts'])}")
    return context

# ---------- Explainability Node ----------
def explainability_node(state: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("🧠 [EXPLAINABILITY NODE] Generating explanation")
    logger.info(f"   State keys available: {list(state.keys())}")
    
    # Retrieve context for this decision (will use cache if available)
    decision_id = state.get("decision_id")
    ctx = retrieve_context(state)
    if not ctx:
        # Error was set by retrieve_context
        return state
    
    session: Session = state.get("session")
    user_question = state.get("message") or "Explain the decision."

    history = state.get("history", [])
    logger.info(f"   Context available: {len(ctx.get('evidence', []))} evidence items")
    logger.info(f"   History available: {len(history)} messages")
    
    # Extract key information from root decision
    root_info = ctx.get("root", {})
    model_score = root_info.get("model_score")
    top_features = root_info.get("top_features", [])
    shap_values = root_info.get("shap_values", {})
    detector_signals = root_info.get("raw_response", {}).get("detector_signals", {})
    
    # Compose prompt (history is passed separately to the chat API)
    prompt_parts = [
        "You are an explainability agent for fraud detection decisions.",
        "You have access to comprehensive audit logs with fraud detection model outputs.",
        f"Decision ID: {ctx['decision_id']}",
        ""
    ]
    
    # Add model information if available
    if root_info.get("model_name"):
        prompt_parts.append(f"Model: {root_info['model_name']}")
    
    if model_score is not None:
        prompt_parts.append(f"Fraud Score: {model_score:.4f} (0=legitimate, 1=fraud)")
    
    # Add top contributing features
    if top_features:
        prompt_parts.append("\nTop Contributing Features:")
        # top_features can be a list of tuples [(feature, value), ...] or a dict
        if isinstance(top_features, dict):
            features_list = list(top_features.items())[:5]
        else:
            features_list = top_features[:5]
        for feature, importance in features_list:
            prompt_parts.append(f"  - {feature}: {importance:.4f}")
    
    # Add SHAP values context if available
    if shap_values:
        prompt_parts.append("\nSHAP Values Available: Yes (feature importance for this specific transaction)")
    
    # Add detector signals if available
    if detector_signals:
        prompt_parts.append("\nDetector Signals:")
        for key, value in detector_signals.items():
            if key not in ["shap_values", "top_features"]:  # Avoid duplication
                prompt_parts.append(f"  - {key}: {value}")
    
    prompt_parts.extend([
        "",
        "Full Audit Trail:",
        ctx.get("context_text", ""),
        "",
        f"User question: {user_question}",
        "",
        "Instructions:",
        "- Explain the fraud decision using the model score, top features, and SHAP values",
        "- Be specific about which features contributed to the decision and how",
        "- Reference the audit trail to show the decision timeline",
        "- Use plain language that a non-technical user can understand",
        "- If the LLM provided an explanation in the audit log, YOU MUST GIVE EXACTLY THAT SAME EXPLANATION again here",
        "",
        "Return JSON with fields:",
        "- explanation (string): Concise explanation of the fraud decision",
        "- confidence (0-1 number): Your confidence in this explanation",
        "- reasons (list of short strings): Key factors that led to this decision",
        "- suggested_followups (list of short strings): Questions user might ask next",
        "If uncertain, set confidence < 0.5 and propose follow-ups."
    ])
    prompt = "\n".join(prompt_parts)

    schema_hint = json.dumps({
        "explanation": "string",
        "confidence": "number",
        "reasons": ["string"],
        "suggested_followups": ["string"]
    })

    logger.info("   📡 Calling Gemini LLM...")
    try:
        parsed = generate_structured_json(prompt=prompt, schema_hint=schema_hint, history=history)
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
    
    # Retrieve context for this decision (will use cache if available)
    ctx = retrieve_context(state)
    if not ctx:
        # Error was set by retrieve_context
        return state
    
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
        details_text = f"""🚨 This transaction is currently blocked. Do you want to proceed with unblocking it?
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
