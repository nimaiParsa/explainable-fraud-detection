import React, { useState } from "react";
import { login, register } from "../api";

export default function Login({ onLoginSuccess }) {
  const [isLogin, setIsLogin] = useState(true);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [role, setRole] = useState("user");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      await login(username, password);
      onLoginSuccess();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      await register({
        username,
        email,
        password,
        display_name: displayName || undefined,
        role
      });
      // Auto login after registration
      await login(username, password);
      onLoginSuccess();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ 
      display: "flex", 
      justifyContent: "center", 
      alignItems: "center", 
      minHeight: "100vh",
      backgroundColor: "#454444ff"
    }}>
      <div style={{ 
        // backgroundColor: "grey", 
        padding: 40, 
        borderRadius: 8, 
        boxShadow: "0 2px 10px rgba(0,0,0,0.1)",
        width: "100%",
        maxWidth: 400
      }}>
        <h2 style={{ textAlign: "center", marginBottom: 30 }}>
          {isLogin ? "Login" : "Register"}
        </h2>

        <form onSubmit={isLogin ? handleLogin : handleRegister}>
          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5, fontWeight: "bold" }}>
              Username
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              style={{ 
                width: "100%", 
                padding: 10, 
                border: "1px solid #ddd", 
                borderRadius: 4,
                boxSizing: "border-box"
              }}
            />
          </div>

          {!isLogin && (
            <>
              <div style={{ marginBottom: 15 }}>
                <label style={{ display: "block", marginBottom: 5, fontWeight: "bold" }}>
                  Email
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  style={{ 
                    width: "100%", 
                    padding: 10, 
                    border: "1px solid #ddd", 
                    borderRadius: 4,
                    boxSizing: "border-box"
                  }}
                />
              </div>

              <div style={{ marginBottom: 15 }}>
                <label style={{ display: "block", marginBottom: 5, fontWeight: "bold" }}>
                  Display Name (Optional)
                </label>
                <input
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  style={{ 
                    width: "100%", 
                    padding: 10, 
                    border: "1px solid #ddd", 
                    borderRadius: 4,
                    boxSizing: "border-box"
                  }}
                />
              </div>

              <div style={{ marginBottom: 15 }}>
                <label style={{ display: "block", marginBottom: 5, fontWeight: "bold" }}>
                  Role
                </label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  style={{ 
                    width: "100%", 
                    padding: 10, 
                    border: "1px solid #ddd", 
                    borderRadius: 4,
                    boxSizing: "border-box"
                  }}
                >
                  <option value="user">User</option>
                  <option value="analyst">Analyst</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
            </>
          )}

          <div style={{ marginBottom: 15 }}>
            <label style={{ display: "block", marginBottom: 5, fontWeight: "bold" }}>
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              style={{ 
                width: "100%", 
                padding: 10, 
                border: "1px solid #ddd", 
                borderRadius: 4,
                boxSizing: "border-box"
              }}
            />
          </div>

          {error && (
            <div style={{ 
              marginBottom: 15, 
              padding: 10, 
              backgroundColor: "#ffe6e6", 
              color: "#d00", 
              borderRadius: 4,
              fontSize: 14
            }}>
              {error}
            </div>
          )}

          <button 
            type="submit" 
            disabled={loading}
            style={{ 
              width: "100%", 
              padding: 12, 
              backgroundColor: "#007bff", 
              color: "white", 
              border: "none", 
              borderRadius: 4,
              fontSize: 16,
              fontWeight: "bold",
              cursor: loading ? "not-allowed" : "pointer",
              opacity: loading ? 0.6 : 1
            }}
          >
            {loading ? "Please wait..." : (isLogin ? "Login" : "Register")}
          </button>
        </form>

        <div style={{ textAlign: "center", marginTop: 20 }}>
          <button 
            onClick={() => {
              setIsLogin(!isLogin);
              setError("");
            }}
            style={{ 
              background: "none", 
              border: "none", 
              color: "#007bff", 
              cursor: "pointer",
              textDecoration: "underline"
            }}
          >
            {isLogin ? "Need an account? Register" : "Already have an account? Login"}
          </button>
        </div>
      </div>
    </div>
  );
}
