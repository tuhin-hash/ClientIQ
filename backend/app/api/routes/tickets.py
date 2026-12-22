import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.entities import Client, SupportTicket, User
from app.schemas.schemas import TicketCreate, TicketOut, TicketUpdate
from app.services.health_scoring import recalculate_client_health

router = APIRouter(prefix="/tickets", tags=["Support Tickets"])


@router.get("", response_model=List[TicketOut])
def list_tickets(
    client_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(SupportTicket, Client)
        .join(Client, Client.id == SupportTicket.client_id)
        .order_by(desc(SupportTicket.opened_at))
    )
    if client_id:
        q = q.filter(SupportTicket.client_id == client_id)
    if status_filter:
        q = q.filter(SupportTicket.status == status_filter)
    if priority:
        q = q.filter(SupportTicket.priority == priority)
    return [
        TicketOut(
            **TicketOut.model_validate(t).model_dump(exclude={"client_name"}),
            client_name=c.company_name,
        )
        for t, c in q.limit(limit).all()
    ]


@router.post("", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    client = db.query(Client).filter(Client.id == payload.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
    t = SupportTicket(
        client_id=payload.client_id,
        assigned_to_id=payload.assigned_to_id or current_user.id,
        ticket_number=f"TKT-{uuid.uuid4().hex[:6].upper()}",
        subject=payload.subject.strip(),
        description=payload.description.strip(),
        category=payload.category,
        priority=payload.priority,
        status="open",
        sla_breached=False,
        opened_at=datetime.now(timezone.utc),
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    recalculate_client_health(db, client.id)
    return TicketOut(**TicketOut.model_validate(t).model_dump(exclude={"client_name"}), client_name=client.company_name)


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    t = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(t, k, v)
    if data.get("status") in ("resolved", "closed") and not t.resolved_at:
        now = datetime.now(timezone.utc)
        t.resolved_at = now
        opened = t.opened_at if t.opened_at.tzinfo else t.opened_at.replace(tzinfo=timezone.utc)
        t.resolution_hours = round(max(0.1, (now - opened).total_seconds() / 3600.0), 1)
    db.commit()
    db.refresh(t)
    recalculate_client_health(db, t.client_id)
    return TicketOut(
        **TicketOut.model_validate(t).model_dump(exclude={"client_name"}),
        client_name=t.client.company_name if t.client else None,
    )
