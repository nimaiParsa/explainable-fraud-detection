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

export async function listTransactions(user_id = null) {
  const url = user_id 
    ? `${API_BASE}/transactions?user_id=${user_id}`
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
