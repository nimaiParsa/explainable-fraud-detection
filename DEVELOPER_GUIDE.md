# Developer Guide - Explainable Fraud Detection System

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Setup & Installation](#setup--installation)
4. [Environment Configuration](#environment-configuration)
5. [Running the Application](#running-the-application)
6. [Project Structure](#project-structure)
7. [Implemented Features](#implemented-features)
8. [API Documentation](#api-documentation)
9. [Database Schema](#database-schema)
10. [Debugging & Troubleshooting](#debugging--troubleshooting)
11. [Logging](#logging)
12. [Database Access](#database-access)
13. [Security Considerations](#security-considerations)
14. [Support & Resources](#support--resources)

---

## Project Overview

An AI-powered fraud detection system with explainable decisions, built for financial transaction monitoring. The system combines multiple fraud detection techniques (ML scoring, anomaly detection, graph analysis) with GenAI-powered decision making and provides transparent explanations for all decisions.

### Technology Stack

**Backend:**
- FastAPI (Python web framework)
- SQLModel (ORM with Pydantic integration)
- PostgreSQL (Database)
- JWT Authentication
- Python 3.11

**Frontend:**
- React 19
- Vite (Build tool)
- Modern JavaScript/JSX

**Infrastructure:**
- Docker & Docker Compose
- PostgreSQL 15

---

## Architecture

### System Components

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Frontend   │────▶│   Backend   │────▶│  Database   │
│   (React)   │     │  (FastAPI)  │     │ (Postgres)  │
└─────────────┘     └─────────────┘     └─────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   Pipeline   │
                    │   Detector   │
                    │   Executor   │
                    └──────────────┘
```

### Key Modules

1. **Transaction Pipeline** - Core fraud detection orchestration
2. **Authentication System** - JWT-based user authentication
3. **Audit System** - Complete decision trail logging
4. **Consent Management** - User consent tracking
5. **Admin Review** - Flagged transaction review interface

---

## Setup & Installation

### Prerequisites

- **Docker & Docker Compose** (recommended for easy setup)
- **Python 3.11+** (for local development)
- **Node.js 18+** (for frontend development)
- **Git**

### Docker Setup (Recommended)

1. **Clone the repository:**
```bash
git clone <repository-url>
cd explainable-fraud-detection
```

2. **Start all services:**
```bash
docker compose up --build
```

This will:
- Start PostgreSQL on port 5432
- Start backend API on port 8000
- Initialize database with schema from `db/init.sql`
- Mount backend code for hot-reload development

3. **Setup frontend (separate terminal):**
```bash
cd frontend

# Create .env file (required)
echo "VITE_API_BASE=http://localhost:8000/api" > .env

npm install
npm run dev
```

Frontend will start on `http://localhost:5173`

---

## Environment Configuration

### Frontend Environment Variables

**Required:** Create `frontend/.env` file:

```bash
cd frontend
echo "VITE_API_BASE=http://localhost:8000/api" > .env
```

Or manually create `frontend/.env`:
```dotenv
VITE_API_BASE=http://localhost:8000/api
```

This tells the frontend where to find the backend API.

### Backend Environment Variables

When running with Docker Compose, environment variables are set in `docker-compose.yml`:
```yaml
environment:
  DATABASE_URL: postgresql+psycopg2://postgres:postgres@db:5432/hackathon
```

For local development, set manually:
```bash
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/hackathon"
export SECRET_KEY="your-secret-key-change-this-in-production"
```

---

## Option 2: Local Development Setup

## Running the Application

### Starting the System

**Full stack with Docker:**
```bash
docker compose up --build
```

**Watch logs:**
```bash
# All services
docker compose logs -f

# Backend only
docker compose logs -f backend

# Database only
docker compose logs -f db
```

**Stop services:**
```bash
docker compose down
```

**Stop and remove volumes (WARNING: deletes all data):**
```bash
docker compose down -v
```

### Accessing the Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs (Swagger):** http://localhost:8000/docs
- **Alternative API Docs (ReDoc):** http://localhost:8000/redoc
- **PostgreSQL:** localhost:5432

### Default Credentials

The system requires registration. No default users are created. Use the Login page to register a new account.

---

## Project Structure

```
explainable-fraud-detection/
├── backend/
│   ├── Dockerfile                    # Backend container definition
│   ├── requirements.txt              # Python dependencies
│   └── app/
│       ├── auth.py                   # JWT authentication logic
│       ├── db.py                     # Database connection & session
│       ├── models.py                 # SQLModel database models
│       ├── schemas.py                # Pydantic request/response schemas
│       ├── routers/
│       │   ├── main.py              # FastAPI app & route registration
│       │   ├── auth.py              # Authentication endpoints
│       │   ├── chat.py              # Chat/AI interaction endpoints
│       │   ├── consent.py           # Consent management endpoints
│       │   ├── admin.py             # Admin review endpoints
│       │   ├── executor.py          # Action execution endpoints
│       │   └── transaction.py       # Transaction CRUD endpoints
│       └── utils/
│           ├── pipeline.py          # Core fraud detection pipeline
│           └── rag_stub.py          # RAG/GenAI decision logic (stub)
├── frontend/
│   ├── package.json                  # Node dependencies
│   ├── vite.config.js               # Vite configuration
│   ├── index.html                   # HTML entry point
│   └── src/
│       ├── main.jsx                 # React entry point
│       ├── App.jsx                  # Main app component
│       ├── api.js                   # API client functions
│       └── components/
│           ├── Login.jsx            # Login/registration UI
│           ├── Chat.jsx             # Chat interface
│           ├── ConsentManager.jsx   # Consent management UI
│           ├── AdminReview.jsx      # Admin review dashboard
│           └── TransactionManager.jsx # Transaction creation UI
├── db/
│   └── init.sql                      # Database schema initialization
├── docker-compose.yml                # Multi-container orchestration
├── base_model.md                     # Original design document
└── README.md                         # Project overview
```

---

## Implemented Features

### 1. **Authentication & Authorization**

- JWT-based authentication
- Role-based access control (user, admin, analyst)
- Secure password hashing (bcrypt)
- Token-based session management

**Roles:**
- `user` - Can create transactions, view own data
- `analyst` - Can view all transactions and audit logs
- `admin` - Full system access

### 2. **Transaction Processing Pipeline**

The core fraud detection pipeline (`backend/app/utils/pipeline.py`) implements:

**Step 1: Enrichment**
- Adds derived fields (BIN country, device fingerprint, masked PAN)
- Calculates velocity features
- Status: **Stub implementation** (needs real data sources)

**Step 2: Fraud Scoring**
- LightGBM score (fast traditional ML)
- Anomaly score (isolation forest/autoencoder concept)
- Graph fraud detection flag
- Status: **Stub implementation** (returns random scores)

**Step 3: Context Assembly (RAG)**
- Assembles transaction context for GenAI
- Retrieves relevant policies and user history
- Status: **Stub implementation** (basic template)

**Step 4: GenAI Decision**
- LLM-based decision reasoning
- Returns action: PASS, BLOCK, CHALLENGE, ESCALATE_ANALYST
- Status: **Stub implementation** (rule-based logic)

**Step 5: Validation**
- Schema validation
- Hard rule enforcement (sanctions, consent)
- Confidence clamping

**Step 6: Audit Logging**
- Records all decisions with full context
- Stores model prompts and responses
- Immutable audit trail

**Step 7: Execution**
- Executes approved actions
- Queues manual review cases
- Status: **Stub implementation** (logs only)

### 3. **API Endpoints**

#### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login (returns JWT)
- `GET /api/auth/me` - Get current user info

#### Transactions
- `POST /api/transactions` - Create & process transaction
- `GET /api/transactions` - List transactions (filtered by role)
- `GET /api/transactions/{id}` - Get specific transaction

#### Chat/AI Interaction
- `POST /api/chat` - Interact with AI for transaction analysis

#### Consent Management
- `POST /api/consent` - Update user consent profile
- `GET /api/consent/{user_id}` - Get user consent profile

#### Admin
- `GET /api/admin/flags` - List flagged transactions
- `GET /api/admin/audit-logs` - Query audit logs
- `GET /api/admin/tx/{txn_id}` - Get transaction details

#### Executor
- `POST /api/execute` - Execute fraud decision action

### 4. **Database Models** (some of them are not created yet)

Fully implemented with SQLModel:
- `User` - User accounts with roles
- `Transaction` - Financial transactions with fraud decisions
- `AuditLog` - Decision audit trail
- `ConsentProfile` - User consent preferences
- `Memory` - User history/context storage
- `Policy` - Fraud detection policies
- `FairnessMetrics` - Model fairness tracking

### 5. **Frontend Components**

- **Login** - Authentication UI with registration
- **Chat** - AI-powered transaction analysis interface
- **Transaction Manager** - Create and view transactions
- **Consent Manager** - Manage user data consent
- **Admin Review** - Review flagged transactions

### 6. **Logging System**

Comprehensive structured logging throughout:
- Request/response logging
- Pipeline step tracking
- Error logging with context
- Performance tracking ready

---

## API Documentation

### Creating a Transaction

```bash
# 1. Register user
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123",
    "display_name": "Test User"
  }'

# 2. Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=testuser&password=password123"

# Response: {"access_token": "eyJ...", "token_type": "bearer"}

# 3. Create transaction
curl -X POST http://localhost:8000/api/transactions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJ..." \
  -d '{
    "user_id": 1,
    "receiver_user_id": 2,
    "amount": 1500.00,
    "merchant": "Online Store",
    "raw_payload": {
      "pan": "4532123456789012",
      "device": "mobile_app",
      "ip_address": "192.168.1.1"
    }
  }'
```

### Querying Audit Logs

```bash
curl -X GET "http://localhost:8000/api/admin/audit-logs?txn_id=1" \
  -H "Authorization: Bearer eyJ..."
```

---

## Database Schema

### Core Tables

**users**
```sql
- id: SERIAL PRIMARY KEY
- username: TEXT UNIQUE NOT NULL
- email: TEXT UNIQUE NOT NULL
- hashed_password: TEXT NOT NULL
- display_name: TEXT
- role: TEXT DEFAULT 'user'
- is_active: BOOLEAN DEFAULT true
- created_at: TIMESTAMP DEFAULT now()
```

**transactions**
```sql
- id: BIGSERIAL PRIMARY KEY
- user_id: INTEGER FK -> users(id)
- receiver_user_id: INTEGER FK -> users(id)
- amount: NUMERIC
- merchant: TEXT
- timestamp: TIMESTAMP DEFAULT now()
- raw_payload: JSONB (contains enrichment + fraud decision)
```

**audit_logs**
```sql
- id: BIGSERIAL PRIMARY KEY
- txn_id: BIGINT
- actor: TEXT (e.g., "pipeline", "user:123")
- action: TEXT (PASS, BLOCK, CHALLENGE, ESCALATE_ANALYST)
- model_name: TEXT
- prompt: TEXT (full context sent to model)
- raw_response: JSONB (complete model response)
- created_at: TIMESTAMP DEFAULT now()
```

**consent_profiles**
```sql
- id: SERIAL PRIMARY KEY
- user_id: INTEGER FK -> users(id)
- profile: JSONB (consent preferences)
- updated_at: TIMESTAMP DEFAULT now()
```

**memories**
```sql
- id: SERIAL PRIMARY KEY
- user_id: INTEGER FK -> users(id)
- key: TEXT
- value: JSONB
- created_at: TIMESTAMP DEFAULT now()
```

---

## Debugging & Troubleshooting

### Common Issues

#### Backend won't start

**Error:** `could not connect to server: Connection refused`

**Solution:** Database not ready
```bash
# Check database status
docker compose ps

# Restart services
docker compose restart db
docker compose restart backend
```

#### Frontend can't reach backend

**Error:** `Failed to fetch` or `CORS error`

**Solution:** Check backend is running and CORS is configured
```bash
# Verify backend is up
curl http://localhost:8000/docs

# Check CORS settings in backend/app/routers/main.py
# Should have allow_origins=["*"] for development
```

#### Database connection errors

**Error:** `sqlalchemy.exc.OperationalError`

**Check connection string:**
```bash
# Inside backend container
docker compose exec backend env | grep DATABASE_URL

# Should be: postgresql+psycopg2://postgres:postgres@db:5432/hackathon
```

#### Permission denied errors

**Error:** `permission denied` in Docker

**Solution:** Fix file permissions
```bash
sudo chown -R $USER:$USER .
```

### Debug Mode

**Enable verbose logging in backend:**

Edit `backend/app/routers/main.py`:
```python
logging.basicConfig(
    level=logging.DEBUG,  # Changed from INFO
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
```

**Enable React DevTools:**
- Install React DevTools browser extension
- Open browser DevTools (F12)
- Check Console and Network tabs

## Logging

### Backend Logging

**Log levels used:**
- `DEBUG` - Detailed diagnostic information
- `INFO` - General informational messages
- `WARNING` - Warning messages for unexpected situations
- `ERROR` - Error messages for failures

**Key log points in pipeline:**

```python
# Transaction pipeline logs:
logger.info(f"=== Starting pipeline for transaction ID: {txn.id} ===")
logger.info(f"Transaction details - User: {txn.user_id}, Amount: {txn.amount}")
logger.info("Step 1: Enriching transaction data")
logger.info(f"LightGBM score: {score}")
logger.info(f"GenAI decision: action={action}")
logger.info(f"=== Pipeline completed for transaction {txn.id} ===")
```

### Viewing Logs

**Real-time log streaming:**
```bash
# All services
docker compose logs -f

# Backend only with timestamps
docker compose logs -f --timestamps backend

# Last 100 lines
docker compose logs --tail=100 backend

# Since specific time
docker compose logs --since=10m backend
```

## Database Access

### Using Docker

**Access PostgreSQL CLI:**
```bash
# Method 1: Using docker compose
docker compose exec db psql -U postgres -d hackathon

# Method 2: Using docker directly
docker exec -it <container_id> psql -U postgres -d hackathon
```

**Common queries:**
```sql
-- List all tables
\dt

-- Describe table structure
\d users
\d transactions
\d audit_logs

-- Count records
SELECT COUNT(*) FROM transactions;
SELECT COUNT(*) FROM audit_logs;

-- Recent transactions with decisions
SELECT 
  t.id,
  t.user_id,
  t.amount,
  t.merchant,
  t.timestamp,
  t.raw_payload->'fraud_decision'->>'action' as decision
FROM transactions t
ORDER BY t.timestamp DESC
LIMIT 10;

-- User activity
SELECT 
  u.username,
  COUNT(t.id) as transaction_count,
  SUM(t.amount) as total_amount
FROM users u
LEFT JOIN transactions t ON u.id = t.user_id
GROUP BY u.id, u.username;

-- Fraud detection statistics
SELECT 
  raw_payload->'fraud_decision'->>'action' as action,
  COUNT(*) as count,
  AVG(amount) as avg_amount
FROM transactions
WHERE raw_payload->'fraud_decision' IS NOT NULL
GROUP BY raw_payload->'fraud_decision'->>'action';
```

**Exit psql:**
```sql
\q
```

---
## Security Considerations

### Environment Variables

**Create `.env` file (DON'T commit to git):**
```bash
# Frontend
VITE_API_URL=http://localhost:8000
```

---

## Support & Resources

- **FastAPI Docs:** https://fastapi.tiangolo.com/
- **React Docs:** https://react.dev/
- **SQLModel Docs:** https://sqlmodel.tiangolo.com/
- **Docker Docs:** https://docs.docker.com/

---

**Last Updated:** November 2025  
**Version:** 1.0.0
