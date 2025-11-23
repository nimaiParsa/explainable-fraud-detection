import React, { useState, useEffect } from "react";
import { createTransaction, listTransactions, getCurrentUser } from "../api";

export default function TransactionManager() {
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
  const [message, setMessage] = useState("");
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
      setMessage("Error loading transactions: " + err.message);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");

    if (!transactionAmount) {
      setMessage("Please fill in transaction amount");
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
      setMessage(`Transaction created successfully! ID: ${result.id}`);
      setTransactionAmount("");
      setTransactionType("debit");
      setLocation("");
      setDeviceId("");
      setIpAddress("");
      setMerchantId("");
      setChannel("ONLINE");
      setTransactionDuration("");
      loadTransactions();
    } catch (err) {
      setMessage("Error creating transaction: " + err.message);
    }
  };

  const handleFilter = () => {
    loadTransactions();
  };

  return (
    <div style={{ maxWidth: 800, margin: "0 auto" }}>
      <h2>Transaction Manager</h2>
      
      {currentUser && (
        <div style={{ 
          marginBottom: 20, 
          padding: 10, 
        //   backgroundColor: "#e6f3ff", 
          borderRadius: 4 
        }}>
          Logged in as: <strong>{currentUser.username}</strong> ({currentUser.role})
        </div>
      )}

      {/* Create Transaction Form */}
      <div style={{ 
        border: "1px solid #ddd", 
        padding: 20, 
        marginBottom: 20, 
        borderRadius: 8 
      }}>
        <h3>Create New Transaction</h3>
        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 10 }}>
            <label>
              Account ID:
              <input
                type="number"
                value={accountId}
                onChange={(e) => setAccountId(e.target.value)}
                style={{ marginLeft: 10, padding: 5, width: 100 }}
                required
                disabled={currentUser?.role === "user"}
              />
              {currentUser?.role === "user" && (
                <span style={{ marginLeft: 10, fontSize: 12, color: "#666" }}>
                  (You can only create transactions for yourself)
                </span>
              )}
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Amount:
              <input
                type="number"
                step="0.01"
                value={transactionAmount}
                onChange={(e) => setTransactionAmount(e.target.value)}
                placeholder="100.00"
                style={{ marginLeft: 10, padding: 5, width: 150 }}
                required
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Transaction Type:
              <select
                value={transactionType}
                onChange={(e) => setTransactionType(e.target.value)}
                style={{ marginLeft: 10, padding: 5, width: 150 }}
              >
                <option value="debit">Debit</option>
                <option value="credit">Credit</option>
              </select>
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Channel:
              <select
                value={channel}
                onChange={(e) => setChannel(e.target.value)}
                style={{ marginLeft: 10, padding: 5, width: 150 }}
              >
                <option value="ONLINE">ONLINE</option>
                <option value="ATM">ATM</option>
                <option value="BRANCH">BRANCH</option>
              </select>
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Location:
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="City, Country"
                style={{ marginLeft: 10, padding: 5, width: 250 }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Device ID:
              <input
                type="text"
                value={deviceId}
                onChange={(e) => setDeviceId(e.target.value)}
                placeholder="Device identifier"
                style={{ marginLeft: 10, padding: 5, width: 250 }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              IP Address:
              <input
                type="text"
                value={ipAddress}
                onChange={(e) => setIpAddress(e.target.value)}
                placeholder="192.168.1.1"
                style={{ marginLeft: 10, padding: 5, width: 200 }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Merchant ID:
              <input
                type="number"
                value={merchantId}
                onChange={(e) => setMerchantId(e.target.value)}
                placeholder="Merchant ID"
                style={{ marginLeft: 10, padding: 5, width: 150 }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Transaction Duration (seconds):
              <input
                type="number"
                step="0.01"
                value={transactionDuration}
                onChange={(e) => setTransactionDuration(e.target.value)}
                placeholder="30.5"
                style={{ marginLeft: 10, padding: 5, width: 150 }}
              />
            </label>
          </div>

          <button 
            type="submit" 
            style={{ 
              padding: "8px 16px", 
              backgroundColor: "#007bff", 
              color: "white", 
              border: "none", 
              borderRadius: 4,
              cursor: "pointer"
            }}
          >
            Create Transaction
          </button>
        </form>

        {message && (
          <div style={{ 
            marginTop: 15, 
            padding: 10, 
            backgroundColor: message.includes("Error") ? "#7f2626ff" : "#0e6a0ec1",
            borderRadius: 4 
          }}>
            {message}
          </div>
        )}
      </div>

      {/* Transaction List */}
      <div style={{ 
        border: "1px solid #ddd", 
        padding: 20, 
        borderRadius: 8 
      }}>
        <h3>Transaction History</h3>
        
        <div style={{ marginBottom: 15, display: "flex", gap: 10 }}>
          <label>
            Filter by Account ID:
            <input
              type="number"
              value={filterAccountId}
              onChange={(e) => setFilterAccountId(e.target.value)}
              placeholder="All accounts"
              style={{ marginLeft: 10, padding: 5, width: 100 }}
            />
          </label>
          <button 
            onClick={handleFilter}
            style={{ 
              padding: "5px 12px", 
              backgroundColor: "#28a745", 
              color: "white", 
              border: "none", 
              borderRadius: 4,
              cursor: "pointer"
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
              padding: "5px 12px", 
              backgroundColor: "#6c757d", 
              color: "white", 
              border: "none", 
              borderRadius: 4,
              cursor: "pointer"
            }}
          >
            Clear Filter
          </button>
        </div>

        {transactions.length === 0 ? (
          <p>No transactions found</p>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", minWidth: 1200 }}>
              <thead>
                <tr style={{ backgroundColor: "#5a5a5aff" }}>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>ID</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Account ID</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Amount</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Type</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Channel</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Location</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Device ID</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>IP</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Merchant ID</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Duration</th>
                  <th style={{ padding: 8, textAlign: "left", border: "1px solid #dee2e6", fontSize: 13 }}>Date</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((txn) => (
                  <tr key={txn.id}>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.id}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.account_id}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>${txn.transaction_amount?.toFixed(2)}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.transaction_type || '-'}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.channel || '-'}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.location || '-'}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.device_id || '-'}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.ip_address || '-'}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.merchant_id || '-'}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>{txn.transaction_duration ? `${txn.transaction_duration}s` : '-'}</td>
                    <td style={{ padding: 8, border: "1px solid #dee2e6", fontSize: 12 }}>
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
  );
}
