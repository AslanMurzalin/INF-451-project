from unittest.mock import patch

from app.core.config import settings
from app.models.course import Course
from app.models.enums import FeedbackSourceType


def test_raw_feedback_saved_and_shown_when_sentiment_ai_crashes(
    client, db_session, test_department, lecturer_user, admin_headers, student_headers
):
    course = Course(
        title="Operating Systems",
        department_id=test_department.department_id,
        lecturer_id=lecturer_user.user_id,
    )
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    raw_text = "Lab computers were offline during the session, but the raw feedback must still be visible."

    with patch("app.crud.crud_feedback.sentiment_analyzer.analyze", side_effect=RuntimeError("AI service down")):
        res = client.post(
            "/api/v1/feedbacks/",
            json={
                "source_type": FeedbackSourceType.COURSE_EVALUATION.value,
                "course_id": course.course_id,
                "raw_text": raw_text,
                "rating": 2,
                "is_anonymous": False,
            },
            headers=student_headers,
        )

    assert res.status_code == 201
    created = res.json()
    assert created["raw_text"] == raw_text
    assert created["rating"] == 2
    assert created["ai_available"] is False
    assert created["analysis"]["status"] == "failed"

    # Admin/lecturer list still returns raw feedback
    res_list = client.get("/api/v1/feedbacks/", headers=admin_headers)
    assert res_list.status_code == 200
    matching = [item for item in res_list.json() if item["feedback_id"] == created["feedback_id"]]
    assert len(matching) == 1
    assert matching[0]["raw_text"] == raw_text
    assert matching[0]["ai_available"] is False

    # Student/authenticated detail view still returns raw feedback
    res_detail = client.get(f"/api/v1/feedbacks/{created['feedback_id']}", headers=student_headers)
    assert res_detail.status_code == 200
    assert res_detail.json()["raw_text"] == raw_text
    assert res_detail.json()["ai_available"] is False


def test_raw_feedback_saved_when_topic_ai_crashes(
    client, db_session, test_department, lecturer_user, student_headers
):
    course = Course(
        title="Computer Networks",
        department_id=test_department.department_id,
        lecturer_id=lecturer_user.user_id,
    )
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    raw_text = "Router configuration lab needs clearer instructions."

    with patch("app.crud.crud_topic.topic_crud.assign_topics_to_feedback", side_effect=RuntimeError("Topic AI down")):
        res = client.post(
            "/api/v1/feedbacks/",
            json={
                "source_type": FeedbackSourceType.COURSE_EVALUATION.value,
                "course_id": course.course_id,
                "raw_text": raw_text,
                "rating": 3,
                "is_anonymous": False,
            },
            headers=student_headers,
        )

    assert res.status_code == 201
    assert res.json()["raw_text"] == raw_text


def test_raw_feedback_works_when_ai_service_disabled(
    client, db_session, test_department, lecturer_user, admin_headers, student_headers, monkeypatch
):
    monkeypatch.setattr(settings, "AI_SERVICE_ENABLED", False)

    course = Course(
        title="Algorithms",
        department_id=test_department.department_id,
        lecturer_id=lecturer_user.user_id,
    )
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    raw_text = "Great problem sets, posting raw feedback while AI is disabled."

    res = client.post(
        "/api/v1/feedbacks/",
        json={
            "source_type": FeedbackSourceType.COURSE_EVALUATION.value,
            "course_id": course.course_id,
            "raw_text": raw_text,
            "rating": 4,
            "is_anonymous": False,
        },
        headers=student_headers,
    )
    assert res.status_code == 201
    data = res.json()
    assert data["raw_text"] == raw_text
    assert data["ai_available"] is False
    assert data["analysis"]["status"] == "failed"

    res_list = client.get("/api/v1/feedbacks/", headers=admin_headers)
    assert res_list.status_code == 200
    assert any(item["raw_text"] == raw_text for item in res_list.json())
