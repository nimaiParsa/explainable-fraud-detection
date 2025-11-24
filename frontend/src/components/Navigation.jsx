import React, { useState, useEffect } from "react";
import { logout, getCurrentUser } from "../api";
import "./Navigation.css";

export default function Navigation({ currentPage, onNavigate }) {
  const [currentUser, setCurrentUser] = useState(null);

  useEffect(() => {
    loadCurrentUser();
  }, []);

  async function loadCurrentUser() {
    try {
      const user = await getCurrentUser();
      setCurrentUser(user);
    } catch (error) {
      console.error("Failed to load user", error);
    }
  }

  function handleLogout() {
    logout();
    window.location.reload();
  }

  function handleNavigate(page) {
    if (onNavigate) {
      onNavigate(page);
    }
  }

  return (
    <div className="app-navbar">
      <nav className="navbar-links">
        <button 
          className={currentPage === "home" ? "active" : ""} 
          onClick={() => handleNavigate("home")}
        >
          Home
        </button>
        <button 
          className={currentPage === "chat" ? "active" : ""} 
          onClick={() => handleNavigate("chat")}
        >
          Chat
        </button>
        <button 
          className={currentPage === "consent" ? "active" : ""} 
          onClick={() => handleNavigate("consent")}
        >
          Consent
        </button>
        <button 
          className={currentPage === "admin" ? "active" : ""} 
          onClick={() => handleNavigate("admin")}
        >
          Audit Logs
        </button>
        <button 
          className={currentPage === "overwrite" ? "active" : ""} 
          onClick={() => handleNavigate("overwrite")}
        >
          Overwrite
        </button>
        <button 
          className={currentPage === "transactions" ? "active" : ""} 
          onClick={() => handleNavigate("transactions")}
        >
          Transactions
        </button>
        <button 
          className={currentPage === "profile" ? "active" : ""} 
          onClick={() => handleNavigate("profile")}
        >
          Profile
        </button>
      </nav>
      <div className="navbar-user">
        {currentUser && (
          <span className="user-info">
            <strong>{currentUser.username}</strong> ({currentUser.role})
          </span>
        )}
        <button className="logout-btn" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </div>
  );
}
