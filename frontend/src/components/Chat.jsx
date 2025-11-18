import React, { useState, useEffect, useRef } from "react";
import { postChat } from "../api";
import "./Chat.css";

export default function Chat() {
  const [userId, setUserId] = useState(1);
  const [txnId, setTxnId] = useState("");
  const [msg, setMsg] = useState("");
  const [history, setHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [history]);

  async function send() {
    if (!msg.trim() || isLoading) return;

    const userMessage = msg.trim();
    setMsg("");
    setIsLoading(true);

    // Add user message immediately
    setHistory((h) => [...h, { type: "user", content: userMessage, timestamp: new Date() }]);

    try {
      const payload = {
        user_id: Number(userId),
        decision_id: txnId ? Number(txnId) : null,
        message: userMessage,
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

  function handleKeyPress(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>Fraud Detection Assistant</h2>
        <div className="chat-settings">
          <div className="setting-item">
            <label>User ID:</label>
            <input
              type="number"
              value={userId}
              onChange={(e) => setUserId(e.target.value)}
              className="setting-input"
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
          onClick={send}
          disabled={!msg.trim() || isLoading}
        >
          {isLoading ? "..." : "Send"}
        </button>
      </div>
    </div>
  );
}
