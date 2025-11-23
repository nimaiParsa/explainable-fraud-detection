import React, { useState, useEffect, useRef } from "react";
import { postChat, listMyTransactionAuditLogs, getCurrentUser } from "../api";
import Navigation from "./Navigation";
import "./Chat.css";
import "./PageContainer.css";

export default function Chat({ currentPage, onNavigate }) {
  const [userId, setUserId] = useState(1);
  const [txnId, setTxnId] = useState("");
  const [msg, setMsg] = useState("");
  const [history, setHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [auditLogs, setAuditLogs] = useState([]);
  const [currentUser, setCurrentUser] = useState(null);
  const [loadingAudits, setLoadingAudits] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [history]);

  useEffect(() => {
    // Fetch current user and their audit logs
    const fetchUserData = async () => {
      try {
        const user = await getCurrentUser();
        setCurrentUser(user);
        setUserId(user.id);
        fetchAuditLogs();
      } catch (error) {
        console.error("Failed to fetch user data:", error);
      }
    };
    fetchUserData();
  }, []);

  const fetchAuditLogs = async () => {
    setLoadingAudits(true);
    try {
      const logs = await listMyTransactionAuditLogs(100);
      setAuditLogs(logs);
    } catch (error) {
      console.error("Failed to fetch audit logs:", error);
    } finally {
      setLoadingAudits(false);
    }
  };

  const handleDecisionClick = (decisionId) => {
    setMsg(`Explain decision ${decisionId}`);
    setTxnId(decisionId.toString());
  };

  async function send(awaitingExecution = false, messageOverride = null, decisionIdOverride = null) {
    if ((!msg.trim() && !awaitingExecution && !messageOverride) || isLoading) return;

    const userMessage = messageOverride || (awaitingExecution ? "confirmed" : msg.trim());
    if (!awaitingExecution && !messageOverride) setMsg("");
    setIsLoading(true);

    // Add user message immediately
    setHistory((h) => [...h, { type: "user", content: userMessage, timestamp: new Date() }]);

    try {
      // Convert history to API format (role + content)
      const conversationHistory = history.map(item => ({
        role: item.type === "user" ? "user" : "assistant",
        content: item.content,
        timestamp: item.timestamp
      }));

      const payload = {
        user_id: Number(userId),
        decision_id: decisionIdOverride || (txnId ? Number(txnId) : null),
        message: userMessage,
        awaiting_execution: awaitingExecution,
        history: conversationHistory,
      };
      const res = await postChat(payload);

      // Add bot response with enhanced data from LangGraph
      setHistory((h) => [
        ...h,
        {
          type: "bot",
          content: res.reply,
          intent: res.intent,
          explanation: res.explanation,
          confidence: res.confidence,
          reasons: res.reasons,
          suggested_followups: res.suggested_followups,
          execute_result: res.execute_result,
          execute_pending: res.execute_pending,
          needs_confirmation: res.needs_confirmation,
          timestamp: new Date(),
        },
      ]);
    } catch (error) {
      console.error("Chat error:", error);
      setHistory((h) => [
        ...h,
        {
          type: "error",
          content: error.message || "Failed to send message. Please try again.",
          timestamp: new Date(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  function handleConfirm() {
    // Extract decision_id from the last bot message with execute_pending
    const lastBotMessage = [...history].reverse().find(
      (msg) => msg.type === "bot" && msg.execute_pending
    );
    const decisionId = lastBotMessage?.execute_pending?.decision_id;
    
    // Pass decision_id directly to send function
    send(true, "Yes, confirm unblock", decisionId);
  }

  function handleCancel() {
    setHistory((h) => [
      ...h,
      {
        type: "user",
        content: "No, cancel",
        timestamp: new Date(),
      },
      {
        type: "bot",
        content: "❌ Unblock operation cancelled.",
        intent: "cancelled",
        timestamp: new Date(),
      },
    ]);
  }

  function handleKeyPress(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  function handleClearChat() {
    setHistory([]);
    setMsg("");
    setTxnId("");
  }

  return (
    <div className="page-container">
      <Navigation currentPage={currentPage} onNavigate={onNavigate} />
      <div className="chat-container-wrapper">
      {/* Left Side - Chatbot */}
      <div className="chat-container">
        <div className="chat-header">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <h2 style={{ margin: 0 }}>Fraud Detection Assistant</h2>
            <button
              onClick={handleClearChat}
              className="clear-chat-btn"
              disabled={isLoading || history.length === 0}
            >
              🗑️ Clear Chat
            </button>
          </div>
          <div className="chat-settings">
            <div className="setting-item">
              <label>User ID:</label>
              <input
                type="number"
                value={userId}
                onChange={(e) => setUserId(e.target.value)}
                className="setting-input"
                disabled
              />
            </div>
            <div className="setting-item">
              <label>Transaction ID:</label>
              <input
                type="text"
                value={txnId}
                onChange={(e) => setTxnId(e.target.value)}
                placeholder="Optional"
                className="setting-input"
              />
            </div>
          </div>
        </div>

      <div className="chat-messages">
        {history.length === 0 ? (
          <div className="welcome-message">
            <div className="welcome-icon">💬</div>
            <h3>Welcome to Fraud Detection Assistant</h3>
            <p>Ask questions about transactions, fraud detection, or request explanations.</p>
          </div>
        ) : (
          history.map((item, i) => (
            <div key={i} className={`message-wrapper ${item.type}`}>
              <div className={`message ${item.type}-message`}>
                <div className="message-avatar">
                  {item.type === "user" ? "👤" : item.type === "error" ? "⚠️" : "🤖"}
                </div>
                <div className="message-content">
                  <div className="message-text">{item.content}</div>
                  
                  {/* Show intent badge for bot messages */}
                  {item.type === "bot" && item.intent && (
                    <div className="intent-badge">
                      <span className="badge-label">Intent:</span>
                      <span className={`intent-type ${item.intent}`}>{item.intent}</span>
                    </div>
                  )}

                  {/* Show confidence if available */}
                  {item.confidence !== undefined && item.confidence !== null && (
                    <div className="confidence-badge">
                      <span className="badge-label">Confidence:</span>
                      <span className="confidence-value">
                        {(item.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                  )}

                  {/* Show reasons if available */}
                  {item.reasons && item.reasons.length > 0 && (
                    <div className="reasons-section">
                      <strong>Reasons:</strong>
                      <ul>
                        {item.reasons.map((reason, idx) => (
                          <li key={idx}>{reason}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Show suggested follow-ups */}
                  {item.suggested_followups && item.suggested_followups.length > 0 && (
                    <div className="followups-section">
                      <strong>Suggested follow-ups:</strong>
                      <ul>
                        {item.suggested_followups.map((followup, idx) => (
                          <li key={idx}>{followup}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Show execute result (unblock success) */}
                  {item.execute_result && item.execute_result.success && (
                    <div className="execute-success">
                      <div className="success-icon">✅</div>
                      <div className="success-details">
                        <div className="success-title">Transaction Unblocked Successfully!</div>
                        <div className="success-info">
                          <span>Transaction ID: <strong>{item.execute_result.transaction_id}</strong></span>
                          <span>Previous Status: <strong className="status-blocked">{item.execute_result.previous_action}</strong></span>
                          <span>New Status: <strong className="status-passed">{item.execute_result.new_action}</strong></span>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Show transaction details for confirmation */}
                  {item.execute_pending && item.needs_confirmation && (
                    <div className="transaction-details-card">
                      <div className="card-header">
                        <span className="card-icon">📋</span>
                        <span className="card-title">Transaction Details</span>
                      </div>
                      <div className="details-grid">
                        <div className="detail-item">
                          <span className="detail-label">Transaction ID:</span>
                          <span className="detail-value">{item.execute_pending.transaction_id}</span>
                        </div>
                        <div className="detail-item">
                          <span className="detail-label">Decision ID:</span>
                          <span className="detail-value">{item.execute_pending.decision_id}</span>
                        </div>
                        <div className="detail-item">
                          <span className="detail-label">User ID:</span>
                          <span className="detail-value">{item.execute_pending.user_id}</span>
                        </div>
                        <div className="detail-item">
                          <span className="detail-label">Receiver ID:</span>
                          <span className="detail-value">{item.execute_pending.receiver_user_id || 'N/A'}</span>
                        </div>
                        <div className="detail-item">
                          <span className="detail-label">Amount:</span>
                          <span className="detail-value amount">${item.execute_pending.amount.toFixed(2)}</span>
                        </div>
                        <div className="detail-item">
                          <span className="detail-label">Merchant:</span>
                          <span className="detail-value">{item.execute_pending.merchant || 'N/A'}</span>
                        </div>
                        <div className="detail-item">
                          <span className="detail-label">Current Status:</span>
                          <span className="detail-value status-badge">{item.execute_pending.current_action}</span>
                        </div>
                        <div className="detail-item">
                          <span className="detail-label">Timestamp:</span>
                          <span className="detail-value">{new Date(item.execute_pending.timestamp).toLocaleString()}</span>
                        </div>
                      </div>
                      <div className="confirmation-buttons">
                        <button 
                          className="cancel-btn" 
                          onClick={handleCancel}
                          disabled={isLoading}
                        >
                          ✕ Cancel
                        </button>
                        <button 
                          className="confirm-btn" 
                          onClick={handleConfirm}
                          disabled={isLoading}
                        >
                          ✓ Confirm Unblock
                        </button>
                      </div>
                    </div>
                  )}

                  <div className="message-time">
                    {item.timestamp?.toLocaleTimeString([], {
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
        {isLoading && (
          <div className="message-wrapper bot">
            <div className="message bot-message">
              <div className="message-avatar">🤖</div>
              <div className="message-content">
                <div className="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-container">
        <textarea
          className="chat-input"
          value={msg}
          onChange={(e) => setMsg(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Type your message... (Press Enter to send, Shift+Enter for new line)"
          rows={1}
          disabled={isLoading}
        />
        <button
          className="send-button"
          onClick={() => send(false)}
          disabled={!msg.trim() || isLoading}
        >
          {isLoading ? "..." : "Send"}
        </button>
      </div>
    </div>

      {/* Right Side - Audit Logs */}
      <div className="audit-panel">
        <div className="audit-header">
          <h2>📋 My Audit Logs</h2>
          <button 
            className="refresh-btn"
            onClick={() => fetchAuditLogs()}
            disabled={loadingAudits}
          >
            {loadingAudits ? "⟳" : "🔄"} Refresh
          </button>
        </div>
        
        <div className="audit-logs-list">
          {loadingAudits ? (
            <div className="audit-loading">
              <div className="loading-spinner"></div>
              <p>Loading audit logs...</p>
            </div>
          ) : auditLogs.length === 0 ? (
            <div className="audit-empty">
              <p>📭 No audit logs found</p>
            </div>
          ) : (
            auditLogs.map((log) => (
              <div 
                key={log.id} 
                className="audit-log-card"
                onClick={() => handleDecisionClick(log.id)}
              >
                <div className="audit-card-header">
                  <span className="audit-decision-id">Decision #{log.id}</span>
                  <span className={`audit-action-badge ${log.action?.toLowerCase()}`}>
                    {log.action}
                  </span>
                </div>
                
                <div className="audit-card-body">
                  {log.txn_id && (
                    <div className="audit-detail">
                      <span className="audit-label">Transaction:</span>
                      <span className="audit-value">#{log.txn_id}</span>
                    </div>
                  )}
                  
                  <div className="audit-detail">
                    <span className="audit-label">Actor:</span>
                    <span className="audit-value">{log.actor}</span>
                  </div>
                  
                  {log.model_name && (
                    <div className="audit-detail">
                      <span className="audit-label">Model:</span>
                      <span className="audit-value">{log.model_name}</span>
                    </div>
                  )}
                  
                  {log.model_score !== null && log.model_score !== undefined && (
                    <div className="audit-detail">
                      <span className="audit-label">Fraud Score:</span>
                      <span className="audit-value score">
                        {(log.model_score * 100).toFixed(1)}%
                      </span>
                    </div>
                  )}
                  
                  {log.explanation && (
                    <div className="audit-explanation">
                      <span className="audit-label">Explanation:</span>
                      <p className="audit-explanation-text">{log.explanation}</p>
                    </div>
                  )}
                  
                  <div className="audit-timestamp">
                    🕒 {new Date(log.created_at).toLocaleString()}
                  </div>
                </div>
                
                <div className="audit-card-footer">
                  <span className="click-hint">Click to explain this decision</span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
      </div>
    </div>
  );
}
