"""Grounded AI Client Success Intelligence Assistant.

Strictly separates VERIFIED DATABASE RECORDS from AI-GENERATED / HEURISTIC
RECOMMENDATIONS so ClientIQ never fabricates client metrics, events, or history.

Uses local Ollama (llama3.2:3b by default) when reachable and enabled.
Automatically falls back to a deterministic, evidence-based synthesis engine
when Ollama is offline or times out.
"""

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    AIRecommendation,
    ChurnPrediction,
    Client,
    ClientActivity,
    ClientHealthScore,
    Feedback,
    SupportTicket,
    Task,
    User,
)


def check_ollama_status() -> Dict[str, Any]:
    settings = get_settings()
    if not settings.ollama_enabled:
        return {"enabled": False, "available": False, "model": settings.ollama_model, "base_url": settings.ollama_base_url}
    try:
        with httpx.Client(timeout=2.5) as client:
            r = client.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags")
            if r.status_code == 200:
                models = [m.get("name", "") for m in r.json().get("models", [])]
                return {
                    "enabled": True,
                    "available": True,
                    "model": settings.ollama_model,
                    "installed_models": models,
                    "model_ready": any(settings.ollama_model.split(":")[0] in m for m in models),
                    "base_url": settings.ollama_base_url,
                }
    except Exception:
        pass
    return {"enabled": True, "available": False, "model": settings.ollama_model, "base_url": settings.ollama_base_url}


def _collect_client_facts(db: Session, client: Client) -> Dict[str, Any]:
    health = (
        db.query(ClientHealthScore)
        .filter(ClientHealthScore.client_id == client.id, ClientHealthScore.is_current.is_(True))
        .first()
    )
    churn = (
        db.query(ChurnPrediction)
        .filter(ChurnPrediction.client_id == client.id, ChurnPrediction.is_current.is_(True))
        .first()
    )
    activities = (
        db.query(ClientActivity)
        .filter(ClientActivity.client_id == client.id)
        .order_by(desc(ClientActivity.occurred_at))
        .limit(8)
        .all()
    )
    tickets = (
        db.query(SupportTicket)
        .filter(SupportTicket.client_id == client.id)
        .order_by(desc(SupportTicket.opened_at))
        .limit(10)
        .all()
    )
    feedbacks = (
        db.query(Feedback)
        .filter(Feedback.client_id == client.id)
        .order_by(desc(Feedback.submitted_at))
        .limit(8)
        .all()
    )
    open_tasks = (
        db.query(Task)
        .filter(Task.client_id == client.id, Task.status.in_(["pending", "in_progress"]))
        .order_by(Task.due_date.asc())
        .limit(6)
        .all()
    )

    open_tickets = [t for t in tickets if t.status in ("open", "in_progress")]
    sla_breaches = sum(1 for t in tickets if t.sla_breached)
    avg_csat = round(sum(f.csat_score for f in feedbacks) / len(feedbacks), 2) if feedbacks else None
    nps_vals = [f.nps_score for f in feedbacks if f.nps_score is not None]
    avg_nps = round(sum(nps_vals) / len(nps_vals), 1) if nps_vals else None
    neg_fb = [f for f in feedbacks if f.sentiment_label == "negative"]
    days_to_renewal = (client.renewal_date - date.today()).days
    renewal_phrase = (
        f"prior renewal {abs(days_to_renewal)}d past ({client.renewal_date.isoformat()}, account churned)"
        if client.status == "churned" and days_to_renewal < 0
        else f"renewal overdue by {abs(days_to_renewal)}d ({client.renewal_date.isoformat()})"
        if days_to_renewal < 0
        else f"{days_to_renewal} days until renewal ({client.renewal_date.isoformat()})"
    )

    return {
        "client_id": client.id,
        "code": client.code,
        "company_name": client.company_name,
        "industry": client.industry,
        "segment": client.segment,
        "ml_cluster": client.ml_cluster_label,
        "status": client.status,
        "mrr": float(client.monthly_recurring_revenue),
        "acv": float(client.annual_contract_value),
        "payment_status": client.payment_status,
        "avg_weekly_logins": round(client.avg_weekly_logins, 1),
        "feature_adoption_rate": round(client.feature_adoption_rate, 1),
        "engagement_score": round(client.engagement_score, 1),
        "onboarding_date": client.onboarding_date.isoformat(),
        "renewal_date": client.renewal_date.isoformat(),
        "days_to_renewal": days_to_renewal,
        "renewal_phrase": renewal_phrase,
        "owner_name": client.owner.full_name if client.owner else "Unassigned",
        "health_score": health.overall_score if health else None,
        "health_category": health.category if health else None,
        "health_risk_indicators": health.risk_indicators_json if health else [],
        "health_factors": health.contributing_factors_json if health else [],
        "churn_probability_pct": round(churn.churn_probability * 100.0, 1) if churn else None,
        "churn_risk_tier": churn.risk_tier if churn else None,
        "churn_top_factors": churn.top_factors_json[:4] if churn else [],
        "open_tickets_count": len(open_tickets),
        "sla_breaches_recent": sla_breaches,
        "recent_tickets": [
            {"number": t.ticket_number, "subject": t.subject, "priority": t.priority, "status": t.status, "sla_breached": t.sla_breached}
            for t in tickets[:4]
        ],
        "avg_csat": avg_csat,
        "avg_nps": avg_nps,
        "negative_feedback_count": len(neg_fb),
        "recent_feedback": [
            {"csat": f.csat_score, "nps": f.nps_score, "sentiment": f.sentiment_label, "category": f.category, "comment": f.comment[:180]}
            for f in feedbacks[:4]
        ],
        "recent_activities": [
            {"type": a.activity_type, "date": a.occurred_at.date().isoformat(), "subject": a.subject, "outcome": a.outcome}
            for a in activities[:5]
        ],
        "open_tasks": [
            {"title": tk.title, "priority": tk.priority, "due_date": tk.due_date.isoformat()}
            for tk in open_tasks
        ],
    }


def _collect_portfolio_dissatisfied(db: Session) -> Dict[str, Any]:
    neg_rows = (
        db.query(Feedback, Client)
        .join(Client, Client.id == Feedback.client_id)
        .filter(Feedback.sentiment_label == "negative")
        .order_by(desc(Feedback.submitted_at))
        .limit(40)
        .all()
    )
    grouped: Dict[int, Dict[str, Any]] = {}
    for fb, cl in neg_rows:
        entry = grouped.setdefault(
            cl.id,
            {
                "client_id": cl.id,
                "company_name": cl.company_name,
                "segment": cl.segment,
                "mrr": float(cl.monthly_recurring_revenue),
                "negative_count": 0,
                "lowest_csat": fb.csat_score,
                "categories": set(),
                "sample_comment": fb.comment[:160],
            },
        )
        entry["negative_count"] += 1
        entry["lowest_csat"] = min(entry["lowest_csat"], fb.csat_score)
        entry["categories"].add(fb.category)

    items = []
    for v in grouped.values():
        v["categories"] = sorted(v["categories"])
        items.append(v)
    items.sort(key=lambda x: (x["negative_count"], x["mrr"]), reverse=True)
    return {
        "total_negative_records_sampled": len(neg_rows),
        "dissatisfied_accounts_count": len(items),
        "accounts": items[:12],
    }


def _deterministic_synthesis(
    action_type: str,
    facts: Dict[str, Any],
    prompt: Optional[str] = None,
) -> Tuple[str, List[str]]:
    if action_type == "dissatisfied_scan":
        accounts = facts.get("accounts", [])
        lines = [
            f"### Dissatisfied Accounts Scan (Verified Database Records)",
            f"Found **{facts.get('dissatisfied_accounts_count', 0)} accounts** across the most recent **{facts.get('total_negative_records_sampled', 0)} negative feedback entries**.",
            "",
        ]
        suggestions: List[str] = []
        for acc in accounts[:8]:
            cats = ", ".join(acc["categories"])
            lines.append(
                f"- **{acc['company_name']}** ({acc['segment']}, ${acc['mrr']:,.0f} MRR) — "
                f"{acc['negative_count']} negative item(s), lowest CSAT {acc['lowest_csat']}/5, themes: `{cats}`.\n"
                f"  > \"{acc['sample_comment']}\""
            )
            suggestions.append(f"Schedule recovery outreach for {acc['company_name']} focusing on {cats}.")
        if not suggestions:
            suggestions.append("No negative feedback detected in the latest sample — continue regular CSAT monitoring.")
        return "\n".join(lines), suggestions[:6]

    name = facts["company_name"]
    hs = facts["health_score"]
    hcat = facts["health_category"] or "Unscored"
    churn_p = facts["churn_probability_pct"]
    churn_tier = facts["churn_risk_tier"] or "Unscored"
    suggestions: List[str] = []

    if facts["open_tickets_count"] > 0 or facts["sla_breaches_recent"] > 0:
        suggestions.append(f"Resolve {facts['open_tickets_count']} open support ticket(s) and brief {name} on root-cause prevention.")
    if facts["payment_status"] != "current":
        suggestions.append(f"Coordinate finance follow-up on payment status ({facts['payment_status'].replace('_', ' ')}).")
    if facts["feature_adoption_rate"] < 65:
        suggestions.append(f"Run an enablement session to lift feature adoption above 70% (currently {facts['feature_adoption_rate']}%).")
    ren_phrase = facts.get("renewal_phrase") or f"{facts['days_to_renewal']} days to renewal"
    if facts["days_to_renewal"] <= 60 and facts["status"] != "churned":
        suggestions.append(f"Initiate renewal readiness & ROI review ({ren_phrase}).")
    elif facts["status"] == "churned":
        suggestions.append(f"Conduct a win-back / churn post-mortem review ({ren_phrase}).")
    if facts["negative_feedback_count"] > 0:
        suggestions.append(f"Address {facts['negative_feedback_count']} negative feedback submission(s) during the next check-in.")
    if not suggestions:
        suggestions.append(f"Maintain QBR cadence with {name} and explore expansion opportunities.")

    header_stats = (
        f"**Account:** {name} ({facts['segment']} · {facts['industry']})  \n"
        f"**MRR / ACV:** ${facts['mrr']:,.0f} / ${facts['acv']:,.0f} · **Owner:** {facts['owner_name']}  \n"
        f"**Health Score:** {hs if hs is not None else 'N/A'}/100 ({hcat}) · "
        f"**ML Churn Risk:** {f'{churn_p}% ({churn_tier})' if churn_p is not None else 'N/A'}"
    )

    if action_type == "health_explanation":
        factor_lines = [
            f"- **{f['label']}:** {f['score']}/100 (weight {int(f['weight']*100)}%, contributes **{f['weighted_points']} pts**) — {f['detail']}"
            for f in facts.get("health_factors", [])
        ]
        risks = facts.get("health_risk_indicators", [])
        risk_block = "\n".join(f"- {r}" for r in risks) if risks else "- No major threshold breaches triggered."
        md = f"### Explainable Health Score Analysis — {name}\n\n{header_stats}\n\n#### Factor Breakdown\n" + "\n".join(factor_lines) + f"\n\n#### Triggered Risk Indicators\n{risk_block}"
        return md, suggestions

    if action_type == "churn_warning":
        tf_lines = [
            f"- **{f['label']}:** observed `{f['value']}` vs median `{f['median']}` ({f['direction'].replace('_', ' ')}, importance {f['importance']})"
            for f in facts.get("churn_top_factors", [])
        ]
        md = (
            f"### Churn Warning Signs — {name}\n\n{header_stats}\n\n"
            f"#### Top Model-Attributed Signals\n"
            + ("\n".join(tf_lines) if tf_lines else "- Run the churn prediction pipeline to populate factor attribution.")
            + f"\n\n#### Operational Check\n- Open tickets: **{facts['open_tickets_count']}** (SLA breaches: **{facts['sla_breaches_recent']}**)\n"
            f"- Recent CSAT: **{facts['avg_csat'] if facts['avg_csat'] is not None else 'N/A'}/5** · Avg NPS: **{facts['avg_nps'] if facts['avg_nps'] is not None else 'N/A'}/10**\n"
            f"- Payment status: **`{facts['payment_status']}`** · Days to renewal: **{facts['days_to_renewal']}**"
        )
        return md, suggestions

    if action_type == "retention_strategy":
        md = (
            f"### 30-60-90 Day Retention Strategy — {name}\n\n{header_stats}\n\n"
            f"**Days 1–30 (Stabilize):**\n"
            f"- Close {facts['open_tickets_count']} open ticket(s) and confirm SLA compliance.\n"
            f"- Resolve payment status (`{facts['payment_status']}`) and align expectations with {facts['owner_name']}.\n\n"
            f"**Days 31–60 (Drive Value):**\n"
            f"- Lift feature adoption from **{facts['feature_adoption_rate']}%** via targeted workflow coaching.\n"
            f"- Follow up on the {facts['negative_feedback_count']} recent negative feedback item(s) with measurable fixes.\n\n"
            f"**Days 61–90 (Secure Renewal):**\n"
            f"- Deliver an executive ROI summary ahead of the **{facts['renewal_date']}** renewal date ({facts['days_to_renewal']} days remaining)."
        )
        return md, suggestions

    if action_type == "interaction_summary":
        acts = facts.get("recent_activities", [])
        act_lines = [
            f"- **{a['date']} · {a['type'].upper()}:** {a['subject']}" + (f" *(outcome: {a['outcome']})*" if a["outcome"] else "")
            for a in acts
        ]
        md = (
            f"### Interaction History Summary — {name}\n\n{header_stats}\n\n"
            f"#### Recent Verified Touchpoints\n"
            + ("\n".join(act_lines) if act_lines else "- No interactions have been logged for this account yet.")
            + f"\n\n#### Open Follow-Up Tasks ({len(facts.get('open_tasks', []))})\n"
            + ("\n".join(f"- {t['title']} *(due {t['due_date']}, {t['priority']})*" for t in facts.get("open_tasks", [])) or "- None currently pending.")
        )
        return md, suggestions

    if action_type == "meeting_brief":
        fb_lines = [
            f"- CSAT {f['csat']}/5 ({f['sentiment']}, `{f['category']}`): \"{f['comment']}\""
            for f in facts.get("recent_feedback", [])[:3]
        ]
        tk_lines = [
            f"- `{t['number']}` ({t['priority']}, {t['status']}): {t['subject']}"
            for t in facts.get("recent_tickets", [])[:3]
        ]
        md = (
            f"### Meeting Preparation Brief — {name}\n\n{header_stats}\n\n"
            f"#### Key Talking Points (Grounded in Records)\n"
            f"1. **Adoption & Usage:** {facts['avg_weekly_logins']} weekly logins; {facts['feature_adoption_rate']}% feature adoption.\n"
            f"2. **Commercial Context:** Renewal timeline — **{ren_phrase}**; payment status `{facts['payment_status']}`.\n"
            f"3. **Customer Voice:** Avg CSAT **{facts['avg_csat'] or 'N/A'}/5**, NPS **{facts['avg_nps'] or 'N/A'}/10**.\n\n"
            f"#### Recent Feedback\n" + ("\n".join(fb_lines) if fb_lines else "- No recent feedback recorded.")
            + "\n\n#### Recent Support Tickets\n" + ("\n".join(tk_lines) if tk_lines else "- No recent tickets recorded.")
        )
        return md, suggestions

    if action_type == "follow_up":
        md = (
            f"### Recommended Follow-Up Plan — {name}\n\n{header_stats}\n\n"
            f"Based strictly on current PostgreSQL records, prioritize these next actions:\n"
            + "\n".join(f"{i+1}. {s}" for i, s in enumerate(suggestions))
        )
        return md, suggestions

    # client_summary or custom_qa
    question_note = f"\n\n**Question:** {prompt}\n" if prompt else ""
    md = (
        f"### Executive Account Brief — {name}\n\n{header_stats}{question_note}\n"
        f"- **Usage:** {facts['avg_weekly_logins']} weekly logins · {facts['feature_adoption_rate']}% adoption · ML Cluster: `{facts['ml_cluster'] or 'Unassigned'}`\n"
        f"- **Support:** {facts['open_tickets_count']} open ticket(s), {facts['sla_breaches_recent']} recent SLA breach(es)\n"
        f"- **Sentiment:** CSAT {facts['avg_csat'] if facts['avg_csat'] is not None else 'N/A'}/5 · NPS {facts['avg_nps'] if facts['avg_nps'] is not None else 'N/A'}/10 · {facts['negative_feedback_count']} negative recent comment(s)\n"
        f"- **Renewal:** {facts['renewal_date']} ({facts['days_to_renewal']} days) · Payment status `{facts['payment_status']}`\n\n"
        f"#### Evidence-Based Recommendations\n" + "\n".join(f"- {s}" for s in suggestions)
    )
    return md, suggestions


def _try_ollama_generate(action_type: str, facts: Dict[str, Any], prompt: Optional[str]) -> Optional[Tuple[str, str]]:
    settings = get_settings()
    if not settings.ollama_enabled:
        return None

    system_rules = (
        "You are ClientIQ, an enterprise Customer Success Intelligence assistant. "
        "STRICT GROUNDING RULE: Use ONLY the verified database facts provided in JSON below. "
        "Never invent metrics, dates, names, tickets, or quotes that are not present in the JSON. "
        "Format your answer concisely in clean Markdown with headings and bullet points. "
        "Clearly label recommendations as AI-generated suggestions."
    )
    user_task = prompt or f"Generate a concise '{action_type.replace('_', ' ')}' report using only the verified JSON facts."
    full_prompt = f"{system_rules}\n\nTask: {user_task}\n\nVerified Database Facts (JSON):\n{facts}\n"

    try:
        with httpx.Client(timeout=settings.ollama_timeout_seconds) as client:
            resp = client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {"temperature": 0.2, "num_predict": 450},
                },
            )
            if resp.status_code == 200:
                text = resp.json().get("response", "").strip()
                if len(text) >= 40:
                    return text, settings.ollama_model
    except Exception:
        return None
    return None


def generate_ai_recommendation(
    db: Session,
    action_type: str,
    user: Optional[User],
    client_id: Optional[int] = None,
    prompt: Optional[str] = None,
) -> AIRecommendation:
    if action_type == "dissatisfied_scan" and not client_id:
        facts = _collect_portfolio_dissatisfied(db)
        client_obj = None
    else:
        if not client_id:
            # Default to highest-risk active client if user didn't pick one
            top_churn = (
                db.query(ChurnPrediction)
                .join(Client, Client.id == ChurnPrediction.client_id)
                .filter(ChurnPrediction.is_current.is_(True), Client.status != "churned")
                .order_by(desc(ChurnPrediction.churn_probability))
                .first()
            )
            client_obj = top_churn.client if top_churn else db.query(Client).first()
            if not client_obj:
                raise ValueError("No clients available in database")
            client_id = client_obj.id
        else:
            client_obj = db.query(Client).filter(Client.id == client_id).first()
            if not client_obj:
                raise ValueError(f"Client {client_id} not found")
        facts = _collect_client_facts(db, client_obj)

    det_md, suggestions = _deterministic_synthesis(action_type, facts, prompt=prompt)

    ollama_out = _try_ollama_generate(action_type, facts, prompt)
    if ollama_out:
        response_md, model_name = ollama_out
        engine_used = "ollama"
    else:
        response_md = det_md
        model_name = "deterministic-evidence-v1"
        engine_used = "deterministic_fallback"

    rec = AIRecommendation(
        client_id=client_obj.id if client_obj else None,
        user_id=user.id if user else None,
        action_type=action_type,
        prompt=prompt,
        response_markdown=response_md,
        verified_facts_json=facts,
        suggestions_json=suggestions,
        engine_used=engine_used,
        model_name=model_name,
        is_ai_generated=True,
        created_at=datetime.now(timezone.utc),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
