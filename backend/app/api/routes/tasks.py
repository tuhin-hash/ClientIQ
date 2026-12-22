from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.entities import Client, Task, User
from app.schemas.schemas import TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Tasks & Follow-ups"])


@router.get("", response_model=List[TaskOut])
def list_tasks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = Query(default=None),
    client_id: Optional[int] = Query(default=None),
    overdue_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    q = (
        db.query(Task, Client)
        .join(Client, Client.id == Task.client_id)
        .order_by(Task.due_date.asc(), Task.id.desc())
    )
    if status_filter:
        q = q.filter(Task.status == status_filter)
    if priority:
        q = q.filter(Task.priority == priority)
    if client_id:
        q = q.filter(Task.client_id == client_id)

    users_map = {u.id: u.full_name for u in db.query(User).all()}
    out = []
    for tk, cl in q.all():
        is_overdue = tk.status in ("pending", "in_progress") and tk.due_date < today
        if overdue_only and not is_overdue:
            continue
        out.append(
            TaskOut(
                id=tk.id,
                client_id=tk.client_id,
                client_name=cl.company_name,
                assigned_to_id=tk.assigned_to_id,
                assigned_to_name=users_map.get(tk.assigned_to_id),
                title=tk.title,
                description=tk.description,
                task_type=tk.task_type,
                priority=tk.priority,
                status=tk.status,
                due_date=tk.due_date,
                is_overdue=is_overdue,
                reminder_at=tk.reminder_at,
                completed_at=tk.completed_at,
                created_at=tk.created_at,
            )
        )
    return out


@router.get("/summary")
def task_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    tasks = db.query(Task).all()
    pending = sum(1 for t in tasks if t.status == "pending")
    in_progress = sum(1 for t in tasks if t.status == "in_progress")
    completed = sum(1 for t in tasks if t.status == "completed")
    overdue = sum(1 for t in tasks if t.status in ("pending", "in_progress") and t.due_date < today)
    due_today = sum(1 for t in tasks if t.status in ("pending", "in_progress") and t.due_date == today)
    return {
        "total": len(tasks),
        "pending": pending,
        "in_progress": in_progress,
        "completed": completed,
        "overdue": overdue,
        "due_today": due_today,
    }


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    client = db.query(Client).filter(Client.id == payload.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
    tk = Task(
        client_id=payload.client_id,
        assigned_to_id=payload.assigned_to_id or current_user.id,
        created_by_id=current_user.id,
        source_activity_id=payload.source_activity_id,
        title=payload.title.strip(),
        description=payload.description,
        task_type=payload.task_type,
        priority=payload.priority,
        status="pending",
        due_date=payload.due_date,
        reminder_at=payload.reminder_at,
    )
    db.add(tk)
    db.commit()
    db.refresh(tk)
    assignee = db.query(User).filter(User.id == tk.assigned_to_id).first() if tk.assigned_to_id else None
    return TaskOut(
        **TaskOut.model_validate(tk).model_dump(exclude={"client_name", "assigned_to_name", "is_overdue"}),
        client_name=client.company_name,
        assigned_to_name=assignee.full_name if assignee else None,
        is_overdue=(tk.due_date < date.today()),
    )


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    tk = db.query(Task).filter(Task.id == task_id).first()
    if not tk:
        raise HTTPException(status_code=404, detail="Task not found.")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(tk, k, v)
    if data.get("status") == "completed":
        tk.completed_at = datetime.now(timezone.utc)
    elif "status" in data and data["status"] != "completed":
        tk.completed_at = None
    db.commit()
    db.refresh(tk)
    assignee = db.query(User).filter(User.id == tk.assigned_to_id).first() if tk.assigned_to_id else None
    return TaskOut(
        **TaskOut.model_validate(tk).model_dump(exclude={"client_name", "assigned_to_name", "is_overdue"}),
        client_name=tk.client.company_name if tk.client else None,
        assigned_to_name=assignee.full_name if assignee else None,
        is_overdue=(tk.status in ("pending", "in_progress") and tk.due_date < date.today()),
    )


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    tk = db.query(Task).filter(Task.id == task_id).first()
    if not tk:
        raise HTTPException(status_code=404, detail="Task not found.")
    db.delete(tk)
    db.commit()
    return None
