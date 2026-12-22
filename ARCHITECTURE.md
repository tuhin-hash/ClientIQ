# ClientIQ Architecture

ClientIQ is structured as a modular, three-tier enterprise SaaS platform separating presentation, API orchestration/ML services, and normalized relational persistence.

## System Diagram

```mermaid
flowchart LR
    U[Browser / Mobile Client] -->|HTTPS / JWT Bearer| FE[React + TypeScript + Vite<br/>Tailwind + Framer Motion + Recharts]
    FE -->|REST JSON / Blob Downloads| API[FastAPI Backend<br/>Pydantic v2 + Structured Logging]
    API --> AUTH[JWT HS256 + bcrypt RBAC]
    API --> HS[Explainable Health Engine<br/>7 Weighted Factors]
    API --> ML[Scikit-learn Pipeline<br/>RF / GB / LogReg + K-Means]
    API --> NLP[NLP Sentiment Engine<br/>Lexicon + Optional Ollama]
    API --> AI[Grounded AI Assistant<br/>Verified Facts + Recommendations]
    API --> REP[Report Engine<br/>CSV & ReportLab PDF]
    API -->|SQLAlchemy 2.0 ORM| DB[(PostgreSQL 14<br/>13 Normalized Tables + Alembic)]
    AI -.Optional local inference.-> OL[Ollama llama3.2:3b]
    NLP -.Optional JSON mode.-> OL
    AI -->|Automatic fallback| DET[Deterministic Evidence Engine]
```

## Layer Responsibilities

### 1. Frontend (`frontend/`)
- **React 18 + TypeScript + Vite**: Strict typing, fast HMR, optimized production bundle.
- **Tailwind CSS (Class Dark Mode)**: Deep charcoal & warm white executive palette with teal/emerald/blue accents and Inter typography.
- **Framer Motion**: Subtle entrance transitions, modal choreography, and collapsible mobile drawer.
- **Recharts**: Responsive data visualizations styled dynamically per theme.
- **State & Networking**: Lightweight `AuthContext` (JWT hydration via `/auth/me`), `ThemeContext` (persisted in `localStorage`), and typed `apiRequest` / `apiDownload` helpers.

### 2. Backend (`backend/app/`)
- **`core/`**: Environment settings (`pydantic-settings`), SQLAlchemy 2.0 engine/session, `bcrypt` + `PyJWT` security utilities, structured JSON HTTP request logging.
- **`models/entities.py`**: 13 normalized SQLAlchemy ORM models with PostgreSQL `JSONB` variants, foreign keys, composite indexes, and `CHECK` constraints.
- **`schemas/schemas.py`**: Strict Pydantic v2 validation contracts.
- **`services/`**: Pure, unit-testable engines for health scoring, churn ML/K-Means, NLP feedback analysis, grounded AI synthesis, executive SQL analytics, and CSV/PDF report exports.
- **`api/routes/`**: 12 focused routers mounted under `/api/v1` with RBAC enforcement (`require_roles`) and clean HTTP error handling.
- **`scripts/`**: Idempotent synthetic data seeder (`seed.py`) and standalone ML retraining CLI (`train_churn.py`).

### 3. Persistence & Infrastructure
- **PostgreSQL 14**: Primary datastore managed via **Alembic** migrations (`backend/alembic/versions/`).
- **Docker Compose**: Reproducible containerized setup (`postgres:14-alpine`, FastAPI backend, Nginx-served React frontend).

## Security Design
- Passwords hashed with `bcrypt` (cost factor 12).
- Signed `HS256` JWTs with expiry, validated on every protected route.
- Role-based guards (`admin`, `manager`, `csm`, `analyst`) restricting write/mutation and admin endpoints.
- Self-registration prevents privilege escalation by defaulting new accounts to `csm` or `analyst`.
- CORS strictly restricted to configured origins via `.env`.
- Zero secrets or `.env` files committed to source control.
