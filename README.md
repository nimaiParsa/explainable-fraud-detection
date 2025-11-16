explainable-fraud-detection/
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
