import React, { useState, useEffect } from "react";
import { createTransaction, listTransactions, getCurrentUser } from "../api";
import Navigation from "./Navigation";
import "./PageContainer.css";

export default function TransactionManager({ currentPage, onNavigate }) {
  const [currentUser, setCurrentUser] = useState(null);
  const [accountId, setAccountId] = useState("");
  const [transactionAmount, setTransactionAmount] = useState("");
  const [transactionType, setTransactionType] = useState("debit");
  const [location, setLocation] = useState("");
  const [deviceId, setDeviceId] = useState("");
  const [ipAddress, setIpAddress] = useState("");
  const [merchantId, setMerchantId] = useState("");
  const [channel, setChannel] = useState("ONLINE");
  const [transactionDuration, setTransactionDuration] = useState("");
  const [transactions, setTransactions] = useState([]);
  const [message, setMessage] = useState(null);
  const [filterAccountId, setFilterAccountId] = useState("");

  useEffect(() => {
    loadCurrentUser();
    loadTransactions();
  }, []);

  const loadCurrentUser = async () => {
    try {
      const user = await getCurrentUser();
      setCurrentUser(user);
      setAccountId(user.id.toString());
    } catch (err) {
      console.error("Failed to load current user:", err);
    }
  };

  const loadTransactions = async () => {
    try {
      const filter = filterAccountId ? parseInt(filterAccountId) : null;
      const data = await listTransactions(filter);
      setTransactions(data);
    } catch (err) {
      setMessage({ text: "Error loading transactions: " + err.message, status: "ERROR" });
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage(null);

    if (!transactionAmount) {
      setMessage({ text: "Please fill in transaction amount", status: "ERROR" });
      return;
    }

    try {
      const payload = {
        account_id: parseInt(accountId),
        transaction_amount: parseFloat(transactionAmount),
        transaction_type: transactionType || null,
        location: location || null,
        device_id: deviceId || null,
        ip_address: ipAddress || null,
        merchant_id: merchantId ? parseInt(merchantId) : null,
        channel: channel || "ONLINE",
        transaction_duration: transactionDuration ? parseFloat(transactionDuration) : null
      };

      const result = await createTransaction(payload);
      // Determine message and severity based on returned status
      const status = result.status || "PENDING";
      let msg = `Transaction created successfully! ID: ${result.id} — status: ${status}`;
      // If status indicates action required, show as warning/error
      if (["BLOCKED", "CHALLENGED", "ESCALATED"].includes(status)) {
        msg = `Attention: Transaction ${result.id} flagged as ${status}`;
      }
      setMessage({ text: msg, status });
      setTransactionAmount("");
      setTransactionType("debit");
      setLocation("");
      setDeviceId("");
      setIpAddress("");
      setMerchantId("");
      setChannel("ONLINE");
      setTransactionDuration("");
      // Refresh list to show updated status
      await loadTransactions();
    } catch (err) {
      setMessage({ text: "Error creating transaction: " + err.message, status: "ERROR" });
    }
  };

  const handleFilter = () => {
    loadTransactions();
  };

  return (
    <div className="page-container">
      <Navigation currentPage={currentPage} onNavigate={onNavigate} />
      <div className="page-content">
        <div className="simple-page-content">
          <h2>Transaction Manager</h2>
      
      {currentUser && (
        <div style={{ 
          marginBottom: 20, 
          padding: 12, 
          backgroundColor: "#f3f4f6", 
          borderRadius: 6,
          color: "#1f2937",
          borderLeft: "4px solid #667eea"
        }}>
          Logged in as: <strong>{currentUser.username}</strong> ({currentUser.role})
        </div>
      )}

      {/* Create Transaction Form */}
      <div style={{ 
        border: "1px solid #e5e7eb", 
        padding: 20, 
        marginBottom: 20, 
        borderRadius: 8,
        backgroundColor: "#f9fafb",
        boxShadow: "0 1px 3px rgba(0,0,0,0.1)"
      }}>
        <h3 style={{ color: "#1f2937", marginTop: 0 }}>Create New Transaction</h3>
        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Account ID:
              <input
                type="number"
                value={accountId}
                onChange={(e) => setAccountId(e.target.value)}
                style={{ marginLeft: 10, padding: 6, width: 100, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
                required
                disabled={currentUser?.role === "user"}
              />
              {currentUser?.role === "user" && (
                <span style={{ marginLeft: 10, fontSize: 12, color: "#6b7280" }}>
                  (You can only create transactions for yourself)
                </span>
              )}
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Amount:
              <input
                type="number"
                step="0.01"
                value={transactionAmount}
                onChange={(e) => setTransactionAmount(e.target.value)}
                placeholder="100.00"
                style={{ marginLeft: 10, padding: 6, width: 150, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
                required
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Transaction Type:
              <select
                value={transactionType}
                onChange={(e) => setTransactionType(e.target.value)}
                style={{ marginLeft: 10, padding: 6, width: 150, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
              >
                <option value="debit">Debit</option>
                <option value="credit">Credit</option>
              </select>
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Channel:
              <select
                value={channel}
                onChange={(e) => setChannel(e.target.value)}
                style={{ marginLeft: 10, padding: 6, width: 150, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
              >
                <option value="ONLINE">ONLINE</option>
                <option value="ATM">ATM</option>
                <option value="BRANCH">BRANCH</option>
              </select>
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Location:
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="City, Country"
                style={{ marginLeft: 10, padding: 6, width: 250, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Device ID:
              <input
                type="text"
                value={deviceId}
                onChange={(e) => setDeviceId(e.target.value)}
                placeholder="Device identifier"
                style={{ marginLeft: 10, padding: 6, width: 250, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              IP Address:
              <input
                type="text"
                value={ipAddress}
                onChange={(e) => setIpAddress(e.target.value)}
                placeholder="192.168.1.1"
                style={{ marginLeft: 10, padding: 6, width: 200, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Merchant ID:
              <input
                type="number"
                value={merchantId}
                onChange={(e) => setMerchantId(e.target.value)}
                placeholder="Merchant ID"
                style={{ marginLeft: 10, padding: 6, width: 150, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label style={{ color: "#374151", fontWeight: 500 }}>
              Transaction Duration (seconds):
              <input
                type="number"
                step="0.01"
                value={transactionDuration}
                onChange={(e) => setTransactionDuration(e.target.value)}
                placeholder="30.5"
                style={{ marginLeft: 10, padding: 6, width: 150, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "white", color: "#1f2937" }}
              />
            </label>
          </div>

          <button 
            type="submit" 
            style={{ 
              padding: "10px 20px", 
              background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", 
              color: "white", 
              border: "none", 
              borderRadius: 6,
              cursor: "pointer",
              fontWeight: 600,
              fontSize: 14
            }}
          >
            Create Transaction
          </button>
        </form>

        {message && (
          <div style={{ 
            marginTop: 15, 
            padding: 12, 
            backgroundColor: (() => {
              const status = typeof message === 'string' ? 'SUCCESS' : (message.status || 'SUCCESS');
              if (status === 'ERROR') return '#fee2e2';
              if (status === 'BLOCKED') return '#fee2e2';
              if (status === 'CHALLENGED') return '#fef3c7';
              if (status === 'ESCALATED') return '#ede9fe';
              if (status === 'APPROVED') return '#d1fae5';
              return '#dbeafe'; // PENDING - light blue
            })(),
            color: (() => {
              const status = typeof message === 'string' ? 'SUCCESS' : (message.status || 'SUCCESS');
              if (status === 'ERROR') return '#991b1b';
              if (status === 'BLOCKED') return '#991b1b';
              if (status === 'CHALLENGED') return '#92400e';
              if (status === 'ESCALATED') return '#5b21b6';
              if (status === 'APPROVED') return '#065f46';
              return '#1e40af'; // PENDING - dark blue
            })(),
            borderRadius: 6,
            borderLeft: `4px solid ${(() => {
              const status = typeof message === 'string' ? 'SUCCESS' : (message.status || 'SUCCESS');
              if (status === 'ERROR') return '#ef4444';
              if (status === 'BLOCKED') return '#ef4444';
              if (status === 'CHALLENGED') return '#f59e0b';
              if (status === 'ESCALATED') return '#8b5cf6';
              if (status === 'APPROVED') return '#10b981';
              return '#3b82f6'; // PENDING - blue
            })()}`,
            fontWeight: 500
          }}>
            {typeof message === 'string' ? message : message.text}
          </div>
        )}
      </div>

      {/* Transaction List */}
      <div style={{ 
        border: "1px solid #e5e7eb", 
        padding: 20, 
        borderRadius: 8,
        backgroundColor: "#f9fafb",
        boxShadow: "0 1px 3px rgba(0,0,0,0.1)"
      }}>
        <h3 style={{ color: "#1f2937", marginTop: 0 }}>Transaction History</h3>
        
        <div style={{ marginBottom: 15, display: "flex", gap: 10, alignItems: "center" }}>
          <label style={{ color: "#374151", fontWeight: 500 }}>
            Filter by Account ID:
            <input
              type="number"
              value={filterAccountId}
              onChange={(e) => setFilterAccountId(e.target.value)}
              placeholder="All accounts"
              style={{ marginLeft: 10, padding: 6, width: 100, borderRadius: 4, border: "1px solid #d1d5db", backgroundColor: "transparent" }}
            />
          </label>
          <button 
            onClick={handleFilter}
            style={{ 
              padding: "6px 14px", 
              backgroundColor: "#10b981", 
              color: "white", 
              border: "none", 
              borderRadius: 6,
              cursor: "pointer",
              fontWeight: 500
            }}
          >
            Apply Filter
          </button>
          <button 
            onClick={() => {
              setFilterAccountId("");
              setTimeout(loadTransactions, 0);
            }}
            style={{ 
              padding: "6px 14px", 
              backgroundColor: "#6b7280", 
              color: "white", 
              border: "none", 
              borderRadius: 6,
              cursor: "pointer",
              fontWeight: 500
            }}
          >
            Clear Filter
          </button>
        </div>

        {transactions.length === 0 ? (
          <p style={{ color: "#6b7280", textAlign: "center", padding: 20 }}>No transactions found</p>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", minWidth: 1200 }}>
              <thead>
                <tr style={{ background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)" }}>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>ID</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Account ID</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Amount</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Type</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Channel</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Location</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Device ID</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>IP</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Merchant ID</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Duration</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Status</th>
                  <th style={{ padding: 10, textAlign: "left", border: "1px solid #e5e7eb", fontSize: 13, color: "white", fontWeight: 600 }}>Date</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((txn, idx) => (
                  <tr key={txn.id} style={{ backgroundColor: idx % 2 === 0 ? "white" : "#f9fafb" }}>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#1f2937" }}>{txn.id}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#374151" }}>{txn.account_id}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#059669", fontWeight: 600 }}>${txn.transaction_amount?.toFixed(2)}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>{txn.transaction_type || '-'}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>{txn.channel || '-'}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>{txn.location || '-'}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>{txn.device_id || '-'}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>{txn.ip_address || '-'}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>{txn.merchant_id || '-'}</td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>
                      {txn.transaction_duration ? `${txn.transaction_duration}s` : '-'}
                    </td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12 }}>
                      {/* Status badge */}
                      {(() => {
                        const s = (txn.status || 'PENDING').toUpperCase();
                        let bg = '#f3f4f6';
                        let color = '#374151';
                        if (s === 'APPROVED') { bg = '#d1fae5'; color = '#065f46'; }
                        if (s === 'BLOCKED') { bg = '#fee2e2'; color = '#991b1b'; }
                        if (s === 'CHALLENGED') { bg = '#fef3c7'; color = '#92400e'; }
                        if (s === 'ESCALATED') { bg = '#ede9fe'; color = '#5b21b6'; }
                        return (
                          <span style={{ display: 'inline-block', padding: '6px 10px', borderRadius: 9999, backgroundColor: bg, color: color, fontWeight: 600, fontSize: 12 }}>
                            {s}
                          </span>
                        );
                      })()}
                    </td>
                    <td style={{ padding: 10, border: "1px solid #e5e7eb", fontSize: 12, color: "#6b7280" }}>
                      {new Date(txn.transaction_date).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        </div>
        </div>
      </div>
    </div>
  );
}
