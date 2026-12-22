from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.models.entities import Client, ClientActivity, ClientRevenue, Feedback, SupportTicket
from app.services.health_scoring import (
    DEFAULT_WEIGHTS,
    classify_health,
    compute_health_components,
    recalculate_client_health,
)


def test_weights_sum_to_one():
    assert abs(sum(DEFAULT_WEIGHTS.values()) - 1.0) < 1e-9


def test_classify_health_boundaries():
    assert classify_health(80.0) == "Healthy"
    assert classify_health(100.0) == "Healthy"
    assert classify_health(79.9) == "Needs Attention"
    assert classify_health(60.0) == "Needs Attention"
    assert classify_health(59.9) == "At Risk"
    assert classify_health(0.0) == "At Risk"


def test_healthy_client_scores_above_80():
    today = date.today()
    now = datetime.now(timezone.utc)
    c = Client(
        code="H1",
        company_name="Healthy Corp",
        industry="SaaS & Cloud",
        segment="Enterprise",
        status="active",
        country="India",
        employee_count=500,
        annual_contract_value=Decimal("240000"),
        monthly_recurring_revenue=Decimal("20000"),
        payment_status="current",
        avg_weekly_logins=48.0,
        feature_adoption_rate=90.0,
        engagement_score=92.0,
        onboarding_date=today - timedelta(days=300),
        renewal_date=today + timedelta(days=180),
    )
    acts = [
        ClientActivity(client_id=1, activity_type="call", subject=f"Call {i}", summary="Good", occurred_at=now - timedelta(days=i * 5 + 1))
        for i in range(5)
    ]
    fbs = [
        Feedback(client_id=1, channel="survey", nps_score=10, csat_score=5, comment="Amazing ROI", category="value_roi", sentiment_label="positive", sentiment_score=0.92, submitted_at=now - timedelta(days=10))
    ]
    revs = [ClientRevenue(client_id=1, period_month=today.replace(day=1), mrr_amount=Decimal("20000"), invoice_status="paid", days_late=0)]

    res = compute_health_components(c, acts, [], fbs, revs, as_of=today)
    assert res["overall_score"] >= 80.0
    assert res["category"] == "Healthy"
    assert len(res["contributing_factors_json"]) == 7
    assert abs(sum(f["weighted_points"] for f in res["contributing_factors_json"]) - res["overall_score"]) < 0.1


def test_at_risk_client_triggers_indicators_and_actions():
    today = date.today()
    now = datetime.now(timezone.utc)
    c = Client(
        code="R1",
        company_name="At Risk Inc",
        industry="FinTech",
        segment="Mid-Market",
        status="at_risk",
        country="US",
        employee_count=200,
        annual_contract_value=Decimal("96000"),
        monthly_recurring_revenue=Decimal("8000"),
        payment_status="overdue_60",
        avg_weekly_logins=4.0,
        feature_adoption_rate=22.0,
        engagement_score=28.0,
        onboarding_date=today - timedelta(days=400),
        renewal_date=today + timedelta(days=20),
    )
    tickets = [
        SupportTicket(
            client_id=1, ticket_number=f"T-{i}", subject="Outage", description="Bad",
            category="reliability", priority="critical", status="open", sla_breached=True,
            opened_at=now - timedelta(days=5),
        )
        for i in range(3)
    ]
    fbs = [
        Feedback(client_id=1, channel="email", nps_score=1, csat_score=1, comment="Unacceptable downtime", category="reliability", sentiment_label="negative", sentiment_score=-0.95, submitted_at=now - timedelta(days=4))
    ]
    revs = [ClientRevenue(client_id=1, period_month=today.replace(day=1), mrr_amount=Decimal("8000"), invoice_status="overdue", days_late=55)]

    res = compute_health_components(c, [], tickets, fbs, revs, as_of=today)
    assert res["overall_score"] < 60.0
    assert res["category"] == "At Risk"
    assert len(res["risk_indicators_json"]) >= 4
    assert len(res["recommended_actions_json"]) >= 3


def test_recalculate_persists_current_flag(db_session, sample_client_row):
    first = recalculate_client_health(db_session, sample_client_row.id)
    second = recalculate_client_health(db_session, sample_client_row.id)
    db_session.refresh(first)
    assert first.is_current is False
    assert second.is_current is True
    assert second.overall_score >= 75.0
