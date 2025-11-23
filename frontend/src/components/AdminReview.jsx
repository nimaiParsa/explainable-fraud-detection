import React, {useEffect, useState} from "react";
import { listAuditLogs } from "../api";
import Navigation from "./Navigation";
import "./PageContainer.css";

export default function AdminReview({ currentPage, onNavigate }){
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  
  useEffect(() => { 
    loadAuditLogs();
  }, []);
  
  async function loadAuditLogs() {
    setLoading(true);
    try {
      const logs = await listAuditLogs({ limit: 500 });
      setItems(logs);
    } catch (error) {
      console.error("Failed to load audit logs:", error);
    } finally {
      setLoading(false);
    }
  }
  
  return (
    <div className="page-container">
      <Navigation currentPage={currentPage} onNavigate={onNavigate} />
      <div className="page-content">
        <div className="simple-page-content">
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20}}>
            <h2 style={{margin: 0}}>Audit Logs</h2>
            <button 
              onClick={loadAuditLogs} 
              disabled={loading}
              style={{
                padding: '8px 16px',
                background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                color: 'white',
                border: 'none',
                borderRadius: 4,
                cursor: loading ? 'not-allowed' : 'pointer',
                fontWeight: 500
              }}
            >
              {loading ? '⟳ Refreshing...' : '🔄 Refresh'}
            </button>
          </div>
      {loading && items.length === 0 ? (
        <div style={{color: '#6b7280', padding: 20, textAlign: 'center'}}>Loading audit logs...</div>
      ) : items.length === 0 ? (
        <div style={{color: '#6b7280', padding: 20, textAlign: 'center'}}>No audit logs found</div>
      ) : (
        items.map(i=>(
          <div key={i.id} style={{border:'1px solid #ddd', padding: 15, marginBottom:10, backgroundColor: '#f9fafb', borderRadius: 6, boxShadow: '0 1px 3px rgba(0,0,0,0.1)'}}>
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'start', marginBottom: 8}}>
              <div style={{color: '#1f2937'}}>
                <b>Decision ID:</b> {i.id} &nbsp;
                <span style={{
                  padding: '2px 8px',
                  backgroundColor: i.action === 'PASS' ? '#d1fae5' : i.action === 'BLOCK' ? '#fee2e2' : '#fef3c7',
                  color: i.action === 'PASS' ? '#065f46' : i.action === 'BLOCK' ? '#991b1b' : '#92400e',
                  borderRadius: 4,
                  fontSize: 12,
                  fontWeight: 600,
                  marginLeft: 8
                }}>
                  {i.action}
                </span>
              </div>
              <div style={{fontSize: 12, color: '#6b7280'}}>
                {new Date(i.created_at).toLocaleString()}
              </div>
            </div>
            <div style={{color: '#374151', marginBottom: 4}}>
              <b>Transaction ID:</b> {i.txn_id || 'N/A'} &nbsp; <b>Actor:</b> {i.actor}
            </div>
            {i.model_name && (
              <div style={{color: '#374151', marginBottom: 4}}>
                <b>Model:</b> {i.model_name} {i.model_score !== null && i.model_score !== undefined && `(Score: ${(i.model_score * 100).toFixed(1)}%)`}
              </div>
            )}
            {i.explanation && (
              <div style={{color: '#6b7280', marginTop: 8, padding: 10, backgroundColor: '#fff', borderLeft: '3px solid #667eea', borderRadius: 4}}>
                <b>Explanation:</b> {i.explanation}
              </div>
            )}
            {i.raw_response && (
              <details style={{marginTop: 8}}>
                <summary style={{fontSize: 12, color: '#6b7280', cursor: 'pointer'}}>View Raw Response</summary>
                <pre style={{fontSize: 11, color: '#6b7280', backgroundColor: '#fff', padding: 10, borderRadius: 4, marginTop: 8, overflow: 'auto'}}>
                  {JSON.stringify(i.raw_response, null, 2)}
                </pre>
              </details>
            )}
          </div>
        ))
      )}
        </div>
      </div>
    </div>
  );
}
