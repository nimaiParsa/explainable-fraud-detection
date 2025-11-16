import React, { useState, useEffect } from "react";
import { createTransaction, listTransactions, getCurrentUser } from "../api";

export default function TransactionManager() {
  const [currentUser, setCurrentUser] = useState(null);
  const [userId, setUserId] = useState("");
  const [receiverUserId, setReceiverUserId] = useState("");
  const [amount, setAmount] = useState("");
  const [merchant, setMerchant] = useState("");
  const [transactions, setTransactions] = useState([]);
  const [message, setMessage] = useState("");
  const [filterUserId, setFilterUserId] = useState("");

  useEffect(() => {
    loadCurrentUser();
    loadTransactions();
  }, []);

  const loadCurrentUser = async () => {
    try {
      const user = await getCurrentUser();
      setCurrentUser(user);
      setUserId(user.id.toString());
    } catch (err) {
      console.error("Failed to load current user:", err);
    }
  };

  const loadTransactions = async () => {
    try {
      const filter = filterUserId ? parseInt(filterUserId) : null;
      const data = await listTransactions(filter);
      setTransactions(data);
    } catch (err) {
      setMessage("Error loading transactions: " + err.message);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");

    if (!amount || !merchant) {
      setMessage("Please fill in all fields");
      return;
    }

    try {
      const payload = {
        user_id: parseInt(userId),
        receiver_user_id: receiverUserId ? parseInt(receiverUserId) : null,
        amount: parseFloat(amount),
        merchant: merchant
      };

      const result = await createTransaction(payload);
      setMessage(`Transaction created successfully! ID: ${result.id}`);
      setAmount("");
      setMerchant("");
      setReceiverUserId("");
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
              Sender User ID (Account Owner):
              <input
                type="number"
                value={userId}
                onChange={(e) => setUserId(e.target.value)}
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
              Receiver User ID (optional):
              <input
                type="number"
                value={receiverUserId}
                onChange={(e) => setReceiverUserId(e.target.value)}
                placeholder="Leave empty if none"
                style={{ marginLeft: 10, padding: 5, width: 150 }}
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Amount:
              <input
                type="number"
                step="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="100.00"
                style={{ marginLeft: 10, padding: 5, width: 150 }}
                required
              />
            </label>
          </div>

          <div style={{ marginBottom: 10 }}>
            <label>
              Merchant:
              <input
                type="text"
                value={merchant}
                onChange={(e) => setMerchant(e.target.value)}
                placeholder="e.g., Amazon, Walmart"
                style={{ marginLeft: 10, padding: 5, width: 250 }}
                required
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
            Filter by User ID:
            <input
              type="number"
              value={filterUserId}
              onChange={(e) => setFilterUserId(e.target.value)}
              placeholder="All users"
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
              setFilterUserId("");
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
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ backgroundColor: "#5a5a5aff" }}>
                <th style={{ padding: 10, textAlign: "left", border: "1px solid #dee2e6" }}>ID</th>
                <th style={{ padding: 10, textAlign: "left", border: "1px solid #dee2e6" }}>Sender ID</th>
                <th style={{ padding: 10, textAlign: "left", border: "1px solid #dee2e6" }}>Receiver ID</th>
                <th style={{ padding: 10, textAlign: "left", border: "1px solid #dee2e6" }}>Amount</th>
                <th style={{ padding: 10, textAlign: "left", border: "1px solid #dee2e6" }}>Merchant</th>
                <th style={{ padding: 10, textAlign: "left", border: "1px solid #dee2e6" }}>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((txn) => (
                <tr key={txn.id}>
                  <td style={{ padding: 10, border: "1px solid #dee2e6" }}>{txn.id}</td>
                  <td style={{ padding: 10, border: "1px solid #dee2e6" }}>{txn.user_id}</td>
                  <td style={{ padding: 10, border: "1px solid #dee2e6" }}>{txn.receiver_user_id || '-'}</td>
                  <td style={{ padding: 10, border: "1px solid #dee2e6" }}>${txn.amount.toFixed(2)}</td>
                  <td style={{ padding: 10, border: "1px solid #dee2e6" }}>{txn.merchant}</td>
                  <td style={{ padding: 10, border: "1px solid #dee2e6" }}>
                    {new Date(txn.timestamp).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
