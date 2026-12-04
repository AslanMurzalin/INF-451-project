from io import BytesIO
from openpyxl import load_workbook

from app.core.security import hash_password, create_access_token
from app.models.course import Course
from app.models.enums import AnalysisStatus, FeedbackSourceType, ReportType, SentimentLabel, UserRole
from app.models.feedback import Feedback
from app.models.ai_analysis import AIAnalysis
from app.models.report import Report
from app.models.user import User


def _make_lecturer(db_session, email: str, full_name: str, dept_id: int):
    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password("LecturerPass123!"),
        role=UserRole.LECTURER,
        department_id=dept_id,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token(subject=user.user_id, role=user.role.value)
    return user, {"Authorization": f"Bearer {token}"}


def _add_feedback(db_session, course_id: int, raw_text: str, sentiment: SentimentLabel, rating: int):
    fb = Feedback(
        source_type=FeedbackSourceType.COURSE_EVALUATION,
        course_id=course_id,
        raw_text=raw_text,
        rating=rating,
        is_anonymous=False,
    )
    db_session.add(fb)
    db_session.flush()
    db_session.add(
        AIAnalysis(
            feedback_id=fb.feedback_id,
            sentiment_label=sentiment,
            sentiment_score=0.9,
            status=AnalysisStatus.DONE,
        )
    )
    db_session.commit()


def test_lecturer_export_excel_scoped_to_own_courses(client, db_session, test_department):
    lec1, lec1_headers = _make_lecturer(db_session, "lec1@uni.edu", "Dr. One", test_department.department_id)
    lec2, _ = _make_lecturer(db_session, "lec2@uni.edu", "Dr. Two", test_department.department_id)

    c_own = Course(title="OWN-101", department_id=test_department.department_id, lecturer_id=lec1.user_id)
    c_other = Course(title="OTHER-202", department_id=test_department.department_id, lecturer_id=lec2.user_id)
    db_session.add_all([c_own, c_other])
    db_session.commit()

    _add_feedback(db_session, c_own.course_id, "Own course feedback text.", SentimentLabel.POSITIVE, 5)
    _add_feedback(db_session, c_other.course_id, "Other lecturer secret feedback.", SentimentLabel.NEGATIVE, 1)

    resp = client.get("/api/v1/reports/export?format=excel", headers=lec1_headers)
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert "attachment;" in resp.headers["content-disposition"]

    wb = load_workbook(BytesIO(resp.content))
    assert "Summary" in wb.sheetnames
    assert "Feedback Details" in wb.sheetnames

    ws_det = wb["Feedback Details"]
    all_texts = [row[6].value for row in ws_det.iter_rows(min_row=2)]
    assert "Own course feedback text." in all_texts
    assert "Other lecturer secret feedback." not in all_texts


def test_lecturer_export_pdf_and_audit_log(client, db_session, test_department):
    lec1, lec1_headers = _make_lecturer(db_session, "lec_pdf@uni.edu", "Dr. PDF", test_department.department_id)
    course = Course(title="PDF-101", department_id=test_department.department_id, lecturer_id=lec1.user_id)
    db_session.add(course)
    db_session.commit()

    _add_feedback(db_session, course.course_id, "Great lectures and clear slides.", SentimentLabel.POSITIVE, 5)

    resp = client.get("/api/v1/reports/export?format=pdf", headers=lec1_headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")

    report_row = db_session.query(Report).filter(Report.generated_by == lec1.user_id).first()
    assert report_row is not None
    assert report_row.report_type == ReportType.PDF


def test_admin_export_and_student_forbidden(client, db_session, test_department, admin_user, admin_headers, student_headers):
    course = Course(title="ADM-301", department_id=test_department.department_id, lecturer_id=admin_user.user_id)
    db_session.add(course)
    db_session.commit()
    _add_feedback(db_session, course.course_id, "Admin visible feedback.", SentimentLabel.NEUTRAL, 3)

    resp_student = client.get("/api/v1/reports/export?format=pdf", headers=student_headers)
    assert resp_student.status_code == 403

    resp_bad_fmt = client.get("/api/v1/reports/export?format=csv", headers=admin_headers)
    assert resp_bad_fmt.status_code == 400

    resp_admin = client.get("/api/v1/reports/export?format=excel", headers=admin_headers)
    assert resp_admin.status_code == 200
    wb = load_workbook(BytesIO(resp_admin.content))
    ws_det = wb["Feedback Details"]
    assert any(row[6].value == "Admin visible feedback." for row in ws_det.iter_rows(min_row=2))
