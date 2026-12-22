from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.entities import Client, Feedback, User
from app.schemas.schemas import FeedbackCreate, FeedbackOut
from app.services.health_scoring import recalculate_client_health
from app.services.sentiment_nlp import analyze_feedback

router = APIRouter(prefix="/feedback", tags=["Feedback & Satisfaction"])


class SentimentPreviewRequest(BaseModel):
    comment: str = Field(min_length=3, max_length=3000)
    csat_score: Optional[int] = Field(default=None, ge=1, le=5)
    nps_score: Optional[int] = Field(default=None, ge=0, le=10)


@router.post("/analyze-preview")
def preview_sentiment(
    payload: SentimentPreviewRequest,
    current_user: User = Depends(get_current_user),
):
    return analyze_feedback(payload.comment, csat_score=payload.csat_score, nps_score=payload.nps_score, try_ollama=False)


@router.get("/overview")
def feedback_overview(
    sentiment: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    client_id: Optional[int] = Query(default=None),
    limit: int = Query(default=150, ge=1, le=600),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    all_rows = (
        db.query(Feedback, Client)
        .join(Client, Client.id == Feedback.client_id)
        .order_by(desc(Feedback.submitted_at))
        .all()
    )
    total = len(all_rows)
    avg_csat = round(sum(f.csat_score for f, _ in all_rows) / total, 2) if total else 0.0
    nps_vals = [f.nps_score for f, _ in all_rows if f.nps_score is not None]
    promoters = sum(1 for v in nps_vals if v >= 9)
    passives = sum(1 for v in nps_vals if 7 <= v <= 8)
    detractors = sum(1 for v in nps_vals if v <= 6)
    nps = round(((promoters - detractors) / len(nps_vals)) * 100.0, 1) if nps_vals else 0.0

    sent_counts = {"positive": 0, "neutral": 0, "negative": 0}
    cat_counts: Dict[str, int] = defaultdict(int)
    monthly: Dict[str, Dict[str, float]] = defaultdict(lambda: {"positive": 0, "neutral": 0, "negative": 0, "csat_sum": 0, "n": 0})

    for f, _ in all_rows:
        sent_counts[f.sentiment_label] = sent_counts.get(f.sentiment_label, 0) + 1
        cat_counts[f.category] += 1
        mk = f.submitted_at.strftime("%Y-%m")
        monthly[mk][f.sentiment_label] += 1
        monthly[mk]["csat_sum"] += f.csat_score
        monthly[mk]["n"] += 1

    trend = [
        {
            "month": k,
            "positive": int(v["positive"]),
            "neutral": int(v["neutral"]),
            "negative": int(v["negative"]),
            "avg_csat": round(v["csat_sum"] / max(v["n"], 1), 2),
        }
        for k, v in sorted(monthly.items())[-12:]
    ]

    categories = [{"category": k, "count": v} for k, v in sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)]

    filtered_items: List[FeedbackOut] = []
    for f, c in all_rows:
        if sentiment and f.sentiment_label != sentiment:
            continue
        if category and f.category != category:
            continue
        if client_id and f.client_id != client_id:
            continue
        filtered_items.append(
            FeedbackOut(
                **FeedbackOut.model_validate(f).model_dump(exclude={"client_name"}),
                client_name=c.company_name,
            )
        )
        if len(filtered_items) >= limit:
            break

    return {
        "summary": {
            "total_responses": total,
            "avg_csat": avg_csat,
            "nps_score": nps,
            "promoters": promoters,
            "passives": passives,
            "detractors": detractors,
            "sentiment_counts": sent_counts,
        },
        "sentiment_trend": trend,
        "categories": categories,
        "items": filtered_items,
    }


@router.post("", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def create_feedback(
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    client = db.query(Client).filter(Client.id == payload.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    nlp = analyze_feedback(payload.comment, csat_score=payload.csat_score, nps_score=payload.nps_score, try_ollama=True)
    fb = Feedback(
        client_id=payload.client_id,
        contact_id=payload.contact_id,
        channel=payload.channel,
        nps_score=payload.nps_score,
        csat_score=payload.csat_score,
        comment=payload.comment.strip(),
        category=nlp["category"],
        sentiment_label=nlp["sentiment_label"],
        sentiment_score=nlp["sentiment_score"],
        sentiment_engine=nlp["sentiment_engine"],
        key_phrases_json=nlp["key_phrases"],
        submitted_at=payload.submitted_at or datetime.now(timezone.utc),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    recalculate_client_health(db, client.id)
    return FeedbackOut(**FeedbackOut.model_validate(fb).model_dump(exclude={"client_name"}), client_name=client.company_name)
