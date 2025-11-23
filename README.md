# Explainable Fraud Detection System

An intelligent fraud detection platform that combines machine learning with explainable AI to provide transparent, auditable transaction monitoring. Built with FastAPI, React, and PostgreSQL, featuring LangGraph-based conversational AI for natural language fraud investigation.

## 🎯 Overview

This system provides:
- **Real-time fraud detection** using ensemble ML models (Isolation Forest, DBSCAN, K-Means, Z-Score, Logistic Regression)
- **Explainable AI** with SHAP values for transparent decision-making
- **Conversational interface** powered by Google Gemini and LangGraph for fraud investigation
- **Admin review dashboard** for human-in-the-loop validation
- **Privacy-first design** with user consent management
- **Audit logging** for compliance and traceability

## 🏗️ Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   React     │ ───▶ │   FastAPI    │ ───▶ │  PostgreSQL │
│  Frontend   │      │   Backend    │      │   Database  │
│  (Vite)     │ ◀─── │   + ML       │ ◀─── │             │
└─────────────┘      └──────────────┘      └─────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  LangGraph   │
                    │  + Gemini AI │
                    └──────────────┘
```

**Tech Stack:**
- **Frontend:** React 19, Vite
- **Backend:** FastAPI, SQLModel, LangGraph
- **Database:** PostgreSQL 15
- **ML:** scikit-learn, SHAP, NumPy, Pandas
- **AI:** Google Gemini (via LangGraph)

## 📋 Prerequisites

- Docker & Docker Compose
- Node.js 18+ (for local frontend development)
- Python 3.10+ (for local backend development)
- Google Gemini API key

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone <repository-url>
cd explainable-fraud-detection
```

### 2. Set Up Environment Variables

#### Backend Configuration (`backend/.env`)

Create a `backend/.env` file with the following variables:

```env
# Database Connection
DATABASE_URL=postgresql://postgres:postgres@db:5432/hackathon

# Google Gemini API Configuration
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.0-flash-exp  # Options: gemini-2.0-flash-exp, gemini-1.5-pro, gemini-1.5-flash

# JWT Authentication
SECRET_KEY=your_random_secret_key_min_32_chars_change_in_production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

**How to get your Gemini API Key:**
1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Get API Key" or "Create API Key"
4. Copy the generated key and paste it as `GEMINI_API_KEY`
5. **Important:** Keep this key secret and never commit it to version control

**Security Notes:**
- `SECRET_KEY`: Generate a secure random string (minimum 32 characters). Use: `openssl rand -hex 32`
- `DATABASE_URL`: When running with Docker Compose, use `db` as hostname. For local development, use `localhost:5433`

#### Frontend Configuration (`frontend/.env`)

Create a `frontend/.env` file:

```env
# Backend API URL
VITE_API_URL=http://localhost:8000
```

**For Production:**
```env
VITE_API_URL=https://your-production-domain.com
```

### 3. Run with Docker Compose
```bash
docker compose up --build
```

This will start:
- **Backend API:** http://localhost:8000
- **Database:** PostgreSQL on port 5433
- **Frontend:** Served via Vite (configure separately or build static files)

### 4. Access the Application

- **API Documentation:** http://localhost:8000/docs
- **Frontend:** Run separately (see below) or integrate with backend

## 🤖 LLM Configuration

### Google Gemini Setup

This project uses **Google Gemini** for conversational AI and fraud investigation through LangGraph workflows.

#### Getting Your API Key

1. **Visit Google AI Studio:** [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. **Sign in** with your Google account
3. **Create a new API key** or use an existing one
4. **Copy the key** and add it to `backend/.env`:
   ```env
   GEMINI_API_KEY=AIzaSy...your_key_here
   ```

#### Available Models

Configure the model in `backend/.env`:

```env
GEMINI_MODEL=gemini-2.0-flash-exp  # Recommended for production
```

#### Safety Settings

The application configures relaxed safety settings for financial analysis:
- All harm categories set to `BLOCK_NONE` for analytical content
- Temperature: `0.2` for consistent JSON responses
- Response format: `application/json` for structured output

#### Testing Your Configuration

```bash
# Start the backend
docker compose up backend

# Test the chat endpoint
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "txn_id": 1, "message": "Is this transaction suspicious?"}'
```

If configured correctly, you'll receive an AI-generated fraud analysis response.

### Alternative LLM Providers (Future Support)

To use other LLM providers, modify `backend/app/llm/gemini_client.py`:
- **OpenAI GPT:** Replace with `openai` library
- **Anthropic Claude:** Use `anthropic` library
- **Local Models:** Integrate Ollama or LM Studio

## 🛠️ Development Setup

### Backend Development
```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run locally (ensure DATABASE_URL points to db)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

Frontend will be available at http://localhost:5173

### Database Access
```bash
# Connect to PostgreSQL
docker compose exec db psql -U postgres -d hackathon

# View transactions
docker compose exec db psql -U postgres -d hackathon -c 'SELECT * FROM "transaction"'
```

## 📁 Project Structure

```
explainable-fraud-detection/
├─ backend/                      # FastAPI backend
│  ├─ app/
│  │  ├─ routers/               # API endpoints
│  │  │  ├─ chat.py            # Conversational AI
│  │  │  ├─ transaction.py     # Transaction management
│  │  │  ├─ admin.py           # Admin review
│  │  │  ├─ consent.py         # Privacy consent
│  │  │  └─ langgraph_run.py   # LangGraph execution
│  │  ├─ langgraph/            # LangGraph workflow
│  │  │  ├─ graph_nodes.py     # AI agent nodes
│  │  │  └─ graph_runner.py    # Graph orchestration
│  │  ├─ llm/                  # LLM integration
│  │  │  └─ gemini_client.py   # Gemini API client
│  │  ├─ utils/                # Utilities
│  │  │  ├─ model_predict.py   # ML inference
│  │  │  ├─ pipeline.py        # Feature pipeline
│  │  │  └─ model_artifacts/   # Trained models
│  │  ├─ models.py             # Database models
│  │  ├─ schemas.py            # Pydantic schemas
│  │  └─ db.py                 # Database connection
│  └─ requirements.txt
├─ frontend/                     # React frontend
│  ├─ src/
│  │  ├─ components/
│  │  │  ├─ Chat.jsx           # AI chat interface
│  │  │  ├─ AdminReview.jsx    # Admin dashboard
│  │  │  ├─ TransactionManager.jsx
│  │  │  └─ ConsentManager.jsx # Privacy controls
│  │  ├─ App.jsx
│  │  └─ api.js                # API client
│  └─ package.json
├─ db/
│  └─ init.sql                  # Database schema
├─ main.py                       # ML model training script
└─ docker-compose.yml
```

## 🤖 ML Model Details

The fraud detection system uses an ensemble approach:

1. **Isolation Forest** - Anomaly detection
2. **DBSCAN** - Density-based clustering
3. **K-Means** - Pattern-based clustering
4. **Z-Score** - Statistical outlier detection
5. **Logistic Regression** - Supervised learning (trained on ensemble consensus)

**Features Used:**
- TransactionAmount, TransactionDuration, LoginAttempts
- AccountBalance, CustomerAge, TimeSinceLastTransaction
- TransactionType, Location, Channel (categorical)

**Explainability:** SHAP values provide feature-level contributions to each prediction.

## 🔑 Key Features

### 1. Transaction Monitoring
- Real-time fraud scoring
- Explainable predictions with SHAP values
- Historical transaction tracking

### 2. Conversational AI
- Natural language queries about transactions
- Context-aware fraud investigation
- Powered by LangGraph + Google Gemini

### 3. Admin Dashboard
- Review flagged transactions
- Override AI decisions with audit trail
- Compliance reporting

### 4. Privacy & Consent
- User-controlled data sharing
- Granular consent management
- GDPR-ready design

## 📊 API Endpoints

- `POST /auth/register` - User registration
- `POST /auth/login` - Authentication
- `POST /transactions` - Create transaction
- `GET /transactions/{id}` - Get transaction details
- `POST /chat` - AI-powered chat
- `POST /langgraph/run` - Execute LangGraph workflow
- `GET /admin/review` - Admin review queue
- `POST /admin/overwrite` - Override decision

See full API docs at http://localhost:8000/docs

## 🧪 Training the Model

```bash
python backend/app/utils/main.py
```

This generates model artifacts in `backend/app/utils/model_artifacts/`:
- `lr_model.joblib` - Logistic regression model
- `lr_weights.npz` - Model weights for inference
- `scaler.joblib` - Feature scaler
- `encoder.joblib` - Categorical encoder

## 🔧 Troubleshooting

### Environment Variable Issues

**Problem:** `GEMINI_API_KEY not found`
```bash
# Solution: Verify .env file exists and is in the correct location
ls backend/.env

# Check if Docker can read the env file
docker compose config | grep GEMINI_API_KEY
```

**Problem:** `RuntimeError: Set GEMINI_API_KEY environment variable`
```bash
# Solution: Ensure .env file is referenced in docker-compose.yml
# Add under backend service:
#   env_file:
#     - ./backend/.env
```

**Problem:** `Invalid API key`
```bash
# Solution: Verify your Gemini API key is valid
curl -H "Content-Type: application/json" \
  -d '{"contents":[{"parts":[{"text":"Hello"}]}]}' \
  "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key=YOUR_API_KEY"
```

### Database Connection Issues

**Problem:** `Connection refused to database`
```bash
# Solution: Ensure database is running
docker compose ps

# Check database logs
docker compose logs db

# Connect manually to verify
docker compose exec db psql -U postgres -d hackathon
```

**Problem:** `Port 5433 already in use`
```bash
# Solution: Change the port in docker-compose.yml
# ports:
#   - "5434:5432"  # Use different host port
```


### Model Artifacts Missing

**Problem:** `FileNotFoundError: Artifacts manifest not found`
```bash
# Solution: Train the model first
python main.py

# Verify artifacts are generated
ls backend/app/utils/model_artifacts/
```

### Quick Reset

If everything breaks, reset the environment:
```bash
# Stop all containers
docker compose down -v

# Remove .env files and recreate them
rm backend/.env frontend/.env

# Recreate .env files with correct values (see Setup section)

# Rebuild and restart
docker compose up --build
```

## 👥 Contributors

- [@nimaiParsa](https://github.com/nimaiParsa)
- [@agrawalanshika307](https://github.com/agrawalanshika307)
- [@doomsday4](https://github.com/doomsday4)
- [@HanushaJain66](https://github.com/HanushaJain66)
