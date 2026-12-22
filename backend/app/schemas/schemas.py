from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Auth & Users ----------
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    title: str = Field(default="Client Success Manager", max_length=120)
    role: Literal["admin", "manager", "csm", "analyst"] = "csm"


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    role: str
    title: str
    avatar_initials: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Contacts ----------
class ContactBase(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=48)
    job_title: str = Field(default="Stakeholder", max_length=120)
    is_primary: bool = False
    is_champion: bool = False


class ContactCreate(ContactBase):
    pass


class ContactOut(ContactBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    created_at: datetime


# ---------- Contracts ----------
class ContractOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    contract_number: str
    plan_tier: str
    billing_cycle: str
    start_date: date
    end_date: date
    renewal_date: date
    contract_value: Decimal
    auto_renew: bool
    status: str
    payment_terms_days: int


class RevenueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    period_month: date
    mrr_amount: Decimal
    expansion_amount: Decimal
    contraction_amount: Decimal
    invoice_status: str
    days_late: int
    paid_at: Optional[datetime] = None


# ---------- Health Scores ----------
class HealthScoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    overall_score: float
    category: str
    engagement_factor: float
    activity_factor: float
    support_factor: float
    satisfaction_factor: float
    payment_factor: float
    renewal_factor: float
    interaction_factor: float
    factor_weights_json: Dict[str, float]
    contributing_factors_json: List[Dict[str, Any]]
    risk_indicators_json: List[str]
    recommended_actions_json: List[str]
    score_date: date
    is_current: bool


# ---------- Churn ----------
class ChurnPredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    model_version: str
    model_name: str
    churn_probability: float
    risk_tier: str
    predicted_churn: bool
    top_factors_json: List[Dict[str, Any]]
    feature_snapshot_json: Dict[str, Any]
    evaluation_metrics_json: Dict[str, Any]
    predicted_at: datetime
    is_current: bool


# ---------- Clients ----------
class ClientBase(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    industry: str = Field(min_length=2, max_length=100)
    segment: Literal["Enterprise", "Mid-Market", "Growth", "SMB"] = "Mid-Market"
    status: Literal["active", "onboarding", "at_risk", "churned", "paused"] = "active"
    website: Optional[str] = Field(default=None, max_length=255)
    country: str = Field(default="India", max_length=80)
    employee_count: int = Field(default=100, ge=1, le=500000)
    annual_contract_value: Decimal = Field(default=Decimal("0.00"), ge=0)
    monthly_recurring_revenue: Decimal = Field(default=Decimal("0.00"), ge=0)
    payment_status: Literal["current", "delayed_15", "delayed_30", "overdue_60"] = "current"
    avg_weekly_logins: float = Field(default=12.0, ge=0)
    feature_adoption_rate: float = Field(default=65.0, ge=0, le=100)
    engagement_score: float = Field(default=70.0, ge=0, le=100)
    onboarding_date: date
    renewal_date: date
    owner_id: Optional[int] = None
    notes: Optional[str] = None


class ClientCreate(ClientBase):
    primary_contact_name: Optional[str] = Field(default=None, max_length=160)
    primary_contact_email: Optional[EmailStr] = None
    primary_contact_phone: Optional[str] = Field(default=None, max_length=48)
    primary_contact_title: Optional[str] = Field(default="VP Marketing", max_length=120)
    plan_tier: str = Field(default="Growth", max_length=64)
    billing_cycle: Literal["monthly", "quarterly", "annual"] = "annual"


class ClientUpdate(BaseModel):
    company_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    industry: Optional[str] = Field(default=None, min_length=2, max_length=100)
    segment: Optional[Literal["Enterprise", "Mid-Market", "Growth", "SMB"]] = None
    status: Optional[Literal["active", "onboarding", "at_risk", "churned", "paused"]] = None
    website: Optional[str] = Field(default=None, max_length=255)
    country: Optional[str] = Field(default=None, max_length=80)
    employee_count: Optional[int] = Field(default=None, ge=1, le=500000)
    annual_contract_value: Optional[Decimal] = Field(default=None, ge=0)
    monthly_recurring_revenue: Optional[Decimal] = Field(default=None, ge=0)
    payment_status: Optional[Literal["current", "delayed_15", "delayed_30", "overdue_60"]] = None
    avg_weekly_logins: Optional[float] = Field(default=None, ge=0)
    feature_adoption_rate: Optional[float] = Field(default=None, ge=0, le=100)
    engagement_score: Optional[float] = Field(default=None, ge=0, le=100)
    onboarding_date: Optional[date] = None
    renewal_date: Optional[date] = None
    owner_id: Optional[int] = None
    notes: Optional[str] = None


class ClientListItem(BaseModel):
    id: int
    code: str
    company_name: str
    industry: str
    segment: str
    ml_cluster_id: Optional[int] = None
    ml_cluster_label: Optional[str] = None
    status: str
    country: str
    annual_contract_value: Decimal
    monthly_recurring_revenue: Decimal
    payment_status: str
    onboarding_date: date
    renewal_date: date
    owner_id: Optional[int] = None
    owner_name: Optional[str] = None
    health_score: Optional[float] = None
    health_category: Optional[str] = None
    churn_probability: Optional[float] = None
    churn_risk_tier: Optional[str] = None
    open_tickets: int = 0
    avg_csat: Optional[float] = None
    last_activity_at: Optional[datetime] = None


class ClientListResponse(BaseModel):
    items: List[ClientListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------- Activities ----------
class ActivityCreate(BaseModel):
    client_id: int
    activity_type: Literal["call", "email", "meeting", "feedback", "note", "qbr", "escalation"]
    subject: str = Field(min_length=2, max_length=240)
    summary: str = Field(min_length=2, max_length=4000)
    outcome: Optional[str] = Field(default=None, max_length=120)
    sentiment_hint: Optional[Literal["positive", "neutral", "negative"]] = None
    duration_minutes: Optional[int] = Field(default=None, ge=0, le=600)
    scheduled_at: Optional[datetime] = None
    occurred_at: Optional[datetime] = None
    user_id: Optional[int] = None
    create_follow_up_task: bool = False
    follow_up_title: Optional[str] = Field(default=None, max_length=220)
    follow_up_due_date: Optional[date] = None
    follow_up_priority: Literal["low", "medium", "high", "urgent"] = "medium"


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    client_name: Optional[str] = None
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    activity_type: str
    subject: str
    summary: str
    outcome: Optional[str] = None
    sentiment_hint: Optional[str] = None
    duration_minutes: Optional[int] = None
    scheduled_at: Optional[datetime] = None
    occurred_at: datetime
    created_at: datetime


# ---------- Support Tickets ----------
class TicketCreate(BaseModel):
    client_id: int
    subject: str = Field(min_length=3, max_length=240)
    description: str = Field(min_length=3, max_length=4000)
    category: Literal["technical", "billing", "onboarding", "feature_request", "integration", "performance"] = "technical"
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    assigned_to_id: Optional[int] = None


class TicketUpdate(BaseModel):
    status: Optional[Literal["open", "in_progress", "resolved", "closed"]] = None
    priority: Optional[Literal["low", "medium", "high", "critical"]] = None
    sla_breached: Optional[bool] = None
    assigned_to_id: Optional[int] = None


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    client_name: Optional[str] = None
    assigned_to_id: Optional[int] = None
    ticket_number: str
    subject: str
    description: str
    category: str
    priority: str
    status: str
    sla_breached: bool
    resolution_hours: Optional[float] = None
    opened_at: datetime
    resolved_at: Optional[datetime] = None


# ---------- Feedback ----------
class FeedbackCreate(BaseModel):
    client_id: int
    contact_id: Optional[int] = None
    channel: Literal["survey", "email", "qbr", "support_followup", "in_app"] = "survey"
    nps_score: Optional[int] = Field(default=None, ge=0, le=10)
    csat_score: int = Field(ge=1, le=5)
    comment: str = Field(min_length=3, max_length=3000)
    submitted_at: Optional[datetime] = None


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    client_name: Optional[str] = None
    contact_id: Optional[int] = None
    channel: str
    nps_score: Optional[int] = None
    csat_score: int
    comment: str
    category: str
    sentiment_label: str
    sentiment_score: float
    sentiment_engine: str
    key_phrases_json: List[str]
    submitted_at: datetime


# ---------- Tasks ----------
class TaskCreate(BaseModel):
    client_id: int
    assigned_to_id: Optional[int] = None
    source_activity_id: Optional[int] = None
    title: str = Field(min_length=2, max_length=220)
    description: Optional[str] = Field(default=None, max_length=2000)
    task_type: Literal["follow_up", "renewal", "qbr_prep", "escalation", "onboarding", "check_in"] = "follow_up"
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    due_date: date
    reminder_at: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=220)
    description: Optional[str] = None
    task_type: Optional[Literal["follow_up", "renewal", "qbr_prep", "escalation", "onboarding", "check_in"]] = None
    priority: Optional[Literal["low", "medium", "high", "urgent"]] = None
    status: Optional[Literal["pending", "in_progress", "completed", "cancelled"]] = None
    due_date: Optional[date] = None
    assigned_to_id: Optional[int] = None
    reminder_at: Optional[datetime] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    client_name: Optional[str] = None
    assigned_to_id: Optional[int] = None
    assigned_to_name: Optional[str] = None
    title: str
    description: Optional[str] = None
    task_type: str
    priority: str
    status: str
    due_date: date
    is_overdue: bool = False
    reminder_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


# ---------- AI Assistant ----------
class AIRequest(BaseModel):
    client_id: Optional[int] = None
    action_type: Literal[
        "client_summary",
        "health_explanation",
        "churn_warning",
        "retention_strategy",
        "follow_up",
        "interaction_summary",
        "dissatisfied_scan",
        "meeting_brief",
        "custom_qa",
    ] = "client_summary"
    prompt: Optional[str] = Field(default=None, max_length=1500)


class AIResponse(BaseModel):
    id: int
    client_id: Optional[int] = None
    client_name: Optional[str] = None
    action_type: str
    prompt: Optional[str] = None
    response_markdown: str
    verified_facts: Dict[str, Any]
    suggestions: List[str]
    engine_used: str
    model_name: str
    is_ai_generated: bool
    created_at: datetime


# ---------- Reports ----------
class ReportGenerateRequest(BaseModel):
    report_type: Literal[
        "client_health",
        "churn_risk",
        "retention",
        "satisfaction",
        "revenue",
        "account_activity",
    ]
    format: Literal["csv", "pdf", "json"] = "csv"
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    segment: Optional[str] = None


class ReportHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    generated_by_id: Optional[int] = None
    generated_by_name: Optional[str] = None
    report_type: str
    title: str
    format: str
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    filters_json: Dict[str, Any]
    row_count: int
    file_size_bytes: int
    status: str
    created_at: datetime


# ---------- Client Detail ----------
class ClientDetailResponse(BaseModel):
    client: ClientListItem
    website: Optional[str] = None
    employee_count: int
    avg_weekly_logins: float
    feature_adoption_rate: float
    engagement_score: float
    churn_date: Optional[date] = None
    notes: Optional[str] = None
    contacts: List[ContactOut]
    contracts: List[ContractOut]
    current_health: Optional[HealthScoreOut] = None
    health_history: List[HealthScoreOut]
    current_churn: Optional[ChurnPredictionOut] = None
    recent_activities: List[ActivityOut]
    open_and_recent_tickets: List[TicketOut]
    feedback_entries: List[FeedbackOut]
    tasks: List[TaskOut]
    revenue_history: List[RevenueOut]
