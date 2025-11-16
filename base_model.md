Nice — below is a **complete skeleton** you can copy/paste to get a working hackathon prototype that matches your DFDs.
It uses:

* **Frontend**: React + Vite (chat UI, consent manager, admin review)
* **Backend**: FastAPI (orchestrator endpoints for Chat/Agents, Consent, Admin review, Executor, Audit)
* **DB**: Postgres (works with Supabase/Postgres — you can swap to Supabase by using its connection string or Supabase client)

I’ve included: project layout, runnable `docker-compose.yml`, DB schema SQL, backend code (models, routers, simple stubs for RAG/explainability/what-if), and frontend code (basic pages + fetch calls). This is intentionally *minimal* — implement business logic, RAG connectors, vector DB, LLM calls, SHAP, and training jobs later.

---

# Project layout

```
hackathon-ai/
├─ frontend/
│  ├─ package.json
│  ├─ vite.config.js
│  ├─ .env
│  └─ src/
│     ├─ main.jsx
│     ├─ App.jsx
│     ├─ api.js
│     └─ components/
│        ├─ Chat.jsx
│        ├─ ConsentManager.jsx
│        └─ AdminReview.jsx
├─ backend/
│  ├─ Dockerfile
│  ├─ requirements.txt
│  └─ app/
│     ├─ main.py
│     ├─ db.py
│     ├─ models.py
│     ├─ schemas.py
│     ├─ crud.py
│     ├─ routers/
│     │  ├─ chat.py
│     │  ├─ consent.py
│     │  ├─ admin.py
│     │  └─ executor.py
│     └─ utils/
│        └─ rag_stub.py
├─ db/
│  └─ init.sql
└─ docker-compose.yml
```

---

## docker-compose.yml

Run Postgres and backend (frontend runs locally with `npm` or you can containerize it later).

```yaml
version: "3.8"
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: hackathon
    ports:
      - "5432:5432"
    volumes:
      - db-data:/var/lib/postgresql/data
      - ./db/init.sql:/docker-entrypoint-initdb.d/init.sql:ro

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql+psycopg2://postgres:postgres@db:5432/hackathon
      # For production use secrets / env files
    depends_on:
      - db
    ports:
      - "8000:8000"
    volumes:
      - ./backend/app:/app/app

volumes:
  db-data:
```

---

## DB schema — `db/init.sql`

Contains basic tables reflecting DFD entities (transactions, audit, consent, memories, policies, fairness_metrics).

```sql
CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  username TEXT UNIQUE,
  display_name TEXT,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS transactions (
  id BIGSERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(id),
  amount NUMERIC,
  merchant TEXT,
  timestamp TIMESTAMP DEFAULT now(),
  raw_payload JSONB
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id BIGSERIAL PRIMARY KEY,
  txn_id BIGINT,
  actor TEXT,
  action TEXT,
  model_name TEXT,
  prompt TEXT,
  raw_response JSONB,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS consent_profiles (
  id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(id),
  profile JSONB,
  updated_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS memories (
  id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(id),
  key TEXT,
  value JSONB,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS policies (
  id SERIAL PRIMARY KEY,
  name TEXT,
  doc TEXT,
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fairness_metrics (
  id SERIAL PRIMARY KEY,
  metric_name TEXT,
  details JSONB,
  computed_at TIMESTAMP DEFAULT now()
);
```

---

## Backend: `backend/requirements.txt`

```text
fastapi
uvicorn[standard]
sqlmodel
psycopg2-binary
aiohttp
python-dotenv
pydantic
httpx
```

(If you prefer async DB layer, replace with `databases[postgresql]` or use Supabase client)

---

## Backend core files

### `backend/app/db.py`

Simple SQLModel engine:

```python
from sqlmodel import create_engine, SQLModel, Session
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/hackathon")
engine = create_engine(DATABASE_URL, echo=False)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
```

### `backend/app/models.py`

SQLModel models for core tables (for quick CRUD).

```python
from typing import Optional
from sqlmodel import SQLModel, Field, JSON, Column
from datetime import datetime

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    display_name: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Transaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    amount: float = 0.0
    merchant: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    raw_payload: Optional[dict] = Field(default=None, sa_column=Column(JSON))

class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    txn_id: Optional[int] = None
    actor: Optional[str] = None
    action: Optional[str] = None
    model_name: Optional[str] = None
    prompt: Optional[str] = None
    raw_response: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ConsentProfile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    profile: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Memory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    key: Optional[str] = None
    value: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### `backend/app/schemas.py`

Pydantic request/response schemas.

```python
from pydantic import BaseModel
from typing import Optional, List, Any

class ChatRequest(BaseModel):
    user_id: int
    txn_id: Optional[int]
    message: str

class ChatResponse(BaseModel):
    reply: str
    decision: Optional[dict] = None

class ConsentUpdate(BaseModel):
    user_id: int
    profile: dict

class AuditEntry(BaseModel):
    txn_id: Optional[int]
    actor: str
    action: str
    model_name: Optional[str]
    prompt: Optional[str]
    raw_response: Optional[dict]
```

### `backend/app/utils/rag_stub.py`

A tiny stub to simulate RAG retrieval and decision generation (replace with LangChain later).

```python
import random
from typing import Tuple, Dict

def assemble_context(txn_payload: dict):
    # placeholder: in real system call vector DB + retriever
    return "Summary of transaction: amount=%s, merchant=%s" % (txn_payload.get("amount"), txn_payload.get("merchant"))

def infer_decision_from_context(context: str) -> Tuple[str, dict]:
    # placeholder inference; replace with LLM chain + parser + schema validator
    actions = ["PASS", "CHALLENGE_2FA", "BLOCK_ACCOUNT", "ESCALATE_ANALYST"]
    choice = random.choice(actions)
    decision = {
        "action": choice,
        "confidence": round(random.random(), 2),
        "reason": "automated heuristic (stub)",
        "evidence": ["doc1","doc2"]
    }
    return choice, decision
```

### `backend/app/routers/chat.py`

Chat endpoint that runs RAG → LLM stub → validates → logs audit.

```python
from fastapi import APIRouter, Depends, HTTPException
from app.schemas import ChatRequest, ChatResponse
from app.db import get_session
from sqlmodel import Session, select
from app.models import Transaction, AuditLog
from app.utils.rag_stub import assemble_context, infer_decision_from_context

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, session: Session = Depends(get_session)):
    # fetch transaction
    txn = None
    if request.txn_id:
        txn = session.exec(select(Transaction).where(Transaction.id == request.txn_id)).first()
    txn_payload = txn.raw_payload if txn else {"amount": None, "merchant": None}

    context = assemble_context(txn_payload)
    action, decision = infer_decision_from_context(context)

    # create audit log
    log = AuditLog(
        txn_id=request.txn_id,
        actor=f"user:{request.user_id}",
        action=action,
        model_name="rag-stub-v0",
        prompt=context,
        raw_response=decision
    )
    session.add(log)
    session.commit()

    reply = f"Assistant recommends: {action} (confidence {decision['confidence']})"
    return ChatResponse(reply=reply, decision=decision)
```

### `backend/app/routers/consent.py`

Consent manager endpoints (get/update).

```python
from fastapi import APIRouter, Depends
from app.schemas import ConsentUpdate
from app.db import get_session
from sqlmodel import select
from app.models import ConsentProfile

router = APIRouter()

@router.get("/consent/{user_id}")
def get_consent(user_id: int, session=Depends(get_session)):
    cp = session.exec(select(ConsentProfile).where(ConsentProfile.user_id == user_id)).first()
    return cp or {"user_id": user_id, "profile": {}}

@router.post("/consent")
def update_consent(req: ConsentUpdate, session=Depends(get_session)):
    cp = session.exec(select(ConsentProfile).where(ConsentProfile.user_id == req.user_id)).first()
    if not cp:
        cp = ConsentProfile(user_id=req.user_id, profile=req.profile)
        session.add(cp)
    else:
        cp.profile = req.profile
    session.commit()
    return {"status":"ok", "profile": cp.profile}
```

### `backend/app/routers/admin.py`

Admin review endpoints to list flagged txns, show audit — simple stubs.

```python
from fastapi import APIRouter, Depends
from app.db import get_session
from sqlmodel import select
from app.models import AuditLog, Transaction

router = APIRouter()

@router.get("/admin/flags")
def list_flagged(session=Depends(get_session)):
    # simple query: return latest audit entries where action not PASS
    q = select(AuditLog).where(AuditLog.action != "PASS").order_by(AuditLog.created_at.desc()).limit(50)
    items = session.exec(q).all()
    return items

@router.get("/admin/tx/{txn_id}")
def get_tx(txn_id: int, session=Depends(get_session)):
    txn = session.get(Transaction, txn_id)
    return txn
```

### `backend/app/routers/executor.py`

Executor stub: enqueue actions (here just logs).

```python
from fastapi import APIRouter, Depends
from app.schemas import AuditEntry
from app.db import get_session
from app.models import AuditLog

router = APIRouter()

@router.post("/execute")
def execute(entry: AuditEntry, session=Depends(get_session)):
    # In a real system, authorize, check consent, require human approval for BLOCK actions, push to queue
    log = AuditLog(
        txn_id=entry.txn_id,
        actor=entry.actor,
        action=entry.action,
        model_name=entry.model_name,
        prompt=entry.prompt,
        raw_response=entry.raw_response
    )
    session.add(log)
    session.commit()
    return {"status":"queued", "entry_id": log.id}
```

### `backend/app/main.py`

Wires everything up and creates DB tables on startup.

```python
from fastapi import FastAPI
from app.routers import chat, consent, admin, executor
from app.db import create_db_and_tables

app = FastAPI(title="Hackathon AI Orchestrator")

app.include_router(chat.router, prefix="/api")
app.include_router(consent.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(executor.router, prefix="/api")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()
```

---

## Frontend (React + Vite)

Install:

```bash
cd frontend
npm install
npm run dev
```

### `frontend/package.json`

```json
{
  "name": "hackathon-frontend",
  "version": "0.0.1",
  "private": true,
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0"
  },
  "devDependencies": {
    "vite": "^5.0.0"
  }
}
```

### `frontend/.env`

```
VITE_API_BASE=http://localhost:8000/api
```

### `frontend/src/api.js`

Simple fetch wrapper to backend.

```javascript
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

export async function postChat(payload) {
  const r = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return r.json();
}

export async function getConsent(user_id) {
  const r = await fetch(`${API_BASE}/consent/${user_id}`);
  return r.json();
}

export async function updateConsent(profile) {
  const r = await fetch(`${API_BASE}/consent`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile)
  });
  return r.json();
}

export async function listFlags() {
  const r = await fetch(`${API_BASE}/admin/flags`);
  return r.json();
}
```

### `frontend/src/main.jsx`

```jsx
import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App";

createRoot(document.getElementById("root")).render(<App />);
```

### `frontend/index.html`

```html
<!doctype html>
<html>
  <head><meta charset="utf-8"><title>Hackathon UI</title></head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

### `frontend/src/App.jsx`

Simple routes between Chat, Consent and Admin.

```jsx
import React, {useState} from "react";
import Chat from "./components/Chat";
import ConsentManager from "./components/ConsentManager";
import AdminReview from "./components/AdminReview";

export default function App(){
  const [page, setPage] = useState("chat");
  return (
    <div style={{padding:20,fontFamily:'sans-serif'}}>
      <nav style={{marginBottom:20}}>
        <button onClick={()=>setPage("chat")}>Chat</button>
        <button onClick={()=>setPage("consent")}>Consent</button>
        <button onClick={()=>setPage("admin")}>Admin</button>
      </nav>
      {page==="chat" && <Chat/>}
      {page==="consent" && <ConsentManager/>}
      {page==="admin" && <AdminReview/>}
    </div>
  );
}
```

### `frontend/src/components/Chat.jsx`

Minimal chat UI calling `/api/chat`.

```jsx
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
```

### `frontend/src/components/ConsentManager.jsx`

View/update consent profile.

```jsx
import React, {useEffect, useState} from "react";
import { getConsent, updateConsent } from "../api";

export default function ConsentManager(){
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
    <div>
      <h2>Consent Manager</h2>
      <div>
        <label>User ID: <input value={userId} onChange={e=>setUserId(e.target.value)} style={{width:60}}/></label>
      </div>
      <div style={{marginTop:10}}>
        <textarea rows={10} cols={80} value={JSON.stringify(profile,null,2)} onChange={e=>setProfile(JSON.parse(e.target.value))} />
      </div>
      <button onClick={save}>Save</button>
    </div>
  );
}
```

### `frontend/src/components/AdminReview.jsx`

List flagged audits.

```jsx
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
```

---

## How to run locally (quick start)

1. Start DB + backend:

```bash
docker-compose up --build
```

This will create DB, run backend on `http://localhost:8000`.

2. Start frontend:

```bash
cd frontend
npm install
npm run dev
# open http://localhost:5173
```

3. Test:

* Use chat page to post a message. The backend will return stubbed RAG decisions and log audit entries in DB.
* Admin page shows flagged audit logs.
* Consent page shows/edits consent profile.

---

## How this maps to your DFDs (where to extend)

* **Context Assembler / RAG**: replace `rag_stub.py` with a LangChain or direct vector store retriever and an LLM chain. Save retrieved doc IDs as `evidence` in audit log.
* **Explainability Agent**: add a router `/api/explain/{txn_id}` that fetches precomputed SHAP values from `train_dataset` or external model store and returns visual URL (store plots in S3 and return link).
* **What-If Agent**: add `/api/whatif` endpoint that takes perturbations, calls score endpoint (model service), returns delta risk.
* **Executor**: current `/execute` router is a stub — implement policy checks, consent checks (read `consent_profiles`), human-in-loop via Step Functions or queue.
* **Feedback/Training**: add endpoints to collect human labels and store them in a `train_dataset` table; hook to offline retrain job.
* **Memory Manager**: implement endpoints to read/write `memories` table, or use vector DB per-user session.

---

## Next steps — I can generate any of these now:

* Full LangChain-based orchestrator + strict JSON output parsing + Pydantic validators for decision schema.
* A Step Functions / serverless variant (AWS) or Cloud Run + background worker for retraining.
* A simple LangChain + Pinecone example wired into this skeleton.
* Add Supabase auth & direct Supabase client integration (frontend + backend).

Which extension do you want next? (I can scaffold a LangChain RAG chain wired into `/api/chat` or replace the RAG stub with Pinecone + OpenAI prompts).
