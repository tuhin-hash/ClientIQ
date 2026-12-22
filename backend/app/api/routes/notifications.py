from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import (
    ChurnPrediction,
    Client,
    Feedback,
    SupportTicket,
    Task,
    User,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def get_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    items = []

    # 1. Overdue tasks
    overdue_tasks = (
        db.query(Task, Client)
        .join(Client, Client.id == Task.client_id)
        .filter(Task.status.in_(["pending", "in_progress"]), Task.due_date < today)
        .order_by(Task.due_date.asc())
        .limit(5)
        .all()
    )
    for tk, cl in overdue_tasks:
        items.append({
            "id": f"task-{tk.id}",
            "severity": "warning",
            "category": "Overdue Task",
            "title": tk.title,
            "subtitle": f"{cl.company_name} · Due {tk.due_date.isoformat()}",
            "link": "/tasks",
        })

    # 2. High churn risk approaching renewal
    high_risk = (
        db.query(ChurnPrediction, Client)
        .join(Client, Client.id == ChurnPrediction.client_id)
        .filter(
            ChurnPrediction.is_current.is_(True),
            ChurnPrediction.risk_tier == "High",
            Client.status != "churned",
            Client.renewal_date <= today + timedelta(days=75),
        )
        .order_by(desc(ChurnPrediction.churn_probability))
        .limit(4)
        .all()
    )
    for cp, cl in high_risk:
        items.append({
            "id": f"churn-{cl.id}",
            "severity": "critical",
            "category": "Churn Alert",
            "title": f"{cl.company_name} ({cp.churn_probability*100:.0f}% risk)",
            "subtitle": f"Renewal {cl.renewal_date.isoformat()} · ${float(cl.monthly_recurring_revenue):,.0f} MRR",
            "link": f"/clients/{cl.id}",
        })

    # 3. Open SLA breaches / critical tickets
    crit_tickets = (
        db.query(SupportTicket, Client)
        .join(Client, Client.id == SupportTicket.client_id)
        .filter(SupportTicket.status.in_(["open", "in_progress"]), SupportTicket.priority.in_(["critical", "high"]))
        .order_by(desc(SupportTicket.opened_at))
        .limit(3)
        .all()
    )
    for t, cl in crit_tickets:
        items.append({
            "id": f"ticket-{t.id}",
            "severity": "critical" if t.sla_breached or t.priority == "critical" else "warning",
            "category": "SLA / Support",
            "title": f"{t.ticket_number}: {t.subject[:56]}",
            "subtitle": f"{cl.company_name} · {t.priority.upper()}",
            "link": f"/clients/{cl.id}",
        })

    # 4. Recent negative feedback
    neg_fb = (
        db.query(Feedback, Client)
        .join(Client, Client.id == Feedback.client_id)
        .filter(Feedback.sentiment_label == "negative")
        .order_by(desc(Feedback.submitted_at))
        .limit(3)
        .all()
    )
    for fb, cl in neg_fb:
        items.append({
            "id": f"fb-{fb.id}",
            "severity": "info",
            "category": "Negative Feedback",
            "title": f"{cl.company_name} — CSAT {fb.csat_score}/5",
            "subtitle": fb.comment[:68] + ("..." if len(fb.comment) > 68 else ""),
            "link": "/feedback",
        })

    return {"count": len(items), "items": items}
