from typing import List, Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from app.models.course import Course
from app.models.enrollment import CourseEnrollment
from app.models.user import User
from app.models.enums import UserRole
from app.schemas.enrollment import EnrolledStudentItem, StudentSearchItem


class CRUDEnrollment:
    def get_course_students(self, db: Session, course_id: int) -> List[EnrolledStudentItem]:
        """Single joinedload query (no N+1) returning enrolled students for a course."""
        rows = (
            db.query(CourseEnrollment)
            .options(joinedload(CourseEnrollment.student).joinedload(User.department))
            .filter(CourseEnrollment.course_id == course_id)
            .order_by(CourseEnrollment.enrolled_at.desc())
            .all()
        )
        return [
            EnrolledStudentItem(
                enrollment_id=r.enrollment_id,
                user_id=r.student.user_id,
                full_name=r.student.full_name,
                email=r.student.email,
                department_name=r.student.department.name if r.student.department else None,
                source=r.source,
                enrolled_at=r.enrolled_at,
            )
            for r in rows
            if r.student is not None
        ]

    def search_students_for_course(
        self,
        db: Session,
        course_id: int,
        q: Optional[str] = None,
        department_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[StudentSearchItem]:
        """Search students with indexed lookup and 1-query enrollment status check (zero N+1)."""
        query = (
            db.query(User)
            .options(joinedload(User.department))
            .filter(User.role == UserRole.STUDENT)
        )

        if q and q.strip():
            pattern = f"%{q.strip()}%"
            query = query.filter(or_(User.full_name.ilike(pattern), User.email.ilike(pattern)))

        if department_id is not None:
            query = query.filter(User.department_id == department_id)

        students = query.order_by(User.full_name.asc()).limit(limit).all()

        enrolled_ids = {
            row[0]
            for row in db.query(CourseEnrollment.student_id)
            .filter(CourseEnrollment.course_id == course_id)
            .all()
        }

        return [
            StudentSearchItem(
                user_id=s.user_id,
                full_name=s.full_name,
                email=s.email,
                department_id=s.department_id,
                department_name=s.department.name if s.department else None,
                is_enrolled=(s.user_id in enrolled_ids),
            )
            for s in students
        ]

    def bulk_enroll(
        self,
        db: Session,
        course_id: int,
        student_ids: List[int],
        enrolled_by: int,
        source: str = "manual",
    ) -> tuple[int, int, List[EnrolledStudentItem]]:
        """Batch-insert enrollments in 1 transaction without N+1 queries."""
        unique_ids = list(dict.fromkeys(student_ids))

        valid_students = {
            row[0]
            for row in db.query(User.user_id)
            .filter(User.user_id.in_(unique_ids), User.role == UserRole.STUDENT)
            .all()
        }

        existing_ids = {
            row[0]
            for row in db.query(CourseEnrollment.student_id)
            .filter(
                CourseEnrollment.course_id == course_id,
                CourseEnrollment.student_id.in_(valid_students),
            )
            .all()
        }

        to_add = [sid for sid in unique_ids if sid in valid_students and sid not in existing_ids]
        skipped = len(unique_ids) - len(to_add)

        if to_add:
            db.add_all([
                CourseEnrollment(
                    course_id=course_id,
                    student_id=sid,
                    enrolled_by=enrolled_by,
                    source=source,
                )
                for sid in to_add
            ])
            db.commit()

        return len(to_add), skipped, self.get_course_students(db, course_id)

    def unenroll_student(self, db: Session, course_id: int, student_id: int) -> bool:
        deleted = (
            db.query(CourseEnrollment)
            .filter(
                CourseEnrollment.course_id == course_id,
                CourseEnrollment.student_id == student_id,
            )
            .delete(synchronize_session=False)
        )
        db.commit()
        return deleted > 0

    def get_student_courses(self, db: Session, student_id: int) -> List[Course]:
        rows = (
            db.query(CourseEnrollment)
            .options(
                joinedload(CourseEnrollment.course).joinedload(Course.lecturer),
                joinedload(CourseEnrollment.course).joinedload(Course.department),
            )
            .filter(CourseEnrollment.student_id == student_id)
            .all()
        )
        return [r.course for r in rows if r.course is not None]


enrollment_crud = CRUDEnrollment()
