from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import require_admin
from app.models.user import User
from app.crud.crud_feedback import feedback_crud
from app.schemas.sentiment import SentimentBreakdownResponse
from app.schemas.trend import EntityTrendResponse
from app.schemas.dashboard import InstitutionDashboardResponse
from app.services.trend_service import get_entity_trends
from app.services.dashboard_service import get_institution_dashboard


router = APIRouter()


@router.get("/sentiment-breakdown", response_model=SentimentBreakdownResponse)
def get_sentiment_breakdown(
    category_type: str = Query(
        "course",
        description="Category to break down sentiment: 'course', 'service', or 'survey'"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    US4.2: Sentiment Breakdown by Category.
    - Breaks down AI sentiment scores across courses, services, or surveys.
    - Percentages are calculated ONLY from entries that already have a sentiment.
    - Handles categories without feedback with empty state ('has_data=False', 'No data', no percentages).
    - Access restricted to ADMIN role only.
    """
    category_type_norm = category_type.strip().lower()
    if category_type_norm not in ["course", "service", "survey"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid category_type. Choose from 'course', 'service', or 'survey'."
        )

    return feedback_crud.get_sentiment_breakdown(db, category_type=category_type_norm)


@router.get("/trends", response_model=EntityTrendResponse)
def get_trends_over_time(
    entity_type: str = Query(
        "course",
        description="Entity type to analyze over semesters: 'course' or 'service'"
    ),
    entity_id: int = Query(
        ...,
        ge=1,
        description="ID of the course or service"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Sprint 6 — Trend Analysis Over Time:
    - Aggregates sentiment and topic frequency across semesters for a selected course or service.
    - Semester boundaries follow the university academic calendar.
    - Requires at least two semesters of data (`has_sufficient_data=True`) to draw a trend.
    - Access restricted to ADMIN role only.
    """
    norm_type = entity_type.strip().lower()
    if norm_type not in ("course", "service"):
        raise HTTPException(
            status_code=400,
            detail="Invalid entity_type. Choose 'course' or 'service'."
        )

    result = get_entity_trends(db, entity_type=norm_type, entity_id=entity_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"{norm_type.capitalize()} with id={entity_id} not found."
        )
    return result


@router.get("/institution-dashboard", response_model=InstitutionDashboardResponse)
def get_admin_institution_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Sprint 6 — Institution-Wide Admin Dashboard:
    - Aggregated sentiment, department-by-department comparison, top topics,
      institution-wide semester trends, and flagged problem areas across all departments.
    - Access restricted to ADMIN role only.
    """
    return get_institution_dashboard(db)

