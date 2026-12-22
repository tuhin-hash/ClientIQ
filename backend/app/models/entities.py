from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'manager', 'csm', 'analyst')", name="ck_users_role"),
        Index("ix_users_role", "role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="csm")
    title: Mapped[str] = mapped_column(String(120), nullable=False, default="Client Success Manager")
    avatar_initials: Mapped[str] = mapped_column(String(8), nullable=False, default="CS")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    owned_clients: Mapped[List["Client"]] = relationship(back_populates="owner")
    activities: Mapped[List["ClientActivity"]] = relationship(back_populates="user")
    assigned_tasks: Mapped[List["Task"]] = relationship(back_populates="assigned_to", foreign_keys="Task.assigned_to_id")
    created_tasks: Mapped[List["Task"]] = relationship(back_populates="created_by", foreign_keys="Task.created_by_id")


class Client(Base):
    __tablename__ = "clients"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'onboarding', 'at_risk', 'churned', 'paused')", name="ck_clients_status"),
        CheckConstraint("segment IN ('Enterprise', 'Mid-Market', 'Growth', 'SMB')", name="ck_clients_segment"),
        CheckConstraint(
            "payment_status IN ('current', 'delayed_15', 'delayed_30', 'overdue_60')",
            name="ck_clients_payment_status",
        ),
        CheckConstraint("feature_adoption_rate >= 0 AND feature_adoption_rate <= 100", name="ck_clients_adoption_range"),
        CheckConstraint("engagement_score >= 0 AND engagement_score <= 100", name="ck_clients_engagement_range"),
        Index("ix_clients_status_industry", "status", "industry"),
        Index("ix_clients_segment", "segment"),
        Index("ix_clients_renewal_date", "renewal_date"),
        Index("ix_clients_owner_id", "owner_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    industry: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    segment: Mapped[str] = mapped_column(String(32), nullable=False, default="Mid-Market")
    ml_cluster_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ml_cluster_label: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    country: Mapped[str] = mapped_column(String(80), nullable=False, default="India")
    employee_count: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    annual_contract_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    monthly_recurring_revenue: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    payment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="current")
    avg_weekly_logins: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    feature_adoption_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    engagement_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    onboarding_date: Mapped[date] = mapped_column(Date, nullable=False)
    renewal_date: Mapped[date] = mapped_column(Date, nullable=False)
    churn_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    owner_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    owner: Mapped[Optional["User"]] = relationship(back_populates="owned_clients")
    contacts: Mapped[List["ClientContact"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    health_scores: Mapped[List["ClientHealthScore"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    activities: Mapped[List["ClientActivity"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    tickets: Mapped[List["SupportTicket"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    feedback_entries: Mapped[List["Feedback"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    tasks: Mapped[List["Task"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    contracts: Mapped[List["Contract"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    revenue_records: Mapped[List["ClientRevenue"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    churn_predictions: Mapped[List["ChurnPrediction"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    ai_recommendations: Mapped[List["AIRecommendation"]] = relationship(back_populates="client", cascade="all, delete-orphan")


class ClientContact(Base):
    __tablename__ = "client_contacts"
    __table_args__ = (Index("ix_client_contacts_client_id", "client_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    job_title: Mapped[str] = mapped_column(String(120), nullable=False, default="Stakeholder")
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_champion: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    client: Mapped["Client"] = relationship(back_populates="contacts")


class ClientHealthScore(Base):
    __tablename__ = "client_health_scores"
    __table_args__ = (
        CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="ck_health_overall_range"),
        CheckConstraint("category IN ('Healthy', 'Needs Attention', 'At Risk')", name="ck_health_category"),
        Index("ix_health_client_current", "client_id", "is_current"),
        Index("ix_health_score_date", "score_date"),
        Index("ix_health_category", "category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    engagement_factor: Mapped[float] = mapped_column(Float, nullable=False)
    activity_factor: Mapped[float] = mapped_column(Float, nullable=False)
    support_factor: Mapped[float] = mapped_column(Float, nullable=False)
    satisfaction_factor: Mapped[float] = mapped_column(Float, nullable=False)
    payment_factor: Mapped[float] = mapped_column(Float, nullable=False)
    renewal_factor: Mapped[float] = mapped_column(Float, nullable=False)
    interaction_factor: Mapped[float] = mapped_column(Float, nullable=False)
    factor_weights_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    contributing_factors_json: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    risk_indicators_json: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    recommended_actions_json: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    score_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    client: Mapped["Client"] = relationship(back_populates="health_scores")


class ClientActivity(Base):
    __tablename__ = "client_activities"
    __table_args__ = (
        CheckConstraint(
            "activity_type IN ('call', 'email', 'meeting', 'feedback', 'note', 'qbr', 'escalation')",
            name="ck_activity_type",
        ),
        Index("ix_activities_client_occurred", "client_id", "occurred_at"),
        Index("ix_activities_type", "activity_type"),
        Index("ix_activities_user_id", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    activity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    subject: Mapped[str] = mapped_column(String(240), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    sentiment_hint: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    client: Mapped["Client"] = relationship(back_populates="activities")
    user: Mapped[Optional["User"]] = relationship(back_populates="activities")


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    __table_args__ = (
        CheckConstraint("priority IN ('low', 'medium', 'high', 'critical')", name="ck_ticket_priority"),
        CheckConstraint("status IN ('open', 'in_progress', 'resolved', 'closed')", name="ck_ticket_status"),
        CheckConstraint(
            "category IN ('technical', 'billing', 'onboarding', 'feature_request', 'integration', 'performance')",
            name="ck_ticket_category",
        ),
        Index("ix_tickets_client_status", "client_id", "status"),
        Index("ix_tickets_opened_at", "opened_at"),
        Index("ix_tickets_priority", "priority"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    assigned_to_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    ticket_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="technical")
    priority: Mapped[str] = mapped_column(String(24), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open")
    sla_breached: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    resolution_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    client: Mapped["Client"] = relationship(back_populates="tickets")
    assigned_to: Mapped[Optional["User"]] = relationship()


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("nps_score IS NULL OR (nps_score >= 0 AND nps_score <= 10)", name="ck_feedback_nps_range"),
        CheckConstraint("csat_score >= 1 AND csat_score <= 5", name="ck_feedback_csat_range"),
        CheckConstraint("sentiment_label IN ('positive', 'neutral', 'negative')", name="ck_feedback_sentiment"),
        CheckConstraint("sentiment_score >= -1 AND sentiment_score <= 1", name="ck_feedback_sentiment_score"),
        Index("ix_feedback_client_submitted", "client_id", "submitted_at"),
        Index("ix_feedback_sentiment", "sentiment_label"),
        Index("ix_feedback_category", "category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    contact_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("client_contacts.id", ondelete="SET NULL"), nullable=True
    )
    channel: Mapped[str] = mapped_column(String(40), nullable=False, default="survey")
    nps_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    csat_score: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False, default="general")
    sentiment_label: Mapped[str] = mapped_column(String(24), nullable=False, default="neutral")
    sentiment_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sentiment_engine: Mapped[str] = mapped_column(String(32), nullable=False, default="nlp_lexicon")
    key_phrases_json: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    client: Mapped["Client"] = relationship(back_populates="feedback_entries")
    contact: Mapped[Optional["ClientContact"]] = relationship()


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("priority IN ('low', 'medium', 'high', 'urgent')", name="ck_task_priority"),
        CheckConstraint("status IN ('pending', 'in_progress', 'completed', 'cancelled')", name="ck_task_status"),
        Index("ix_tasks_status_due", "status", "due_date"),
        Index("ix_tasks_client_id", "client_id"),
        Index("ix_tasks_assigned_to", "assigned_to_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    assigned_to_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_activity_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("client_activities.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    task_type: Mapped[str] = mapped_column(String(40), nullable=False, default="follow_up")
    priority: Mapped[str] = mapped_column(String(24), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    reminder_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    client: Mapped["Client"] = relationship(back_populates="tasks")
    assigned_to: Mapped[Optional["User"]] = relationship(back_populates="assigned_tasks", foreign_keys=[assigned_to_id])
    created_by: Mapped[Optional["User"]] = relationship(back_populates="created_tasks", foreign_keys=[created_by_id])
    source_activity: Mapped[Optional["ClientActivity"]] = relationship()


class Contract(Base):
    __tablename__ = "contracts"
    __table_args__ = (
        CheckConstraint("billing_cycle IN ('monthly', 'quarterly', 'annual')", name="ck_contract_billing_cycle"),
        CheckConstraint("status IN ('active', 'pending_renewal', 'expired', 'terminated')", name="ck_contract_status"),
        Index("ix_contracts_client_id", "client_id"),
        Index("ix_contracts_renewal_date", "renewal_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    contract_number: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    plan_tier: Mapped[str] = mapped_column(String(64), nullable=False, default="Professional")
    billing_cycle: Mapped[str] = mapped_column(String(24), nullable=False, default="annual")
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    renewal_date: Mapped[date] = mapped_column(Date, nullable=False)
    contract_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    auto_renew: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    payment_terms_days: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    client: Mapped["Client"] = relationship(back_populates="contracts")
    revenue_records: Mapped[List["ClientRevenue"]] = relationship(back_populates="contract")


class ClientRevenue(Base):
    __tablename__ = "client_revenue"
    __table_args__ = (
        UniqueConstraint("client_id", "period_month", name="uq_client_revenue_month"),
        CheckConstraint("invoice_status IN ('paid', 'pending', 'overdue')", name="ck_revenue_invoice_status"),
        Index("ix_revenue_period_month", "period_month"),
        Index("ix_revenue_invoice_status", "invoice_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    contract_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("contracts.id", ondelete="SET NULL"), nullable=True)
    period_month: Mapped[date] = mapped_column(Date, nullable=False)
    mrr_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    expansion_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    contraction_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    invoice_status: Mapped[str] = mapped_column(String(24), nullable=False, default="paid")
    days_late: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    client: Mapped["Client"] = relationship(back_populates="revenue_records")
    contract: Mapped[Optional["Contract"]] = relationship(back_populates="revenue_records")


class ChurnPrediction(Base):
    __tablename__ = "churn_predictions"
    __table_args__ = (
        CheckConstraint("churn_probability >= 0 AND churn_probability <= 1", name="ck_churn_prob_range"),
        CheckConstraint("risk_tier IN ('High', 'Medium', 'Low')", name="ck_churn_risk_tier"),
        Index("ix_churn_client_current", "client_id", "is_current"),
        Index("ix_churn_risk_tier", "risk_tier"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    churn_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(24), nullable=False)
    predicted_churn: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    top_factors_json: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    feature_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    evaluation_metrics_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    client: Mapped["Client"] = relationship(back_populates="churn_predictions")


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"
    __table_args__ = (
        CheckConstraint("engine_used IN ('ollama', 'deterministic_fallback')", name="ck_ai_engine"),
        Index("ix_ai_rec_client_created", "client_id", "created_at"),
        Index("ix_ai_rec_action_type", "action_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=True)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action_type: Mapped[str] = mapped_column(String(48), nullable=False)
    prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    response_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    verified_facts_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    suggestions_json: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    engine_used: Mapped[str] = mapped_column(String(40), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    client: Mapped[Optional["Client"]] = relationship(back_populates="ai_recommendations")
    user: Mapped[Optional["User"]] = relationship()


class ReportHistory(Base):
    __tablename__ = "report_history"
    __table_args__ = (
        CheckConstraint("format IN ('csv', 'pdf', 'json')", name="ck_report_format"),
        Index("ix_report_history_created", "created_at"),
        Index("ix_report_history_type", "report_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    generated_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    report_type: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    format: Mapped[str] = mapped_column(String(16), nullable=False)
    date_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    date_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    filters_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    generated_by: Mapped[Optional["User"]] = relationship()
