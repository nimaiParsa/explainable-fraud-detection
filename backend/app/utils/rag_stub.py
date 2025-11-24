import logging
from typing import Tuple, Dict
from app.llm.gemini_client import generate_structured_json

logger = logging.getLogger(__name__)

def assemble_context(txn_payload: dict) -> str:
    """
    Assemble a comprehensive prompt for fraud detection analysis based on enriched transaction data.
    """
    # Extract key fields from enriched payload
    account_id = txn_payload.get("AccountID", "Unknown")
    transaction_date = txn_payload.get("TransactionDate", "Unknown")
    transaction_amount = txn_payload.get("TransactionAmount", 0)
    transaction_type = txn_payload.get("TransactionType", "Unknown")
    location = txn_payload.get("Location", "Unknown")
    channel = txn_payload.get("Channel", "Unknown")
    transaction_duration = txn_payload.get("TransactionDuration", 0)
    
    # Customer details
    customer_age = txn_payload.get("CustomerAge", "Unknown")
    customer_occupation = txn_payload.get("CustomerOccupation", "Unknown")
    login_attempts = txn_payload.get("LoginAttempts", 0)
    account_balance = txn_payload.get("AccountBalance", 0)
    previous_transaction_date = txn_payload.get("PreviousTransactionDate", "None")
    time_since_last_txn = txn_payload.get("TimeSinceLastTransaction", 0)
    
    # Fraud detection model outputs
    fraud_score = txn_payload.get("fraud_score", 0)
    fraud_log_odds = txn_payload.get("fraud_log_odds", 0)
    shap_values = txn_payload.get("shap_values", {})
    top_features = txn_payload.get("top_features", [])
    
    # Format top features for readability
    top_features_str = ""
    if top_features:
        top_features_str = "\n".join([f"  - {feat[0]}" for feat in top_features[:5]])
    else:
        top_features_str = "  No feature importance data available"
    
    # Format SHAP values for key features
    # shap_summary = ""
    # if shap_values:
    #     shap_items = sorted(shap_values.items(), key=lambda x: abs(x[1]), reverse=True)[:5]
    #     shap_summary = "\n".join([f"  - {key}: {value:.4f}" for key, value in shap_items])
    # else:
    #     shap_summary = "  No SHAP values available"
        
    # Build comprehensive prompt
    prompt = f"""You are an expert fraud detection analyst. Analyze the following transaction and determine the appropriate action.

TRANSACTION DETAILS:
- Account ID: {account_id}
- Transaction Date: {transaction_date}
- Amount: ${transaction_amount:,.2f}
- Transaction Type: {transaction_type}
- Location: {location}
- Channel: {channel}
- Duration: {transaction_duration} seconds

CUSTOMER PROFILE:
- Age: {customer_age}
- Occupation: {customer_occupation}
- Login Attempts: {login_attempts}
- Account Balance: ${account_balance:,.2f}
- Previous Transaction: {previous_transaction_date}
- Time Since Last Transaction: {time_since_last_txn:.2f} hours

FRAUD DETECTION MODEL OUTPUT:
- Fraud Probability: {fraud_score:.4f} ({fraud_score*100:.2f}%)
- Log Odds: {fraud_log_odds:.4f}

TOP CONTRIBUTING FEATURES (SHAP):
{top_features_str}

ANALYSIS REQUIREMENTS:
1. Evaluate the fraud probability and contributing factors
2. Consider the customer profile and transaction context
3. Assess risk level (low, medium, high)
4. Determine appropriate action: PASS, CHALLENGE, BLOCK, or ESCALATE_ANALYST
5. Provide clear reasoning based on the data

DECISION CRITERIA:
- PASS: Low risk, normal transaction pattern (fraud_score < 0.3)
- CHALLENGE: Medium risk, requires additional authentication (0.3 <= fraud_score < 0.6)
- BLOCK: High risk, suspicious patterns detected (0.6 <= fraud_score < 0.8)
- ESCALATE_ANALYST: Very high risk or complex case requiring human review (fraud_score >= 0.8)

Provide your analysis and decision in 100 words or less."""

    return prompt

def infer_decision_from_context(context: str) -> Tuple[str, dict]:
    """
    Call LLM to make fraud detection decision based on context.
    Returns action and structured decision with parsing and validation.
    """
    logger.info("Calling LLM for fraud detection decision")
    
    # Define expected JSON schema
    schema_hint = """{
        "action": "PASS|CHALLENGE|BLOCK|ESCALATE_ANALYST",
        "confidence": 0.0-1.0,
        "risk_level": "low|medium|high|critical",
        "reason": "detailed explanation",
        "key_factors": ["factor1", "factor2", ...],
        "recommended_steps": ["step1", "step2", ...]
    }"""
    
    try:
        # Call Gemini LLM
        response = generate_structured_json(
            prompt=context,
            schema_hint=schema_hint,
            max_output_tokens=5000
        )
        
        logger.info(f"LLM raw response: {response}")
        
        # Parse and validate response
        action = response.get("action", "ESCALATE_ANALYST")
        
        # Validate action
        valid_actions = {"PASS", "CHALLENGE", "BLOCK", "ESCALATE_ANALYST"}
        if action not in valid_actions:
            logger.warning(f"Invalid action '{action}' from LLM, defaulting to ESCALATE_ANALYST")
            action = "ESCALATE_ANALYST"
            response["action"] = action
            response["reason"] = f"Invalid action detected. Original: {response.get('action')}. " + response.get("reason", "")
        
        # Ensure confidence is in valid range
        confidence = response.get("confidence", 0.5)
        if not isinstance(confidence, (int, float)) or confidence < 0 or confidence > 1:
            logger.warning(f"Invalid confidence {confidence}, defaulting to 0.5")
            confidence = 0.5
            response["confidence"] = confidence
        
        # Ensure required fields exist
        decision = {
            "action": action,
            "confidence": float(confidence),
            "risk_level": response.get("risk_level", "medium"),
            "reason": response.get("reason", "LLM analysis completed"),
            "key_factors": response.get("key_factors", []),
            "recommended_steps": response.get("recommended_steps", []),
            "evidence": response.get("evidence", [])
        }
        
        logger.info(f"Validated decision: action={action}, confidence={confidence}")
        return action, decision
        
    except Exception as e:
        logger.error(f"Error during LLM inference: {e}")
        # Fallback decision on error
        fallback_action = "ESCALATE_ANALYST"
        fallback_decision = {
            "action": fallback_action,
            "confidence": 0.0,
            "risk_level": "unknown",
            "reason": f"LLM inference failed: {str(e)}. Escalating to analyst for manual review.",
            "key_factors": ["llm_error"],
            "recommended_steps": ["Manual review required"],
            "evidence": []
        }
        return fallback_action, fallback_decision
