from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.entities import Client, ClientActivity, Task, User
from app.schemas.schemas import ActivityCreate, ActivityOut
from app.services.health_scoring import recalculate_client_health

router = APIRouter(prefix="/activities", tags=["Activities"])


@router.get("", response_model=List[ActivityOut])
def list_activities(
    client_id: Optional[int] = Query(default=None),
    activity_type: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(ClientActivity, Client)
        .join(Client, Client.id == ClientActivity.client_id)
        .order_by(desc(ClientActivity.occurred_at))
    )
    if client_id:
        q = q.filter(ClientActivity.client_id == client_id)
    if activity_type:
        q = q.filter(ClientActivity.activity_type == activity_type)
    rows = q.limit(limit).all()

    users_map = {u.id: u.full_name for u in db.query(User).all()}
    s = (search or "").strip().lower()
    out = []
    for a, c in rows:
        if s and s not in f"{a.subject} {a.summary} {c.company_name}".lower():
            continue
        out.append(
            ActivityOut(
                id=a.id,
                client_id=a.client_id,
                client_name=c.company_name,
                user_id=a.user_id,
                user_name=users_map.get(a.user_id),
                activity_type=a.activity_type,
                subject=a.subject,
                summary=a.summary,
                outcome=a.outcome,
                sentiment_hint=a.sentiment_hint,
                duration_minutes=a.duration_minutes,
                scheduled_at=a.scheduled_at,
                occurred_at=a.occurred_at,
                created_at=a.created_at,
            )
        )
    return out


@router.post("", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    client = db.query(Client).filter(Client.id == payload.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    occurred = payload.occurred_at or payload.scheduled_at or datetime.now(timezone.utc)
    act = ClientActivity(
        client_id=payload.client_id,
        user_id=payload.user_id or current_user.id,
        activity_type=payload.activity_type,
        subject=payload.subject.strip(),
        summary=payload.summary.strip(),
        outcome=payload.outcome,
        sentiment_hint=payload.sentiment_hint,
        duration_minutes=payload.duration_minutes,
        scheduled_at=payload.scheduled_at,
        occurred_at=occurred,
    )
    db.add(act)
    db.flush()

    if payload.create_follow_up_task:
        task = Task(
            client_id=payload.client_id,
            assigned_to_id=payload.user_id or current_user.id,
            created_by_id=current_user.id,
            source_activity_id=act.id,
            title=(payload.follow_up_title or f"Follow up: {payload.subject}").strip()[:220],
            description=f"Auto-created from {payload.activity_type} interaction: {payload.summary[:250]}",
            task_type="follow_up",
            priority=payload.follow_up_priority,
            status="pending",
            due_date=payload.follow_up_due_date or (date.today() + timedelta(days=5)),
        )
        db.add(task)

    db.commit()
    db.refresh(act)
    recalculate_client_health(db, client.id)
    user_obj = db.query(User).filter(User.id == act.user_id).first() if act.user_id else None
    return ActivityOut(
        id=act.id,
        client_id=act.client_id,
        client_name=client.company_name,
        user_id=act.user_id,
        user_name=user_obj.full_name if user_obj else None,
        activity_type=act.activity_type,
        subject=act.subject,
        summary=act.summary,
        outcome=act.outcome,
        sentiment_hint=act.sentiment_hint,
        duration_minutes=act.duration_minutes,
        scheduled_at=act.scheduled_at,
        occurred_at=act.occurred_at,
        created_at=act.created_at,
    )


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    act = db.query(ClientActivity).filter(ClientActivity.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found.")
    cid = act.client_id
    db.delete(act)
    db.commit()
    recalculate_client_health(db, cid)
    return None
