import React, {useState} from "react";
import { postChat } from "../api";

export default function Chat(){
  const [userId, setUserId] = useState(1);
  const [txnId, setTxnId] = useState("");
  const [msg, setMsg] = useState("");
  const [history, setHistory] = useState([]);

  async function send(){
    const payload = { user_id: Number(userId), txn_id: txnId ? Number(txnId) : null, message: msg};
    const res = await postChat(payload);
    setHistory(h=>[...h, {in: msg, out: res.reply, decision: res.decision}]);
    setMsg("");
  }

  return (
    <div>
      <h2>Chat / Orchestrator</h2>
      <div>
        <label>User ID: <input value={userId} onChange={e=>setUserId(e.target.value)} style={{width:60}}/></label>
        <label style={{marginLeft:10}}>Txn ID: <input value={txnId} onChange={e=>setTxnId(e.target.value)} style={{width:120}}/></label>
      </div>
      <div style={{marginTop:10}}>
        <textarea rows={3} cols={60} value={msg} onChange={e=>setMsg(e.target.value)} />
      </div>
      <button onClick={send}>Send</button>

      <div style={{marginTop:20}}>
        {history.map((h,i)=>(
          <div key={i} style={{border:'1px solid #ddd', padding:10, marginBottom:8}}>
            <div><b>You:</b> {h.in}</div>
            <div><b>Assistant:</b> {h.out}</div>
            <div style={{fontSize:12,color:'#666'}}><b>Decision:</b> {JSON.stringify(h.decision)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
