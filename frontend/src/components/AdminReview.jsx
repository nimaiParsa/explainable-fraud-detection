import React, {useEffect, useState} from "react";
import { listFlags } from "../api";

export default function AdminReview(){
  const [items, setItems] = useState([]);
  useEffect(()=>{ listFlags().then(setItems) }, []);
  return (
    <div>
      <h2>Admin Review: Flagged</h2>
      {items.length===0 ? <div>No flags</div> :
        items.map(i=>(
          <div key={i.id} style={{border:'1px solid #ddd', padding:10, marginBottom:8}}>
            <div><b>Action:</b> {i.action} &nbsp; <b>Actor:</b> {i.actor}</div>
            <div><b>Txn:</b> {i.txn_id}</div>
            <div style={{fontSize:12}}><b>Response:</b> {JSON.stringify(i.raw_response)}</div>
          </div>
        ))
      }
    </div>
  );
}
