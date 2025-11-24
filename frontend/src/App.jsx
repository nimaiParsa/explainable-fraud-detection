import React, {useState, useEffect} from "react";
import Home from "./components/Home";
import Chat from "./components/Chat";
import ConsentManager from "./components/ConsentManager";
import AdminReview from "./components/AdminReview";
import AdminOverwrite from "./components/AdminOverwrite";
import TransactionManager from "./components/TransactionManager";
import UserProfile from "./components/UserProfile";
import Login from "./components/Login";
import { isAuthenticated, getCurrentUser } from "./api";

export default function App(){
  const [page, setPage] = useState("home");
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

  if (!authenticated) {
    return <Login onLoginSuccess={() => {
      setAuthenticated(true);
      checkAuth();
    }} />;
  }

  // All pages now render in full screen with navigation
  return (
    <>
      {page==="home" && <Home currentPage="home" onNavigate={setPage} />}
      {page==="chat" && <Chat currentPage="chat" onNavigate={setPage} />}
      {page==="consent" && <ConsentManager currentPage="consent" onNavigate={setPage} />}
      {page==="admin" && <AdminReview currentPage="admin" onNavigate={setPage} />}
      {page==="overwrite" && <AdminOverwrite currentPage="overwrite" onNavigate={setPage} />}
      {page==="transactions" && <TransactionManager currentPage="transactions" onNavigate={setPage} />}
      {page==="profile" && <UserProfile currentPage="profile" onNavigate={setPage} />}
    </>
  );
}
