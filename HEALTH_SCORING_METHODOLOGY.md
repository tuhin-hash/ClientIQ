# Client Health Scoring Methodology

ClientIQ calculates an **explainable, deterministic 0–100 Client Health Score** derived exclusively from measurable PostgreSQL records. There are no arbitrary random scores or hidden black-box rules.

## Scoring Dimensions & Weights

| Factor | Weight | Primary Data Inputs | Calculation Overview |
| --- | ---: | --- | --- |
| **Product Engagement** | 20% | `feature_adoption_rate`, `engagement_score` | `0.55 × adoption + 0.45 × engagement_index` |
| **Customer Satisfaction** | 20% | `feedback` (last 180d preferred) | `0.45 × normalized CSAT + 0.30 × normalized NPS + 0.25 × normalized NLP sentiment` (neutral baseline `68` if no surveys exist) |
| **Login & Activity Frequency** | 15% | `avg_weekly_logins` vs. segment benchmark | Benchmarks: Enterprise `40`, Mid-Market `24`, Growth `16`, SMB `10` logins/week |
| **Support Ticket Health** | 15% | `support_tickets` (last 90d) | Starts at `100`, deducts penalties for volume (`3.5/ticket`), open backlog (`5/open`), high/critical open (`10`), and SLA breaches (`12`) |
| **Payment Reliability** | 12% | `clients.payment_status` + last 6 `client_revenue` rows | Base score: `current=100`, `delayed_15=70`, `delayed_30=40`, `overdue_60=15`, minus overdue invoice & average days-late penalties |
| **CSM Interaction Frequency** | 10% | `client_activities` (last 60d + recency) | `0.55 × touchpoint volume (target 4/60d) + 0.45 × recency decay after 7 days` |
| **Renewal Readiness** | 8% | `renewal_date` + engagement/CSAT/payment baseline | Near-term renewals (`≤60d`) amplify weak underlying fundamentals while long-horizon accounts receive lower proximity pressure |

Total weight: `0.20 + 0.20 + 0.15 + 0.15 + 0.12 + 0.10 + 0.08 = 1.00` (100%).

## Health Classification Tiers
- **Healthy**: `80 – 100` (Expansion-ready; maintain executive cadence)
- **Needs Attention**: `60 – 79` (Proactive enablement & monitoring)
- **At Risk**: `0 – 59` (Immediate escalation & retention save plan)

## Explainability Guarantees
Every persisted row in `client_health_scores` stores:
- Exact sub-factor scores (`0–100`) and applied weights.
- `contributing_factors_json`: Weighted point contributions (`score × weight`), impact polarity, and plain-English metric details.
- `risk_indicators_json`: Specific threshold breaches (e.g., SLA breaches, low adoption, delinquent payments, upcoming renewal risk).
- `recommended_actions_json`: Concrete playbooks mapped directly to the triggered risk indicators.

## Automatic Recalculation Triggers
Health scores recalculate automatically whenever a client is created/updated, an interaction is logged/deleted, a support ticket is opened/updated, or new client feedback is submitted. Users can also trigger single-account or portfolio-wide recalculations on demand.
