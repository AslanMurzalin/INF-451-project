from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_any_authenticated, require_lecturer_or_admin
from app.models.user import User
from app.schemas.notification import ReminderDispatchResponse, UpcomingSurveyReminderItem
from app.services.reminder_service import (
    check_and_send_survey_reminders,
    get_upcoming_surveys_for_user,
)

router = APIRouter()


@router.post("/reminders/send", response_model=ReminderDispatchResponse)
def send_deadline_reminders(
    hours_before: Optional[int] = Query(
        None,
        ge=1,
        le=336,
        description="Send reminders for active surveys ending within this many hours",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_lecturer_or_admin),
):
    """
    Trigger FastMail deadline reminder emails for students who haven't submitted
    feedback for surveys/evaluations ending soon.
    """
    result = check_and_send_survey_reminders(db, hours_before=hours_before)
    return ReminderDispatchResponse(**result)


@router.get("/reminders/upcoming", response_model=List[UpcomingSurveyReminderItem])
def list_upcoming_survey_deadlines(
    hours_before: Optional[int] = Query(
        None,
        ge=1,
        le=336,
        description="Window in hours to look ahead for upcoming deadlines",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_authenticated),
):
    """List active surveys approaching their deadline and whether the user has submitted."""
    return get_upcoming_surveys_for_user(db, user=current_user, hours_before=hours_before)
