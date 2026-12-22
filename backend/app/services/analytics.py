"""Executive Dashboard & Portfolio Analytics Service.

All figures are computed live from PostgreSQL 14 records — zero hardcoded metrics.
"""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.models.entities import (
    ChurnPrediction,
    Client,
    ClientActivity,
    ClientHealthScore,
    ClientRevenue,
    Feedback,
    SupportTicket,
    Task,
)


def _d2f(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, Decimal):
        return float(val)
    return float(val)


def get_executive_dashboard(db: Session) -> Dict[str, Any]:
    today = date.today()
    clients = db.query(Client).all()
    total_clients = len(clients)
    active_clients = sum(1 for c in clients if c.status in ("active", "onboarding", "at_risk"))
    churned_clients = sum(1 for c in clients if c.status == "churned")
    paused_clients = sum(1 for c in clients if c.status == "paused")

    # Current health scores
    health_rows = (
        db.query(ClientHealthScore)
        .filter(ClientHealthScore.is_current.is_(True))
        .all()
    )
    health_by_client = {h.client_id: h for h in health_rows}
    non_churned_health = [
        health_by_client[c.id]
        for c in clients
        if c.status != "churned" and c.id in health_by_client
    ]

    healthy_count = sum(1 for h in non_churned_health if h.category == "Healthy")
    needs_attention_count = sum(1 for h in non_churned_health if h.category == "Needs Attention")
    at_risk_count = sum(1 for h in non_churned_health if h.category == "At Risk")

    avg_health = (
        round(sum(h.overall_score for h in non_churned_health) / len(non_churned_health), 1)
        if non_churned_health
        else 0.0
    )

    churn_rate = round((churned_clients / total_clients) * 100.0, 2) if total_clients else 0.0
    retention_rate = round(100.0 - churn_rate, 2) if total_clients else 0.0

    # Revenue (active portfolio)
    total_mrr = sum(_d2f(c.monthly_recurring_revenue) for c in clients if c.status != "churned")
    total_arr = total_mrr * 12.0
    total_acv = sum(_d2f(c.annual_contract_value) for c in clients if c.status != "churned")

    # CSAT / NPS from recent 180 days (or all if fewer)
    cutoff_180 = datetime.now(timezone.utc) - timedelta(days=180)
    fb_recent = db.query(Feedback).filter(Feedback.submitted_at >= cutoff_180).all()
    if not fb_recent:
        fb_recent = db.query(Feedback).all()
    avg_csat = round(sum(f.csat_score for f in fb_recent) / len(fb_recent), 2) if fb_recent else 0.0
    nps_vals = [f.nps_score for f in fb_recent if f.nps_score is not None]
    if nps_vals:
        promoters = sum(1 for v in nps_vals if v >= 9)
        detractors = sum(1 for v in nps_vals if v <= 6)
        nps_score = round(((promoters - detractors) / len(nps_vals)) * 100.0, 1)
    else:
        nps_score = 0.0

    # Upcoming follow-ups (next 14 days) and overdue tasks
    upcoming_end = today + timedelta(days=14)
    open_tasks = (
        db.query(Task, Client)
        .join(Client, Client.id == Task.client_id)
        .filter(Task.status.in_(["pending", "in_progress"]))
        .all()
    )
    upcoming_follow_ups = sum(1 for tk, _ in open_tasks if today <= tk.due_date <= upcoming_end)
    overdue_tasks = sum(1 for tk, _ in open_tasks if tk.due_date < today)

    # Renewals in next 60 days
    renewals_60d = [
        c for c in clients
        if c.status != "churned" and today <= c.renewal_date <= (today + timedelta(days=60))
    ]
    revenue_at_renewal_60d = sum(_d2f(c.annual_contract_value) for c in renewals_60d)

    # Open critical/high tickets
    open_tickets_total = db.query(func.count(SupportTicket.id)).filter(
        SupportTicket.status.in_(["open", "in_progress"])
    ).scalar() or 0

    # Health distribution chart data
    health_distribution = [
        {"name": "Healthy", "range": "80–100", "count": healthy_count, "color": "#10B981"},
        {"name": "Needs Attention", "range": "60–79", "count": needs_attention_count, "color": "#F59E0B"},
        {"name": "At Risk", "range": "0–59", "count": at_risk_count, "color": "#EF4444"},
    ]

    # Retention & Churn monthly trends derived from Client onboarding/churn dates + revenue months
    month_starts: List[date] = []
    cur = today.replace(day=1)
    for i in range(11, -1, -1):
        m_date = (cur - timedelta(days=i * 30)).replace(day=1)
        if m_date not in month_starts:
            month_starts.append(m_date)
    # Deduplicate cleanly by generating exact calendar months
    month_starts = []
    y, m = today.year, today.month
    for _ in range(12):
        month_starts.append(date(y, m, 1))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    month_starts.reverse()

    # Pre-aggregate MRR per month from client_revenue
    rev_by_month = dict(
        db.query(ClientRevenue.period_month, func.sum(ClientRevenue.mrr_amount))
        .group_by(ClientRevenue.period_month)
        .all()
    )

    retention_churn_trends = []
    for ms in month_starts:
        # Next month boundary
        if ms.month == 12:
            me = date(ms.year + 1, 1, 1) - timedelta(days=1)
        else:
            me = date(ms.year, ms.month + 1, 1) - timedelta(days=1)
        cohort_total = sum(1 for c in clients if c.onboarding_date <= me)
        churned_in_month = sum(1 for c in clients if c.churn_date and ms <= c.churn_date <= me)
        active_at_end = sum(
            1 for c in clients
            if c.onboarding_date <= me and (c.churn_date is None or c.churn_date > me)
        )
        m_churn = round((churned_in_month / max(cohort_total, 1)) * 100.0, 2)
        m_retention = round((active_at_end / max(cohort_total, 1)) * 100.0, 2)
        retention_churn_trends.append({
            "month": ms.strftime("%b %y"),
            "period": ms.isoformat(),
            "active_clients": active_at_end,
            "churned_clients": churned_in_month,
            "churn_rate": m_churn,
            "retention_rate": m_retention,
            "mrr": round(_d2f(rev_by_month.get(ms, 0.0)), 2),
        })

    # Revenue by client segment (active portfolio)
    seg_totals: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"segment": "", "clients": 0, "mrr": 0.0, "acv": 0.0, "avg_health_sum": 0.0, "health_n": 0}
    )
    for c in clients:
        if c.status == "churned":
            continue
        s = seg_totals[c.segment]
        s["segment"] = c.segment
        s["clients"] += 1
        s["mrr"] += _d2f(c.monthly_recurring_revenue)
        s["acv"] += _d2f(c.annual_contract_value)
        if c.id in health_by_client:
            s["avg_health_sum"] += health_by_client[c.id].overall_score
            s["health_n"] += 1

    segment_order = ["Enterprise", "Mid-Market", "Growth", "SMB"]
    revenue_by_segment = []
    for seg in segment_order:
        if seg in seg_totals:
            s = seg_totals[seg]
            revenue_by_segment.append({
                "segment": seg,
                "clients": s["clients"],
                "mrr": round(s["mrr"], 2),
                "acv": round(s["acv"], 2),
                "avg_health": round(s["avg_health_sum"] / s["health_n"], 1) if s["health_n"] else 0.0,
            })

    # ML churn risk distribution (non-churned accounts)
    churn_preds = {
        cp.client_id: cp
        for cp in db.query(ChurnPrediction).filter(ChurnPrediction.is_current.is_(True)).all()
    }
    churn_tiers = {"High": 0, "Medium": 0, "Low": 0}
    for c in clients:
        if c.status != "churned" and c.id in churn_preds:
            churn_tiers[churn_preds[c.id].risk_tier] = churn_tiers.get(churn_preds[c.id].risk_tier, 0) + 1

    # Recent activities (top 8)
    recent_act_rows = (
        db.query(ClientActivity, Client)
        .join(Client, Client.id == ClientActivity.client_id)
        .order_by(desc(ClientActivity.occurred_at))
        .limit(8)
        .all()
    )
    recent_activities = [
        {
            "id": a.id,
            "client_id": c.id,
            "client_name": c.company_name,
            "activity_type": a.activity_type,
            "subject": a.subject,
            "outcome": a.outcome,
            "sentiment_hint": a.sentiment_hint,
            "occurred_at": a.occurred_at.isoformat(),
        }
        for a, c in recent_act_rows
    ]

    # Priority Action List (ranked active accounts needing immediate CSM attention)
    priority_candidates = []
    for c in clients:
        if c.status == "churned":
            continue
        hs = health_by_client.get(c.id)
        cp = churn_preds.get(c.id)
        score = hs.overall_score if hs else 70.0
        prob = cp.churn_probability if cp else 0.2
        days_to_ren = (c.renewal_date - today).days
        urgency = (100.0 - score) * 0.55 + (prob * 100.0) * 0.45 + (18.0 if 0 <= days_to_ren <= 45 else 0.0)
        if score < 70 or prob >= 0.5 or c.payment_status in ("delayed_30", "overdue_60"):
            reason = (
                hs.risk_indicators_json[0]
                if hs and hs.risk_indicators_json
                else f"Churn probability {prob*100:.0f}%"
            )
            priority_candidates.append({
                "client_id": c.id,
                "company_name": c.company_name,
                "segment": c.segment,
                "mrr": round(_d2f(c.monthly_recurring_revenue), 2),
                "health_score": round(score, 1),
                "health_category": hs.category if hs else "Unscored",
                "churn_probability": round(prob * 100.0, 1),
                "churn_risk_tier": cp.risk_tier if cp else "Unscored",
                "days_to_renewal": days_to_ren,
                "payment_status": c.payment_status,
                "primary_reason": reason,
                "recommended_action": (
                    hs.recommended_actions_json[0]
                    if hs and hs.recommended_actions_json
                    else "Schedule executive check-in."
                ),
                "urgency_index": round(urgency, 1),
            })
    priority_candidates.sort(key=lambda x: x["urgency_index"], reverse=True)

    return {
        "kpis": {
            "total_clients": total_clients,
            "active_clients": active_clients,
            "churned_clients": churned_clients,
            "paused_clients": paused_clients,
            "healthy_clients": healthy_count,
            "needs_attention_clients": needs_attention_count,
            "at_risk_clients": at_risk_count,
            "churn_rate_pct": churn_rate,
            "retention_rate_pct": retention_rate,
            "avg_health_score": avg_health,
            "total_mrr": round(total_mrr, 2),
            "total_arr": round(total_arr, 2),
            "total_acv": round(total_acv, 2),
            "avg_csat": avg_csat,
            "nps_score": nps_score,
            "upcoming_follow_ups": upcoming_follow_ups,
            "overdue_tasks": overdue_tasks,
            "open_tickets": open_tickets_total,
            "renewals_next_60d": len(renewals_60d),
            "revenue_at_renewal_60d": round(revenue_at_renewal_60d, 2),
        },
        "health_distribution": health_distribution,
        "churn_risk_distribution": [
            {"tier": "High", "count": churn_tiers.get("High", 0), "color": "#EF4444"},
            {"tier": "Medium", "count": churn_tiers.get("Medium", 0), "color": "#F59E0B"},
            {"tier": "Low", "count": churn_tiers.get("Low", 0), "color": "#10B981"},
        ],
        "retention_churn_trends": retention_churn_trends,
        "revenue_by_segment": revenue_by_segment,
        "recent_activities": recent_activities,
        "priority_actions": priority_candidates[:8],
        "data_disclosure": "Synthetic demonstration dataset generated in PostgreSQL 14 for portfolio evaluation.",
    }
