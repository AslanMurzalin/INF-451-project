from datetime import datetime, timezone
from app.models.enums import FeedbackSourceType, SentimentLabel, AnalysisStatus
from app.models.course import Course
from app.models.service import Service
from app.models.feedback import Feedback
from app.models.ai_analysis import AIAnalysis
from app.crud.crud_topic import topic_crud
from app.services.semester_manager import get_semester_info


def _create_feedback_with_analysis(
    db_session,
    *,
    source_type: FeedbackSourceType,
    submitted_at: datetime,
    raw_text: str,
    sentiment_label: SentimentLabel,
    sentiment_score: float = 0.9,
    rating: int = 4,
    course_id: int = None,
    service_id: int = None,
    user_id: int = None,
):
    fb = Feedback(
        user_id=user_id,
        source_type=source_type,
        course_id=course_id,
        service_id=service_id,
        raw_text=raw_text,
        rating=rating,
        is_anonymous=False,
        submitted_at=submitted_at,
    )
    db_session.add(fb)
    db_session.flush()

    analysis = AIAnalysis(
        feedback_id=fb.feedback_id,
        sentiment_label=sentiment_label,
        sentiment_score=sentiment_score,
        status=AnalysisStatus.DONE,
        processed_at=submitted_at,
    )
    db_session.add(analysis)
    db_session.commit()
    topic_crud.assign_topics_to_feedback(db_session, fb.feedback_id)
    return fb


def test_semester_calendar_boundaries():
    assert get_semester_info(datetime(2025, 9, 1, tzinfo=timezone.utc))["semester_code"] == "2025-FALL"
    assert get_semester_info(datetime(2025, 12, 31, tzinfo=timezone.utc))["semester_code"] == "2025-FALL"
    assert get_semester_info(datetime(2026, 1, 19, 23, 59, tzinfo=timezone.utc))["semester_code"] == "2025-FALL"
    assert get_semester_info(datetime(2026, 1, 20, 0, 0, tzinfo=timezone.utc))["semester_code"] == "2026-SPRING"
    assert get_semester_info(datetime(2026, 6, 30, tzinfo=timezone.utc))["semester_code"] == "2026-SPRING"
    assert get_semester_info(datetime(2026, 7, 1, tzinfo=timezone.utc))["semester_code"] == "2026-SUMMER-BREAK"
    assert get_semester_info(datetime(2026, 8, 31, tzinfo=timezone.utc))["semester_code"] == "2026-SUMMER-BREAK"
    assert get_semester_info(datetime(2026, 9, 1, tzinfo=timezone.utc))["semester_code"] == "2026-FALL"


def test_course_trends_across_semesters_pass(client, db_session, test_department, admin_user, admin_headers):
    course = Course(
        title="INF451 - Software Architecture",
        department_id=test_department.department_id,
        lecturer_id=admin_user.user_id,
    )
    db_session.add(course)
    db_session.commit()

    # 2025-FALL: 1 negative (Jan 10, 2026 belongs to 2025-FALL!), 1 neutral
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course.course_id,
        submitted_at=datetime(2025, 11, 10, 10, 0, tzinfo=timezone.utc),
        raw_text="Unclear grading criteria and late assignment feedback.",
        sentiment_label=SentimentLabel.NEGATIVE,
        rating=2,
    )
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course.course_id,
        submitted_at=datetime(2026, 1, 10, 10, 0, tzinfo=timezone.utc),
        raw_text="Standard lecture pace and average lab assignments.",
        sentiment_label=SentimentLabel.NEUTRAL,
        rating=3,
    )

    # 2026-SPRING: 2 positive
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course.course_id,
        submitted_at=datetime(2026, 3, 15, 10, 0, tzinfo=timezone.utc),
        raw_text="Great grading rubric and very clear lecture slides.",
        sentiment_label=SentimentLabel.POSITIVE,
        rating=5,
    )
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course.course_id,
        submitted_at=datetime(2026, 5, 20, 10, 0, tzinfo=timezone.utc),
        raw_text="Excellent lab assignments and helpful instructor.",
        sentiment_label=SentimentLabel.POSITIVE,
        rating=5,
    )

    # 2026-FALL: 1 positive
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course.course_id,
        submitted_at=datetime(2026, 10, 5, 10, 0, tzinfo=timezone.utc),
        raw_text="Outstanding course structure and clear lab instructions.",
        sentiment_label=SentimentLabel.POSITIVE,
        rating=5,
    )

    resp = client.get(
        f"/api/v1/analytics/trends?entity_type=course&entity_id={course.course_id}",
        headers=admin_headers,
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["entity_type"] == "course"
    assert data["entity_id"] == course.course_id
    assert data["has_sufficient_data"] is True
    assert data["semester_count"] == 3
    assert [s["semester_code"] for s in data["semesters"]] == [
        "2025-FALL",
        "2026-SPRING",
        "2026-FALL",
    ]

    fall_2025 = data["semesters"][0]
    assert fall_2025["total_feedbacks"] == 2
    assert fall_2025["negative_percentage"] == 50.0
    assert fall_2025["neutral_percentage"] == 50.0
    assert fall_2025["positive_percentage"] == 0.0
    assert len(fall_2025["topics"]) > 0

    spring_2026 = data["semesters"][1]
    assert spring_2026["total_feedbacks"] == 2
    assert spring_2026["positive_percentage"] == 100.0
    assert len(spring_2026["topics"]) > 0


def test_service_trends_across_semesters_pass(client, db_session, admin_headers):
    service = Service(name="Main Campus Cafeteria", category="Dining")
    db_session.add(service)
    db_session.commit()

    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.SERVICE_REVIEW,
        service_id=service.service_id,
        submitted_at=datetime(2025, 10, 12, 12, 0, tzinfo=timezone.utc),
        raw_text="Slow cafeteria service and long queues.",
        sentiment_label=SentimentLabel.NEGATIVE,
        rating=2,
    )
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.SERVICE_REVIEW,
        service_id=service.service_id,
        submitted_at=datetime(2026, 2, 14, 12, 0, tzinfo=timezone.utc),
        raw_text="Cafeteria food quality and service speed improved significantly.",
        sentiment_label=SentimentLabel.POSITIVE,
        rating=5,
    )

    resp = client.get(
        f"/api/v1/analytics/trends?entity_type=service&entity_id={service.service_id}",
        headers=admin_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["entity_type"] == "service"
    assert data["has_sufficient_data"] is True
    assert data["semester_count"] == 2
    assert [s["semester_code"] for s in data["semesters"]] == ["2025-FALL", "2026-SPRING"]


def test_fewer_than_two_semesters_disables_trend(client, db_session, test_department, admin_user, admin_headers):
    course_empty = Course(
        title="CS100 - Empty Course",
        department_id=test_department.department_id,
        lecturer_id=admin_user.user_id,
    )
    course_single = Course(
        title="CS101 - Single Semester Course",
        department_id=test_department.department_id,
        lecturer_id=admin_user.user_id,
    )
    db_session.add_all([course_empty, course_single])
    db_session.commit()

    # Two feedbacks, but BOTH fall into 2025-FALL (Oct 2025 and Jan 15, 2026)
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course_single.course_id,
        submitted_at=datetime(2025, 10, 20, 10, 0, tzinfo=timezone.utc),
        raw_text="Good introductory lectures.",
        sentiment_label=SentimentLabel.POSITIVE,
        rating=4,
    )
    _create_feedback_with_analysis(
        db_session,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course_single.course_id,
        submitted_at=datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc),
        raw_text="Helpful lab assignments.",
        sentiment_label=SentimentLabel.POSITIVE,
        rating=5,
    )

    resp_empty = client.get(
        f"/api/v1/analytics/trends?entity_type=course&entity_id={course_empty.course_id}",
        headers=admin_headers,
    )
    assert resp_empty.status_code == 200
    assert resp_empty.json()["has_sufficient_data"] is False
    assert resp_empty.json()["semester_count"] == 0
    assert "two semesters" in resp_empty.json()["message"].lower()

    resp_single = client.get(
        f"/api/v1/analytics/trends?entity_type=course&entity_id={course_single.course_id}",
        headers=admin_headers,
    )
    assert resp_single.status_code == 200
    data_single = resp_single.json()
    assert data_single["has_sufficient_data"] is False
    assert data_single["semester_count"] == 1
    assert "two semesters" in data_single["message"].lower()


def test_trends_access_control_and_validation(client, student_headers, admin_headers):
    resp_forbidden = client.get(
        "/api/v1/analytics/trends?entity_type=course&entity_id=1",
        headers=student_headers,
    )
    assert resp_forbidden.status_code == 403

    resp_bad_type = client.get(
        "/api/v1/analytics/trends?entity_type=survey&entity_id=1",
        headers=admin_headers,
    )
    assert resp_bad_type.status_code == 400

    resp_not_found = client.get(
        "/api/v1/analytics/trends?entity_type=course&entity_id=999999",
        headers=admin_headers,
    )
    assert resp_not_found.status_code == 404
