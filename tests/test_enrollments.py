from fastapi.testclient import TestClient


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_enrollment_bulk_search_and_rbac(client: TestClient, db_session):
    db = db_session
    from app.core.security import hash_password
    from app.models.course import Course
    from app.models.department import Department
    from app.models.enums import UserRole
    from app.models.user import User

    dept = Department(name="Software Engineering")
    db.add(dept)
    db.flush()

    admin = User(
        full_name="Admin User",
        email="admin_enr@univ.edu",
        password_hash=hash_password("Pass123!"),
        role=UserRole.ADMIN,
        department_id=dept.department_id,
    )
    lecturer_owner = User(
        full_name="Owner Lecturer",
        email="owner_lec@univ.edu",
        password_hash=hash_password("Pass123!"),
        role=UserRole.LECTURER,
        department_id=dept.department_id,
    )
    lecturer_other = User(
        full_name="Other Lecturer",
        email="other_lec@univ.edu",
        password_hash=hash_password("Pass123!"),
        role=UserRole.LECTURER,
        department_id=dept.department_id,
    )
    st1 = User(
        full_name="Student One",
        email="s1@univ.edu",
        password_hash=hash_password("Pass123!"),
        role=UserRole.STUDENT,
        department_id=dept.department_id,
    )
    st2 = User(
        full_name="Student Two",
        email="s2@univ.edu",
        password_hash=hash_password("Pass123!"),
        role=UserRole.STUDENT,
        department_id=dept.department_id,
    )
    db.add_all([admin, lecturer_owner, lecturer_other, st1, st2])
    db.flush()

    course = Course(
        title="SE101 - Architecture",
        lecturer_id=lecturer_owner.user_id,
        department_id=dept.department_id,
    )
    db.add(course)
    db.commit()

    from app.core.security import create_access_token
    owner_token = create_access_token(subject=lecturer_owner.user_id, role=lecturer_owner.role.value)
    other_token = create_access_token(subject=lecturer_other.user_id, role=lecturer_other.role.value)
    student_token = create_access_token(subject=st1.user_id, role=st1.role.value)

    # 1. Other lecturer cannot manage a course they do not teach
    res_forbidden = client.post(
        f"/api/v1/enrollments/course/{course.course_id}/bulk",
        json={"student_ids": [st1.user_id]},
        headers=_auth_header(other_token),
    )
    assert res_forbidden.status_code == 403

    # 2. Course lecturer bulk-enrolls 2 students at once
    res_bulk = client.post(
        f"/api/v1/enrollments/course/{course.course_id}/bulk",
        json={"student_ids": [st1.user_id, st2.user_id], "source": "manual"},
        headers=_auth_header(owner_token),
    )
    assert res_bulk.status_code == 201
    data = res_bulk.json()
    assert data["added_count"] == 2
    assert data["skipped_count"] == 0
    assert len(data["enrolled_students"]) == 2

    # 3. Re-enrolling skips duplicates cleanly
    res_dup = client.post(
        f"/api/v1/enrollments/course/{course.course_id}/bulk",
        json={"student_ids": [st1.user_id], "source": "portal_sync"},
        headers=_auth_header(owner_token),
    )
    assert res_dup.status_code == 201
    assert res_dup.json()["added_count"] == 0
    assert res_dup.json()["skipped_count"] == 1

    # 4. Search reflects is_enrolled=True
    res_search = client.get(
        f"/api/v1/enrollments/students/search?course_id={course.course_id}&q=Student",
        headers=_auth_header(owner_token),
    )
    assert res_search.status_code == 200
    items = res_search.json()
    assert len(items) == 2
    assert all(item["is_enrolled"] is True for item in items)

    # 5. Student sees their enrolled courses
    res_my = client.get("/api/v1/enrollments/my-courses", headers=_auth_header(student_token))
    assert res_my.status_code == 200
    assert len(res_my.json()) == 1
    assert res_my.json()[0]["course_id"] == course.course_id

    # 6. Lecturer removes one student
    res_del = client.delete(
        f"/api/v1/enrollments/course/{course.course_id}/student/{st2.user_id}",
        headers=_auth_header(owner_token),
    )
    assert res_del.status_code == 200


def test_semester_rollover_preserves_public_feedbacks(client: TestClient, db_session, admin_headers):
    from app.core.security import hash_password
    from app.models.course import Course
    from app.models.department import Department
    from app.models.enrollment import CourseEnrollment
    from app.models.enums import FeedbackSourceType, UserRole
    from app.models.feedback import Feedback
    from app.models.service import Service
    from app.models.user import User

    dept = Department(name="CS Dept Rollover")
    db_session.add(dept)
    db_session.flush()

    student = User(
        full_name="Student Rollover",
        email="st_roll@univ.edu",
        password_hash=hash_password("Pass123!"),
        role=UserRole.STUDENT,
        department_id=dept.department_id,
    )
    db_session.add(student)
    db_session.flush()

    course = Course(title="TEMP101", department_id=dept.department_id)
    service = Service(name="Main Library", category="Library")
    db_session.add_all([course, service])
    db_session.flush()

    db_session.add(CourseEnrollment(course_id=course.course_id, student_id=student.user_id, source="manual"))
    db_session.add(Feedback(
        user_id=student.user_id,
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course.course_id,
        raw_text="Course feedback to be cleared on rollover.",
        rating=4,
    ))
    db_session.add(Feedback(
        user_id=student.user_id,
        source_type=FeedbackSourceType.SERVICE_REVIEW,
        service_id=service.service_id,
        raw_text="Library quiet hours are great and must be preserved.",
        rating=5,
    ))
    db_session.commit()

    # Check current semester endpoint
    sem_res = client.get("/api/v1/courses/semester/current", headers=admin_headers)
    assert sem_res.status_code == 200
    assert "semester_code" in sem_res.json()

    # Trigger semester rollover
    roll_res = client.post("/api/v1/courses/semester/rollover", headers=admin_headers)
    assert roll_res.status_code == 200
    body = roll_res.json()
    assert body["deleted_courses"] >= 1
    assert body["deleted_enrollments"] >= 1
    assert body["preserved_public_feedbacks"] >= 1

    # Verify service review feedback is still in DB
    remaining_service_fb = (
        db_session.query(Feedback)
        .filter(Feedback.source_type == FeedbackSourceType.SERVICE_REVIEW)
        .count()
    )
    assert remaining_service_fb >= 1

