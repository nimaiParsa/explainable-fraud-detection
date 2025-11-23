import React, { useState, useEffect } from "react";
import { getCurrentUser, updateUserProfile } from "../api";

export default function UserProfile() {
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
    <div style={{ maxWidth: 600, margin: "0 auto" }}>
      <h2>User Profile</h2>

      <div style={{ 
        border: "1px solid #ddd", 
        padding: 20, 
        marginBottom: 20, 
        borderRadius: 8,
        // backgroundColor: "#3d3d3dff"
      }}>
        <h3>Account Information</h3>
        <div style={{ marginBottom: 10 }}>
          <strong>Username:</strong> {currentUser.username}
        </div>
        <div style={{ marginBottom: 10 }}>
          <strong>Email:</strong> {currentUser.email}
        </div>
        <div style={{ marginBottom: 10 }}>
          <strong>Role:</strong> {currentUser.role}
        </div>
        <div style={{ marginBottom: 10 }}>
          <strong>Account ID:</strong> {currentUser.id}
        </div>
        <div style={{ marginBottom: 10 }}>
          <strong>Login Attempts:</strong> {currentUser.login_attempts}
        </div>
        <div>
          <strong>Member Since:</strong> {new Date(currentUser.created_at).toLocaleDateString()}
        </div>
      </div>

      <div style={{ 
        border: "1px solid #ddd", 
        padding: 20, 
        borderRadius: 8 
      }}>
        <h3>Update Profile</h3>
        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5 }}>
              Display Name:
            </label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="Your display name"
              style={{ 
                padding: 8, 
                width: "100%", 
                borderRadius: 4, 
                border: "1px solid #ccc" 
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5 }}>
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
                padding: 8, 
                width: "100%", 
                borderRadius: 4, 
                border: "1px solid #ccc" 
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5 }}>
              Occupation:
            </label>
            <input
              type="text"
              value={occupation}
              onChange={(e) => setOccupation(e.target.value)}
              placeholder="Your occupation"
              style={{ 
                padding: 8, 
                width: "100%", 
                borderRadius: 4, 
                border: "1px solid #ccc" 
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5 }}>
              Account Balance:
            </label>
            <input
              type="number"
              step="0.01"
              value={accountBalance}
              onChange={(e) => setAccountBalance(e.target.value)}
              placeholder="0.00"
              style={{ 
                padding: 8, 
                width: "100%", 
                borderRadius: 4, 
                border: "1px solid #ccc" 
              }}
            />
          </div>

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5 }}>
              Login Attempts:
            </label>
            <input
              type="number"
              value={loginAttempts}
              onChange={(e) => setLoginAttempts(e.target.value)}
              placeholder="0"
              min="0"
              style={{ 
                padding: 8, 
                width: "100%", 
                borderRadius: 4, 
                border: "1px solid #ccc" 
              }}
            />
          </div>

          <button 
            type="submit" 
            disabled={loading}
            style={{ 
              padding: "10px 20px", 
              backgroundColor: loading ? "#6c757d" : "#007bff", 
              color: "white", 
              border: "none", 
              borderRadius: 4,
              cursor: loading ? "not-allowed" : "pointer",
              width: "100%"
            }}
          >
            {loading ? "Updating..." : "Update Profile"}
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
    </div>
  );
}
