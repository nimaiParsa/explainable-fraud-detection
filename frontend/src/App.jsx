import React, {useState, useEffect} from "react";
import Chat from "./components/Chat";
import ConsentManager from "./components/ConsentManager";
import AdminReview from "./components/AdminReview";
import AdminOverwrite from "./components/AdminOverwrite";
import TransactionManager from "./components/TransactionManager";
import UserProfile from "./components/UserProfile";
import Login from "./components/Login";
import { isAuthenticated, logout, getCurrentUser } from "./api";

export default function App(){
  const [page, setPage] = useState("chat");
  const [authenticated, setAuthenticated] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    if (isAuthenticated()) {
      try {
        const user = await getCurrentUser();
        setCurrentUser(user);
        setAuthenticated(true);
      } catch (err) {
        setAuthenticated(false);
        setCurrentUser(null);
      }
    }
  };

  const handleLogout = () => {
    logout();
    setAuthenticated(false);
    setCurrentUser(null);
    setPage("chat");
  };

  if (!authenticated) {
    return <Login onLoginSuccess={() => {
      setAuthenticated(true);
      checkAuth();
    }} />;
  }

  return (
    <div style={{padding:20,fontFamily:'sans-serif'}}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <nav>
          <button onClick={()=>setPage("chat")}>Chat</button>
          <button onClick={()=>setPage("consent")}>Consent</button>
          <button onClick={()=>setPage("admin")}>Admin</button>
          <button onClick={()=>setPage("overwrite")}>Overwrite</button>
          <button onClick={()=>setPage("transactions")}>Transactions</button>
          <button onClick={()=>setPage("profile")}>Profile</button>
        </nav>
        <div style={{ display: "flex", gap: 15, alignItems: "center" }}>
          {currentUser && (
            <span style={{ fontSize: 14 }}>
              <strong>{currentUser.username}</strong> ({currentUser.role})
            </span>
          )}
          <button 
            onClick={handleLogout}
            style={{ 
              padding: "6px 12px", 
              backgroundColor: "#dc3545", 
              color: "white", 
              border: "none", 
              borderRadius: 4,
              cursor: "pointer"
            }}
          >
            Logout
          </button>
        </div>
      </div>
      {page==="chat" && <Chat/>}
      {page==="consent" && <ConsentManager/>}
      {page==="admin" && <AdminReview/>}
      {page==="overwrite" && <AdminOverwrite/>}
      {page==="transactions" && <TransactionManager/>}
      {page==="profile" && <UserProfile/>}
    </div>
  );
}
