# ClientIQ — AI-Powered Client Success Management Platform

<p align="center">
  <strong>Enterprise Customer Success Intelligence · Explainable Health Scoring · Predictive Churn ML · Grounded AI Briefings</strong>
</p>

<p align="center">
  <img alt="React" src="https://img.shields.io/badge/React-18-0D9488?style=flat-square&logo=react" />
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5.7-2563EB?style=flat-square&logo=typescript" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-059669?style=flat-square&logo=fastapi" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-14-336791?style=flat-square&logo=postgresql" />
  <img alt="Scikit-Learn" src="https://img.shields.io/badge/Scikit--Learn-1.6-F59E0B?style=flat-square&logo=scikitlearn" />
  <img alt="Ollama" src="https://img.shields.io/badge/Ollama-llama3.2%3A3b-11161C?style=flat-square" />
</p>

**ClientIQ** is an end-to-end enterprise Customer Success Management & predictive intelligence platform built with React, TypeScript, FastAPI, PostgreSQL 14, Scikit-learn, and optional local Ollama inference (with deterministic evidence-based fallback). It is designed to mirror the real workflows of a **Client Success Associate** — prioritizing renewals, diagnosing declining product adoption, managing SLA escalations, analyzing customer voice, and translating account signals into concrete retention playbooks.

> **Data Disclosure:** All accounts, contacts, revenue records, support tickets, and survey responses included in the seed script are **synthetic demonstration data** persisted in PostgreSQL 14 for portfolio evaluation.

---

## Application Screenshots

### Executive Command Center (Light & Dark Themes)
| Warm White Light Theme | Deep Charcoal Dark Theme |
| --- | --- |
| ![Executive Dashboard Light](docs/screenshots/dashboard-light.png) | ![Executive Dashboard Dark](docs/screenshots/dashboard-dark.png) |

### Client Portfolio & 360° Account Profile
| Client Directory & K-Means Segments | Client 360° Profile & Health Breakdown |
| --- | --- |
| ![Clients Portfolio](docs/screenshots/clients.png) | ![Client 360 Profile](docs/screenshots/client-detail.png) |

### Explainable Health Scoring & Predictive Churn ML
| 7-Factor Explainable Health Scoring | Random Forest Churn & K-Means Clusters |
| --- | --- |
| ![Health Scoring](docs/screenshots/health-scoring.png) | ![Churn Prediction](docs/screenshots/churn-prediction.png) |

### AI Client Assistant & Voice of the Customer
| Grounded AI Assistant (Verified vs. Suggested) | CSAT, NPS & NLP Sentiment Trends |
| --- | --- |
| ![AI Assistant](docs/screenshots/ai-assistant.png) | ![CSAT and Feedback](docs/screenshots/feedback.png) |

### Tasks Calendar, Executive Reports & Mobile Responsiveness
| Tasks & Follow-Ups Calendar View | Reports & CSV/PDF Exports | Mobile Viewport (390×844) |
| --- | --- | --- |
| ![Tasks Calendar](docs/screenshots/tasks-calendar.png) | ![Reports and Exports](docs/screenshots/reports.png) | ![Mobile Dashboard](docs/screenshots/mobile-dashboard.png) |

---

## Core Capabilities

- **Executive Dashboard:** Live PostgreSQL KPIs (Total, Active, Healthy, At-Risk clients, Retention & Churn rates, Avg Health Score, MRR/ARR, CSAT/NPS, Upcoming Follow-ups & Overdue tasks), 12-month Retention & Churn trajectory, Health Distribution, Revenue by Segment, Recent Activities, and ranked Priority Action List.
- **Client Management (Full CRUD):** Create, edit, delete, search, sort, paginate, and filter clients by status, industry, segment, and health tier. Deep 360° profile views with contacts, contracts, revenue history, tickets, feedback, tasks, activity timeline, and AI briefs.
- **Explainable Health Scoring (0–100):** 7 weighted measurable dimensions (`Engagement 20%`, `Satisfaction 20%`, `Activity 15%`, `Support 15%`, `Payment 12%`, `Interaction 10%`, `Renewal 8%`), tier classification (`Healthy 80–100`, `Needs Attention 60–79`, `At Risk 0–59`), historical snapshots, risk indicators, and recommended actions.
- **Leak-Free Churn Prediction & K-Means Segmentation:** Compares **Random Forest**, **Gradient Boosting**, and **Logistic Regression** inside Scikit-learn `Pipeline`s using strict pre-churn observation windows and 5-fold stratified CV (`ROC-AUC 0.771` held-out test, `0.800` CV-AUC). K-Means (`K=4`, Silhouette `0.298`) classifies accounts into *Strategic Champions*, *Scaling Growth*, *Steady Value*, and *High-Touch At-Risk*.
- **Interaction & Ticket Management:** Log calls, emails, meetings, QBRs, notes, feedback, and escalations with inline follow-up task creation; manage support tickets, SLA breaches, and resolution hours.
- **CSAT, NPS & NLP Feedback Analysis:** Automated sentiment polarity (with negation, intensifier, and contrast clause handling), category classification, key-phrase extraction, live NLP preview before submission, and optional Ollama JSON-mode upgrade.
- **Grounded AI Client Assistant:** 9 workflow modes (Client Summary, Health Explanation, Churn Warnings, 30-60-90 Retention Strategy, Follow-Up Plan, Interaction Summary, Dissatisfied Scan, Meeting Prep Brief, Custom Q&A). Uses local **Ollama `llama3.2:3b`** when reachable and falls back seamlessly to a deterministic evidence-based engine — always separating **Verified Business Records** from **AI-Generated Suggestions**.
- **Tasks & Follow-Ups:** List and monthly Calendar views, priority levels, overdue alerts, quick completion, and client links.
- **Reports & Exports:** 6 report types with date-range and segment filters, live previews, streaming **CSV** and **ReportLab PDF** exports, and persistent `report_history` re-downloads.
- **Security & Enterprise UX:** `bcrypt` password hashing, `HS256` JWT authentication, RBAC role guards (`admin`, `manager`, `csm`, `analyst`), strict CORS, structured JSON logging, collapsible sidebar, live notifications popover, dark/light themes, and mobile-responsive drawer.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, Lucide React |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, ReportLab, bcrypt, PyJWT |
| **Database** | PostgreSQL 14 (13 normalized tables, JSONB variants, Alembic migrations) |
| **AI & ML** | Pandas, NumPy, Scikit-learn (Random Forest, Gradient Boosting, Logistic Regression, K-Means), NLP lexicon engine, Ollama (`llama3.2:3b`) |
| **Testing** | Pytest (`11/11` passing), Vitest + React Testing Library (`5/5` passing) |
| **Infrastructure** | Docker Compose, Nginx, Git & GitHub |

---

## Seeded Dataset Summary (PostgreSQL 14)

| Table | Seeded Rows |
| --- | ---: |
| `users` | 6 |
| `clients` | 165 *(116 active/onboarding/at-risk, 4 paused, 45 churned)* |
| `client_contacts` | 411 |
| `client_health_scores` | 654 *(historical + current)* |
| `client_activities` | 1,636 |
| `support_tickets` | 737 |
| `feedback` | 665 |
| `tasks` | 133 |
| `contracts` | 165 |
| `client_revenue` | 1,739 |
| `churn_predictions` | 330 |

---

## Quick Start

```bash
git clone https://github.com/tuhin-hash/ClientIQ.git
cd ClientIQ
cp .env.example .env
# Update SECRET_KEY and POSTGRES_PASSWORD in .env
docker compose up --build
```
- **Frontend:** `http://localhost:5180`
- **Backend Swagger Docs:** `http://localhost:8010/api/docs`
- **Health Check:** `http://localhost:8010/api/health`

See [SETUP_GUIDE.md](SETUP_GUIDE.md) for full local (non-Docker) installation instructions and demo login credentials.

---

## Documentation Index

- [ARCHITECTURE.md](ARCHITECTURE.md) — System architecture & security design
- [DATABASE_DESIGN.md](DATABASE_DESIGN.md) — Normalized PostgreSQL 14 schema & ERD
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) — Complete REST API reference
- [HEALTH_SCORING_METHODOLOGY.md](HEALTH_SCORING_METHODOLOGY.md) — Explainable 7-factor scoring model
- [CHURN_MODEL_METHODOLOGY.md](CHURN_MODEL_METHODOLOGY.md) — Leak-free ML pipeline, metrics & K-Means clusters
- [AI_FEATURES.md](AI_FEATURES.md) — Grounded AI assistant, Ollama integration & NLP engine
- [SETUP_GUIDE.md](SETUP_GUIDE.md) — Docker & local setup instructions
- [TESTING.md](TESTING.md) — Pytest, Vitest & QA verification guide

---

## Author

Built by **Tuhin Das** ([@tuhin-hash](https://github.com/tuhin-hash)) — portfolio project for the **Client Success Associate** role.
