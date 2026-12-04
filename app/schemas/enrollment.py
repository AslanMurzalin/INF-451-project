from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class StudentSearchItem(BaseModel):
    user_id: int
    full_name: str
    email: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    is_enrolled: bool = False

    model_config = ConfigDict(from_attributes=True)


class EnrolledStudentItem(BaseModel):
    enrollment_id: int
    user_id: int
    full_name: str
    email: str
    department_name: Optional[str] = None
    source: str = "manual"
    enrolled_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BulkEnrollRequest(BaseModel):
    student_ids: List[int] = Field(..., min_length=1)
    source: Literal["manual", "portal_sync"] = "manual"


class BulkEnrollResponse(BaseModel):
    course_id: int
    added_count: int
    skipped_count: int
    enrolled_students: List[EnrolledStudentItem]
