from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.entities import ChurnPrediction, Client, ClientHealthScore, User
from app.services.churn_ml import load_model_metadata, train_and_persist_churn_model

router = APIRouter(prefix="/churn", tags=["Churn Prediction"])


@router.get("/overview")
def churn_overview(
    risk_tier: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    include_churned: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    metadata = load_model_metadata()
    q = (
        db.query(ChurnPrediction, Client)
        .join(Client, Client.id == ChurnPrediction.client_id)
        .filter(ChurnPrediction.is_current.is_(True))
        .order_by(desc(ChurnPrediction.churn_probability))
    )
    rows = q.all()
    health_map = {
        h.client_id: h.overall_score
        for h in db.query(ClientHealthScore).filter(ClientHealthScore.is_current.is_(True)).all()
    }

    tier_counts = {"High": 0, "Medium": 0, "Low": 0}
    mrr_at_risk = 0.0
    accounts = []
    scatter_points = []
    for cp, cl in rows:
        if cl.status != "churned":
            tier_counts[cp.risk_tier] = tier_counts.get(cp.risk_tier, 0) + 1
            if cp.risk_tier == "High":
                mrr_at_risk += float(cl.monthly_recurring_revenue)
            scatter_points.append({
                "client_id": cl.id,
                "company_name": cl.company_name,
                "engagement": round(cl.engagement_score, 1),
                "mrr": round(float(cl.monthly_recurring_revenue), 2),
                "churn_probability": round(cp.churn_probability * 100.0, 1),
                "cluster_label": cl.ml_cluster_label or "Unclustered",
                "cluster_id": cl.ml_cluster_id if cl.ml_cluster_id is not None else -1,
                "risk_tier": cp.risk_tier,
            })

        if not include_churned and cl.status == "churned":
            continue
        if risk_tier and cp.risk_tier != risk_tier:
            continue
        if segment and cl.segment != segment:
            continue
        accounts.append({
            "client_id": cl.id,
            "code": cl.code,
            "company_name": cl.company_name,
            "segment": cl.segment,
            "industry": cl.industry,
            "status": cl.status,
            "ml_cluster_label": cl.ml_cluster_label,
            "mrr": float(cl.monthly_recurring_revenue),
            "renewal_date": cl.renewal_date.isoformat(),
            "health_score": round(health_map[cl.id], 1) if cl.id in health_map else None,
            "churn_probability": round(cp.churn_probability * 100.0, 1),
            "risk_tier": cp.risk_tier,
            "predicted_churn": cp.predicted_churn,
            "model_name": cp.model_name,
            "model_version": cp.model_version,
            "top_factors": cp.top_factors_json,
            "feature_snapshot": cp.feature_snapshot_json,
            "predicted_at": cp.predicted_at.isoformat(),
        })

    return {
        "model_metrics": metadata,
        "risk_counts": tier_counts,
        "high_risk_mrr_exposure": round(mrr_at_risk, 2),
        "scatter_points": scatter_points,
        "accounts": accounts,
    }


@router.post("/train")
def retrain_churn_model(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "manager", "csm")),
):
    try:
        result = train_and_persist_churn_model(db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return result
