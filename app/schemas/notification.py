from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from app.models.enums import EntityType


class AlertResponse(BaseModel):
    alert_id: int
    admin_id: int
    entity_type: EntityType
    entity_id: int
    entity_name: Optional[str] = None
    trigger_reason: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UnreadAlertCountResponse(BaseModel):
    unread_count: int


class AlertScanResponse(BaseModel):
    entities_checked: int
    alerts_created: int
    emails_sent: int
    alerts: List[AlertResponse]


class ReminderDispatchResponse(BaseModel):
    surveys_checked: int
    reminders_sent: int
    recipients: List[str]


class UpcomingSurveyReminderItem(BaseModel):
    survey_id: int
    title: str
    source_type: str
    end_date: datetime
    hours_remaining: float
    already_submitted: bool
    reminder_sent: bool
