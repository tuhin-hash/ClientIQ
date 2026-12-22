"""Reports & Export Engine (CSV, PDF via ReportLab, JSON) with persistent report_history."""

import csv
import io
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    ChurnPrediction,
    Client,
    ClientActivity,
    ClientHealthScore,
    ClientRevenue,
    Feedback,
    ReportHistory,
    User,
)

REPORT_TITLES = {
    "client_health": "Client Health Portfolio Report",
    "churn_risk": "Customer Churn Risk Report",
    "retention": "Customer Retention & Renewal Report",
    "satisfaction": "Customer Satisfaction & Feedback Report",
    "revenue": "Recurring Revenue & Billing Report",
    "account_activity": "Account Activity & Engagement Report",
}


def build_report_dataset(
    db: Session,
    report_type: str,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    segment: Optional[str] = None,
) -> Tuple[List[str], List[Dict[str, Any]]]:
    client_q = db.query(Client)
    if segment:
        client_q = client_q.filter(Client.segment == segment)
    clients = client_q.order_by(Client.company_name.asc()).all()
    client_map = {c.id: c for c in clients}
    client_ids = set(client_map.keys())

    if report_type == "client_health":
        headers = ["Code", "Company", "Segment", "Industry", "Status", "Health Score", "Category", "Engagement", "Support", "Satisfaction", "Payment", "Renewal Date"]
        hs_map = {
            h.client_id: h
            for h in db.query(ClientHealthScore).filter(ClientHealthScore.is_current.is_(True)).all()
            if h.client_id in client_ids
        }
        rows = []
        for c in clients:
            h = hs_map.get(c.id)
            if date_from and h and h.score_date < date_from:
                continue
            if date_to and h and h.score_date > date_to:
                continue
            rows.append({
                "Code": c.code,
                "Company": c.company_name,
                "Segment": c.segment,
                "Industry": c.industry,
                "Status": c.status,
                "Health Score": round(h.overall_score, 1) if h else "",
                "Category": h.category if h else "Unscored",
                "Engagement": round(h.engagement_factor, 1) if h else "",
                "Support": round(h.support_factor, 1) if h else "",
                "Satisfaction": round(h.satisfaction_factor, 1) if h else "",
                "Payment": round(h.payment_factor, 1) if h else "",
                "Renewal Date": c.renewal_date.isoformat(),
            })
        return headers, rows

    if report_type == "churn_risk":
        headers = ["Code", "Company", "Segment", "Status", "MRR ($)", "Churn Prob (%)", "Risk Tier", "Model", "Top Signal"]
        cp_map = {
            p.client_id: p
            for p in db.query(ChurnPrediction).filter(ChurnPrediction.is_current.is_(True)).all()
            if p.client_id in client_ids
        }
        rows = []
        for c in clients:
            p = cp_map.get(c.id)
            if not p:
                continue
            top = p.top_factors_json[0]["label"] if p.top_factors_json else "N/A"
            rows.append({
                "Code": c.code,
                "Company": c.company_name,
                "Segment": c.segment,
                "Status": c.status,
                "MRR ($)": round(float(c.monthly_recurring_revenue), 2),
                "Churn Prob (%)": round(p.churn_probability * 100.0, 1),
                "Risk Tier": p.risk_tier,
                "Model": p.model_name,
                "Top Signal": top,
            })
        rows.sort(key=lambda r: float(r["Churn Prob (%)"]), reverse=True)
        return headers, rows

    if report_type == "retention":
        headers = ["Code", "Company", "Segment", "Status", "Onboarding", "Renewal Date", "Churn Date", "ACV ($)", "Payment Status"]
        rows = []
        for c in clients:
            if date_from and c.renewal_date < date_from:
                continue
            if date_to and c.renewal_date > date_to:
                continue
            rows.append({
                "Code": c.code,
                "Company": c.company_name,
                "Segment": c.segment,
                "Status": c.status,
                "Onboarding": c.onboarding_date.isoformat(),
                "Renewal Date": c.renewal_date.isoformat(),
                "Churn Date": c.churn_date.isoformat() if c.churn_date else "",
                "ACV ($)": round(float(c.annual_contract_value), 2),
                "Payment Status": c.payment_status,
            })
        return headers, rows

    if report_type == "satisfaction":
        headers = ["Date", "Company", "Segment", "Channel", "CSAT (1-5)", "NPS (0-10)", "Category", "Sentiment", "Score", "Comment"]
        q = db.query(Feedback).order_by(desc(Feedback.submitted_at))
        rows = []
        for f in q.limit(600).all():
            if f.client_id not in client_ids:
                continue
            d = f.submitted_at.date()
            if date_from and d < date_from:
                continue
            if date_to and d > date_to:
                continue
            c = client_map[f.client_id]
            rows.append({
                "Date": d.isoformat(),
                "Company": c.company_name,
                "Segment": c.segment,
                "Channel": f.channel,
                "CSAT (1-5)": f.csat_score,
                "NPS (0-10)": "" if f.nps_score is None else f.nps_score,
                "Category": f.category,
                "Sentiment": f.sentiment_label,
                "Score": f.sentiment_score,
                "Comment": f.comment[:120],
            })
        return headers, rows

    if report_type == "revenue":
        headers = ["Period", "Company", "Segment", "MRR ($)", "Expansion ($)", "Contraction ($)", "Invoice Status", "Days Late"]
        q = db.query(ClientRevenue).order_by(desc(ClientRevenue.period_month))
        rows = []
        for r in q.limit(1000).all():
            if r.client_id not in client_ids:
                continue
            if date_from and r.period_month < date_from:
                continue
            if date_to and r.period_month > date_to:
                continue
            c = client_map[r.client_id]
            rows.append({
                "Period": r.period_month.isoformat(),
                "Company": c.company_name,
                "Segment": c.segment,
                "MRR ($)": round(float(r.mrr_amount), 2),
                "Expansion ($)": round(float(r.expansion_amount), 2),
                "Contraction ($)": round(float(r.contraction_amount), 2),
                "Invoice Status": r.invoice_status,
                "Days Late": r.days_late,
            })
        return headers, rows

    # account_activity
    headers = ["Date", "Company", "Segment", "Type", "Subject", "Outcome", "Sentiment"]
    q = db.query(ClientActivity).order_by(desc(ClientActivity.occurred_at))
    rows = []
    for a in q.limit(600).all():
        if a.client_id not in client_ids:
            continue
        d = a.occurred_at.date()
        if date_from and d < date_from:
            continue
        if date_to and d > date_to:
            continue
        c = client_map[a.client_id]
        rows.append({
            "Date": d.isoformat(),
            "Company": c.company_name,
            "Segment": c.segment,
            "Type": a.activity_type,
            "Subject": a.subject,
            "Outcome": a.outcome or "",
            "Sentiment": a.sentiment_hint or "",
        })
    return headers, rows


def _render_csv_bytes(headers: List[str], rows: List[Dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=headers)
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    return buf.getvalue().encode("utf-8")


def _render_pdf_bytes(title: str, headers: List[str], rows: List[Dict[str, Any]], meta_line: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=1.2 * cm,
        rightMargin=1.2 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ClientIQTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "ClientIQSub",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=7, leading=8.5)

    elements = [
        Paragraph(f"ClientIQ — {title}", title_style),
        Paragraph(meta_line, sub_style),
    ]

    display_rows = rows[:80]  # Keep PDF crisp & readable
    data = [[Paragraph(f"<b>{h}</b>", cell_style) for h in headers]]
    for r in display_rows:
        data.append([Paragraph(str(r.get(h, ""))[:85], cell_style) for h in headers])

    col_width = (landscape(A4)[0] - 2.4 * cm) / max(len(headers), 1)
    table = Table(data, colWidths=[col_width] * len(headers), repeatRows=1)
    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D9488")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    elements.append(table)
    if len(rows) > 80:
        elements.append(Spacer(1, 8))
        elements.append(Paragraph(f"Showing first 80 of {len(rows)} rows. Use CSV export for the complete dataset.", sub_style))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph("Disclosure: Generated from synthetic PostgreSQL 14 demonstration records.", sub_style))
    doc.build(elements)
    return buf.getvalue()


def generate_and_record_report(
    db: Session,
    report_type: str,
    fmt: str,
    user: Optional[User],
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    segment: Optional[str] = None,
) -> Tuple[ReportHistory, bytes, str, str]:
    headers, rows = build_report_dataset(db, report_type, date_from=date_from, date_to=date_to, segment=segment)
    title = REPORT_TITLES.get(report_type, report_type)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_id = uuid.uuid4().hex[:6]
    filename = f"clientiq_{report_type}_{stamp}_{safe_id}.{fmt}"
    reports_dir = Path(get_settings().reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    file_path = reports_dir / filename

    if fmt == "csv":
        content = _render_csv_bytes(headers, rows)
        media_type = "text/csv"
    elif fmt == "pdf":
        meta = (
            f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · "
            f"Rows: {len(rows)} · Date Filter: {date_from or 'All'} to {date_to or 'All'} · "
            f"Segment: {segment or 'All'}"
        )
        content = _render_pdf_bytes(title, headers, rows, meta)
        media_type = "application/pdf"
    else:
        import json
        content = json.dumps({"title": title, "headers": headers, "rows": rows}, indent=2, default=str).encode("utf-8")
        media_type = "application/json"

    file_path.write_bytes(content)

    record = ReportHistory(
        generated_by_id=user.id if user else None,
        report_type=report_type,
        title=title,
        format=fmt,
        date_from=date_from,
        date_to=date_to,
        filters_json={"segment": segment} if segment else {},
        row_count=len(rows),
        file_size_bytes=len(content),
        file_path=str(file_path),
        status="completed",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record, content, media_type, filename
