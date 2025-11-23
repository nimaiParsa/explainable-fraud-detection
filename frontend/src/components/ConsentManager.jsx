import React, {useEffect, useState} from "react";
import { getConsent, updateConsent } from "../api";
import Navigation from "./Navigation";
import "./PageContainer.css";

export default function ConsentManager({ currentPage, onNavigate }){
  const [userId, setUserId] = useState(1);
  const [profile, setProfile] = useState({});
  useEffect(()=>{ fetchProfile(); }, [userId]);
  async function fetchProfile(){
    const r = await getConsent(userId);
    setProfile(r.profile || r);
  }
  async function save(){
    const res = await updateConsent({user_id: Number(userId), profile});
    alert("Saved");
  }
  return (
    <div className="page-container">
      <Navigation currentPage={currentPage} onNavigate={onNavigate} />
      <div className="page-content">
        <div className="simple-page-content">
          <h2>Consent Manager</h2>
      <div>
        <label>User ID: <input value={userId} onChange={e=>setUserId(e.target.value)} style={{width:60}}/></label>
      </div>
      <div style={{marginTop:10}}>
        <textarea rows={10} cols={80} value={JSON.stringify(profile,null,2)} onChange={e=>setProfile(JSON.parse(e.target.value))} />
      </div>
          <button onClick={save}>Save</button>
        </div>
      </div>
    </div>
  );
}
