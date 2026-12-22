"""Explainable 0-100 Client Health Scoring Engine.

Every score is derived strictly from measurable PostgreSQL records across
7 weighted dimensions summing to 100%, with full factor attribution,
risk indicators, and recommended actions.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.entities import (
    Client,
    ClientActivity,
    ClientHealthScore,
    ClientRevenue,
    Feedback,
    SupportTicket,
)

DEFAULT_WEIGHTS: Dict[str, float] = {
    "engagement": 0.20,
    "activity": 0.15,
    "support": 0.15,
    "satisfaction": 0.20,
    "payment": 0.12,
    "renewal": 0.08,
    "interaction": 0.10,
}

# Segment-calibrated login benchmarks (weekly logins representing strong usage)
SEGMENT_LOGIN_BENCHMARK: Dict[str, float] = {
    "Enterprise": 40.0,
    "Mid-Market": 24.0,
    "Growth": 16.0,
    "SMB": 10.0,
}

PAYMENT_SCORES: Dict[str, float] = {
    "current": 100.0,
    "delayed_15": 70.0,
    "delayed_30": 40.0,
    "overdue_60": 15.0,
}


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return round(max(lo, min(hi, float(val))), 2)


def classify_health(score: float) -> str:
    if score >= 80.0:
        return "Healthy"
    if score >= 60.0:
        return "Needs Attention"
    return "At Risk"


def compute_health_components(
    client: Client,
    activities: List[ClientActivity],
    tickets: List[SupportTicket],
    feedbacks: List[Feedback],
    revenues: List[ClientRevenue],
    as_of: Optional[date] = None,
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Pure calculation function (unit-testable without DB session)."""
    w = weights or DEFAULT_WEIGHTS
    ref_date = as_of or date.today()
    ref_dt = datetime.combine(ref_date, datetime.max.time(), tzinfo=timezone.utc)
    dt_90d = ref_dt - timedelta(days=90)
    dt_60d = ref_dt - timedelta(days=60)

    # 1. Product Engagement (adoption rate + engagement index)
    adoption = _clamp(client.feature_adoption_rate)
    engagement_idx = _clamp(client.engagement_score)
    engagement_factor = _clamp(0.55 * adoption + 0.45 * engagement_idx)

    # 2. Login / Activity Frequency relative to segment benchmark
    benchmark = SEGMENT_LOGIN_BENCHMARK.get(client.segment, 20.0)
    login_ratio = (client.avg_weekly_logins or 0.0) / max(benchmark, 1.0)
    activity_factor = _clamp(min(login_ratio, 1.25) / 1.15 * 100.0)

    # 3. Support Ticket History (last 90d)
    recent_tickets = [
        t for t in tickets
        if t.opened_at and _ensure_utc(t.opened_at) >= dt_90d and _ensure_utc(t.opened_at) <= ref_dt
    ]
    open_tickets = [t for t in recent_tickets if t.status in ("open", "in_progress")]
    high_open = sum(1 for t in open_tickets if t.priority in ("high", "critical"))
    sla_breaches = sum(1 for t in recent_tickets if t.sla_breached)
    ticket_penalty = (
        len(recent_tickets) * 3.5
        + len(open_tickets) * 5.0
        + high_open * 10.0
        + sla_breaches * 12.0
    )
    support_factor = _clamp(100.0 - ticket_penalty)

    # 4. Customer Satisfaction (recent 180d preferred, else all available)
    dt_180d = ref_dt - timedelta(days=180)
    recent_fb = [
        f for f in feedbacks
        if f.submitted_at and _ensure_utc(f.submitted_at) >= dt_180d and _ensure_utc(f.submitted_at) <= ref_dt
    ]
    fb_pool = recent_fb if recent_fb else [
        f for f in feedbacks if f.submitted_at and _ensure_utc(f.submitted_at) <= ref_dt
    ]
    if fb_pool:
        avg_csat = sum(f.csat_score for f in fb_pool) / len(fb_pool)
        csat_norm = (avg_csat - 1.0) / 4.0 * 100.0
        nps_vals = [f.nps_score for f in fb_pool if f.nps_score is not None]
        if nps_vals:
            avg_nps = sum(nps_vals) / len(nps_vals)
            nps_norm = avg_nps * 10.0
        else:
            nps_norm = csat_norm
        avg_sent = sum(f.sentiment_score for f in fb_pool) / len(fb_pool)
        sent_norm = (avg_sent + 1.0) * 50.0
        satisfaction_factor = _clamp(0.45 * csat_norm + 0.30 * nps_norm + 0.25 * sent_norm)
    else:
        avg_csat = None
        avg_nps = None
        satisfaction_factor = 68.0  # neutral baseline when no survey responses exist

    # 5. Payment Status + recent overdue invoice ratio
    base_pay = PAYMENT_SCORES.get(client.payment_status, 75.0)
    recent_rev = sorted(
        [r for r in revenues if r.period_month <= ref_date],
        key=lambda r: r.period_month,
        reverse=True,
    )[:6]
    if recent_rev:
        overdue_cnt = sum(1 for r in recent_rev if r.invoice_status == "overdue")
        avg_days_late = sum(max(0, r.days_late) for r in recent_rev) / len(recent_rev)
        rev_penalty = overdue_cnt * 10.0 + min(avg_days_late * 0.6, 25.0)
        payment_factor = _clamp(base_pay - rev_penalty)
    else:
        payment_factor = _clamp(base_pay)

    # 6. Renewal Proximity (upcoming renewal compounds risk when engagement/satisfaction are low)
    days_to_renewal = (client.renewal_date - ref_date).days
    baseline_health_hint = (engagement_factor + satisfaction_factor + payment_factor) / 3.0
    if days_to_renewal < 0:
        renewal_factor = 35.0 if client.status != "active" else 55.0
    elif days_to_renewal <= 30:
        renewal_factor = _clamp(baseline_health_hint * 0.85)
    elif days_to_renewal <= 60:
        renewal_factor = _clamp(baseline_health_hint * 0.92 + 5.0)
    elif days_to_renewal <= 90:
        renewal_factor = _clamp(baseline_health_hint * 0.95 + 8.0)
    else:
        renewal_factor = _clamp(min(100.0, 82.0 + baseline_health_hint * 0.18))

    # 7. Interaction Frequency & Recency (last 60d)
    recent_acts = [
        a for a in activities
        if a.occurred_at and _ensure_utc(a.occurred_at) >= dt_60d and _ensure_utc(a.occurred_at) <= ref_dt
    ]
    all_past_acts = [a for a in activities if a.occurred_at and _ensure_utc(a.occurred_at) <= ref_dt]
    if all_past_acts:
        last_act_dt = max(_ensure_utc(a.occurred_at) for a in all_past_acts)
        days_since_last = max(0, (ref_dt - last_act_dt).days)
    else:
        days_since_last = 90

    touchpoint_score = min(100.0, len(recent_acts) / 4.0 * 100.0)
    recency_score = max(0.0, 100.0 - max(0, days_since_last - 7) * 2.2)
    interaction_factor = _clamp(0.55 * touchpoint_score + 0.45 * recency_score)

    factor_values = {
        "engagement": engagement_factor,
        "activity": activity_factor,
        "support": support_factor,
        "satisfaction": satisfaction_factor,
        "payment": payment_factor,
        "renewal": renewal_factor,
        "interaction": interaction_factor,
    }

    overall_score = _clamp(sum(factor_values[k] * w[k] for k in w))
    category = classify_health(overall_score)

    # Human-readable attribution for transparency
    labels = {
        "engagement": "Product Engagement",
        "activity": "Login & Usage Frequency",
        "support": "Support Ticket Health",
        "satisfaction": "Customer Satisfaction (CSAT/NPS)",
        "payment": "Payment Reliability",
        "renewal": "Renewal Readiness",
        "interaction": "CSM Interaction Frequency",
    }
    details = {
        "engagement": f"{client.feature_adoption_rate:.1f}% feature adoption, {client.engagement_score:.1f} engagement index",
        "activity": f"{client.avg_weekly_logins:.1f} weekly logins vs {benchmark:.0f} {client.segment} target",
        "support": f"{len(recent_tickets)} tickets (90d), {len(open_tickets)} open, {sla_breaches} SLA breaches",
        "satisfaction": (
            f"Avg CSAT {avg_csat:.2f}/5" + (f", NPS {avg_nps:.1f}/10" if avg_nps is not None else "") + f" ({len(fb_pool)} responses)"
            if fb_pool else "No survey responses yet (neutral baseline 68)"
        ),
        "payment": f"Status: {client.payment_status.replace('_', ' ')}" + (
            f", {sum(1 for r in recent_rev if r.invoice_status == 'overdue')} overdue invoices" if recent_rev else ""
        ),
        "renewal": (
            f"Renewal overdue by {abs(days_to_renewal)}d" if days_to_renewal < 0
            else f"{days_to_renewal} days until renewal ({client.renewal_date.isoformat()})"
        ),
        "interaction": f"{len(recent_acts)} touchpoints (60d), last contact {days_since_last}d ago",
    }

    contributing_factors: List[Dict[str, Any]] = []
    for k, score in factor_values.items():
        weight = w[k]
        weighted_pts = round(score * weight, 2)
        impact = "positive" if score >= 78 else ("neutral" if score >= 60 else "negative")
        contributing_factors.append({
            "key": k,
            "label": labels[k],
            "score": score,
            "weight": weight,
            "weighted_points": weighted_pts,
            "impact": impact,
            "detail": details[k],
        })

    # Risk indicators
    risk_indicators: List[str] = []
    if engagement_factor < 55:
        risk_indicators.append(f"Low feature adoption ({client.feature_adoption_rate:.0f}%) signals under-utilization.")
    if activity_factor < 50:
        risk_indicators.append(f"Weekly login frequency ({client.avg_weekly_logins:.1f}) is well below {client.segment} benchmark ({benchmark:.0f}).")
    if high_open >= 1:
        risk_indicators.append(f"{high_open} open high/critical support ticket(s) awaiting resolution.")
    if sla_breaches >= 1:
        risk_indicators.append(f"{sla_breaches} SLA breach(es) recorded in the last 90 days.")
    if fb_pool and avg_csat is not None and avg_csat < 3.2:
        risk_indicators.append(f"Low average CSAT ({avg_csat:.2f}/5) indicates customer dissatisfaction.")
    if client.payment_status in ("delayed_30", "overdue_60"):
        risk_indicators.append(f"Payment delinquency ({client.payment_status.replace('_', ' ')}) raises commercial churn risk.")
    if 0 <= days_to_renewal <= 60 and overall_score < 72:
        risk_indicators.append(f"Renewal is {days_to_renewal} days away with below-healthy score ({overall_score:.1f}).")
    if days_since_last >= 30:
        risk_indicators.append(f"No CSM interaction logged in {days_since_last} days.")

    # Prioritized recommended actions
    recommended_actions: List[str] = []
    if high_open >= 1 or sla_breaches >= 1:
        recommended_actions.append("Escalate open high-priority tickets with Support Engineering and send an executive status update within 24h.")
    if client.payment_status in ("delayed_30", "overdue_60"):
        recommended_actions.append("Coordinate with Finance & Account Owner for a billing alignment call before renewal negotiations.")
    if engagement_factor < 60 or activity_factor < 55:
        recommended_actions.append("Schedule a targeted enablement & workflow adoption workshop covering unused high-value modules.")
    if fb_pool and avg_csat is not None and avg_csat < 3.5:
        recommended_actions.append("Run a root-cause listening session addressing negative feedback themes and share a 30-day action plan.")
    if 0 <= days_to_renewal <= 60:
        recommended_actions.append("Prepare an ROI-backed QBR / renewal readiness deck highlighting realized outcomes and next-year roadmap.")
    if days_since_last >= 21:
        recommended_actions.append("Log a proactive CSM check-in call with the primary stakeholder this week.")
    if not recommended_actions:
        recommended_actions.append("Maintain executive cadence and evaluate expansion/upsell readiness for the upcoming QBR.")

    return {
        "overall_score": overall_score,
        "category": category,
        "engagement_factor": engagement_factor,
        "activity_factor": activity_factor,
        "support_factor": support_factor,
        "satisfaction_factor": satisfaction_factor,
        "payment_factor": payment_factor,
        "renewal_factor": renewal_factor,
        "interaction_factor": interaction_factor,
        "factor_weights_json": w,
        "contributing_factors_json": contributing_factors,
        "risk_indicators_json": risk_indicators,
        "recommended_actions_json": recommended_actions,
        "score_date": ref_date,
    }


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def recalculate_client_health(
    db: Session,
    client_id: int,
    as_of: Optional[date] = None,
    commit: bool = True,
) -> ClientHealthScore:
    """Compute and persist a new current health score snapshot for one client."""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise ValueError(f"Client {client_id} not found")

    activities = db.query(ClientActivity).filter(ClientActivity.client_id == client_id).all()
    tickets = db.query(SupportTicket).filter(SupportTicket.client_id == client_id).all()
    feedbacks = db.query(Feedback).filter(Feedback.client_id == client_id).all()
    revenues = db.query(ClientRevenue).filter(ClientRevenue.client_id == client_id).all()

    result = compute_health_components(client, activities, tickets, feedbacks, revenues, as_of=as_of)

    db.query(ClientHealthScore).filter(
        ClientHealthScore.client_id == client_id,
        ClientHealthScore.is_current.is_(True),
    ).update({"is_current": False}, synchronize_session=False)

    record = ClientHealthScore(
        client_id=client_id,
        is_current=True,
        **result,
    )
    db.add(record)

    # Keep client engagement_score aligned cleanly with observed engagement factor? No—preserve raw input,
    # only reflect health category cleanly on dedicated health records.
    if commit:
        db.commit()
        db.refresh(record)
    else:
        db.flush()
    return record


def recalculate_all_health_scores(db: Session, as_of: Optional[date] = None) -> Tuple[int, Dict[str, int]]:
    clients = db.query(Client).all()
    counts = {"Healthy": 0, "Needs Attention": 0, "At Risk": 0}
    for c in clients:
        hs = recalculate_client_health(db, c.id, as_of=as_of, commit=False)
        counts[hs.category] = counts.get(hs.category, 0) + 1
    db.commit()
    return len(clients), counts
