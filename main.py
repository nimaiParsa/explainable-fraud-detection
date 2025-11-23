import pandas as pd
import numpy as np
import shap
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.cluster import KMeans, DBSCAN
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from scipy.stats import zscore
from sklearn.model_selection import train_test_split
import warnings

# Suppress all warnings
warnings.filterwarnings("ignore")

# --- Configuration ---
FILE_PATH = "bank_transactions_data_2.csv"
MODELING_FEATURES = ['TransactionAmount', 'TransactionDuration', 'LoginAttempts', 'AccountBalance', 'CustomerAge', 'TimeSinceLastTransaction']
CATEGORICAL_FEATURES = ['TransactionType', 'Location', 'Channel']
FRAUD_VOTES_THRESHOLD = 3 # Majority voting rule: 3 out of 5 models
PROXY_LABEL_CONSENSUS = 2 # FIX 2: Require 2/3 unsupervised models for LR training label

# --- 1. Data Loading and Preprocessing ---
try:
    data = pd.read_csv(FILE_PATH)
except FileNotFoundError:
    print(f"Error: File not found at {FILE_PATH}. Please check the path.")
    exit()

print("--- Data Loading and Preprocessing ---")

# Handle missing values 
numeric_columns = data.select_dtypes(include=['float64', 'int64']).columns
data[numeric_columns] = data[numeric_columns].fillna(data[numeric_columns].median())

# Feature Engineering: Time Since Last Transaction
data['TransactionDate'] = pd.to_datetime(data['TransactionDate'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
data['PreviousTransactionDate'] = pd.to_datetime(data['PreviousTransactionDate'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
time_diff = (data['TransactionDate'] - data['PreviousTransactionDate']).dt.total_seconds().fillna(data['TransactionDuration'])
data['TimeSinceLastTransaction'] = time_diff

# --- 2. Preprocessing for Modeling ---
scaler = StandardScaler()
encoder = OneHotEncoder(sparse_output=False, handle_unknown='ignore', drop='first')

numeric_scaled = pd.DataFrame(scaler.fit_transform(data[MODELING_FEATURES]), columns=MODELING_FEATURES, index=data.index)
categorical_encoded = pd.DataFrame(encoder.fit_transform(data[CATEGORICAL_FEATURES]),
                                   columns=encoder.get_feature_names_out(CATEGORICAL_FEATURES), index=data.index)
processed_data = pd.concat([numeric_scaled, categorical_encoded], axis=1)

# Initialize Fraud Score Columns
for model in ['KMeans', 'ZScore', 'DBSCAN', 'IsolationForest', 'LogisticRegression']:
    data[f'{model}_Fraud'] = 0

# --- 3. Fraud Detection Methods (Unsupervised) ---
print("Running 4 Unsupervised Anomaly Detection Models...")

# 3.1 K-Means Clustering
kmeans = KMeans(n_clusters=5, random_state=42, n_init='auto').fit(numeric_scaled[MODELING_FEATURES])
distances = np.linalg.norm(numeric_scaled[MODELING_FEATURES].values - kmeans.cluster_centers_[kmeans.predict(numeric_scaled[MODELING_FEATURES])], axis=1)
threshold = distances.mean() + 3 * distances.std()
data['KMeans_Fraud'] = (distances > threshold).astype(int)

# 3.2 Z-Score Analysis
z_scores = numeric_scaled[MODELING_FEATURES].apply(zscore)
data['ZScore_Fraud'] = (np.abs(z_scores) > 3).any(axis=1).astype(int)

# 3.3 DBSCAN Analysis
dbscan_labels = DBSCAN(eps=0.5, min_samples=5).fit_predict(processed_data)
data['DBSCAN_Fraud'] = (dbscan_labels == -1).astype(int)

# 3.4 Isolation Forest
iforest_predictions = IsolationForest(contamination=0.01, random_state=42).fit_predict(processed_data)
data['IsolationForest_Fraud'] = (iforest_predictions == -1).astype(int)

# --- 4. Supervised Model (Logistic Regression) and SHAP ---
print("Running Logistic Regression and SHAP (Conditional Check)...")

# FIX 2 Applied: Proxy Label requires at least PROXY_LABEL_CONSENSUS (e.g., 2) flags
proxy_fraud_label = (data['KMeans_Fraud'] + data['ZScore_Fraud'] + data['DBSCAN_Fraud'] >= PROXY_LABEL_CONSENSUS).astype(int)
X_lr = processed_data
y_lr = proxy_fraud_label

# Split data using stratification to maximize class separation in training set
X_train, X_test, y_train, y_test = train_test_split(
    X_lr, y_lr, test_size=0.2, random_state=42, stratify=y_lr
)

# FIX 1 Applied: Conditional Check for Two Classes
if len(y_train.unique()) < 2:
    print("\n❌ CRITICAL: Training set for Logistic Regression has only one class.")
    print("   Skipping LR training and SHAP calculation. Final decision relies on 4 models.")
    
    # Set LR result to 0 (Non-Fraud) for all entries to prevent errors in final tally
    data['LogisticRegression_Fraud'] = 0 
    data['Total_Absolute_SHAP'] = 0
    data['Top_SHAP_Features'] = 'N/A (LR model skipped due to single class)'
    
else:
    # Train Logistic Regression Model
    lr_model = LogisticRegression(solver='liblinear', random_state=42)
    lr_model.fit(X_train, y_train)

    # Predict fraud probability
    lr_proba = lr_model.predict_proba(X_lr)[:, 1]
    data['LogisticRegression_Fraud'] = (lr_proba >= 0.5).astype(int)

    # Calculate SHAP Values (Only runs if training was successful)
    print("   Calculating SHAP Values...")
    explainer = shap.Explainer(lr_model, X_train)
    shap_values = explainer(processed_data)

    shap_df = pd.DataFrame(shap_values.values, columns=[f'SHAP_{col}' for col in processed_data.columns])
    data['Total_Absolute_SHAP'] = np.abs(shap_df.values).sum(axis=1)

    # Function to get top N features driving the decision
    def get_top_n_features(row, n=3):
        abs_shap_values = np.abs(row)
        top_n_indices = abs_shap_values.argsort()[-n:][::-1]
        result = []
        for idx in top_n_indices:
            feature_name = processed_data.columns[idx]
            original_feature = feature_name.split('_')[-1] if feature_name.startswith(('Location_', 'Channel_')) else feature_name
            sign = "+" if row[idx] > 0 else "-"
            result.append(f"{original_feature} ({sign})")
        return "; ".join(result)

    data['Top_SHAP_Features'] = shap_df.apply(get_top_n_features, axis=1)


# --- 5. Final Consolidation & Decision ---
print("Applying Tally-Based Final Decision...")

# Aggregate the number of fraud detections
data['Threat_Level'] = (
    data['KMeans_Fraud'] +
    data['ZScore_Fraud'] +
    data['DBSCAN_Fraud'] +
    data['IsolationForest_Fraud'] +
    data['LogisticRegression_Fraud']
)

# Final Decision: Fraud if Threat_Level >= 3
data['Final_Fraud_Decision'] = (data['Threat_Level'] >= FRAUD_VOTES_THRESHOLD).astype(bool)


# --- 6. Final Reporting ---
final_report = data[data['Final_Fraud_Decision'] == True].sort_values(by='Threat_Level', ascending=False)

output_cols_final = [
    'TransactionID',
    'TransactionAmount',
    'AccountBalance',
    'Threat_Level',
    'Final_Fraud_Decision',
    'Total_Absolute_SHAP',
    'Top_SHAP_Features'
]

final_report_shap = final_report[output_cols_final].head(10)

print("\n--- Model Execution Complete ---")
print(f"Total Transactions Flagged by Majority Vote (>= {FRAUD_VOTES_THRESHOLD}/5):", len(final_report))

print("\nSample Output (Top 10 High-Risk Transactions):")
print(final_report_shap.to_string(index=False))