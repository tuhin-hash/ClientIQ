from datetime import date
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import ReportHistory, User
from app.schemas.schemas import ReportGenerateRequest, ReportHistoryOut
from app.services.reports import (
    REPORT_TITLES,
    build_report_dataset,
    generate_and_record_report,
)

router = APIRouter(prefix="/reports", tags=["Reports & Exports"])


@router.get("/types")
def list_report_types(current_user: User = Depends(get_current_user)):
    return [{"id": k, "title": v} for k, v in REPORT_TITLES.items()]


@router.get("/preview")
def preview_report(
    report_type: str = Query(...),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if report_type not in REPORT_TITLES:
        raise HTTPException(status_code=400, detail="Unsupported report type.")
    headers, rows = build_report_dataset(db, report_type, date_from=date_from, date_to=date_to, segment=segment)
    return {
        "report_type": report_type,
        "title": REPORT_TITLES[report_type],
        "headers": headers,
        "total_rows": len(rows),
        "rows": rows[:50],
    }


@router.post("/generate")
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record, content, media_type, filename = generate_and_record_report(
        db,
        report_type=payload.report_type,
        fmt=payload.format,
        user=current_user,
        date_from=payload.date_from,
        date_to=payload.date_to,
        segment=payload.segment,
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Report-Id": str(record.id),
            "Access-Control-Expose-Headers": "Content-Disposition, X-Report-Id",
        },
    )


@router.get("/history", response_model=List[ReportHistoryOut])
def report_history(
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    users_map = {u.id: u.full_name for u in db.query(User).all()}
    rows = db.query(ReportHistory).order_by(desc(ReportHistory.created_at)).limit(limit).all()
    return [
        ReportHistoryOut(
            **ReportHistoryOut.model_validate(r).model_dump(exclude={"generated_by_name"}),
            generated_by_name=users_map.get(r.generated_by_id),
        )
        for r in rows
    ]


@router.get("/history/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(ReportHistory).filter(ReportHistory.id == report_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Report record not found.")
    if not rec.file_path or not Path(rec.file_path).exists():
        # Regenerate on demand if file was cleaned up
        _, content, media_type, filename = generate_and_record_report(
            db,
            report_type=rec.report_type,
            fmt=rec.format,
            user=current_user,
            date_from=rec.date_from,
            date_to=rec.date_to,
            segment=(rec.filters_json or {}).get("segment"),
        )
        return Response(content=content, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    p = Path(rec.file_path)
    media_map = {"csv": "text/csv", "pdf": "application/pdf", "json": "application/json"}
    return Response(
        content=p.read_bytes(),
        media_type=media_map.get(rec.format, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="{p.name}"'},
    )
