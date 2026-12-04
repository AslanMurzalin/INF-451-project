from collections import defaultdict
from typing import Dict, List, Optional
from sqlalchemy.orm import Session, joinedload

from app.models.course import Course
from app.models.service import Service
from app.models.feedback import Feedback
from app.models.topic import FeedbackTopic
from app.models.enums import SentimentLabel, AnalysisStatus
from app.schemas.trend import (
    TopicFrequencyPoint,
    SemesterTrendPoint,
    EntityTrendResponse,
)
from app.services.semester_manager import get_semester_info


def get_entity_trends(
    db: Session,
    entity_type: str,
    entity_id: int,
) -> Optional[EntityTrendResponse]:
    """
    Aggregate sentiment and topic frequency by university semester for a course or service.
    Requires at least two semesters of data to show a trend.
    """
    norm_type = entity_type.strip().lower()
    if norm_type == "course":
        entity = db.query(Course).filter(Course.course_id == entity_id).first()
        if not entity:
            return None
        entity_name = entity.title
        feedback_filter = Feedback.course_id == entity_id
    elif norm_type == "service":
        entity = db.query(Service).filter(Service.service_id == entity_id).first()
        if not entity:
            return None
        entity_name = entity.name
        feedback_filter = Feedback.service_id == entity_id
    else:
        raise ValueError("entity_type must be 'course' or 'service'")

    feedbacks = (
        db.query(Feedback)
        .options(
            joinedload(Feedback.analysis),
            joinedload(Feedback.feedback_topics).joinedload(FeedbackTopic.topic),
        )
        .filter(feedback_filter)
        .all()
    )

    # Group feedbacks by semester using the university calendar
    buckets: Dict[str, Dict] = {}
    for fb in feedbacks:
        sem = get_semester_info(fb.submitted_at)
        code = sem["semester_code"]
        if code not in buckets:
            buckets[code] = {
                "info": sem,
                "feedbacks": [],
            }
        buckets[code]["feedbacks"].append(fb)

    sorted_buckets = sorted(buckets.values(), key=lambda b: b["info"]["sort_key"])

    total_topic_counts: Dict[str, int] = defaultdict(int)
    semester_points: List[SemesterTrendPoint] = []

    for bucket in sorted_buckets:
        sem_info = bucket["info"]
        fbs = bucket["feedbacks"]
        total_fb = len(fbs)

        pos = 0
        neu = 0
        neg = 0
        analyzed = 0
        topic_counts: Dict[int, Dict] = {}

        for fb in fbs:
            if fb.analysis and fb.analysis.status == AnalysisStatus.DONE and fb.analysis.sentiment_label:
                analyzed += 1
                if fb.analysis.sentiment_label == SentimentLabel.POSITIVE:
                    pos += 1
                elif fb.analysis.sentiment_label == SentimentLabel.NEUTRAL:
                    neu += 1
                elif fb.analysis.sentiment_label == SentimentLabel.NEGATIVE:
                    neg += 1

            for ft in fb.feedback_topics or []:
                if not ft.topic:
                    continue
                tid = ft.topic.topic_id
                tname = ft.topic.name
                if tid not in topic_counts:
                    topic_counts[tid] = {"topic_id": tid, "topic_name": tname, "count": 0}
                topic_counts[tid]["count"] += 1
                total_topic_counts[tname] += 1

        topics_list = [
            TopicFrequencyPoint(
                topic_id=tc["topic_id"],
                topic_name=tc["topic_name"],
                count=tc["count"],
                percentage=round((tc["count"] / total_fb) * 100.0, 1) if total_fb > 0 else 0.0,
            )
            for tc in sorted(
                topic_counts.values(),
                key=lambda item: (-item["count"], item["topic_name"]),
            )
        ]

        has_analyzed = analyzed > 0
        pos_pct = round((pos / analyzed) * 100.0, 1) if has_analyzed else None
        neu_pct = round((neu / analyzed) * 100.0, 1) if has_analyzed else None
        neg_pct = round((neg / analyzed) * 100.0, 1) if has_analyzed else None
        satisfaction_idx = (
            round(((pos * 100.0 + neu * 50.0) / analyzed), 1) if has_analyzed else None
        )

        semester_points.append(
            SemesterTrendPoint(
                semester_code=sem_info["semester_code"],
                semester_name=sem_info["semester_name"],
                period=sem_info["period"],
                is_break=sem_info["is_break"],
                total_feedbacks=total_fb,
                analyzed_feedbacks=analyzed,
                positive_count=pos,
                neutral_count=neu,
                negative_count=neg,
                positive_percentage=pos_pct,
                neutral_percentage=neu_pct,
                negative_percentage=neg_pct,
                satisfaction_index=satisfaction_idx,
                topics=topics_list,
            )
        )

    semester_count = len(semester_points)
    has_sufficient_data = semester_count >= 2

    if semester_count == 0:
        message = "No feedback data found for this selection. At least two semesters of data are needed to show a trend."
    elif semester_count == 1:
        message = (
            f"Only 1 semester of data ({semester_points[0].semester_code}) exists. "
            "At least two semesters of data are needed to show a trend."
        )
    else:
        message = None

    all_topics = [
        name
        for name, _ in sorted(
            total_topic_counts.items(),
            key=lambda kv: (-kv[1], kv[0]),
        )
    ]

    return EntityTrendResponse(
        entity_type=norm_type,
        entity_id=entity_id,
        entity_name=entity_name,
        semester_count=semester_count,
        has_sufficient_data=has_sufficient_data,
        message=message,
        all_topics=all_topics,
        semesters=semester_points,
    )
