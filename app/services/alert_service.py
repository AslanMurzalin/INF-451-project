from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.ai_analysis import AIAnalysis
from app.models.alert import Alert
from app.models.course import Course
from app.models.enums import AnalysisStatus, EntityType, SentimentLabel, UserRole
from app.models.feedback import Feedback
from app.models.service import Service
from app.models.user import User
from app.services.email_service import build_sentiment_drop_html, send_email_sync


def _label_to_polarity(label: Optional[SentimentLabel]) -> float:
    if label == SentimentLabel.POSITIVE:
        return 1.0
    if label == SentimentLabel.NEGATIVE:
        return 0.0
    return 0.5


def _get_entity_name(db: Session, entity_type: EntityType, entity_id: int) -> str:
    if entity_type == EntityType.COURSE:
        course = db.query(Course).filter(Course.course_id == entity_id).first()
        return course.title if course else f"Course #{entity_id}"
    if entity_type == EntityType.SERVICE:
        service = db.query(Service).filter(Service.service_id == entity_id).first()
        return service.name if service else f"Service #{entity_id}"
    return f"{entity_type.value.title()} #{entity_id}"


def evaluate_entity_sentiment_drop(
    db: Session,
    entity_type: EntityType,
    entity_id: int,
    send_email_notification: bool = True,
) -> Tuple[List[Alert], int]:
    """
    Detect whether sentiment has dropped sharply for a course or service.
    If a sharp drop is detected and no unread alert exists within the last 24h,
    creates Alert records for all admins and sends a FastMail notification.
    Returns (created_alerts, emails_sent_count).
    """
    if entity_type not in (EntityType.COURSE, EntityType.SERVICE):
        return [], 0

    query = (
        db.query(Feedback)
        .join(AIAnalysis, AIAnalysis.feedback_id == Feedback.feedback_id)
        .options(joinedload(Feedback.analysis))
        .filter(
            AIAnalysis.status == AnalysisStatus.DONE,
            AIAnalysis.sentiment_label.isnot(None),
        )
    )
    if entity_type == EntityType.COURSE:
        query = query.filter(Feedback.course_id == entity_id)
    else:
        query = query.filter(Feedback.service_id == entity_id)

    feedbacks = query.order_by(Feedback.submitted_at.asc(), Feedback.feedback_id.asc()).all()
    if len(feedbacks) < 3:
        return [], 0

    recent_count = min(3, max(1, len(feedbacks) // 3))
    baseline = feedbacks[:-recent_count]
    recent = feedbacks[-recent_count:]

    prev_avg = sum(_label_to_polarity(fb.analysis.sentiment_label) for fb in baseline) / len(baseline)
    recent_avg = sum(_label_to_polarity(fb.analysis.sentiment_label) for fb in recent) / len(recent)
    drop_delta = prev_avg - recent_avg

    if drop_delta < settings.SENTIMENT_DROP_THRESHOLD or recent_avg >= 0.50:
        return [], 0

    # Deduplicate: skip if an unread alert for this entity was created in the last 24 hours
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    existing_unread = (
        db.query(Alert)
        .filter(
            Alert.entity_type == entity_type,
            Alert.entity_id == entity_id,
            Alert.is_read.is_(False),
            Alert.created_at >= cutoff,
        )
        .first()
    )
    if existing_unread:
        return [], 0

    admins = db.query(User).filter(User.role == UserRole.ADMIN).all()
    if not admins:
        return [], 0

    entity_name = _get_entity_name(db, entity_type, entity_id)
    trigger_reason = (
        f"Sharp sentiment drop on {entity_type.value} '{entity_name}': "
        f"polarity fell from {prev_avg:.2f} to {recent_avg:.2f} (-{drop_delta:.2f})."
    )

    created_alerts: List[Alert] = []
    for admin in admins:
        alert = Alert(
            admin_id=admin.user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            trigger_reason=trigger_reason,
            is_read=False,
        )
        db.add(alert)
        created_alerts.append(alert)

    db.commit()
    for alert in created_alerts:
        db.refresh(alert)

    emails_sent = 0
    if send_email_notification:
        admin_emails = [a.email for a in admins if a.email]
        if admin_emails:
            subject = f"[Alert] Sharp Sentiment Drop: {entity_name}"
            html_body = build_sentiment_drop_html(
                entity_type=entity_type.value,
                entity_name=entity_name,
                previous_avg=prev_avg,
                recent_avg=recent_avg,
                drop_delta=drop_delta,
                trigger_reason=trigger_reason,
            )
            if send_email_sync(admin_emails, subject, html_body):
                emails_sent = len(admin_emails)

    return created_alerts, emails_sent


def scan_all_entities_for_sentiment_drops(db: Session) -> Dict[str, Any]:
    """Scan all courses and services for sharp sentiment drops."""
    courses = db.query(Course.course_id).all()
    services = db.query(Service.service_id).all()

    all_alerts: List[Alert] = []
    total_emails = 0
    entities_checked = 0

    for (course_id,) in courses:
        entities_checked += 1
        alerts, emails = evaluate_entity_sentiment_drop(db, EntityType.COURSE, course_id)
        all_alerts.extend(alerts)
        total_emails += emails

    for (service_id,) in services:
        entities_checked += 1
        alerts, emails = evaluate_entity_sentiment_drop(db, EntityType.SERVICE, service_id)
        all_alerts.extend(alerts)
        total_emails += emails

    return {
        "entities_checked": entities_checked,
        "alerts_created": len(all_alerts),
        "emails_sent": total_emails,
        "alerts": all_alerts,
    }
