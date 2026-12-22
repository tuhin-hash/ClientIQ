# Churn Prediction & K-Means Segmentation Methodology

ClientIQ includes a real, leak-free **Scikit-learn** machine learning pipeline (`backend/app/services/churn_ml.py`) that predicts customer churn probability and clusters accounts into actionable success segments.

## Feature Engineering (15 Behavioral, Support, Sentiment & Billing Signals)
- `avg_weekly_logins`, `feature_adoption_rate`, `engagement_score`
- `days_since_last_interaction`, `interactions_90d`
- `tickets_90d`, `critical_high_tickets_90d`, `sla_breaches_90d`
- `avg_csat_180d`, `avg_nps_180d`, `avg_sentiment_180d`
- `contract_tenure_months`, `avg_payment_delay_days`, `overdue_invoices_6m`, `monthly_recurring_revenue`

## Strict Data Leakage Prevention
1. **Pre-event observation windows**: For churned accounts, features are computed using events strictly up to `churn_date - 1 day`. Active accounts use `snapshot_date`.
2. **Excluded target proxies**: `status`, `churn_date`, post-churn inactivity, future revenue zero-outs, and composite `overall_score` are excluded from model features.
3. **Pipeline isolation**: `SimpleImputer(strategy="median")` and `StandardScaler()` are fitted inside a Scikit-learn `Pipeline` strictly on `X_train`.
4. **Stratified evaluation**: `train_test_split(..., test_size=0.25, stratify=y, random_state=42)` with **5-fold Stratified Cross-Validation** on `X_train` to select the best model without peeking at `X_test`.

## Candidate Model Comparison (Latest Live PostgreSQL 14 Run — n=165, 27.27% churn)

| Model | 5-Fold CV ROC-AUC | Test ROC-AUC | Test Accuracy | Precision | Recall | F1 Score | Brier Score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Random Forest** *(selected)* | **0.8002 ± 0.0647** | 0.7713 | 0.7381 | 0.5000 | 0.5455 | 0.5217 | 0.1695 |
| Logistic Regression | 0.7868 ± 0.0777 | 0.7859 | 0.6905 | 0.4375 | 0.6364 | 0.5185 | 0.1890 |
| Gradient Boosting | 0.7706 ± 0.0131 | 0.8123 | 0.7381 | 0.5000 | 0.2727 | 0.3529 | 0.1779 |

*Why aren't metrics an artificial 0.99?* Because ClientIQ's synthetic cohort intentionally includes overlapping behavioral noise (some healthy-looking clients churn for commercial reasons; some active accounts remain distressed without churning yet), yielding realistic, honest generalization performance.

## Risk Tier Thresholds
- **High Risk**: `churn_probability >= 0.65`
- **Medium Risk**: `0.35 <= churn_probability < 0.65`
- **Low Risk**: `churn_probability < 0.35`

## K-Means Client Segmentation (`K = 4`, Silhouette = `0.2978`)
Standardized features (`engagement_score`, `feature_adoption_rate`, `avg_weekly_logins`, `monthly_recurring_revenue`, `avg_csat_180d`, `tickets_90d`) produce 4 business-readable clusters persisted back to `clients.ml_cluster_label`:
- **Strategic Champions** (18 clients · avg MRR `$28,289` · avg CSAT `4.06` · `5.6%` historical churn)
- **Scaling Growth** (56 clients · avg Eng `83.3` · avg CSAT `4.26` · `7.1%` historical churn)
- **Steady Value** (37 clients · avg Eng `60.3` · avg CSAT `3.50` · `35.1%` historical churn)
- **High-Touch At-Risk** (54 clients · avg Eng `41.0` · avg CSAT `2.39` · `50.0%` historical churn)

## Top Global Feature Importances (Random Forest)
1. Engagement Index (`15.63%`)
2. Feature Adoption (`9.36%`)
3. Feedback Sentiment 180d (`9.02%`)
4. CSM Touchpoints 90d (`8.61%`)
5. Contract Tenure (`7.94%`)
6. Weekly Logins (`6.87%`)
7. Avg CSAT 180d (`6.69%`)
8. Days Since Last Interaction (`6.11%`)
9. Avg Payment Delay (`6.06%`)
