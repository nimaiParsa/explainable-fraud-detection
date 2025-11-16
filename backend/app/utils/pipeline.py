# backend/app/utils/pipeline.py
from typing import Dict, Tuple
import random
import logging
from app.utils.rag_stub import assemble_context, infer_decision_from_context
from app.models import AuditLog, Transaction
from sqlmodel import Session

logger = logging.getLogger(__name__)

# --- Enrichment (stub) ---
def enrich_transaction(raw_payload: Dict) -> Dict:
    """
    Enrich the incoming transaction with derived fields:
    - bin_country, device_fingerprint, velocity features, masked_pan, etc.
    Replace with real lookups.
    """
    logger.info(f"Enriching transaction with payload keys: {list(raw_payload.keys())}")
    enriched = dict(raw_payload)
    # example derived fields
    enriched.setdefault("bin_country", "US")
    enriched.setdefault("device_fingerprint", raw_payload.get("device", "unknown_device"))
    enriched.setdefault("masked_pan", (raw_payload.get("pan") or "0000")[:4] + "**" + (raw_payload.get("pan") or "0000")[-4:])
    # velocity stub
    enriched["tx_velocity_1h"] = random.randint(0, 10)
    logger.debug(f"Enriched transaction: {enriched}")
    return enriched

# --- Scorers / detectors (stubs) ---
def fast_score(enriched: Dict) -> float:
    # replace with model inference (LightGBM)
    score = round(random.random(), 3)
    logger.info(f"LightGBM score: {score}")
    return score

def anomaly_score(enriched: Dict) -> float:
    # replace with isolation forest / autoencoder
    score = round(random.random(), 3)
    logger.info(f"Anomaly score: {score}")
    return score

def graph_flag(enriched: Dict) -> bool:
    # replace with graph detector / neo4j / GNN
    flag = random.random() < 0.05
    logger.info(f"Graph fraud flag: {flag}")
    return flag

# --- Validator (hard rules) ---
ALLOWED_ACTIONS = {"PASS", "BLOCK", "ESCALATE_ANALYST", "CHALLENGE"}

def validate_decision(decision: Dict) -> Dict:
    # Ensure schema correctness + enforce hard rules (sanctions / consent checks)
    action = decision.get("action", "PASS")
    logger.info(f"Validating decision with action: {action}")
    if action not in ALLOWED_ACTIONS:
        logger.warning(f"Invalid action '{action}' replaced with ESCALATE_ANALYST")
        decision["action"] = "ESCALATE_ANALYST"
        decision["reason"] = (decision.get("reason","") or "") + " | replaced invalid action with ESCALATE_ANALYST"
    # clamp confidence
    if "confidence" not in decision:
        decision["confidence"] = 0.0
    logger.info(f"Validated decision: action={decision['action']}, confidence={decision['confidence']}")
    return decision

# --- Executor (stub) ---
def execute_action(txn_id: int, action: str, session: Session) -> Dict:
    """
    Execute action: in prod this will call payment network / OTP service / case management.
    For now we just create an AuditLog entry stating the execution request and return status.
    """
    logger.info(f"Executing action '{action}' for transaction {txn_id}")
    exec_record = {
        "txn_id": txn_id,
        "action": action,
        "status": "queued" if action in ("CHALLENGE","ESCALATE_ANALYST") else "executed",
    }
    logger.info(f"Action '{action}' execution status: {exec_record['status']}")
    return exec_record

# --- Orchestration: run full pipeline for a single txn ---
def run_pipeline_for_txn(txn: Transaction, session: Session) -> Dict:
    """
    Runs the pipeline synchronously and returns the decision dict.
    Also writes an AuditLog entry with model/prompt/decision.
    """
    logger.info(f"=== Starting pipeline for transaction ID: {txn.id} ===")
    logger.info(f"Transaction details - User: {txn.user_id}, Receiver: {txn.receiver_user_id}, Amount: {txn.amount}, Merchant: {txn.merchant}")

    # 1) Enrich
    logger.info("Step 1: Enriching transaction data")
    enriched = enrich_transaction(txn.raw_payload or {})

    # 2) Detectors / Scores
    logger.info("Step 2: Running fraud detectors and scorers")
    lgb_score = fast_score(enriched)
    anom = anomaly_score(enriched)
    gflag = graph_flag(enriched)

    # attach scores to context (and optionally update feature store)
    enriched["lightgbm_score"] = lgb_score
    enriched["anomaly_score"] = anom
    enriched["graph_alert"] = gflag

    # 3) Context assembly (RAG / prompt)
    logger.info("Step 3: Assembling context for decision making")
    context = assemble_context(enriched)
    logger.debug(f"Context assembled: {context[:200]}...")  # Log first 200 chars

    # 4) GenAI inference (LLM / RAG) -> returns action & decision dict
    logger.info("Step 4: Running GenAI inference for decision")
    action, decision = infer_decision_from_context(context)
    logger.info(f"GenAI decision: action={action}, decision={decision}")

    # 5) Enrich decision with detector signals for auditing
    decision["detector_signals"] = {
        "lightgbm_score": lgb_score,
        "anomaly_score": anom,
        "graph_flag": gflag
    }
    logger.info(f"Detector signals attached: LightGBM={lgb_score}, Anomaly={anom}, GraphFlag={gflag}")

    # 6) Validate decision (schema + hard rules)
    logger.info("Step 5: Validating decision")
    decision = validate_decision(decision)

    # 7) Write audit log (decision produced)
    logger.info("Step 6: Writing audit log")
    audit = AuditLog(
        txn_id=txn.id,
        actor="pipeline",
        action=decision.get("action"),
        model_name="rag-stub-v0",
        prompt=context,
        raw_response=decision
    )
    session.add(audit)
    session.commit()
    logger.info(f"Audit log created for transaction {txn.id}")

    # 8) Execute (stub) - may be queued or require human approval for some actions
    logger.info("Step 7: Executing action")
    exec_result = execute_action(txn.id, decision["action"], session)

    # 9) Append execution result to decision and return to caller
    decision["exec_result"] = exec_result
    logger.info(f"=== Pipeline completed for transaction {txn.id} - Final action: {decision['action']} ===")
    return decision
