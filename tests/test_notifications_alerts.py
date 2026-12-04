from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.models.course import Course
from app.models.enrollment import CourseEnrollment
from app.models.enums import FeedbackSourceType
from app.models.survey import Survey


def test_admin_notified_on_sharp_sentiment_drop(
    client, db_session, test_department, admin_user, lecturer_user, student_user, admin_headers, student_headers
):
    course = Course(
        title="Software Engineering",
        department_id=test_department.department_id,
        lecturer_id=lecturer_user.user_id,
    )
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    with patch("app.services.alert_service.send_email_sync", return_value=True) as mock_email:
        # 2 positive feedbacks establish a positive baseline
        for _ in range(2):
            r = client.post(
                "/api/v1/feedbacks/",
                json={
                    "source_type": FeedbackSourceType.COURSE_EVALUATION.value,
                    "course_id": course.course_id,
                    "raw_text": "Excellent lectures, very clear and well organized!",
                    "rating": 5,
                    "is_anonymous": False,
                },
                headers=student_headers,
            )
            assert r.status_code == 201

        assert mock_email.call_count == 0

        # 1 strongly negative feedback causes a sharp drop
        r_neg = client.post(
            "/api/v1/feedbacks/",
            json={
                "source_type": FeedbackSourceType.COURSE_EVALUATION.value,
                "course_id": course.course_id,
                "raw_text": "Terrible, confusing, disorganized, and frustrating grading delays.",
                "rating": 1,
                "is_anonymous": False,
            },
            headers=student_headers,
        )
        assert r_neg.status_code == 201
        assert mock_email.call_count == 1
        recipients, subject, html_body = mock_email.call_args[0]
        assert admin_user.email in recipients
        assert "Software Engineering" in subject
        assert "Sharp Sentiment Drop" in html_body or "Sentiment Drop Alert" in html_body

    # Verify alert stored and accessible via /api/v1/alerts
    res_alerts = client.get("/api/v1/alerts/", headers=admin_headers)
    assert res_alerts.status_code == 200
    alerts = res_alerts.json()
    assert len(alerts) == 1
    assert alerts[0]["entity_id"] == course.course_id
    assert alerts[0]["is_read"] is False

    res_count = client.get("/api/v1/alerts/unread-count", headers=admin_headers)
    assert res_count.status_code == 200
    assert res_count.json()["unread_count"] == 1

    # Mark as read
    alert_id = alerts[0]["alert_id"]
    res_read = client.patch(f"/api/v1/alerts/{alert_id}/read", headers=admin_headers)
    assert res_read.status_code == 200
    assert res_read.json()["is_read"] is True

    # Student cannot access admin alerts
    assert client.get("/api/v1/alerts/", headers=student_headers).status_code == 403


def test_student_survey_deadline_reminder_and_deduplication(
    client, db_session, test_department, admin_user, lecturer_user, student_user, admin_headers, student_headers
):
    now = datetime.now(timezone.utc)
    course = Course(
        title="Distributed Systems",
        department_id=test_department.department_id,
        lecturer_id=lecturer_user.user_id,
    )
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    db_session.add(
        CourseEnrollment(
            course_id=course.course_id,
            student_id=student_user.user_id,
            enrolled_by=admin_user.user_id,
            source="manual",
        )
    )

    survey = Survey(
        title="Mid-Semester Distributed Systems Evaluation",
        source_type="COURSE_EVALUATION",
        course_id=course.course_id,
        created_by=lecturer_user.user_id,
        start_date=now - timedelta(days=5),
        end_date=now + timedelta(hours=12),
    )
    db_session.add(survey)
    db_session.commit()
    db_session.refresh(survey)

    with patch("app.services.reminder_service.send_email_sync", return_value=True) as mock_email:
        res1 = client.post("/api/v1/notifications/reminders/send?hours_before=24", headers=admin_headers)
        assert res1.status_code == 200
        data1 = res1.json()
        assert data1["surveys_checked"] == 1
        assert data1["reminders_sent"] == 1
        assert student_user.email in data1["recipients"]
        assert mock_email.call_count == 1

        # Second run should NOT send duplicate reminder to the same student
        res2 = client.post("/api/v1/notifications/reminders/send?hours_before=24", headers=admin_headers)
        assert res2.status_code == 200
        assert res2.json()["reminders_sent"] == 0
        assert mock_email.call_count == 1

    # Student can see upcoming survey deadline
    res_upcoming = client.get("/api/v1/notifications/reminders/upcoming?hours_before=24", headers=student_headers)
    assert res_upcoming.status_code == 200
    items = res_upcoming.json()
    assert len(items) == 1
    assert items[0]["survey_id"] == survey.survey_id
    assert items[0]["already_submitted"] is False
    assert items[0]["reminder_sent"] is True
