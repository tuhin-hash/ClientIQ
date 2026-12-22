from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.services.analytics import get_executive_dashboard

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/executive")
def executive_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_executive_dashboard(db)
