from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from app.core.database import Base


class CourseEnrollment(Base):
    __tablename__ = "course_enrollments"
    __table_args__ = (
        UniqueConstraint("course_id", "student_id", name="uq_course_student"),
        Index("ix_enrollments_course_student", "course_id", "student_id"),
        Index("ix_enrollments_student_course", "student_id", "course_id"),
    )

    enrollment_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey("courses.course_id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    enrolled_by = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    source = Column(String(32), nullable=False, default="manual", server_default="manual")
    enrolled_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    course = relationship("Course", back_populates="enrollments")
    student = relationship("User", back_populates="enrolled_courses", foreign_keys=[student_id])
    actor = relationship("User", foreign_keys=[enrolled_by])
