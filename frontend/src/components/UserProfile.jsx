import React, { useState, useEffect } from "react";
import { getCurrentUser, updateUserProfile } from "../api";
import Navigation from "./Navigation";
import "./PageContainer.css";

export default function UserProfile({ currentPage, onNavigate }) {
  const [currentUser, setCurrentUser] = useState(null);
  const [displayName, setDisplayName] = useState("");
  const [age, setAge] = useState("");
  const [occupation, setOccupation] = useState("");
  const [accountBalance, setAccountBalance] = useState("");
  const [loginAttempts, setLoginAttempts] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadUserProfile();
  }, []);

  const loadUserProfile = async () => {
    try {
      const user = await getCurrentUser();
      setCurrentUser(user);
      setDisplayName(user.display_name || "");
      setAge(user.age || "");
      setOccupation(user.occupation || "");
      setAccountBalance(user.account_balance || "");
      setLoginAttempts(user.login_attempts || "");
    } catch (err) {
      setMessage("Error loading profile: " + err.message);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setLoading(true);

    try {
      const profileData = {
        display_name: displayName || null,
        age: age ? parseInt(age) : null,
        occupation: occupation || null,
        account_balance: accountBalance ? parseFloat(accountBalance) : null,
        login_attempts: loginAttempts ? parseInt(loginAttempts) : null
      };

      const updatedUser = await updateUserProfile(profileData);
      setCurrentUser(updatedUser);
      setMessage("Profile updated successfully!");
    } catch (err) {
      setMessage("Error updating profile: " + err.message);
    } finally {
      setLoading(false);
    }
  };

  if (!currentUser) {
    return <div>Loading...</div>;
  }

  return (
    <div className="page-container">
      <Navigation currentPage={currentPage} onNavigate={onNavigate} />
      <div className="page-content">
        <div className="simple-page-content" style={{ maxWidth: 600 }}>
          <h2>User Profile</h2>

      <div style={{ 
        border: "1px solid #e5e7eb", 
        padding: 20, 
        marginBottom: 20, 
        borderRadius: 8,
        backgroundColor: "#f9fafb",
        boxShadow: "0 1px 3px rgba(0,0,0,0.1)"
      }}>
        <h3 style={{ color: "#1f2937", marginTop: 0 }}>Account Information</h3>
        <div style={{ marginBottom: 10, color: "#374151" }}>
          <strong>Username:</strong> {currentUser.username}
        </div>
        <div style={{ marginBottom: 10, color: "#374151" }}>
          <strong>Email:</strong> {currentUser.email}
        </div>
        <div style={{ marginBottom: 10, color: "#374151" }}>
          <strong>Role:</strong> <span style={{ 
            padding: "2px 8px",
            backgroundColor: currentUser.role === "admin" ? "#dbeafe" : "#fef3c7",
            color: currentUser.role === "admin" ? "#1e40af" : "#92400e",
            borderRadius: 4,
            fontSize: 13,
            fontWeight: 600
          }}>{currentUser.role}</span>
        </div>
        <div style={{ marginBottom: 10, color: "#374151" }}>
          <strong>Account ID:</strong> {currentUser.id}
        </div>
        <div style={{ marginBottom: 10, color: "#374151" }}>
          <strong>Login Attempts:</strong> {currentUser.login_attempts}
        </div>
        <div style={{ color: "#374151" }}>
          <strong>Member Since:</strong> {new Date(currentUser.created_at).toLocaleDateString()}
        </div>
      </div>

      <div style={{ 
        border: "1px solid #e5e7eb", 
        padding: 20, 
        borderRadius: 8,
        backgroundColor: "#f9fafb",
        boxShadow: "0 1px 3px rgba(0,0,0,0.1)"
      }}>
        <h3 style={{ color: "#1f2937", marginTop: 0 }}>Update Profile</h3>
        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5, color: "#374151", fontWeight: 500 }}>
              Display Name:
            </label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="Your display name"
              style={{ 
                padding: 10, 
                width: "100%", 
                borderRadius: 6, 
                border: "1px solid #d1d5db",
                backgroundColor: "transparent",
                color: "#1f2937"
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5, color: "#374151", fontWeight: 500 }}>
              Age:
            </label>
            <input
              type="number"
              value={age}
              onChange={(e) => setAge(e.target.value)}
              placeholder="Your age"
              min="18"
              max="120"
              style={{ 
                padding: 10, 
                width: "100%", 
                borderRadius: 6, 
                border: "1px solid #d1d5db",
                backgroundColor: "transparent",
                color: "#1f2937"
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5, color: "#374151", fontWeight: 500 }}>
              Occupation:
            </label>
            <input
              type="text"
              value={occupation}
              onChange={(e) => setOccupation(e.target.value)}
              placeholder="Your occupation"
              style={{ 
                padding: 10, 
                width: "100%", 
                borderRadius: 6, 
                border: "1px solid #d1d5db",
                backgroundColor: "transparent",
                color: "#1f2937"
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5, color: "#374151", fontWeight: 500 }}>
              Account Balance:
            </label>
            <input
              type="number"
              step="0.01"
              value={accountBalance}
              onChange={(e) => setAccountBalance(e.target.value)}
              placeholder="0.00"
              style={{ 
                padding: 10, 
                width: "100%", 
                borderRadius: 6, 
                border: "1px solid #d1d5db",
                backgroundColor: "transparent",
                color: "#1f2937"
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5, color: "#374151", fontWeight: 500 }}>
              Login Attempts:
            </label>
            <input
              type="number"
              value={loginAttempts}
              onChange={(e) => setLoginAttempts(e.target.value)}
              placeholder="0"
              min="0"
              style={{ 
                padding: 10, 
                width: "100%", 
                borderRadius: 6, 
                border: "1px solid #d1d5db",
                backgroundColor: "transparent",
                color: "#1f2937"
              }}
            />
          </div>

          <button 
            type="submit" 
            disabled={loading}
            style={{ 
              padding: "12px 20px", 
              background: loading ? "#9ca3af" : "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", 
              color: "white", 
              border: "none", 
              borderRadius: 6,
              cursor: loading ? "not-allowed" : "pointer",
              width: "100%",
              fontWeight: 600,
              fontSize: 15
            }}
          >
            {loading ? "Updating..." : "Update Profile"}
          </button>
        </form>

        {message && (
          <div style={{ 
            marginTop: 15, 
            padding: 12, 
            backgroundColor: message.includes("Error") ? "#fee2e2" : "#d1fae5",
            color: message.includes("Error") ? "#991b1b" : "#065f46",
            borderRadius: 6,
            borderLeft: `4px solid ${message.includes("Error") ? "#ef4444" : "#10b981"}`,
            fontWeight: 500
          }}>
            {message}
          </div>
        )}
      </div>
        </div>
      </div>
    </div>
  );
}
