from io import BytesIO
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_lecturer_or_admin
from app.models.enums import FeedbackSourceType
from app.models.user import User
from app.services.report_service import generate_feedback_report

router = APIRouter()


@router.get("/export")
def export_feedback_report(
    format: str = Query(
        "pdf",
        description="Export format: 'pdf' or 'excel'"
    ),
    course_id: Optional[int] = Query(
        None,
        ge=1,
        description="Optional filter by course ID"
    ),
    source_type: Optional[FeedbackSourceType] = Query(
        None,
        description="Optional filter by feedback source type"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_lecturer_or_admin),
):
    """
    Export a feedback report in PDF or Excel (.xlsx) format for meetings.
    - Lecturers export feedbacks scoped to their own taught courses / created surveys.
    - Admins can export across all feedbacks.
    """
    norm_fmt = format.strip().lower()
    if norm_fmt not in ("pdf", "excel"):
        raise HTTPException(
            status_code=400,
            detail="Invalid format. Choose 'pdf' or 'excel'."
        )

    content, media_type, filename = generate_feedback_report(
        db=db,
        current_user=current_user,
        report_format=norm_fmt,
        course_id=course_id,
        source_type=source_type,
    )

    return StreamingResponse(
        BytesIO(content),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
