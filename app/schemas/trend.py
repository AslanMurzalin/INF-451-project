from typing import List, Optional
from pydantic import BaseModel


class TopicFrequencyPoint(BaseModel):
    topic_id: int
    topic_name: str
    count: int
    percentage: float


class SemesterTrendPoint(BaseModel):
    semester_code: str
    semester_name: str
    period: str
    is_break: bool = False
    total_feedbacks: int
    analyzed_feedbacks: int
    positive_count: int = 0
    neutral_count: int = 0
    negative_count: int = 0
    positive_percentage: Optional[float] = None
    neutral_percentage: Optional[float] = None
    negative_percentage: Optional[float] = None
    satisfaction_index: Optional[float] = None
    topics: List[TopicFrequencyPoint] = []


class EntityTrendResponse(BaseModel):
    entity_type: str  # "course" or "service"
    entity_id: int
    entity_name: str
    semester_count: int
    has_sufficient_data: bool
    message: Optional[str] = None
    all_topics: List[str] = []
    semesters: List[SemesterTrendPoint] = []
