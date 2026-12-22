# ClientIQ Setup Guide

## Prerequisites
- **Python 3.12+**
- **Node.js 20+** and `npm`
- **PostgreSQL 14** (local service, dedicated cluster, or Docker)
- *(Optional)* **Docker Desktop** for Compose deployment
- *(Optional)* **Ollama** with `llama3.2:3b` for local LLM briefings

## Option 1: Docker Compose (Quickest)
```bash
cp .env.example .env
# Edit .env with strong SECRET_KEY and POSTGRES_PASSWORD values
docker compose up --build
```
- Frontend: `http://localhost:5180`
- Backend API & Swagger: `http://localhost:8010/api/docs`
- PostgreSQL 14: `localhost:5436`

## Option 2: Local Development

### 1. Environment Variables
```bash
cp .env.example .env
```
Update `SECRET_KEY` (32+ random chars), `POSTGRES_PASSWORD`, and `DATABASE_URL` in `.env`. Never commit `.env` to Git.

### 2. PostgreSQL 14 Database
Ensure a PostgreSQL 14 database (`clientiq_db`) and user (`clientiq`) exist matching `DATABASE_URL` in `.env`.

### 3. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
python -m app.scripts.seed
uvicorn app.main:app --host 127.0.0.1 --port 8010 --reload
```

### 4. Frontend Setup
```bash
cd frontend
npm install
# Create frontend/.env containing:
# VITE_API_BASE_URL=http://127.0.0.1:8010/api/v1
npm run dev -- --port 5180
```

## Demo Login Credentials (Local Seed)
Configured via `.env` (`DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` and `DEMO_CSM_EMAIL` / `DEMO_CSM_PASSWORD`):
- **Admin / Head of CS**: `admin@clientiq.demo` (`ClientIQ!Admin2026` — default local demo seed)
- **CS Associate**: `csm@clientiq.demo` (`ClientIQ!Csm2026` — default local demo seed)

> All client records seeded by `app.scripts.seed` are strictly synthetic demonstration data.

## Retraining the Churn Model
```bash
cd backend
python -m app.scripts.train_churn
```
Or click **Retrain Pipeline** inside the **Churn Prediction** screen.
