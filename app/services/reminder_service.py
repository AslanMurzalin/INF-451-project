from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.enrollment import CourseEnrollment
from app.models.enums import UserRole
from app.models.feedback import Feedback
from app.models.reminder_log import SurveyReminderLog
from app.models.survey import Survey
from app.models.user import User
from app.schemas.notification import UpcomingSurveyReminderItem
from app.services.email_service import build_survey_reminder_html, send_email_sync


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get_target_students_for_survey(db: Session, survey: Survey) -> List[User]:
    """
    If the survey is linked to a course and has enrolled students, target those students.
    Otherwise target all students in the system.
    """
    if survey.course_id is not None:
        enrolled_student_ids = [
            row[0]
            for row in db.query(CourseEnrollment.student_id)
            .filter(CourseEnrollment.course_id == survey.course_id)
            .all()
        ]
        if enrolled_student_ids:
            return (
                db.query(User)
                .filter(
                    User.user_id.in_(enrolled_student_ids),
                    User.role == UserRole.STUDENT,
                )
                .all()
            )

    return db.query(User).filter(User.role == UserRole.STUDENT).all()


def check_and_send_survey_reminders(
    db: Session,
    hours_before: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Find active surveys whose deadline is within `hours_before` hours and email
    students who have neither submitted feedback nor already received a reminder.
    """
    window_hours = hours_before if hours_before is not None else settings.REMINDER_HOURS_BEFORE_DEADLINE
    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(hours=window_hours)

    all_surveys = db.query(Survey).all()
    upcoming_surveys = [
        s for s in all_surveys
        if _ensure_utc(s.start_date) <= now < _ensure_utc(s.end_date) <= cutoff
    ]

    reminders_sent = 0
    recipients: List[str] = []

    for survey in upcoming_surveys:
        students = _get_target_students_for_survey(db, survey)
        if not students:
            continue

        submitted_user_ids = {
            row[0]
            for row in db.query(Feedback.user_id)
            .filter(
                Feedback.survey_id == survey.survey_id,
                Feedback.user_id.isnot(None),
            )
            .all()
        }
        already_reminded_ids = {
            row[0]
            for row in db.query(SurveyReminderLog.user_id)
            .filter(SurveyReminderLog.survey_id == survey.survey_id)
            .all()
        }

        end_utc = _ensure_utc(survey.end_date)
        hours_remaining = max(0.1, (end_utc - now).total_seconds() / 3600.0)

        for student in students:
            if student.user_id in submitted_user_ids or student.user_id in already_reminded_ids:
                continue

            subject = f"Reminder: '{survey.title}' deadline is approaching"
            html_body = build_survey_reminder_html(
                student_name=student.full_name,
                survey_title=survey.title,
                end_date=end_utc,
                hours_remaining=hours_remaining,
            )
            sent = send_email_sync([student.email], subject, html_body)
            if sent:
                log = SurveyReminderLog(survey_id=survey.survey_id, user_id=student.user_id)
                db.add(log)
                reminders_sent += 1
                recipients.append(student.email)

    if reminders_sent > 0:
        db.commit()

    return {
        "surveys_checked": len(upcoming_surveys),
        "reminders_sent": reminders_sent,
        "recipients": recipients,
    }


def get_upcoming_surveys_for_user(
    db: Session,
    user: User,
    hours_before: Optional[int] = None,
) -> List[UpcomingSurveyReminderItem]:
    """Return active surveys due within `hours_before` hours with submission & reminder status."""
    window_hours = hours_before if hours_before is not None else settings.REMINDER_HOURS_BEFORE_DEADLINE
    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(hours=window_hours)

    surveys = db.query(Survey).all()
    items: List[UpcomingSurveyReminderItem] = []

    for survey in surveys:
        start_utc = _ensure_utc(survey.start_date)
        end_utc = _ensure_utc(survey.end_date)
        if not (start_utc <= now < end_utc <= cutoff):
            continue

        submitted = (
            db.query(Feedback.feedback_id)
            .filter(Feedback.survey_id == survey.survey_id, Feedback.user_id == user.user_id)
            .first()
            is not None
        )
        reminded = (
            db.query(SurveyReminderLog.log_id)
            .filter(SurveyReminderLog.survey_id == survey.survey_id, SurveyReminderLog.user_id == user.user_id)
            .first()
            is not None
        )
        items.append(
            UpcomingSurveyReminderItem(
                survey_id=survey.survey_id,
                title=survey.title,
                source_type=survey.source_type,
                end_date=end_utc,
                hours_remaining=round((end_utc - now).total_seconds() / 3600.0, 2),
                already_submitted=submitted,
                reminder_sent=reminded,
            )
        )

    return items
