import random
from typing import Tuple, Dict

def assemble_context(txn_payload: dict):
    # placeholder: in real system call vector DB + retriever
    return "Summary of transaction: amount=%s, merchant=%s" % (txn_payload.get("amount"), txn_payload.get("merchant"))

def infer_decision_from_context(context: str) -> Tuple[str, dict]:
    # placeholder inference; replace with LLM chain + parser + schema validator
    actions = ["PASS", "CHALLENGE", "BLOCK", "ESCALATE_ANALYST"]
    choice = random.choice(actions)
    decision = {
        "action": choice,
        "confidence": round(random.random(), 2),
        "reason": "automated heuristic (stub)",
        "evidence": ["doc1","doc2"]
    }
    return choice, decision
