from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import AIRecommendation, Client, User
from app.schemas.schemas import AIRequest, AIResponse
from app.services.ai_assistant import check_ollama_status, generate_ai_recommendation

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@router.get("/status")
def ollama_status(current_user: User = Depends(get_current_user)):
    return check_ollama_status()


@router.post("/generate", response_model=AIResponse)
def generate_insight(
    payload: AIRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        rec = generate_ai_recommendation(
            db,
            action_type=payload.action_type,
            user=current_user,
            client_id=payload.client_id,
            prompt=payload.prompt,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    client_name = rec.client.company_name if rec.client else None
    return AIResponse(
        id=rec.id,
        client_id=rec.client_id,
        client_name=client_name,
        action_type=rec.action_type,
        prompt=rec.prompt,
        response_markdown=rec.response_markdown,
        verified_facts=rec.verified_facts_json,
        suggestions=rec.suggestions_json,
        engine_used=rec.engine_used,
        model_name=rec.model_name,
        is_ai_generated=rec.is_ai_generated,
        created_at=rec.created_at,
    )


@router.get("/history", response_model=List[AIResponse])
def ai_history(
    client_id: Optional[int] = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(AIRecommendation).order_by(desc(AIRecommendation.created_at))
    if client_id:
        q = q.filter(AIRecommendation.client_id == client_id)
    rows = q.limit(limit).all()
    client_names = {c.id: c.company_name for c in db.query(Client.id, Client.company_name).all()}
    return [
        AIResponse(
            id=r.id,
            client_id=r.client_id,
            client_name=client_names.get(r.client_id) if r.client_id else "Portfolio",
            action_type=r.action_type,
            prompt=r.prompt,
            response_markdown=r.response_markdown,
            verified_facts=r.verified_facts_json,
            suggestions=r.suggestions_json,
            engine_used=r.engine_used,
            model_name=r.model_name,
            is_ai_generated=r.is_ai_generated,
            created_at=r.created_at,
        )
        for r in rows
    ]
