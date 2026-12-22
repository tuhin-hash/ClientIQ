# ClientIQ API Documentation

Base URL (local): `http://127.0.0.1:8010/api/v1`  
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8010/api/docs`

All endpoints under `/api/v1/*` (except `/auth/login` and `/auth/register`) require an `Authorization: Bearer <jwt>` header.

## System Endpoints
- `GET /api/health` — Returns API, PostgreSQL 14 connectivity, Ollama reachability, and synthetic disclosure flag.

## Authentication (`/api/v1/auth`)
- `POST /auth/register` — Register a new `csm` or `analyst` account; returns JWT + user profile.
- `POST /auth/login` — Authenticate with email/password; returns JWT + user profile.
- `GET /auth/me` — Current authenticated user profile.
- `GET /auth/team` — Active team directory for assignment dropdowns.
- `GET /auth/admin/audit-check` — RBAC-protected endpoint (`admin` / `manager` only).

## Executive Dashboard (`/api/v1/dashboard`)
- `GET /dashboard/executive` — Live PostgreSQL KPIs (total/active/healthy/at-risk clients, retention & churn rates, avg health, MRR/ARR/ACV, CSAT/NPS, upcoming follow-ups, overdue tasks), 12-month trends, health distribution, segment revenue, recent activities, and ranked priority action list.

## Clients (`/api/v1/clients`)
- `GET /clients` — Paginated list supporting `search`, `status`, `industry`, `segment`, `health_category`, `risk_tier`, `sort_by`, `sort_dir`, `page`, `page_size`.
- `GET /clients/meta/filters` — Distinct filter options and team owners.
- `POST /clients` — Create client + optional primary contact + initial contract + current-month revenue row; auto-computes health score and churn prediction.
- `GET /clients/{client_id}` — Full 360° profile (contacts, contracts, health history, churn risk, activities, tickets, feedback, tasks, revenue history).
- `PUT /clients/{client_id}` — Update client fields; recalculates health score & churn risk.
- `DELETE /clients/{client_id}` — Delete client and cascaded child rows.
- `POST /clients/{client_id}/contacts` — Add stakeholder contact.
- `DELETE /clients/{client_id}/contacts/{contact_id}` — Remove contact.

## Health Scoring (`/api/v1/health`)
- `GET /health/overview` — Portfolio average, category counts, factor averages, 10-pt histogram, and account matrix.
- `GET /health/clients/{client_id}` — Full historical snapshots for one client.
- `POST /health/recalculate/{client_id}` — Persist fresh health score snapshot.
- `POST /health/recalculate-all` — Recompute scores for all clients.

## Churn Prediction & Segmentation (`/api/v1/churn`)
- `GET /churn/overview` — Selected model metrics, CV comparison, ROC curve, confusion matrix, feature importance, K-Means cluster summaries, scatter plot points, and risk register.
- `POST /churn/train` — Retrain Random Forest / Gradient Boosting / Logistic Regression + K-Means pipeline and persist predictions.

## Activities & Support Tickets
- `GET /activities`, `POST /activities` (supports inline `create_follow_up_task`), `DELETE /activities/{id}`
- `GET /tickets`, `POST /tickets`, `PATCH /tickets/{id}` (auto-records `resolution_hours` and recalculates health score)

## Feedback & NLP (`/api/v1/feedback`)
- `POST /feedback/analyze-preview` — Live sentiment & category preview without persisting.
- `GET /feedback/overview` — CSAT, NPS, promoters/passives/detractors, monthly sentiment trends, category counts, and filtered entries.
- `POST /feedback` — Analyze feedback (lexicon or optional Ollama), persist, and recalculate client health.

## Tasks (`/api/v1/tasks`)
- `GET /tasks` (`status`, `priority`, `client_id`, `overdue_only`)
- `GET /tasks/summary` — Pending, in progress, overdue, due today, completed counts.
- `POST /tasks`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}`

## AI Assistant (`/api/v1/ai`)
- `GET /ai/status` — Live Ollama connectivity and model availability.
- `POST /ai/generate` — Run any of 9 grounded actions (`client_summary`, `health_explanation`, `churn_warning`, `retention_strategy`, `follow_up`, `interaction_summary`, `dissatisfied_scan`, `meeting_brief`, `custom_qa`).
- `GET /ai/history` — Saved recommendation history.

## Reports & Notifications
- `GET /reports/types`, `GET /reports/preview`
- `POST /reports/generate` — Streams CSV, PDF, or JSON attachment and writes a `report_history` row.
- `GET /reports/history`, `GET /reports/history/{id}/download`
- `GET /notifications` — Live alerts for overdue tasks, high-risk renewals, SLA breaches, and negative feedback.
