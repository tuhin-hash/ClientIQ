from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.entities import Client, ClientHealthScore, User
from app.schemas.schemas import HealthScoreOut
from app.services.health_scoring import (
    DEFAULT_WEIGHTS,
    recalculate_all_health_scores,
    recalculate_client_health,
)

router = APIRouter(prefix="/health", tags=["Health Scoring"])


@router.get("/overview")
def health_overview(
    category: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(ClientHealthScore, Client)
        .join(Client, Client.id == ClientHealthScore.client_id)
        .filter(ClientHealthScore.is_current.is_(True), Client.status != "churned")
        .order_by(ClientHealthScore.overall_score.asc())
        .all()
    )
    items = []
    counts = {"Healthy": 0, "Needs Attention": 0, "At Risk": 0}
    factor_sums = {k: 0.0 for k in DEFAULT_WEIGHTS.keys()}
    for hs, cl in rows:
        counts[hs.category] = counts.get(hs.category, 0) + 1
        factor_sums["engagement"] += hs.engagement_factor
        factor_sums["activity"] += hs.activity_factor
        factor_sums["support"] += hs.support_factor
        factor_sums["satisfaction"] += hs.satisfaction_factor
        factor_sums["payment"] += hs.payment_factor
        factor_sums["renewal"] += hs.renewal_factor
        factor_sums["interaction"] += hs.interaction_factor

        if category and hs.category != category:
            continue
        if segment and cl.segment != segment:
            continue
        items.append({
            "client_id": cl.id,
            "code": cl.code,
            "company_name": cl.company_name,
            "segment": cl.segment,
            "industry": cl.industry,
            "status": cl.status,
            "mrr": float(cl.monthly_recurring_revenue),
            "renewal_date": cl.renewal_date.isoformat(),
            "overall_score": round(hs.overall_score, 1),
            "category": hs.category,
            "engagement_factor": round(hs.engagement_factor, 1),
            "activity_factor": round(hs.activity_factor, 1),
            "support_factor": round(hs.support_factor, 1),
            "satisfaction_factor": round(hs.satisfaction_factor, 1),
            "payment_factor": round(hs.payment_factor, 1),
            "renewal_factor": round(hs.renewal_factor, 1),
            "interaction_factor": round(hs.interaction_factor, 1),
            "risk_indicators": hs.risk_indicators_json,
            "recommended_actions": hs.recommended_actions_json,
            "contributing_factors": hs.contributing_factors_json,
            "score_date": hs.score_date.isoformat(),
        })

    n = max(len(rows), 1)
    factor_averages = [
        {"factor": k, "avg_score": round(factor_sums[k] / n, 1), "weight_pct": int(DEFAULT_WEIGHTS[k] * 100)}
        for k in DEFAULT_WEIGHTS
    ]
    avg_overall = round(sum(hs.overall_score for hs, _ in rows) / n, 1) if rows else 0.0

    # Score histogram buckets (0-100 in 10pt steps)
    buckets = []
    for lo in range(0, 100, 10):
        hi = lo + 10
        cnt = sum(1 for hs, _ in rows if (lo <= hs.overall_score < hi) or (hi == 100 and hs.overall_score == 100))
        buckets.append({"range": f"{lo}-{hi}", "count": cnt})

    return {
        "avg_health_score": avg_overall,
        "total_scored": len(rows),
        "category_counts": counts,
        "weights": DEFAULT_WEIGHTS,
        "factor_averages": factor_averages,
        "histogram": buckets,
        "accounts": items,
    }


@router.get("/clients/{client_id}", response_model=list[HealthScoreOut])
def client_health_history(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(ClientHealthScore)
        .filter(ClientHealthScore.client_id == client_id)
        .order_by(desc(ClientHealthScore.score_date), desc(ClientHealthScore.id))
        .all()
    )
    if not rows:
        raise HTTPException(status_code=404, detail="No health scores found for this client.")
    return [HealthScoreOut.model_validate(r) for r in rows]


@router.post("/recalculate/{client_id}", response_model=HealthScoreOut)
def recompute_client_health(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    try:
        hs = recalculate_client_health(db, client_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return HealthScoreOut.model_validate(hs)


@router.post("/recalculate-all")
def recompute_all_health(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    total, counts = recalculate_all_health_scores(db)
    return {"total_recalculated": total, "category_counts": counts}
