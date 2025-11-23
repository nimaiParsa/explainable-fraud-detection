import os
import json
import numpy as np
import pandas as pd
import joblib
from scipy.special import expit

FILE_PATH = "bank_transactions_data_2.csv"
MODELING_FEATURES = ['TransactionAmount', 'TransactionDuration', 'LoginAttempts', 'AccountBalance', 'CustomerAge', 'TimeSinceLastTransaction']
CATEGORICAL_FEATURES = ['TransactionType', 'Location', 'Channel']
FRAUD_VOTES_THRESHOLD = 3 # Majority voting rule: 3 out of 5 models
PROXY_LABEL_CONSENSUS = 2 # FIX 2: Require 2/3 unsupervised models for LR training label


def predict_with_weights(raw_input, artifacts_dir=None):
    """Load saved weights and preprocessing artifacts and predict probability + SHAP contributions.

    raw_input: dict, pd.Series or pd.DataFrame (single row or multiple rows)
    Returns: dict with probability(s), log_odds, shap per processed feature and aggregated per original feature
    """
    # Load manifest and weights
    abs_path = os.path.dirname(os.path.abspath(__file__))
    if artifacts_dir is None:
        # Use absolute path relative to this file's location
        artifacts_dir = os.path.join(abs_path, "model_artifacts")
    manifest_path = os.path.join(artifacts_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        raise FileNotFoundError(f"Artifacts manifest not found at {manifest_path}")
    with open(manifest_path, "r") as f:
        manifest = json.load(f)
        
    weights_path = os.path.join(abs_path, manifest["model_artifacts"]["weights_npz"])

    weights = np.load(weights_path, allow_pickle=True)
    coef = weights["coef"]  # shape (1, n_features)
    intercept = float(weights["intercept"])
    processed_feature_names = list(weights["feature_names"])

    # Load preprocessing objects
    scaler = joblib.load(manifest["model_artifacts"]["scaler"]) if os.path.exists(manifest["model_artifacts"]["scaler"]) else None
    encoder = joblib.load(manifest["model_artifacts"]["encoder"]) if os.path.exists(manifest["model_artifacts"]["encoder"]) else None

    # Normalize input to DataFrame
    if isinstance(raw_input, dict) or isinstance(raw_input, pd.Series):
        df_in = pd.DataFrame([raw_input])
    elif isinstance(raw_input, pd.DataFrame):
        df_in = raw_input.copy()
    else:
        raise ValueError("raw_input must be dict, pd.Series or pd.DataFrame")

    # Ensure required columns exist
    missing_num = [c for c in MODELING_FEATURES if c not in df_in.columns]
    missing_cat = [c for c in CATEGORICAL_FEATURES if c not in df_in.columns]
    if missing_num or missing_cat:
        raise ValueError(f"Missing expected columns. Missing numeric: {missing_num}, missing categorical: {missing_cat}")

    # Preprocess
    num_vals = scaler.transform(df_in[MODELING_FEATURES]) if scaler is not None else df_in[MODELING_FEATURES].values
    cat_vals = encoder.transform(df_in[CATEGORICAL_FEATURES]) if encoder is not None else np.empty((len(df_in), 0))
    cat_cols = list(encoder.get_feature_names_out(CATEGORICAL_FEATURES)) if encoder is not None else []

    processed = pd.DataFrame(np.hstack([num_vals, cat_vals]), columns=list(MODELING_FEATURES) + cat_cols)

    # Reorder/process to the saved processed_feature_names ordering (fill missing with zeros)
    for col in processed_feature_names:
        if col not in processed.columns:
            processed[col] = 0.0
    processed = processed[processed_feature_names]

    # Compute linear output and probability
    lin_output = processed.values.dot(coef.T).reshape(-1) + intercept
    proba = expit(lin_output)

    # Compute SHAP-like contributions for linear model: contribution = coef * feature_value (log-odds space)
    shap_contribs = (processed.values * coef).reshape(processed.shape)

    results = []
    for i in range(processed.shape[0]):
        row_processed = processed.iloc[i]
        row_shap = shap_contribs[i]
        shap_per_processed = dict(zip(processed_feature_names, row_shap))

        # Aggregate one-hot contributions back to original categorical features
        agg_shap_original = {}
        # Numeric features: keep as-is
        for f in MODELING_FEATURES:
            agg_shap_original[f] = shap_per_processed.get(f, 0.0)
        # Categorical: sum absolute contributions of corresponding one-hot columns
        for cat in CATEGORICAL_FEATURES:
            cat_prefixes = [c for c in processed_feature_names if c.startswith(cat + "_")]
            agg_shap_original[cat] = float(sum(abs(shap_per_processed.get(c, 0.0)) for c in cat_prefixes))

        # Top features by absolute impact (processed-level)
        top_idx = np.argsort(np.abs(row_shap))[-5:][::-1]
        top_feats = [(processed_feature_names[idx], float(row_shap[idx])) for idx in top_idx]

        results.append({
            "log_odds": float(lin_output[i]),
            "probability": float(proba[i]),
            "shap_per_processed_feature": {k: float(v) for k, v in shap_per_processed.items()},
            "shap_aggregated_original_feature_abs": agg_shap_original,
            "top_processed_features": top_feats
        })

    return results[0] if len(results) == 1 else results

