from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import require_any_authenticated, require_lecturer_or_admin
from app.crud.crud_course import course_crud
from app.crud.crud_enrollment import enrollment_crud
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.course import CourseDetailResponse
from app.schemas.enrollment import (
    BulkEnrollRequest,
    BulkEnrollResponse,
    EnrolledStudentItem,
    StudentSearchItem,
)

router = APIRouter()


def _assert_course_manage_permission(db: Session, course_id: int, current_user: User) -> None:
    course = course_crud.get_by_id(db, course_id=course_id)
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Course with id {course_id} not found.",
        )
    if current_user.role == UserRole.LECTURER and course.lecturer_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Lecturers can only manage enrollments for their own courses.",
        )


@router.get("/course/{course_id}", response_model=List[EnrolledStudentItem])
def list_course_enrollments(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_lecturer_or_admin),
):
    """List all students enrolled in a course (Admin or the course's Lecturer)."""
    _assert_course_manage_permission(db, course_id, current_user)
    return enrollment_crud.get_course_students(db, course_id=course_id)


@router.get("/students/search", response_model=List[StudentSearchItem])
def search_students_for_enrollment(
    course_id: int = Query(..., description="Course ID to check current enrollment status"),
    q: Optional[str] = Query(None, description="Search by student name or email"),
    department_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_lecturer_or_admin),
):
    """Fast indexed student search with 1-query enrollment status check."""
    _assert_course_manage_permission(db, course_id, current_user)
    return enrollment_crud.search_students_for_course(
        db, course_id=course_id, q=q, department_id=department_id, limit=limit
    )


@router.post("/course/{course_id}/bulk", response_model=BulkEnrollResponse, status_code=status.HTTP_201_CREATED)
def bulk_enroll_students(
    course_id: int,
    payload: BulkEnrollRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_lecturer_or_admin),
):
    """Bulk-enroll multiple students into a course in a single batch transaction."""
    _assert_course_manage_permission(db, course_id, current_user)
    added, skipped, students = enrollment_crud.bulk_enroll(
        db=db,
        course_id=course_id,
        student_ids=payload.student_ids,
        enrolled_by=current_user.user_id,
        source=payload.source,
    )
    return BulkEnrollResponse(
        course_id=course_id,
        added_count=added,
        skipped_count=skipped,
        enrolled_students=students,
    )


@router.delete("/course/{course_id}/student/{student_id}", response_model=MessageResponse)
def remove_student_enrollment(
    course_id: int,
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_lecturer_or_admin),
):
    """Remove a student from a course."""
    _assert_course_manage_permission(db, course_id, current_user)
    removed = enrollment_crud.unenroll_student(db, course_id=course_id, student_id=student_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Enrollment not found for this student and course.",
        )
    return MessageResponse(message="Student removed from course.")


@router.get("/my-courses", response_model=List[CourseDetailResponse])
def get_my_enrolled_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_authenticated),
):
    """Return courses the current user is enrolled in."""
    courses = enrollment_crud.get_student_courses(db, student_id=current_user.user_id)
    return [course_crud.to_detail(c) for c in courses]
