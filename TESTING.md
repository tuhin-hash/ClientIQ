# ClientIQ Testing Strategy & Verification Results

ClientIQ includes automated **Backend (Pytest)**, **Frontend (Vitest + React Testing Library)**, and **live PostgreSQL + Browser QA** verification.

## Running Automated Tests

### Backend (Pytest)
```bash
cd backend
.\.venv\Scripts\pytest.exe -v
```
Coverage areas (`backend/tests/`):
- `test_health_scoring.py`: Weight sum invariant, tier boundary checks (`Healthy`/`Needs Attention`/`At Risk`), healthy vs. at-risk attribution, DB persistence of `is_current` snapshots.
- `test_churn_ml.py`: Pre-event leakage exclusion assertions (`status`, `churn_date`, `overall_score` absent), 3-model comparison, ROC-AUC/precision/recall/F1 checks, K-Means `K=4` cluster summaries.
- `test_sentiment_and_ai.py`: Positive/negative/negation NLP scoring, category classification, deterministic AI fallback across 4 client modes + portfolio dissatisfied scan.
- `test_api_integration.py`: JWT auth enforcement (`401`), RBAC enforcement (`403` for analyst on admin route), full Client CRUD lifecycle, activity logging with inline follow-up task creation, feedback NLP processing, dashboard aggregation, CSV & PDF report generation + `report_history` persistence, and live notifications.

**Latest Result:** `11 passed in 13.30s` (0 failures).

### Frontend (Vitest + React Testing Library)
```bash
cd frontend
npm test
```
Coverage areas (`frontend/src/__tests__/`):
- `DashboardPage.test.tsx`: Executive KPI rendering, priority actions, and recent activities.
- `ClientsPage.test.tsx`: Client table rendering, cluster badge display, live search query dispatch, New Client modal workflow.
- `ThemeAndLayout.test.tsx`: Dark/light theme toggle (`document.documentElement.classList`), sidebar collapse/expand.
- `TasksPage.test.tsx`: Overdue alerts, completion toggle PATCH call, List ↔ Calendar grid switch.
- `FormsValidation.test.tsx`: API auth error surfacing and client-side password length validation.

**Latest Result:** `5 test files passed, 5 tests passed in 6.36s` (0 failures).

### Frontend Production Build
```bash
cd frontend
npm run build
```
**Latest Result:** `tsc -b && vite build` succeeded cleanly (`dist/assets/index-B5y_bAuK.js`).
