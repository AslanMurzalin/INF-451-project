from typing import List, Optional
from pydantic import BaseModel
from app.schemas.trend import SemesterTrendPoint


class OverallSentimentSummary(BaseModel):
    total_departments: int
    departments_with_data: int
    total_feedbacks: int
    total_analyzed: int
    positive_count: int = 0
    neutral_count: int = 0
    negative_count: int = 0
    positive_percentage: Optional[float] = None
    neutral_percentage: Optional[float] = None
    negative_percentage: Optional[float] = None
    satisfaction_index: Optional[float] = None


class DepartmentTopicBrief(BaseModel):
    topic_name: str
    count: int
    negative_count: int = 0


class DepartmentAnalyticsItem(BaseModel):
    department_id: int
    department_name: str
    course_count: int = 0
    total_feedbacks: int = 0
    analyzed_feedbacks: int = 0
    has_data: bool = False
    positive_count: int = 0
    neutral_count: int = 0
    negative_count: int = 0
    positive_percentage: Optional[float] = None
    neutral_percentage: Optional[float] = None
    negative_percentage: Optional[float] = None
    satisfaction_index: Optional[float] = None
    problem_level: str = "no_data"  # "critical" | "warning" | "healthy" | "no_data"
    top_topics: List[DepartmentTopicBrief] = []


class InstitutionTopicItem(BaseModel):
    topic_id: int
    topic_name: str
    total_count: int
    positive_count: int = 0
    neutral_count: int = 0
    negative_count: int = 0
    predominant_sentiment: str = "neutral"
    affected_departments: List[str] = []


class ProblemAreaItem(BaseModel):
    kind: str  # "department" | "topic"
    title: str
    severity: str  # "high" | "medium"
    metric_label: str
    detail: str


class InstitutionDashboardResponse(BaseModel):
    overall_sentiment: OverallSentimentSummary
    departments: List[DepartmentAnalyticsItem] = []
    top_topics: List[InstitutionTopicItem] = []
    trends: List[SemesterTrendPoint] = []
    has_sufficient_trend_data: bool = False
    trend_message: Optional[str] = None
    problem_areas: List[ProblemAreaItem] = []
