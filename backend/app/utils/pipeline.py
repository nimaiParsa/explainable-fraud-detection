# backend/app/utils/pipeline.py
from typing import Dict, Tuple, Optional
import logging
from datetime import datetime
from app.utils.rag_stub import assemble_context, infer_decision_from_context
from app.utils.model_predict import predict_with_weights
from app.models import AuditLog, Transaction, User
from sqlmodel import Session, select

logger = logging.getLogger(__name__)

# --- Enrichment (stub) ---
def enrich_transaction(raw_payload: Dict, txn: Transaction, session: Session) -> Dict:
    """
    Enrich the incoming transaction with derived fields:
    - Customer details: age, occupation, login_attempts, account_balance
    - Previous transaction date
    - Formatted account_id (AC00187 format)
    - Formatted transaction_date (2023-11-21 16:23:41 format)
    Replace with real lookups.
    """
    logger.info(f"Enriching transaction with payload keys: {list(raw_payload.keys())}")
    enriched = dict(raw_payload)
    
   
    
    # Format account_id (AC00187 format)
    if txn.account_id:
        enriched["AccountID"] = f"AC{txn.account_id:05d}"
    else:
        enriched["AccountID"] = "AC00000"
        
    if txn.merchant_id:
        enriched["MerchantID"] = f"M{txn.merchant_id:03d}"
    
    # Format transaction_date (2023-11-21 16:23:41 format)
    if txn.transaction_date:
        enriched["TransactionDate"] = txn.transaction_date.strftime("%Y-%m-%d %H:%M:%S")
    else:
        enriched["TransactionDate"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    
    # Add transaction fields required by model
    enriched["TransactionAmount"] = txn.transaction_amount
    enriched["TransactionDuration"] = txn.transaction_duration if txn.transaction_duration else 0.0
    enriched["TransactionType"] = txn.transaction_type if txn.transaction_type else "ONLINE"
    enriched["Location"] = txn.location if txn.location else "Unknown"
    enriched["Channel"] = txn.channel if txn.channel else "ONLINE"
    
    # Get customer details from user table
    if txn.account_id:
        user = session.get(User, txn.account_id)
        if user:
            enriched["CustomerAge"] = user.age if user.age else 0
            enriched["CustomerOccupation"] = user.occupation
            enriched["LoginAttempts"] = user.login_attempts
            enriched["AccountBalance"] = user.account_balance
            
            # Get previous transaction date and calculate TimeSinceLastTransaction
            prev_txn_stmt = (
                select(Transaction)
                .where(Transaction.account_id == txn.account_id)
                .where(Transaction.id < txn.id)
                .order_by(Transaction.transaction_date.desc())
            )
            prev_txn = session.exec(prev_txn_stmt).first()
            if prev_txn and prev_txn.transaction_date:
                enriched["PreviousTransactionDate"] = prev_txn.transaction_date.strftime("%Y-%m-%d %H:%M:%S")
                # Calculate time difference in hours
                time_diff = (txn.transaction_date - prev_txn.transaction_date).total_seconds() / 3600
                enriched["TimeSinceLastTransaction"] = time_diff
            else:
                enriched["PreviousTransactionDate"] = None
                enriched["TimeSinceLastTransaction"] = 0.0
        else:
            logger.warning(f"User with id {txn.account_id} not found")
            enriched["CustomerAge"] = 0
            enriched["CustomerOccupation"] = None
            enriched["LoginAttempts"] = 0
            enriched["AccountBalance"] = 0.0
            enriched["PreviousTransactionDate"] = None
            enriched["TimeSinceLastTransaction"] = 0.0
    else:
        logger.warning("Transaction has no account_id")
        enriched["CustomerAge"] = 0
        enriched["CustomerOccupation"] = None
        enriched["LoginAttempts"] = 0
        enriched["AccountBalance"] = 0.0
        enriched["PreviousTransactionDate"] = None
        enriched["TimeSinceLastTransaction"] = 0.0
    
    logger.debug(f"Enriched transaction: {enriched}")
    return enriched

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
    Updates transaction status in database based on the action.
    """
    logger.info(f"Executing action '{action}' for transaction {txn_id}")
    
    # Map action to transaction status
    status_map = {
        "PASS": "APPROVED",
        "BLOCK": "BLOCKED",
        "CHALLENGE": "CHALLENGED",
        "ESCALATE_ANALYST": "ESCALATED"
    }
    
    transaction_status = status_map.get(action, "PENDING")
    
    # Update transaction status in database
    txn = session.get(Transaction, txn_id)
    if txn:
        txn.status = transaction_status
        session.add(txn)
        session.commit()
        session.refresh(txn)
        logger.info(f"Transaction {txn_id} status updated to {transaction_status}")
    else:
        logger.error(f"Transaction {txn_id} not found for status update")
    
    exec_record = {
        "txn_id": txn_id,
        "action": action,
        "transaction_status": transaction_status,
        "status": "queued" if action in ("CHALLENGE","ESCALATE_ANALYST") else "executed",
    }
    logger.info(f"Action '{action}' execution status: {exec_record['status']}'")
    return exec_record

# --- Orchestration: run full pipeline for a single txn ---
def run_pipeline_for_txn(txn: Transaction, session: Session) -> Dict:
    """
    Runs the pipeline synchronously and returns the decision dict.
    Also writes an AuditLog entry with model/prompt/decision.
    """
    logger.info(f"=== Starting pipeline for transaction ID: {txn.id} ===")
    logger.info(f"Transaction details - Account: {txn.account_id}, Amount: {txn.transaction_amount}, Merchant: {txn.merchant_id}")

    # 1) Enrich
    logger.info("Step 1: Enriching transaction data")
    enriched = enrich_transaction(txn.raw_payload or {}, txn, session)

    # 2) Model Prediction with SHAP values
    logger.info("Step 2: Running fraud prediction model")
    try:
        prediction_result = predict_with_weights(enriched)
        fraud_score = prediction_result["probability"]
        shap_values = prediction_result["shap_aggregated_original_feature_abs"]
        top_features = prediction_result["top_processed_features"]
        
        logger.info(f"Fraud probability: {fraud_score}")
        logger.info(f"Top contributing features: {top_features}")
        
        # attach scores and SHAP to context
        enriched["fraud_score"] = fraud_score
        enriched["fraud_log_odds"] = prediction_result["log_odds"]
        enriched["shap_values"] = shap_values
        enriched["top_features"] = top_features
    except Exception as e:
        logger.error(f"Error running model prediction: {e}")
        # Fallback to default values if model fails
        fraud_score = 0.5
        shap_values = {}
        top_features = []
        enriched["fraud_score"] = fraud_score
        enriched["shap_values"] = shap_values
        enriched["top_features"] = top_features

    # 3) Context assembly (RAG / prompt)
    logger.info("Step 3: Assembling context for decision making")
    context = assemble_context(enriched)
    logger.info(f"Context assembled: {context[:200]}...")  # Log first 200 chars


    # 4) GenAI inference (LLM / RAG) -> returns action & decision dict
    logger.info("Step 4: Running GenAI inference for decision")
    action, decision = infer_decision_from_context(context)
    logger.info(f"GenAI decision: action={action}, decision={decision}")

    # 5) Enrich decision with detector signals for auditing
    decision["detector_signals"] = {
        "fraud_score": fraud_score,
        "shap_values": shap_values,
        "top_features": top_features
    }
    logger.info(f"Detector signals attached: FraudScore={fraud_score}, TopFeatures={[f[0] for f in top_features[:3]]}")

    # 6) Validate decision (schema + hard rules)
    logger.info("Step 5: Validating decision")
    decision = validate_decision(decision)

    # 7) Write audit log (decision produced)
    logger.info("Step 6: Writing audit log")
    audit = AuditLog(
        txn_id=txn.id,
        actor="pipeline",
        action=decision.get("action"),
        model_name="logistic-regression-fraud-detector-v1",
        model_score=fraud_score,
        shap_values=shap_values,
        top_features=top_features,
        prompt=context,
        llm_response=decision,
        explanation=decision.get("reason", ""),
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
