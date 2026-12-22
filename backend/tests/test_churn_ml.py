from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import random

from app.models.entities import Client, ClientActivity, ClientRevenue, Feedback, SupportTicket
from app.services.churn_ml import (
    FEATURE_COLUMNS,
    build_feature_dataframe,
    train_and_persist_churn_model,
)


def test_churn_pipeline_leak_free_and_metrics(db_session, monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.churn_ml._artifact_path", lambda: tmp_path / "test_churn.joblib")
    rng = random.Random(42)
    today = date.today()

    for i in range(60):
        churned = i < 20
        churn_date = (today - timedelta(days=rng.randint(15, 120))) if churned else None
        obs = (churn_date - timedelta(days=1)) if churn_date else today
        obs_dt = datetime.combine(obs, datetime.min.time(), tzinfo=timezone.utc)
        c = Client(
            code=f"ML-{i}",
            company_name=f"ML Test Co {i}",
            industry="SaaS & Cloud",
            segment="Mid-Market",
            status="churned" if churned else "active",
            country="India",
            employee_count=100,
            annual_contract_value=Decimal("60000"),
            monthly_recurring_revenue=Decimal("5000"),
            payment_status="delayed_30" if churned else "current",
            avg_weekly_logins=rng.gauss(8 if churned else 26, 4),
            feature_adoption_rate=max(10, min(95, rng.gauss(38 if churned else 78, 12))),
            engagement_score=max(10, min(95, rng.gauss(40 if churned else 80, 12))),
            onboarding_date=obs - timedelta(days=200),
            renewal_date=obs + timedelta(days=90),
            churn_date=churn_date,
        )
        db_session.add(c)
        db_session.flush()
        db_session.add(
            ClientActivity(
                client_id=c.id, activity_type="call", subject="Checkin", summary="Notes",
                occurred_at=obs_dt - timedelta(days=rng.randint(1, 40)),
            )
        )
        db_session.add(
            Feedback(
                client_id=c.id, channel="survey", nps_score=3 if churned else 9,
                csat_score=2 if churned else 5,
                comment="Bad bugs" if churned else "Great ROI",
                category="reliability" if churned else "value_roi",
                sentiment_label="negative" if churned else "positive",
                sentiment_score=-0.7 if churned else 0.8,
                submitted_at=obs_dt - timedelta(days=10),
            )
        )
        db_session.add(
            SupportTicket(
                client_id=c.id, ticket_number=f"TML-{i}", subject="Issue", description="Details",
                category="technical", priority="high" if churned else "low",
                status="open" if churned else "resolved", sla_breached=churned,
                opened_at=obs_dt - timedelta(days=8),
            )
        )
        db_session.add(
            ClientRevenue(
                client_id=c.id, period_month=obs.replace(day=1),
                mrr_amount=Decimal("5000"),
                invoice_status="overdue" if churned else "paid",
                days_late=25 if churned else 0,
            )
        )
    db_session.commit()

    df = build_feature_dataframe(db_session)
    assert len(df) == 60
    assert "status" not in FEATURE_COLUMNS
    assert "churn_date" not in FEATURE_COLUMNS
    assert "overall_score" not in FEATURE_COLUMNS

    res = train_and_persist_churn_model(db_session)
    m = res["metrics"]
    assert res["predictions_created"] == 60
    assert 0.5 <= m["roc_auc"] <= 1.0
    assert len(m["model_comparison"]) == 3
    assert len(m["feature_importance"]) == len(FEATURE_COLUMNS)
    assert m["segmentation"]["k"] == 4
    assert len(m["segmentation"]["clusters"]) == 4
