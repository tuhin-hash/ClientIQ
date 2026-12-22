import math
import uuid
from datetime import date, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.entities import (
    ChurnPrediction,
    Client,
    ClientActivity,
    ClientContact,
    ClientHealthScore,
    ClientRevenue,
    Contract,
    Feedback,
    SupportTicket,
    Task,
    User,
)
from app.schemas.schemas import (
    ActivityOut,
    ChurnPredictionOut,
    ClientCreate,
    ClientDetailResponse,
    ClientListItem,
    ClientListResponse,
    ClientUpdate,
    ContactCreate,
    ContactOut,
    ContractOut,
    FeedbackOut,
    HealthScoreOut,
    RevenueOut,
    TaskOut,
    TicketOut,
)
from app.services.churn_ml import score_single_client_if_model_exists
from app.services.health_scoring import recalculate_client_health

router = APIRouter(prefix="/clients", tags=["Clients"])


def _build_client_list_item(
    client: Client,
    health: Optional[ClientHealthScore],
    churn: Optional[ChurnPrediction],
    open_tickets: int,
    avg_csat: Optional[float],
    last_act_at,
    owner_name: Optional[str],
) -> ClientListItem:
    return ClientListItem(
        id=client.id,
        code=client.code,
        company_name=client.company_name,
        industry=client.industry,
        segment=client.segment,
        ml_cluster_id=client.ml_cluster_id,
        ml_cluster_label=client.ml_cluster_label,
        status=client.status,
        country=client.country,
        annual_contract_value=client.annual_contract_value,
        monthly_recurring_revenue=client.monthly_recurring_revenue,
        payment_status=client.payment_status,
        onboarding_date=client.onboarding_date,
        renewal_date=client.renewal_date,
        owner_id=client.owner_id,
        owner_name=owner_name,
        health_score=round(health.overall_score, 1) if health else None,
        health_category=health.category if health else None,
        churn_probability=round(churn.churn_probability * 100.0, 1) if churn else None,
        churn_risk_tier=churn.risk_tier if churn else None,
        open_tickets=open_tickets,
        avg_csat=round(avg_csat, 2) if avg_csat is not None else None,
        last_activity_at=last_act_at,
    )


@router.get("/meta/filters")
def client_filter_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    industries = [r[0] for r in db.query(Client.industry).distinct().order_by(Client.industry.asc()).all()]
    segments = [r[0] for r in db.query(Client.segment).distinct().order_by(Client.segment.asc()).all()]
    statuses = [r[0] for r in db.query(Client.status).distinct().order_by(Client.status.asc()).all()]
    owners = [{"id": u.id, "full_name": u.full_name} for u in db.query(User).order_by(User.full_name.asc()).all()]
    return {
        "industries": industries,
        "segments": segments,
        "statuses": statuses,
        "health_categories": ["Healthy", "Needs Attention", "At Risk"],
        "risk_tiers": ["High", "Medium", "Low"],
        "owners": owners,
    }


@router.get("", response_model=ClientListResponse)
def list_clients(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    industry: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    health_category: Optional[str] = Query(default=None),
    risk_tier: Optional[str] = Query(default=None),
    sort_by: str = Query(default="company_name"),
    sort_dir: str = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    clients = db.query(Client).all()
    users_map = {u.id: u.full_name for u in db.query(User).all()}
    health_map = {
        h.client_id: h
        for h in db.query(ClientHealthScore).filter(ClientHealthScore.is_current.is_(True)).all()
    }
    churn_map = {
        cp.client_id: cp
        for cp in db.query(ChurnPrediction).filter(ChurnPrediction.is_current.is_(True)).all()
    }
    open_ticket_counts: Dict[int, int] = dict(
        db.query(SupportTicket.client_id, func.count(SupportTicket.id))
        .filter(SupportTicket.status.in_(["open", "in_progress"]))
        .group_by(SupportTicket.client_id)
        .all()
    )
    csat_avgs: Dict[int, float] = dict(
        db.query(Feedback.client_id, func.avg(Feedback.csat_score))
        .group_by(Feedback.client_id)
        .all()
    )
    last_acts: Dict[int, object] = dict(
        db.query(ClientActivity.client_id, func.max(ClientActivity.occurred_at))
        .group_by(ClientActivity.client_id)
        .all()
    )

    items: List[ClientListItem] = []
    q = (search or "").strip().lower()
    for c in clients:
        hs = health_map.get(c.id)
        cp = churn_map.get(c.id)
        if status_filter and c.status != status_filter:
            continue
        if industry and c.industry.lower() != industry.lower():
            continue
        if segment and c.segment.lower() != segment.lower():
            continue
        if health_category and (not hs or hs.category != health_category):
            continue
        if risk_tier and (not cp or cp.risk_tier != risk_tier):
            continue
        if q:
            haystack = f"{c.company_name} {c.code} {c.industry} {c.segment} {c.country} {users_map.get(c.owner_id, '')}".lower()
            if q not in haystack:
                continue
        items.append(
            _build_client_list_item(
                c,
                hs,
                cp,
                open_ticket_counts.get(c.id, 0),
                csat_avgs.get(c.id),
                last_acts.get(c.id),
                users_map.get(c.owner_id),
            )
        )

    reverse = sort_dir.lower() == "desc"
    sort_keys = {
        "company_name": lambda x: x.company_name.lower(),
        "mrr": lambda x: float(x.monthly_recurring_revenue),
        "acv": lambda x: float(x.annual_contract_value),
        "health_score": lambda x: x.health_score if x.health_score is not None else -1,
        "churn_probability": lambda x: x.churn_probability if x.churn_probability is not None else -1,
        "renewal_date": lambda x: x.renewal_date,
    }
    items.sort(key=sort_keys.get(sort_by, sort_keys["company_name"]), reverse=reverse)

    total = len(items)
    total_pages = max(1, math.ceil(total / page_size))
    start = (page - 1) * page_size
    page_items = items[start: start + page_size]

    return ClientListResponse(
        items=page_items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=ClientListItem, status_code=status.HTTP_201_CREATED)
def create_client(
    payload: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    code = f"CLQ-{uuid.uuid4().hex[:6].upper()}"
    acv = payload.annual_contract_value if payload.annual_contract_value > 0 else payload.monthly_recurring_revenue * 12
    mrr = payload.monthly_recurring_revenue if payload.monthly_recurring_revenue > 0 else (acv / 12)

    client = Client(
        code=code,
        company_name=payload.company_name.strip(),
        industry=payload.industry.strip(),
        segment=payload.segment,
        status=payload.status,
        website=payload.website,
        country=payload.country,
        employee_count=payload.employee_count,
        annual_contract_value=acv,
        monthly_recurring_revenue=mrr,
        payment_status=payload.payment_status,
        avg_weekly_logins=payload.avg_weekly_logins,
        feature_adoption_rate=payload.feature_adoption_rate,
        engagement_score=payload.engagement_score,
        onboarding_date=payload.onboarding_date,
        renewal_date=payload.renewal_date,
        owner_id=payload.owner_id or current_user.id,
        notes=payload.notes,
        churn_date=date.today() if payload.status == "churned" else None,
    )
    db.add(client)
    db.flush()

    if payload.primary_contact_name and payload.primary_contact_email:
        contact = ClientContact(
            client_id=client.id,
            full_name=payload.primary_contact_name.strip(),
            email=payload.primary_contact_email.lower(),
            phone=payload.primary_contact_phone,
            job_title=payload.primary_contact_title or "Primary Stakeholder",
            is_primary=True,
            is_champion=True,
        )
        db.add(contact)

    contract = Contract(
        client_id=client.id,
        contract_number=f"CNT-{uuid.uuid4().hex[:8].upper()}",
        plan_tier=payload.plan_tier,
        billing_cycle=payload.billing_cycle,
        start_date=payload.onboarding_date,
        end_date=payload.renewal_date,
        renewal_date=payload.renewal_date,
        contract_value=acv,
        auto_renew=(payload.status != "at_risk"),
        status="active" if payload.status != "churned" else "terminated",
        payment_terms_days=30,
    )
    db.add(contract)
    db.flush()

    # Record current month MRR entry
    period_m = date.today().replace(day=1)
    rev = ClientRevenue(
        client_id=client.id,
        contract_id=contract.id,
        period_month=period_m,
        mrr_amount=mrr,
        invoice_status="paid" if payload.payment_status == "current" else "overdue",
        days_late=0 if payload.payment_status == "current" else 20,
    )
    db.add(rev)
    db.commit()
    db.refresh(client)

    hs = recalculate_client_health(db, client.id)
    cp = score_single_client_if_model_exists(db, client.id)
    owner_name = client.owner.full_name if client.owner else None
    return _build_client_list_item(client, hs, cp, 0, None, None, owner_name)


@router.get("/{client_id}", response_model=ClientDetailResponse)
def get_client_detail(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")

    contacts = db.query(ClientContact).filter(ClientContact.client_id == client_id).order_by(desc(ClientContact.is_primary)).all()
    contracts = db.query(Contract).filter(Contract.client_id == client_id).order_by(desc(Contract.start_date)).all()
    health_hist = (
        db.query(ClientHealthScore)
        .filter(ClientHealthScore.client_id == client_id)
        .order_by(desc(ClientHealthScore.score_date), desc(ClientHealthScore.id))
        .limit(12)
        .all()
    )
    current_health = next((h for h in health_hist if h.is_current), health_hist[0] if health_hist else None)
    current_churn = (
        db.query(ChurnPrediction)
        .filter(ChurnPrediction.client_id == client_id, ChurnPrediction.is_current.is_(True))
        .first()
    )
    users_map = {u.id: u.full_name for u in db.query(User).all()}
    acts = (
        db.query(ClientActivity)
        .filter(ClientActivity.client_id == client_id)
        .order_by(desc(ClientActivity.occurred_at))
        .limit(30)
        .all()
    )
    tickets = (
        db.query(SupportTicket)
        .filter(SupportTicket.client_id == client_id)
        .order_by(desc(SupportTicket.opened_at))
        .limit(20)
        .all()
    )
    feedbacks = (
        db.query(Feedback)
        .filter(Feedback.client_id == client_id)
        .order_by(desc(Feedback.submitted_at))
        .limit(20)
        .all()
    )
    tasks = (
        db.query(Task)
        .filter(Task.client_id == client_id)
        .order_by(Task.due_date.asc())
        .limit(20)
        .all()
    )
    revs = (
        db.query(ClientRevenue)
        .filter(ClientRevenue.client_id == client_id)
        .order_by(desc(ClientRevenue.period_month))
        .limit(12)
        .all()
    )

    open_tickets_cnt = sum(1 for t in tickets if t.status in ("open", "in_progress"))
    avg_csat = (sum(f.csat_score for f in feedbacks) / len(feedbacks)) if feedbacks else None
    last_act_at = acts[0].occurred_at if acts else None
    today = date.today()

    return ClientDetailResponse(
        client=_build_client_list_item(
            client,
            current_health,
            current_churn,
            open_tickets_cnt,
            avg_csat,
            last_act_at,
            users_map.get(client.owner_id),
        ),
        website=client.website,
        employee_count=client.employee_count,
        avg_weekly_logins=client.avg_weekly_logins,
        feature_adoption_rate=client.feature_adoption_rate,
        engagement_score=client.engagement_score,
        churn_date=client.churn_date,
        notes=client.notes,
        contacts=[ContactOut.model_validate(ct) for ct in contacts],
        contracts=[ContractOut.model_validate(co) for co in contracts],
        current_health=HealthScoreOut.model_validate(current_health) if current_health else None,
        health_history=[HealthScoreOut.model_validate(h) for h in reversed(health_hist)],
        current_churn=ChurnPredictionOut.model_validate(current_churn) if current_churn else None,
        recent_activities=[
            ActivityOut(
                **ActivityOut.model_validate(a).model_dump(exclude={"client_name", "user_name"}),
                client_name=client.company_name,
                user_name=users_map.get(a.user_id),
            )
            for a in acts
        ],
        open_and_recent_tickets=[
            TicketOut(
                **TicketOut.model_validate(t).model_dump(exclude={"client_name"}),
                client_name=client.company_name,
            )
            for t in tickets
        ],
        feedback_entries=[
            FeedbackOut(
                **FeedbackOut.model_validate(f).model_dump(exclude={"client_name"}),
                client_name=client.company_name,
            )
            for f in feedbacks
        ],
        tasks=[
            TaskOut(
                **TaskOut.model_validate(tk).model_dump(exclude={"client_name", "assigned_to_name", "is_overdue"}),
                client_name=client.company_name,
                assigned_to_name=users_map.get(tk.assigned_to_id),
                is_overdue=(tk.status in ("pending", "in_progress") and tk.due_date < today),
            )
            for tk in tasks
        ],
        revenue_history=[RevenueOut.model_validate(r) for r in reversed(revs)],
    )


@router.put("/{client_id}", response_model=ClientListItem)
def update_client(
    client_id: int,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(client, field, val)
    if "status" in update_data:
        if update_data["status"] == "churned" and client.churn_date is None:
            client.churn_date = date.today()
        elif update_data["status"] != "churned":
            client.churn_date = None

    db.commit()
    db.refresh(client)

    hs = recalculate_client_health(db, client.id)
    cp = score_single_client_if_model_exists(db, client.id)
    open_tickets_cnt = db.query(func.count(SupportTicket.id)).filter(
        SupportTicket.client_id == client_id,
        SupportTicket.status.in_(["open", "in_progress"]),
    ).scalar() or 0
    avg_csat = db.query(func.avg(Feedback.csat_score)).filter(Feedback.client_id == client_id).scalar()
    last_act = db.query(func.max(ClientActivity.occurred_at)).filter(ClientActivity.client_id == client_id).scalar()
    owner_name = client.owner.full_name if client.owner else None
    return _build_client_list_item(client, hs, cp, open_tickets_cnt, avg_csat, last_act, owner_name)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")
    db.delete(client)
    db.commit()
    return None


@router.post("/{client_id}/contacts", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
def add_contact(
    client_id: int,
    payload: ContactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")
    contact = ClientContact(client_id=client_id, **payload.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return ContactOut.model_validate(contact)


@router.delete("/{client_id}/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    client_id: int,
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    contact = db.query(ClientContact).filter(
        ClientContact.id == contact_id, ClientContact.client_id == client_id
    ).first()
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found.")
    db.delete(contact)
    db.commit()
    return None
