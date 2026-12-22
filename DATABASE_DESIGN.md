# ClientIQ Database Design

ClientIQ uses **PostgreSQL 14** with **13 normalized relational tables**, managed by **Alembic migrations** (`backend/alembic/versions/85ffd0b1c77d_initial_schema.py`).

## Entity-Relationship Overview

```mermaid
erDiagram
    users ||--o{ clients : owns
    users ||--o{ client_activities : logs
    users ||--o{ tasks : assigned_to
    clients ||--o{ client_contacts : has
    clients ||--o{ contracts : signs
    contracts ||--o{ client_revenue : bills
    clients ||--o{ client_revenue : generates
    clients ||--o{ client_health_scores : tracks
    clients ||--o{ client_activities : records
    clients ||--o{ support_tickets : raises
    clients ||--o{ feedback : submits
    clients ||--o{ tasks : links
    clients ||--o{ churn_predictions : scores
    clients ||--o{ ai_recommendations : briefs
    users ||--o{ report_history : exports
```

## Table Reference

| Table | Purpose | Key Constraints & Indexes |
| --- | --- | --- |
| `users` | Internal CS team accounts & RBAC roles | `UNIQUE(email)`, `CHECK(role IN ('admin','manager','csm','analyst'))`, `ix_users_role` |
| `clients` | Master account records, usage & ML cluster labels | `UNIQUE(code)`, status/segment/payment/range `CHECK`s, `ix_clients_status_industry`, `ix_clients_renewal_date`, `ix_clients_owner_id` |
| `client_contacts` | Stakeholder directory per client | FK `clients.id CASCADE`, `ix_client_contacts_client_id`, `ix_client_contacts_email` |
| `client_health_scores` | Historical & current 0–100 health score snapshots | `CHECK(overall_score BETWEEN 0 AND 100)`, `CHECK(category IN ...)`, JSONB factor attribution, `ix_health_client_current` |
| `client_activities` | Calls, emails, meetings, QBRs, notes, escalations | `CHECK(activity_type IN ...)`, `ix_activities_client_occurred` |
| `support_tickets` | Support history, SLA breach flags & resolution time | `UNIQUE(ticket_number)`, priority/status/category `CHECK`s, `ix_tickets_client_status`, `ix_tickets_opened_at` |
| `feedback` | CSAT (1–5), NPS (0–10), NLP sentiment & categories | Range `CHECK`s, `ix_feedback_client_submitted`, `ix_feedback_sentiment`, `ix_feedback_category` |
| `tasks` | Follow-ups, due dates, priorities & reminders | Status/priority `CHECK`s, optional FK `source_activity_id`, `ix_tasks_status_due` |
| `contracts` | Active/renewal contract terms & billing cycles | `UNIQUE(contract_number)`, billing/status `CHECK`s, `ix_contracts_renewal_date` |
| `client_revenue` | Monthly MRR, expansion, contraction & invoice status | `UNIQUE(client_id, period_month)`, `CHECK(invoice_status IN ...)`, `ix_revenue_period_month` |
| `churn_predictions` | Persisted ML probabilities, risk tiers & factors | `CHECK(churn_probability BETWEEN 0 AND 1)`, `JSONB` snapshots & CV metrics, `ix_churn_client_current` |
| `ai_recommendations` | Grounded AI outputs, verified DB facts & engine used | `CHECK(engine_used IN ('ollama','deterministic_fallback'))`, `ix_ai_rec_client_created` |
| `report_history` | Audit trail for CSV, PDF & JSON exports | `CHECK(format IN ('csv','pdf','json'))`, `ix_report_history_created` |

## PostgreSQL JSONB Strategy
Explainability payloads (`contributing_factors_json`, `top_factors_json`, `verified_facts_json`, `evaluation_metrics_json`) use SQLAlchemy `JSON().with_variant(JSONB(), "postgresql")` for native PostgreSQL JSONB storage while preserving full unit-test compatibility with in-memory SQLite.

## Migrations
```bash
cd backend
alembic upgrade head
```
To create a new migration after changing `app/models/entities.py`:
```bash
alembic revision --autogenerate -m "describe_change"
alembic upgrade head
```
