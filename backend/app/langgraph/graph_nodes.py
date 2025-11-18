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
    
    if any(x in msg for x in ["explain", "why", "what happened"]) and decision_id:
        intent = "explain_decision"
    elif any(x in msg for x in ["hi", "hello", "hey"]):
        intent = "greeting"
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
