from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.entities import (
    Client,
    ClientActivity,
    ClientRevenue,
    Feedback,
    SupportTicket,
    User,
)


@pytest.fixture()
def db_session():
    """Isolated in-memory SQLAlchemy DB so tests never mutate live PostgreSQL seed data."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def api_client(db_session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded_users(db_session):
    admin = User(
        email="admin.test@clientiq.demo",
        full_name="Test Admin",
        hashed_password=hash_password("StrongPass!123"),
        role="admin",
        title="Head of CS",
        avatar_initials="TA",
        is_active=True,
    )
    analyst = User(
        email="analyst.test@clientiq.demo",
        full_name="Test Analyst",
        hashed_password=hash_password("StrongPass!123"),
        role="analyst",
        title="CS Analyst",
        avatar_initials="AN",
        is_active=True,
    )
    db_session.add_all([admin, analyst])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(analyst)
    return {"admin": admin, "analyst": analyst}


@pytest.fixture()
def admin_headers(api_client, seeded_users):
    res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "admin.test@clientiq.demo", "password": "StrongPass!123"},
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def analyst_headers(api_client, seeded_users):
    res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "analyst.test@clientiq.demo", "password": "StrongPass!123"},
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def sample_client_row(db_session, seeded_users):
    today = date.today()
    now = datetime.now(timezone.utc)
    c = Client(
        code="CLQ-TEST-1",
        company_name="Acme MarTech Labs",
        industry="AdTech & MarTech",
        segment="Enterprise",
        status="active",
        country="India",
        employee_count=450,
        annual_contract_value=Decimal("180000.00"),
        monthly_recurring_revenue=Decimal("15000.00"),
        payment_status="current",
        avg_weekly_logins=42.0,
        feature_adoption_rate=86.0,
        engagement_score=88.0,
        onboarding_date=today - timedelta(days=260),
        renewal_date=today + timedelta(days=140),
        owner_id=seeded_users["admin"].id,
    )
    db_session.add(c)
    db_session.flush()
    db_session.add(
        ClientActivity(
            client_id=c.id,
            user_id=seeded_users["admin"].id,
            activity_type="qbr",
            subject="Q3 Executive QBR",
            summary="Strong ROI reviewed with CMO.",
            outcome="Renewing",
            sentiment_hint="positive",
            occurred_at=now - timedelta(days=5),
        )
    )
    db_session.add(
        Feedback(
            client_id=c.id,
            channel="qbr",
            nps_score=9,
            csat_score=5,
            comment="Excellent reporting clarity and very proactive support team!",
            category="value_roi",
            sentiment_label="positive",
            sentiment_score=0.88,
            sentiment_engine="nlp_lexicon",
            key_phrases_json=["proactive", "excellent"],
            submitted_at=now - timedelta(days=10),
        )
    )
    db_session.add(
        ClientRevenue(
            client_id=c.id,
            period_month=today.replace(day=1),
            mrr_amount=Decimal("15000.00"),
            invoice_status="paid",
            days_late=0,
        )
    )
    db_session.add(
        SupportTicket(
            client_id=c.id,
            ticket_number="TKT-UNIT-1",
            subject="API question",
            description="Quick webhook guidance.",
            category="integration",
            priority="low",
            status="resolved",
            sla_breached=False,
            resolution_hours=4.0,
            opened_at=now - timedelta(days=20),
            resolved_at=now - timedelta(days=19),
        )
    )
    db_session.commit()
    db_session.refresh(c)
    return c
