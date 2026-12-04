from datetime import datetime, timezone
from app.models.department import Department
from app.models.course import Course
from app.models.feedback import Feedback
from app.models.ai_analysis import AIAnalysis
from app.models.enums import FeedbackSourceType, SentimentLabel, AnalysisStatus
from app.crud.crud_topic import topic_crud


def _add_course_feedback(db_session, course_id: int, text: str, label: SentimentLabel, dt: datetime, rating: int):
    fb = Feedback(
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course_id,
        raw_text=text,
        rating=rating,
        is_anonymous=False,
        submitted_at=dt,
    )
    db_session.add(fb)
    db_session.flush()
    db_session.add(
        AIAnalysis(
            feedback_id=fb.feedback_id,
            sentiment_label=label,
            sentiment_score=0.9,
            status=AnalysisStatus.DONE,
            processed_at=dt,
        )
    )
    db_session.commit()
    topic_crud.assign_topics_to_feedback(db_session, fb.feedback_id)


def test_institution_dashboard_aggregates_departments_topics_trends(
    client, db_session, test_department, admin_user, admin_headers
):
    dept_ds = Department(name="Data Science")
    dept_empty = Department(name="Empty Department")
    db_session.add_all([dept_ds, dept_empty])
    db_session.commit()

    c1 = Course(title="CS101", department_id=test_department.department_id, lecturer_id=admin_user.user_id)
    c2 = Course(title="DS201", department_id=dept_ds.department_id, lecturer_id=admin_user.user_id)
    db_session.add_all([c1, c2])
    db_session.commit()

    # Negative feedbacks in CS dept across 2 semesters
    _add_course_feedback(
        db_session,
        c1.course_id,
        "Terrible grading delays on all lab assignments.",
        SentimentLabel.NEGATIVE,
        datetime(2025, 11, 10, 10, 0, tzinfo=timezone.utc),
        rating=1,
    )
    _add_course_feedback(
        db_session,
        c1.course_id,
        "Late grading and unclear assignment rubric.",
        SentimentLabel.NEGATIVE,
        datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc),
        rating=2,
    )

    # Positive feedback in DS dept
    _add_course_feedback(
        db_session,
        c2.course_id,
        "Clear lectures and great practical labs.",
        SentimentLabel.POSITIVE,
        datetime(2026, 4, 20, 10, 0, tzinfo=timezone.utc),
        rating=5,
    )

    resp = client.get("/api/v1/analytics/institution-dashboard", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()

    # Overall sentiment
    ov = data["overall_sentiment"]
    assert ov["total_departments"] == 3
    assert ov["departments_with_data"] == 2
    assert ov["total_feedbacks"] == 3
    assert ov["negative_count"] == 2
    assert ov["positive_count"] == 1

    # Departments breakdown includes all 3, including empty
    depts_by_name = {d["department_name"]: d for d in data["departments"]}
    assert depts_by_name[test_department.name]["problem_level"] == "critical"
    assert depts_by_name["Data Science"]["problem_level"] == "healthy"
    assert depts_by_name["Empty Department"]["has_data"] is False
    assert depts_by_name["Empty Department"]["problem_level"] == "no_data"

    # Trends across >= 2 semesters
    assert data["has_sufficient_trend_data"] is True
    assert [t["semester_code"] for t in data["trends"]] == ["2025-FALL", "2026-SPRING"]

    # Top topics & problem areas
    assert len(data["top_topics"]) > 0
    assert any(p["kind"] == "department" and p["title"] == test_department.name for p in data["problem_areas"])


def test_institution_dashboard_forbidden_for_student(client, student_headers):
    resp = client.get("/api/v1/analytics/institution-dashboard", headers=student_headers)
    assert resp.status_code == 403
