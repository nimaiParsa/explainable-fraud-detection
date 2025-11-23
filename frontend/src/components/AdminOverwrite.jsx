import React, { useState, useEffect } from "react";
import { listTransactions, overwriteTransaction, getTransaction } from "../api";
import Navigation from "./Navigation";
import "./AdminOverwrite.css";

export default function AdminOverwrite({ currentPage, onNavigate }) {
  const [transactions, setTransactions] = useState([]);
  const [selectedTxn, setSelectedTxn] = useState(null);
  const [selectedAction, setSelectedAction] = useState("");
  const [note, setNote] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [notification, setNotification] = useState(null);
  const [searchFilter, setSearchFilter] = useState("");

  useEffect(() => {
    loadTransactions();
  }, []);

  async function loadTransactions() {
    setIsLoading(true);
    try {
      const txns = await listTransactions();
      // Filter only escalated transactions
      const escalated = txns.filter(
        (t) => t.status === "ESCALATED"
      );
      setTransactions(escalated);
    } catch (error) {
      showNotification("Failed to load transactions", "error");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleSelectTransaction(txnId) {
    setIsLoading(true);
    try {
      const txn = await getTransaction(txnId);
      setSelectedTxn(txn);
      setSelectedAction("");
      setNote("");
    } catch (error) {
      showNotification("Failed to load transaction details", "error");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleOverwrite() {
    if (!selectedTxn || !selectedAction) {
      showNotification("Please select an action", "error");
      return;
    }

    setIsLoading(true);
    try {
      const result = await overwriteTransaction(selectedTxn.id, {
        action: selectedAction,
        note: note.trim() || undefined,
      });
      
      showNotification(
        `Transaction ${result.txn_id} overwritten successfully! Status changed from ${result.previous_status} to ${result.new_status}`,
        "success"
      );
      
      // Reload transactions and clear selection
      await loadTransactions();
      setSelectedTxn(null);
      setSelectedAction("");
      setNote("");
    } catch (error) {
      showNotification(error.message || "Failed to overwrite transaction", "error");
    } finally {
      setIsLoading(false);
    }
  }

  function showNotification(message, type = "info") {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 5000);
  }

  const filteredTransactions = transactions.filter((txn) =>
    searchFilter
      ? txn.id.toString().includes(searchFilter) ||
        txn.account_id?.toString().includes(searchFilter)
      : true
  );

  return (
    <div className="admin-overwrite-container">
      <Navigation currentPage={currentPage} onNavigate={onNavigate} />
      
      {/* Header */}
      <div className="admin-header">
        <div className="header-content">
          <h2>🔐 Admin Transaction Overwrite</h2>
          <p className="header-subtitle">
            Review and overwrite escalated transactions
          </p>
        </div>
        <button
          className="refresh-btn"
          onClick={loadTransactions}
          disabled={isLoading}
        >
          🔄 Refresh
        </button>
      </div>

      {/* Notification */}
      {notification && (
        <div className={`notification notification-${notification.type}`}>
          <span className="notification-icon">
            {notification.type === "success" ? "✅" : "⚠️"}
          </span>
          <span className="notification-message">{notification.message}</span>
          <button
            className="notification-close"
            onClick={() => setNotification(null)}
          >
            ✕
          </button>
        </div>
      )}

      <div className="admin-content">
        {/* Transaction List */}
        <div className="transactions-panel">
          <div className="panel-header">
            <h3>Escalated Transactions ({filteredTransactions.length})</h3>
            <input
              type="text"
              className="search-input"
              placeholder="Search by ID..."
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
            />
          </div>

          <div className="transactions-list">
            {isLoading && filteredTransactions.length === 0 ? (
              <div className="loading-state">
                <div className="loading-spinner"></div>
                <p>Loading transactions...</p>
              </div>
            ) : filteredTransactions.length === 0 ? (
              <div className="empty-state">
                <div className="empty-icon">📭</div>
                <h4>No Escalated Transactions</h4>
                <p>All transactions have been reviewed!</p>
              </div>
            ) : (
              filteredTransactions.map((txn) => (
                <div
                  key={txn.id}
                  className={`transaction-card ${
                    selectedTxn?.id === txn.id ? "selected" : ""
                  }`}
                  onClick={() => handleSelectTransaction(txn.id)}
                >
                  <div className="card-header-row">
                    <span className="txn-id">Transaction #{txn.id}</span>
                    <span className="status-badge escalated">{txn.status}</span>
                  </div>
                  <div className="card-details">
                    <div className="detail-row">
                      <span className="detail-label">Account:</span>
                      <span className="detail-value">#{txn.account_id}</span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">Amount:</span>
                      <span className="detail-value amount">
                        ${txn.transaction_amount?.toFixed(2)}
                      </span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">Date:</span>
                      <span className="detail-value">
                        {new Date(txn.transaction_date).toLocaleString()}
                      </span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Overwrite Panel */}
        <div className="overwrite-panel">
          {!selectedTxn ? (
            <div className="select-prompt">
              <div className="prompt-icon">👈</div>
              <h3>Select a Transaction</h3>
              <p>Choose an escalated transaction from the list to review and overwrite</p>
            </div>
          ) : (
            <>
              <div className="panel-header">
                <h3>Transaction Details</h3>
              </div>

              <div className="transaction-details">
                <div className="detail-section">
                  <h4>Basic Information</h4>
                  <div className="detail-grid">
                    <div className="detail-item">
                      <label>Transaction ID:</label>
                      <span>{selectedTxn.id}</span>
                    </div>
                    <div className="detail-item">
                      <label>Account ID:</label>
                      <span>#{selectedTxn.account_id}</span>
                    </div>
                    <div className="detail-item">
                      <label>Amount:</label>
                      <span className="amount-large">
                        ${selectedTxn.transaction_amount?.toFixed(2)}
                      </span>
                    </div>
                    <div className="detail-item">
                      <label>Current Status:</label>
                      <span className="status-badge escalated">
                        {selectedTxn.status}
                      </span>
                    </div>
                    <div className="detail-item">
                      <label>Date:</label>
                      <span>
                        {new Date(selectedTxn.transaction_date).toLocaleString()}
                      </span>
                    </div>
                    <div className="detail-item">
                      <label>Type:</label>
                      <span>{selectedTxn.transaction_type || "N/A"}</span>
                    </div>
                    <div className="detail-item">
                      <label>Channel:</label>
                      <span>{selectedTxn.channel || "N/A"}</span>
                    </div>
                    <div className="detail-item">
                      <label>Location:</label>
                      <span>{selectedTxn.location || "N/A"}</span>
                    </div>
                  </div>
                </div>

                {selectedTxn.raw_payload?.fraud_decision && (
                  <div className="detail-section">
                    <h4>Fraud Detection Result</h4>
                    <div className="fraud-info">
                      <div className="fraud-item">
                        <label>Action:</label>
                        <span className="fraud-action">
                          {selectedTxn.raw_payload.fraud_decision.action}
                        </span>
                      </div>
                      <div className="fraud-item">
                        <label>Confidence:</label>
                        <span className="fraud-confidence">
                          {(
                            (selectedTxn.raw_payload.fraud_decision.confidence || 0) * 100
                          ).toFixed(1)}
                          %
                        </span>
                      </div>
                      {selectedTxn.raw_payload.fraud_decision.reason && (
                        <div className="fraud-item full-width">
                          <label>Reason:</label>
                          <span className="fraud-reason">
                            {selectedTxn.raw_payload.fraud_decision.reason}
                          </span>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                <div className="detail-section overwrite-section">
                  <h4>Override Decision</h4>
                  
                  <div className="action-selector">
                    <label className="input-label">Select New Action:</label>
                    <div className="action-buttons">
                      {["PASS", "CHALLENGE", "BLOCK", "ESCALATE_ANALYST"].map(
                        (action) => (
                          <button
                            key={action}
                            className={`action-btn action-${action.toLowerCase()} ${
                              selectedAction === action ? "selected" : ""
                            }`}
                            onClick={() => setSelectedAction(action)}
                            disabled={isLoading}
                          >
                            {action === "PASS" && "✓"}
                            {action === "CHALLENGE" && "❓"}
                            {action === "BLOCK" && "✕"}
                            {action === "ESCALATE_ANALYST" && "⚠️"}
                            <span>{action}</span>
                          </button>
                        )
                      )}
                    </div>
                  </div>

                  <div className="note-input-group">
                    <label className="input-label">Admin Note (Optional):</label>
                    <textarea
                      className="note-textarea"
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      placeholder="Add a note explaining the reason for this override..."
                      rows={4}
                      disabled={isLoading}
                    />
                  </div>

                  <div className="action-buttons-group">
                    <button
                      className="cancel-action-btn"
                      onClick={() => {
                        setSelectedTxn(null);
                        setSelectedAction("");
                        setNote("");
                      }}
                      disabled={isLoading}
                    >
                      Cancel
                    </button>
                    <button
                      className="confirm-action-btn"
                      onClick={handleOverwrite}
                      disabled={!selectedAction || isLoading}
                    >
                      {isLoading ? "Processing..." : "Confirm Override"}
                    </button>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
