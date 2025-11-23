const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

// Auth helpers
function getToken() {
  return localStorage.getItem('access_token');
}

function getAuthHeaders() {
  const token = getToken();
  return token ? {
    "Content-Type": "application/json",
    "Authorization": `Bearer ${token}`
  } : {
    "Content-Type": "application/json"
  };
}

// Auth endpoints
export async function register(userData) {
  const r = await fetch(`${API_BASE}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(userData)
  });
  if (!r.ok) {
    const error = await r.json();
    throw new Error(error.detail || "Registration failed");
  }
  return r.json();
}

export async function login(username, password) {
  const formData = new URLSearchParams();
  formData.append('username', username);
  formData.append('password', password);
  
  const r = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: formData
  });
  if (!r.ok) {
    const error = await r.json();
    throw new Error(error.detail || "Login failed");
  }
  const data = await r.json();
  localStorage.setItem('access_token', data.access_token);
  return data;
}

export async function getCurrentUser() {
  const r = await fetch(`${API_BASE}/auth/me`, {
    headers: getAuthHeaders()
  });
  if (!r.ok) {
    if (r.status === 401) {
      localStorage.removeItem('access_token');
    }
    throw new Error("Failed to get current user");
  }
  return r.json();
}

export function logout() {
  localStorage.removeItem('access_token');
}

export function isAuthenticated() {
  return !!getToken();
}

export async function postChat(payload) {
  const r = await fetch(`${API_BASE}/langgraph/run`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload)
  });
  if (!r.ok) {
    const error = await r.json();
    throw new Error(error.detail || "Chat request failed");
  }
  return r.json();
}

export async function getConsent(user_id) {
  const r = await fetch(`${API_BASE}/consent/${user_id}`, {
    headers: getAuthHeaders()
  });
  return r.json();
}

export async function updateConsent(profile) {
  const r = await fetch(`${API_BASE}/consent`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(profile)
  });
  return r.json();
}

export async function listFlags() {
  const r = await fetch(`${API_BASE}/admin/flags`, {
    headers: getAuthHeaders()
  });
  return r.json();
}

export async function createTransaction(payload) {
  const r = await fetch(`${API_BASE}/transactions`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload)
  });
  if (!r.ok) {
    const error = await r.json();
    throw new Error(error.detail || "Failed to create transaction");
  }
  return r.json();
}

export async function listTransactions(account_id = null) {
  const url = account_id 
    ? `${API_BASE}/transactions?account_id=${account_id}`
    : `${API_BASE}/transactions`;
  const r = await fetch(url, {
    headers: getAuthHeaders()
  });
  if (!r.ok) {
    throw new Error("Failed to fetch transactions");
  }
  return r.json();
}

export async function getTransaction(transaction_id) {
  const r = await fetch(`${API_BASE}/transactions/${transaction_id}`, {
    headers: getAuthHeaders()
  });
  if (!r.ok) {
    throw new Error("Failed to fetch transaction");
  }
  return r.json();
}

export async function overwriteTransaction(txnId, payload) {
  const r = await fetch(`${API_BASE}/admin/tx/${txnId}/overwrite`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload)
  });
  if (!r.ok) {
    const error = await r.json();
    throw new Error(error.detail || "Failed to overwrite transaction");
  }
  return r.json();
}

export async function updateUserProfile(profileData) {
  const r = await fetch(`${API_BASE}/auth/me`, {
    method: "PUT",
    headers: getAuthHeaders(),
    body: JSON.stringify(profileData)
  });
  if (!r.ok) {
    const error = await r.json();
    throw new Error(error.detail || "Failed to update profile");
  }
  return r.json();
}

export async function listAuditLogs(params = {}) {
  const { txn_id, actor, limit = 100 } = params;
  const queryParams = new URLSearchParams();
  if (txn_id) queryParams.append('txn_id', txn_id);
  if (actor) queryParams.append('actor', actor);
  if (limit) queryParams.append('limit', limit);
  
  const url = `${API_BASE}/admin/audit-logs${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
  const r = await fetch(url, {
    headers: getAuthHeaders()
  });
  if (!r.ok) {
    throw new Error("Failed to fetch audit logs");
  }
  return r.json();
}

export async function listMyTransactionAuditLogs(limit = 100) {
  const queryParams = new URLSearchParams();
  if (limit) queryParams.append('limit', limit);
  
  const url = `${API_BASE}/audit-logs/my-transactions${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
  const r = await fetch(url, {
    headers: getAuthHeaders()
  });
  if (!r.ok) {
    throw new Error("Failed to fetch my transaction audit logs");
  }
  return r.json();
}
