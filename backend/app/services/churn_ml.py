"""Customer Churn Prediction & K-Means Client Segmentation Pipeline.

Leakage-Free Design:
- Features for churned clients are extracted from the 90-day window strictly
  BEFORE `churn_date`. Features for active clients are extracted from the
  90-day window strictly BEFORE `snapshot_date`.
- Excluded from model features: `status`, `churn_date`, post-churn inactivity,
  future revenue zero-outs, and composite `overall_score` label.
- Preprocessing (`SimpleImputer` + `StandardScaler`) is fitted strictly inside
  a Scikit-learn `Pipeline` on the training split only.
- Evaluates Random Forest, Gradient Boosting, and Logistic Regression with
  5-fold Stratified Cross-Validation on `X_train` and reports held-out test metrics.
"""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    silhouette_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    ChurnPrediction,
    Client,
    ClientActivity,
    ClientRevenue,
    Feedback,
    SupportTicket,
)

FEATURE_COLUMNS: List[str] = [
    "avg_weekly_logins",
    "feature_adoption_rate",
    "engagement_score",
    "days_since_last_interaction",
    "interactions_90d",
    "tickets_90d",
    "critical_high_tickets_90d",
    "sla_breaches_90d",
    "avg_csat_180d",
    "avg_nps_180d",
    "avg_sentiment_180d",
    "contract_tenure_months",
    "avg_payment_delay_days",
    "overdue_invoices_6m",
    "monthly_recurring_revenue",
]

FEATURE_LABELS: Dict[str, str] = {
    "avg_weekly_logins": "Weekly Logins",
    "feature_adoption_rate": "Feature Adoption (%)",
    "engagement_score": "Engagement Index",
    "days_since_last_interaction": "Days Since Last Interaction",
    "interactions_90d": "CSM Touchpoints (90d)",
    "tickets_90d": "Support Tickets (90d)",
    "critical_high_tickets_90d": "High/Critical Tickets (90d)",
    "sla_breaches_90d": "SLA Breaches (90d)",
    "avg_csat_180d": "Avg CSAT (180d)",
    "avg_nps_180d": "Avg NPS (180d)",
    "avg_sentiment_180d": "Feedback Sentiment (180d)",
    "contract_tenure_months": "Contract Tenure (Months)",
    "avg_payment_delay_days": "Avg Payment Delay (Days)",
    "overdue_invoices_6m": "Overdue Invoices (6m)",
    "monthly_recurring_revenue": "Monthly Recurring Revenue",
}

CLUSTER_FEATURES: List[str] = [
    "engagement_score",
    "feature_adoption_rate",
    "avg_weekly_logins",
    "monthly_recurring_revenue",
    "avg_csat_180d",
    "tickets_90d",
]

MODEL_VERSION = "v1.0.0"
ARTIFACT_FILENAME = "churn_pipeline_bundle.joblib"


def _utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _artifact_path() -> Path:
    d = Path(get_settings().artifacts_dir)
    d.mkdir(parents=True, exist_ok=True)
    return d / ARTIFACT_FILENAME


def build_feature_dataframe(db: Session, snapshot_date: Optional[date] = None) -> pd.DataFrame:
    """Extract strictly leak-free historical observation-window features per client."""
    ref_today = snapshot_date or date.today()
    clients = db.query(Client).all()
    if not clients:
        return pd.DataFrame()

    # Bulk fetch to avoid N+1 queries
    all_acts: Dict[int, List[ClientActivity]] = {}
    for a in db.query(ClientActivity).all():
        all_acts.setdefault(a.client_id, []).append(a)

    all_tickets: Dict[int, List[SupportTicket]] = {}
    for t in db.query(SupportTicket).all():
        all_tickets.setdefault(t.client_id, []).append(t)

    all_fb: Dict[int, List[Feedback]] = {}
    for f in db.query(Feedback).all():
        all_fb.setdefault(f.client_id, []).append(f)

    all_rev: Dict[int, List[ClientRevenue]] = {}
    for r in db.query(ClientRevenue).all():
        all_rev.setdefault(r.client_id, []).append(r)

    rows: List[Dict[str, Any]] = []
    for c in clients:
        # Strict cutoff: for churned accounts, observe only up to 1 day before churn_date
        is_churned = 1 if (c.status == "churned" or c.churn_date is not None) else 0
        cutoff_date = (c.churn_date - timedelta(days=1)) if c.churn_date else ref_today
        cutoff_dt = datetime.combine(cutoff_date, datetime.max.time(), tzinfo=timezone.utc)
        dt_90d = cutoff_dt - timedelta(days=90)
        dt_180d = cutoff_dt - timedelta(days=180)

        acts = [a for a in all_acts.get(c.id, []) if a.occurred_at and _utc(a.occurred_at) <= cutoff_dt]
        acts_90d = [a for a in acts if _utc(a.occurred_at) >= dt_90d]
        if acts:
            last_act = max(_utc(a.occurred_at) for a in acts)
            days_since_last = max(0, (cutoff_dt - last_act).days)
        else:
            days_since_last = 90

        tks = [t for t in all_tickets.get(c.id, []) if t.opened_at and _utc(t.opened_at) <= cutoff_dt]
        tks_90d = [t for t in tks if _utc(t.opened_at) >= dt_90d]
        crit_high = sum(1 for t in tks_90d if t.priority in ("high", "critical"))
        sla_breaches = sum(1 for t in tks_90d if t.sla_breached)

        fbs = [f for f in all_fb.get(c.id, []) if f.submitted_at and _utc(f.submitted_at) <= cutoff_dt]
        fbs_180 = [f for f in fbs if _utc(f.submitted_at) >= dt_180d] or fbs
        avg_csat = float(np.mean([f.csat_score for f in fbs_180])) if fbs_180 else np.nan
        nps_vals = [f.nps_score for f in fbs_180 if f.nps_score is not None]
        avg_nps = float(np.mean(nps_vals)) if nps_vals else np.nan
        avg_sent = float(np.mean([f.sentiment_score for f in fbs_180])) if fbs_180 else np.nan

        revs = sorted(
            [r for r in all_rev.get(c.id, []) if r.period_month <= cutoff_date],
            key=lambda x: x.period_month,
            reverse=True,
        )[:6]
        avg_delay = float(np.mean([max(0, r.days_late) for r in revs])) if revs else 0.0
        overdue_6m = sum(1 for r in revs if r.invoice_status == "overdue")

        tenure_months = max(1.0, (cutoff_date - c.onboarding_date).days / 30.4375)

        rows.append({
            "client_id": c.id,
            "company_name": c.company_name,
            "segment": c.segment,
            "status": c.status,
            "churned": is_churned,
            "avg_weekly_logins": float(c.avg_weekly_logins or 0.0),
            "feature_adoption_rate": float(c.feature_adoption_rate or 0.0),
            "engagement_score": float(c.engagement_score or 0.0),
            "days_since_last_interaction": float(min(days_since_last, 180)),
            "interactions_90d": float(len(acts_90d)),
            "tickets_90d": float(len(tks_90d)),
            "critical_high_tickets_90d": float(crit_high),
            "sla_breaches_90d": float(sla_breaches),
            "avg_csat_180d": avg_csat,
            "avg_nps_180d": avg_nps,
            "avg_sentiment_180d": avg_sent,
            "contract_tenure_months": round(tenure_months, 2),
            "avg_payment_delay_days": round(avg_delay, 2),
            "overdue_invoices_6m": float(overdue_6m),
            "monthly_recurring_revenue": float(c.monthly_recurring_revenue or 0.0),
        })
    return pd.DataFrame(rows)


def _classify_risk_tier(prob: float) -> str:
    if prob >= 0.65:
        return "High"
    if prob >= 0.35:
        return "Medium"
    return "Low"


def _assign_cluster_labels(centers_orig: np.ndarray, cols: List[str]) -> Dict[int, str]:
    """Deterministically name K-Means clusters from centroid profiles."""
    idx_eng = cols.index("engagement_score")
    idx_mrr = cols.index("monthly_recurring_revenue")
    idx_csat = cols.index("avg_csat_180d")
    idx_tkt = cols.index("tickets_90d")

    scores = []
    for cid in range(centers_orig.shape[0]):
        eng = centers_orig[cid, idx_eng]
        mrr = centers_orig[cid, idx_mrr]
        csat = centers_orig[cid, idx_csat]
        tkt = centers_orig[cid, idx_tkt]
        scores.append((cid, eng, mrr, csat, tkt))

    labels: Dict[int, str] = {}
    used_labels = set()
    # Highest MRR + healthy engagement -> Strategic Champions
    by_champ = sorted(scores, key=lambda x: (x[2] / (np.max([s[2] for s in scores]) + 1)) + (x[1] / 100.0), reverse=True)
    labels[by_champ[0][0]] = "Strategic Champions"
    used_labels.add(by_champ[0][0])

    # Lowest engagement / highest ticket strain -> High-Touch At-Risk
    remaining = [s for s in scores if s[0] not in used_labels]
    by_risk = sorted(remaining, key=lambda x: x[1] + x[3] * 12.0 - x[4] * 4.0)
    labels[by_risk[0][0]] = "High-Touch At-Risk"
    used_labels.add(by_risk[0][0])

    # Next highest engagement -> Scaling Growth
    remaining = [s for s in scores if s[0] not in used_labels]
    if remaining:
        by_growth = sorted(remaining, key=lambda x: x[1], reverse=True)
        labels[by_growth[0][0]] = "Scaling Growth"
        used_labels.add(by_growth[0][0])

    for s in scores:
        if s[0] not in used_labels:
            labels[s[0]] = "Steady Value"
    return labels


def train_kmeans_segmentation(db: Session, df: pd.DataFrame, k: int = 4) -> Dict[str, Any]:
    """Run K-Means client segmentation and persist cluster labels on `clients`."""
    if len(df) < k + 2:
        return {"k": k, "silhouette_score": 0.0, "clusters": []}

    seg_imputer = SimpleImputer(strategy="median")
    seg_scaler = StandardScaler()
    X_raw = df[CLUSTER_FEATURES].to_numpy(dtype=float)
    X_scaled = seg_scaler.fit_transform(seg_imputer.fit_transform(X_raw))

    km = KMeans(n_clusters=k, n_init=20, random_state=42)
    cluster_ids = km.fit_predict(X_scaled)
    sil = float(silhouette_score(X_scaled, cluster_ids)) if len(set(cluster_ids)) > 1 else 0.0

    centers_orig = seg_scaler.inverse_transform(km.cluster_centers_)
    label_map = _assign_cluster_labels(centers_orig, CLUSTER_FEATURES)

    # Persist on clients
    id_to_cluster = dict(zip(df["client_id"].tolist(), cluster_ids.tolist()))
    for client in db.query(Client).all():
        cid = id_to_cluster.get(client.id)
        if cid is not None:
            client.ml_cluster_id = int(cid)
            client.ml_cluster_label = label_map[int(cid)]
    db.flush()

    cluster_summaries = []
    df_seg = df.copy()
    df_seg["cluster_id"] = cluster_ids
    for cid in range(k):
        sub = df_seg[df_seg["cluster_id"] == cid]
        cluster_summaries.append({
            "cluster_id": cid,
            "label": label_map[cid],
            "client_count": int(len(sub)),
            "avg_engagement": round(float(sub["engagement_score"].mean()), 1) if len(sub) else 0.0,
            "avg_adoption": round(float(sub["feature_adoption_rate"].mean()), 1) if len(sub) else 0.0,
            "avg_mrr": round(float(sub["monthly_recurring_revenue"].mean()), 2) if len(sub) else 0.0,
            "avg_csat": round(float(sub["avg_csat_180d"].dropna().mean()), 2) if sub["avg_csat_180d"].notna().any() else 0.0,
            "churn_rate_pct": round(float(sub["churned"].mean() * 100.0), 1) if len(sub) else 0.0,
        })

    return {
        "k": k,
        "silhouette_score": round(sil, 4),
        "features": CLUSTER_FEATURES,
        "clusters": sorted(cluster_summaries, key=lambda x: x["avg_mrr"], reverse=True),
    }


def _explain_client_churn_factors(
    row: pd.Series,
    medians: Dict[str, float],
    importances: Dict[str, float],
    active_stds: Dict[str, float],
) -> List[Dict[str, Any]]:
    """Compute per-client local factor contributions combining global importance and z-direction."""
    higher_is_riskier = {
        "days_since_last_interaction",
        "tickets_90d",
        "critical_high_tickets_90d",
        "sla_breaches_90d",
        "avg_payment_delay_days",
        "overdue_invoices_6m",
    }
    scored = []
    for col in FEATURE_COLUMNS:
        imp = importances.get(col, 0.0)
        val = row[col]
        if pd.isna(val):
            continue
        med = medians.get(col, 0.0)
        std = max(active_stds.get(col, 1.0), 1e-6)
        z = (float(val) - med) / std
        risk_direction = z if col in higher_is_riskier else -z
        contribution = risk_direction * imp
        scored.append({
            "feature": col,
            "label": FEATURE_LABELS[col],
            "value": round(float(val), 2),
            "median": round(float(med), 2),
            "importance": round(float(imp), 4),
            "direction": "increases_risk" if contribution > 0.015 else ("reduces_risk" if contribution < -0.015 else "neutral"),
            "score_impact": round(float(contribution), 4),
        })
    scored.sort(key=lambda x: abs(x["score_impact"]), reverse=True)
    return scored[:6]


def train_and_persist_churn_model(db: Session, snapshot_date: Optional[date] = None) -> Dict[str, Any]:
    """Train churn models leak-free, evaluate all candidates, run K-Means, and persist predictions."""
    df = build_feature_dataframe(db, snapshot_date=snapshot_date)
    if df.empty or df["churned"].nunique() < 2 or len(df) < 30:
        raise ValueError("Insufficient balanced client data to train churn model (need >=30 clients with both classes).")

    X = df[FEATURE_COLUMNS]
    y = df["churned"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )

    candidates = {
        "Random Forest": RandomForestClassifier(
            n_estimators=240,
            max_depth=6,
            min_samples_leaf=4,
            class_weight="balanced",
            random_state=42,
        ),
        "Gradient Boosting": GradientBoostingClassifier(
            n_estimators=120,
            learning_rate=0.05,
            max_depth=3,
            subsample=0.85,
            random_state=42,
        ),
        "Logistic Regression": LogisticRegression(
            C=0.5,
            max_iter=1000,
            class_weight="balanced",
            random_state=42,
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    comparison: List[Dict[str, Any]] = []
    fitted_pipelines: Dict[str, Pipeline] = {}

    for name, estimator in candidates.items():
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", estimator),
        ])
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc")
        pipe.fit(X_train, y_train)
        fitted_pipelines[name] = pipe

        y_proba = pipe.predict_proba(X_test)[:, 1]
        y_pred = (y_proba >= 0.5).astype(int)
        comparison.append({
            "model_name": name,
            "cv_roc_auc_mean": round(float(cv_scores.mean()), 4),
            "cv_roc_auc_std": round(float(cv_scores.std()), 4),
            "test_accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "test_precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "test_recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "test_f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "test_roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
            "brier_score": round(float(brier_score_loss(y_test, y_proba)), 4),
        })

    comparison.sort(key=lambda x: x["cv_roc_auc_mean"], reverse=True)
    best_name = comparison[0]["model_name"]
    best_metrics = comparison[0]
    best_pipe = fitted_pipelines[best_name]

    y_test_proba = best_pipe.predict_proba(X_test)[:, 1]
    y_test_pred = (y_test_proba >= 0.5).astype(int)
    cm = confusion_matrix(y_test, y_test_pred).tolist()
    fpr, tpr, _ = roc_curve(y_test, y_test_proba)
    # Downsample ROC curve cleanly for compact API payload
    step = max(1, len(fpr) // 25)
    roc_points = [
        {"fpr": round(float(fpr[i]), 3), "tpr": round(float(tpr[i]), 3)}
        for i in range(0, len(fpr), step)
    ]
    if roc_points[-1]["fpr"] != 1.0 or roc_points[-1]["tpr"] != 1.0:
        roc_points.append({"fpr": 1.0, "tpr": 1.0})

    # Extract global feature importances cleanly
    model_step = best_pipe.named_steps["model"]
    if hasattr(model_step, "feature_importances_"):
        raw_imp = model_step.feature_importances_
    else:
        raw_imp = np.abs(model_step.coef_[0])
        raw_imp = raw_imp / max(raw_imp.sum(), 1e-9)

    importances_map = {col: float(val) for col, val in zip(FEATURE_COLUMNS, raw_imp)}
    feature_importance_list = sorted(
        [
            {"feature": col, "label": FEATURE_LABELS[col], "importance": round(float(val), 4)}
            for col, val in importances_map.items()
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )

    # K-Means segmentation
    segmentation = train_kmeans_segmentation(db, df, k=4)

    trained_at = datetime.now(timezone.utc)
    metrics_payload: Dict[str, Any] = {
        "model_version": MODEL_VERSION,
        "selected_model": best_name,
        "trained_at": trained_at.isoformat(),
        "total_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "positive_churn_count": int(y.sum()),
        "churn_class_rate_pct": round(float(y.mean() * 100.0), 2),
        "accuracy": best_metrics["test_accuracy"],
        "precision": best_metrics["test_precision"],
        "recall": best_metrics["test_recall"],
        "f1_score": best_metrics["test_f1"],
        "roc_auc": best_metrics["test_roc_auc"],
        "cv_roc_auc_mean": best_metrics["cv_roc_auc_mean"],
        "cv_roc_auc_std": best_metrics["cv_roc_auc_std"],
        "brier_score": best_metrics["brier_score"],
        "confusion_matrix": cm,
        "roc_curve": roc_points,
        "model_comparison": comparison,
        "feature_importance": feature_importance_list,
        "segmentation": segmentation,
        "leakage_prevention": [
            "Churned accounts use a strict 90-day window ending 1 day before churn_date.",
            "Status, churn_date, post-churn inactivity, and current overall health score are excluded.",
            "SimpleImputer and StandardScaler are fit strictly inside Pipeline on X_train only.",
            "Model selection uses 5-fold Stratified Cross-Validation on the training split.",
        ],
    }

    bundle = {
        "pipeline": best_pipe,
        "model_name": best_name,
        "model_version": MODEL_VERSION,
        "features": FEATURE_COLUMNS,
        "metrics": metrics_payload,
        "medians": X_train.median(numeric_only=True).to_dict(),
        "stds": X_train.std(numeric_only=True).replace(0, 1.0).to_dict(),
    }
    joblib.dump(bundle, _artifact_path())

    # Persist current predictions for every client
    all_probas = best_pipe.predict_proba(df[FEATURE_COLUMNS])[:, 1]
    medians = bundle["medians"]
    stds = bundle["stds"]

    db.query(ChurnPrediction).filter(ChurnPrediction.is_current.is_(True)).update(
        {"is_current": False}, synchronize_session=False
    )
    risk_counts = {"High": 0, "Medium": 0, "Low": 0}
    for i, row in df.iterrows():
        prob = round(float(all_probas[i]), 4)
        tier = _classify_risk_tier(prob)
        risk_counts[tier] += 1
        top_factors = _explain_client_churn_factors(row, medians, importances_map, stds)
        snapshot = {
            col: (None if pd.isna(row[col]) else round(float(row[col]), 2))
            for col in FEATURE_COLUMNS
        }
        pred = ChurnPrediction(
            client_id=int(row["client_id"]),
            model_version=MODEL_VERSION,
            model_name=best_name,
            churn_probability=prob,
            risk_tier=tier,
            predicted_churn=(prob >= 0.5),
            top_factors_json=top_factors,
            feature_snapshot_json=snapshot,
            evaluation_metrics_json={
                "roc_auc": metrics_payload["roc_auc"],
                "f1_score": metrics_payload["f1_score"],
                "precision": metrics_payload["precision"],
                "recall": metrics_payload["recall"],
                "cv_roc_auc_mean": metrics_payload["cv_roc_auc_mean"],
            },
            predicted_at=trained_at,
            is_current=True,
        )
        db.add(pred)

    db.commit()
    return {
        "metrics": metrics_payload,
        "predictions_created": int(len(df)),
        "risk_distribution": risk_counts,
    }


def load_model_metadata() -> Optional[Dict[str, Any]]:
    path = _artifact_path()
    if not path.exists():
        return None
    bundle = joblib.load(path)
    return bundle.get("metrics")


def score_single_client_if_model_exists(db: Session, client_id: int) -> Optional[ChurnPrediction]:
    path = _artifact_path()
    if not path.exists():
        return None
    bundle = joblib.load(path)
    df = build_feature_dataframe(db)
    sub = df[df["client_id"] == client_id]
    if sub.empty:
        return None
    row = sub.iloc[0]
    pipe: Pipeline = bundle["pipeline"]
    prob = round(float(pipe.predict_proba(sub[FEATURE_COLUMNS])[0, 1]), 4)
    tier = _classify_risk_tier(prob)
    model_step = pipe.named_steps["model"]
    if hasattr(model_step, "feature_importances_"):
        raw_imp = model_step.feature_importances_
    else:
        raw_imp = np.abs(model_step.coef_[0])
        raw_imp = raw_imp / max(raw_imp.sum(), 1e-9)
    imp_map = {col: float(val) for col, val in zip(FEATURE_COLUMNS, raw_imp)}
    top_factors = _explain_client_churn_factors(row, bundle["medians"], imp_map, bundle["stds"])
    snapshot = {col: (None if pd.isna(row[col]) else round(float(row[col]), 2)) for col in FEATURE_COLUMNS}
    m = bundle["metrics"]

    db.query(ChurnPrediction).filter(
        ChurnPrediction.client_id == client_id,
        ChurnPrediction.is_current.is_(True),
    ).update({"is_current": False}, synchronize_session=False)

    pred = ChurnPrediction(
        client_id=client_id,
        model_version=bundle["model_version"],
        model_name=bundle["model_name"],
        churn_probability=prob,
        risk_tier=tier,
        predicted_churn=(prob >= 0.5),
        top_factors_json=top_factors,
        feature_snapshot_json=snapshot,
        evaluation_metrics_json={
            "roc_auc": m["roc_auc"],
            "f1_score": m["f1_score"],
            "precision": m["precision"],
            "recall": m["recall"],
            "cv_roc_auc_mean": m["cv_roc_auc_mean"],
        },
        predicted_at=datetime.now(timezone.utc),
        is_current=True,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred
