from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.models.alert import Alert
from app.models.course import Course
from app.models.enums import EntityType
from app.models.service import Service
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.notification import (
    AlertResponse,
    AlertScanResponse,
    UnreadAlertCountResponse,
)
from app.services.alert_service import scan_all_entities_for_sentiment_drops

router = APIRouter()


def _to_alert_response(db: Session, alert: Alert) -> AlertResponse:
    entity_name = None
    if alert.entity_type == EntityType.COURSE:
        course = db.query(Course).filter(Course.course_id == alert.entity_id).first()
        entity_name = course.title if course else None
    elif alert.entity_type == EntityType.SERVICE:
        service = db.query(Service).filter(Service.service_id == alert.entity_id).first()
        entity_name = service.name if service else None

    return AlertResponse(
        alert_id=alert.alert_id,
        admin_id=alert.admin_id,
        entity_type=alert.entity_type,
        entity_id=alert.entity_id,
        entity_name=entity_name,
        trigger_reason=alert.trigger_reason,
        is_read=alert.is_read,
        created_at=alert.created_at,
    )


@router.get("/", response_model=List[AlertResponse])
def list_admin_alerts(
    unread_only: bool = Query(False, description="Return only unread alerts"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """List sentiment drop alerts for the current admin."""
    query = db.query(Alert).filter(Alert.admin_id == current_user.user_id)
    if unread_only:
        query = query.filter(Alert.is_read.is_(False))
    alerts = query.order_by(Alert.created_at.desc(), Alert.alert_id.desc()).offset(skip).limit(limit).all()
    return [_to_alert_response(db, a) for a in alerts]


@router.get("/unread-count", response_model=UnreadAlertCountResponse)
def get_unread_alert_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Get count of unread sentiment drop alerts for the current admin."""
    count = (
        db.query(Alert)
        .filter(Alert.admin_id == current_user.user_id, Alert.is_read.is_(False))
        .count()
    )
    return UnreadAlertCountResponse(unread_count=count)


@router.patch("/{alert_id}/read", response_model=AlertResponse)
def mark_alert_as_read(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Mark a specific alert as read."""
    alert = (
        db.query(Alert)
        .filter(Alert.alert_id == alert_id, Alert.admin_id == current_user.user_id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    alert.is_read = True
    db.commit()
    db.refresh(alert)
    return _to_alert_response(db, alert)


@router.post("/read-all", response_model=MessageResponse)
def mark_all_alerts_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Mark all alerts for the current admin as read."""
    db.query(Alert).filter(
        Alert.admin_id == current_user.user_id,
        Alert.is_read.is_(False),
    ).update({"is_read": True}, synchronize_session=False)
    db.commit()
    return MessageResponse(message="All alerts marked as read.")


@router.post("/check", response_model=AlertScanResponse)
def trigger_sentiment_drop_scan(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Manually scan all courses and services for sharp sentiment drops and notify admins."""
    result = scan_all_entities_for_sentiment_drops(db)
    return AlertScanResponse(
        entities_checked=result["entities_checked"],
        alerts_created=result["alerts_created"],
        emails_sent=result["emails_sent"],
        alerts=[_to_alert_response(db, a) for a in result["alerts"]],
    )
