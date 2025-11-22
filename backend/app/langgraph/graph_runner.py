# backend/app/langgraph/graph_runner.py
from langgraph.graph import StateGraph, END
from typing import Dict, Any, Optional, TypedDict
from sqlmodel import Session
import logging
from app.langgraph.graph_nodes import (
    intent_node,
    greeting_node,
    ask_for_id_node,
    unknown_node,
    context_retrieval_node,
    memory_loader_node,
    explainability_node,
    execute_node
)

logger = logging.getLogger(__name__)

# Define the state schema
class GraphState(TypedDict, total=False):
    session: Session
    user_id: int
    message: str
    decision_id: Optional[int]
    intent: Optional[str]
    reply: Optional[str]
    explain_result: Optional[Dict[str, Any]]
    context: Optional[Dict[str, Any]]
    context_error: Optional[str]
    memory: Optional[list]
    memory_text: Optional[str]
    explain_error: Optional[str]
    execute_pending: Optional[Dict[str, Any]]
    execute_result: Optional[Dict[str, Any]]
    execute_error: Optional[str]
    needs_confirmation: Optional[bool]
    awaiting_execution: Optional[bool]

# Condition functions (unchanged)
def is_greeting(state: Dict[str, Any]) -> bool:
    return state.get("intent") == "greeting"

def is_clarify(state: Dict[str, Any]) -> bool:
    return state.get("intent") == "clarify_missing_decision"

def is_explain(state: Dict[str, Any]) -> bool:
    return state.get("intent") == "explain_decision"

def is_unblock(state: Dict[str, Any]) -> bool:
    return state.get("intent") == "unblock"

def is_unknown(state: Dict[str, Any]) -> bool:
    return state.get("intent") == "unknown"

def route_intent(state: GraphState) -> str:
    """Route based on intent classification"""
    intent = state.get("intent", "unknown")
    logger.info(f"🧭 [ROUTING] Intent '{intent}' detected")
    
    if intent == "greeting":
        next_node = "greeting"
    elif intent == "clarify_missing_decision":
        next_node = "ask_for_id"
    elif intent == "explain_decision":
        next_node = "context_retrieval"
    elif intent == "unblock":
        next_node = "execute"
    else:
        next_node = "unknown"
    
    logger.info(f"   ➡️  Routing to node: '{next_node}'")
    return next_node

def build_graph():
    logger.info("🔧 [GRAPH] Building LangGraph workflow")
    g = StateGraph(GraphState)
    
    # Add nodes
    g.add_node("intent", intent_node)
    g.add_node("greeting", greeting_node)
    g.add_node("ask_for_id", ask_for_id_node)
    g.add_node("unknown", unknown_node)
    g.add_node("context_retrieval", context_retrieval_node)
    g.add_node("memory_loader", memory_loader_node)
    g.add_node("explain", explainability_node)
    g.add_node("execute", execute_node)

    # Set entry point
    g.set_entry_point("intent")

    # Conditional routing out of 'intent' node
    g.add_conditional_edges(
        "intent",
        route_intent,
        {
            "greeting": "greeting",
            "ask_for_id": "ask_for_id",
            "context_retrieval": "context_retrieval",
            "execute": "execute",
            "unknown": "unknown"
        }
    )

    # Terminal nodes
    g.add_edge("greeting", END)
    g.add_edge("ask_for_id", END)
    g.add_edge("unknown", END)

    # When the path is explain_decision:
    # context_retrieval -> memory_loader -> explain -> END
    g.add_edge("context_retrieval", "memory_loader")
    g.add_edge("memory_loader", "explain")
    g.add_edge("explain", END)
    
    # When the path is unblock:
    # execute -> END (execute node handles context building if needed)
    g.add_edge("execute", END)

    logger.info("✅ [GRAPH] Workflow compiled successfully")
    return g.compile()

GRAPH = build_graph()

def execute_langgraph(session: Session, user_id: int, message: str, decision_id: Optional[int] = None, awaiting_execution: Optional[bool] = None):
    logger.info("="*80)
    logger.info("🚀 [LANGGRAPH EXECUTION] Starting new conversation turn")
    logger.info(f"   User ID: {user_id}")
    logger.info(f"   Message: '{message}'")
    logger.info(f"   Decision ID: {decision_id}")
    logger.info(f"   Awaiting Execution: {awaiting_execution}")
    logger.info("="*80)
    
    state: GraphState = {
        "session": session,
        "user_id": user_id,
        "message": message,
        "decision_id": decision_id,
        "intent": None,
        "reply": None,
        "explain_result": None,
        "awaiting_execution": awaiting_execution or False
    }

    logger.info("🎯 [GRAPH] Invoking workflow...")
    final_state = GRAPH.invoke(state)
    logger.info("✅ [GRAPH] Workflow execution complete")

    # if explain_result exists: format reply
    explain_res = final_state.get("explain_result")
    if explain_res:
        logger.info("📤 [RESULT] Formatting explanation response")
        ex = explain_res
        reply = f"{ex['explanation']}\n\nConfidence: {ex.get('confidence', 0):.2f}"
        if ex.get("suggested_followups"):
            reply += "\nSuggested follow-ups: " + ", ".join(ex["suggested_followups"])
        
        result = {
            "reply": reply,
            "intent": "explain_decision",
            "explanation": ex["explanation"],
            "confidence": ex["confidence"],
            "reasons": ex["reasons"],
            "suggested_followups": ex["suggested_followups"],
            "llm_raw": ex.get("llm_raw")
        }
        logger.info(f"✅ [EXECUTION] Complete - confidence: {ex['confidence']:.2f}")
        logger.info("="*80)
        return result
    
    # if execute_result exists: format reply for unblock
    execute_res = final_state.get("execute_result")
    if execute_res:
        logger.info("📤 [RESULT] Formatting execute response")
        result = {
            "reply": final_state.get("reply"),
            "intent": "unblock",
            "execute_result": execute_res
        }
        logger.info(f"✅ [EXECUTION] Complete - unblock successful")
        logger.info("="*80)
        return result
    
    # if needs_confirmation: return pending confirmation
    if final_state.get("needs_confirmation"):
        logger.info("📤 [RESULT] Returning confirmation request")
        result = {
            "reply": final_state.get("reply"),
            "intent": "unblock",
            "needs_confirmation": True,
            "execute_pending": final_state.get("execute_pending")
        }
        logger.info(f"✅ [EXECUTION] Complete - awaiting confirmation")
        logger.info("="*80)
        return result

    # Non-explain intents:
    intent = final_state.get("intent")
    logger.info(f"📤 [RESULT] Formatting simple response for intent: {intent}")
    
    if intent == "greeting":
        result = {"reply": final_state.get("reply"), "intent": "greeting"}
    elif intent == "clarify_missing_decision":
        result = {"reply": final_state.get("reply"), "intent": "clarify_missing_decision"}
    elif intent == "unknown":
        result = {"reply": final_state.get("reply"), "intent": "unknown"}
    elif intent == "unblock":
        # Unblock intent but no execute_result (probably error)
        result = {"reply": final_state.get("reply"), "intent": "unblock"}
    else:
        logger.error("❌ [EXECUTION] Unexpected result state")
        result = {"reply": "unexpected result", "intent": "error"}
    
    logger.info(f"✅ [EXECUTION] Complete - intent: {intent}")
    logger.info("="*80)
    return result
