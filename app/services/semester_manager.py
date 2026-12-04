from datetime import datetime, timezone
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models.course import Course
from app.models.enrollment import CourseEnrollment
from app.models.enums import FeedbackSourceType
from app.models.feedback import Feedback


def get_semester_info(now: Optional[datetime] = None) -> Dict[str, Any]:
    """
    Academic calendar:
    - Semester 1 (Fall): September 1 – January 19
    - Semester 2 (Spring): January 20 – June 30
    - Summer Break: July 1 – August 31
    """
    dt = now or datetime.now(timezone.utc)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc)
    month, day, year = dt.month, dt.day, dt.year

    if month >= 9:
        return {
            "semester_code": f"{year}-FALL",
            "semester_name": "Semester 1 (Fall: Sep 1 – Jan 19)",
            "period": "Sep 1 – Jan 19",
            "is_break": False,
            "sort_key": year * 10000 + 901,
        }
    if month == 1 and day <= 19:
        return {
            "semester_code": f"{year - 1}-FALL",
            "semester_name": "Semester 1 (Fall: Sep 1 – Jan 19)",
            "period": "Sep 1 – Jan 19",
            "is_break": False,
            "sort_key": (year - 1) * 10000 + 901,
        }
    if (month == 1 and day >= 20) or (2 <= month <= 6):
        return {
            "semester_code": f"{year}-SPRING",
            "semester_name": "Semester 2 (Spring: Jan 20 – Jun 30)",
            "period": "Jan 20 – Jun 30",
            "is_break": False,
            "sort_key": year * 10000 + 120,
        }
    return {
        "semester_code": f"{year}-SUMMER-BREAK",
        "semester_name": "Summer Break (Jul 1 – Aug 31)",
        "period": "Jul 1 – Aug 31",
        "is_break": True,
        "sort_key": year * 10000 + 701,
    }


def rollover_semester(db: Session) -> Dict[str, Any]:
    """
    Clear all courses and their enrollments for a new semester.
    Strictly preserves all public/campus/service/survey feedbacks.
    """
    deleted_enrollments = db.query(CourseEnrollment).delete(synchronize_session=False)

    # Delete only course-evaluation feedbacks tied to courses; preserve all service/survey/public feedbacks
    deleted_course_feedbacks = (
        db.query(Feedback)
        .filter(Feedback.source_type == FeedbackSourceType.COURSE_EVALUATION)
        .delete(synchronize_session=False)
    )

    deleted_courses = db.query(Course).delete(synchronize_session=False)
    db.commit()

    preserved_public_feedbacks = db.query(Feedback).count()

    return {
        **get_semester_info(),
        "deleted_courses": deleted_courses,
        "deleted_enrollments": deleted_enrollments,
        "deleted_course_feedbacks": deleted_course_feedbacks,
        "preserved_public_feedbacks": preserved_public_feedbacks,
    }
