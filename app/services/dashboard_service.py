from collections import defaultdict
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload

from app.models.department import Department
from app.models.course import Course
from app.models.feedback import Feedback
from app.models.topic import FeedbackTopic
from app.models.enums import SentimentLabel, AnalysisStatus
from app.schemas.dashboard import (
    OverallSentimentSummary,
    DepartmentTopicBrief,
    DepartmentAnalyticsItem,
    InstitutionTopicItem,
    ProblemAreaItem,
    InstitutionDashboardResponse,
)
from app.schemas.trend import TopicFrequencyPoint, SemesterTrendPoint
from app.services.semester_manager import get_semester_info


def _resolve_department_id(fb: Feedback) -> Optional[int]:
    """Resolve the academic department associated with a feedback entry, if any."""
    if fb.course and fb.course.department_id:
        return fb.course.department_id
    if fb.survey and fb.survey.course_id and fb.survey.creator and fb.survey.creator.department_id:
        return fb.survey.creator.department_id
    if fb.survey and fb.survey.creator and fb.survey.creator.department_id:
        return fb.survey.creator.department_id
    if fb.user and fb.user.department_id and fb.course_id is not None:
        return fb.user.department_id
    return None


def _count_sentiments(feedbacks: List[Feedback]) -> Tuple[int, int, int, int]:
    """Return (analyzed, positive, neutral, negative) counts for a list of feedbacks."""
    analyzed = pos = neu = neg = 0
    for fb in feedbacks:
        if fb.analysis and fb.analysis.status == AnalysisStatus.DONE and fb.analysis.sentiment_label:
            analyzed += 1
            if fb.analysis.sentiment_label == SentimentLabel.POSITIVE:
                pos += 1
            elif fb.analysis.sentiment_label == SentimentLabel.NEUTRAL:
                neu += 1
            elif fb.analysis.sentiment_label == SentimentLabel.NEGATIVE:
                neg += 1
    return analyzed, pos, neu, neg


def _compute_percentages(analyzed: int, pos: int, neu: int, neg: int):
    if analyzed <= 0:
        return None, None, None, None
    pos_pct = round((pos / analyzed) * 100.0, 1)
    neu_pct = round((neu / analyzed) * 100.0, 1)
    neg_pct = round((neg / analyzed) * 100.0, 1)
    sat_idx = round(((pos * 100.0 + neu * 50.0) / analyzed), 1)
    return pos_pct, neu_pct, neg_pct, sat_idx


def _classify_problem_level(has_data: bool, neg_pct: Optional[float], pos: int, neg: int) -> str:
    if not has_data or neg_pct is None:
        return "no_data"
    if neg_pct >= 40.0 or (neg > pos and neg >= 2):
        return "critical"
    if neg_pct >= 25.0:
        return "warning"
    return "healthy"


def get_institution_dashboard(db: Session) -> InstitutionDashboardResponse:
    """
    Aggregate sentiment, top topics, semester trends, and problem areas across all departments.
    """
    departments = db.query(Department).order_by(Department.name.asc()).all()
    dept_name_by_id: Dict[int, str] = {d.department_id: d.name for d in departments}

    course_counts: Dict[int, int] = defaultdict(int)
    for c in db.query(Course.department_id).all():
        course_counts[c.department_id] += 1

    feedbacks = (
        db.query(Feedback)
        .options(
            joinedload(Feedback.analysis),
            joinedload(Feedback.course),
            joinedload(Feedback.survey),
            joinedload(Feedback.user),
            joinedload(Feedback.feedback_topics).joinedload(FeedbackTopic.topic),
        )
        .all()
    )

    # 1. Institution-wide sentiment
    all_analyzed, all_pos, all_neu, all_neg = _count_sentiments(feedbacks)
    ov_pos, ov_neu, ov_neg, ov_sat = _compute_percentages(all_analyzed, all_pos, all_neu, all_neg)

    # 2. Group feedbacks by department
    dept_feedbacks: Dict[int, List[Feedback]] = defaultdict(list)
    for fb in feedbacks:
        did = _resolve_department_id(fb)
        if did is not None and did in dept_name_by_id:
            dept_feedbacks[did].append(fb)

    dept_items: List[DepartmentAnalyticsItem] = []
    for dept in departments:
        did = dept.department_id
        fbs = dept_feedbacks.get(did, [])
        analyzed, pos, neu, neg = _count_sentiments(fbs)
        has_data = analyzed > 0
        pos_pct, neu_pct, neg_pct, sat_idx = _compute_percentages(analyzed, pos, neu, neg)
        level = _classify_problem_level(has_data, neg_pct, pos, neg)

        # Top topics within this department
        d_topics: Dict[str, Dict[str, int]] = {}
        for fb in fbs:
            is_neg = bool(
                fb.analysis
                and fb.analysis.status == AnalysisStatus.DONE
                and fb.analysis.sentiment_label == SentimentLabel.NEGATIVE
            )
            for ft in fb.feedback_topics or []:
                if not ft.topic:
                    continue
                tname = ft.topic.name
                if tname not in d_topics:
                    d_topics[tname] = {"count": 0, "neg": 0}
                d_topics[tname]["count"] += 1
                if is_neg:
                    d_topics[tname]["neg"] += 1

        top_dept_topics = [
            DepartmentTopicBrief(topic_name=tname, count=vals["count"], negative_count=vals["neg"])
            for tname, vals in sorted(d_topics.items(), key=lambda kv: (-kv[1]["count"], -kv[1]["neg"], kv[0]))[:5]
        ]

        dept_items.append(
            DepartmentAnalyticsItem(
                department_id=did,
                department_name=dept.name,
                course_count=course_counts.get(did, 0),
                total_feedbacks=len(fbs),
                analyzed_feedbacks=analyzed,
                has_data=has_data,
                positive_count=pos,
                neutral_count=neu,
                negative_count=neg,
                positive_percentage=pos_pct,
                neutral_percentage=neu_pct,
                negative_percentage=neg_pct,
                satisfaction_index=sat_idx,
                problem_level=level,
                top_topics=top_dept_topics,
            )
        )

    # Sort departments: highest negative percentage first, no_data last
    dept_items.sort(
        key=lambda d: (
            0 if d.has_data else 1,
            -(d.negative_percentage or 0.0),
            -d.total_feedbacks,
            d.department_name,
        )
    )

    departments_with_data = sum(1 for d in dept_items if d.has_data)
    overall_summary = OverallSentimentSummary(
        total_departments=len(departments),
        departments_with_data=departments_with_data,
        total_feedbacks=len(feedbacks),
        total_analyzed=all_analyzed,
        positive_count=all_pos,
        neutral_count=all_neu,
        negative_count=all_neg,
        positive_percentage=ov_pos,
        neutral_percentage=ov_neu,
        negative_percentage=ov_neg,
        satisfaction_index=ov_sat,
    )

    # 3. Institution-wide Top Topics across all departments
    topic_agg: Dict[int, Dict] = {}
    for fb in feedbacks:
        did = _resolve_department_id(fb)
        dname = dept_name_by_id.get(did) if did is not None else None
        label = (
            fb.analysis.sentiment_label
            if fb.analysis and fb.analysis.status == AnalysisStatus.DONE
            else None
        )
        for ft in fb.feedback_topics or []:
            if not ft.topic:
                continue
            tid = ft.topic.topic_id
            if tid not in topic_agg:
                topic_agg[tid] = {
                    "topic_id": tid,
                    "topic_name": ft.topic.name,
                    "total": 0,
                    "pos": 0,
                    "neu": 0,
                    "neg": 0,
                    "depts": set(),
                }
            entry = topic_agg[tid]
            entry["total"] += 1
            if label == SentimentLabel.POSITIVE:
                entry["pos"] += 1
            elif label == SentimentLabel.NEUTRAL:
                entry["neu"] += 1
            elif label == SentimentLabel.NEGATIVE:
                entry["neg"] += 1
            if dname:
                entry["depts"].add(dname)

    top_topics: List[InstitutionTopicItem] = []
    for entry in sorted(topic_agg.values(), key=lambda e: (-e["total"], -e["neg"], e["topic_name"]))[:10]:
        if entry["neg"] > entry["pos"] and entry["neg"] >= entry["neu"]:
            predom = "negative"
        elif entry["pos"] > entry["neg"] and entry["pos"] >= entry["neu"]:
            predom = "positive"
        else:
            predom = "neutral"

        top_topics.append(
            InstitutionTopicItem(
                topic_id=entry["topic_id"],
                topic_name=entry["topic_name"],
                total_count=entry["total"],
                positive_count=entry["pos"],
                neutral_count=entry["neu"],
                negative_count=entry["neg"],
                predominant_sentiment=predom,
                affected_departments=sorted(entry["depts"]),
            )
        )

    # 4. Institution-wide Semester Trends
    sem_buckets: Dict[str, Dict] = {}
    for fb in feedbacks:
        sem = get_semester_info(fb.submitted_at)
        code = sem["semester_code"]
        if code not in sem_buckets:
            sem_buckets[code] = {"info": sem, "feedbacks": []}
        sem_buckets[code]["feedbacks"].append(fb)

    trend_points: List[SemesterTrendPoint] = []
    for bucket in sorted(sem_buckets.values(), key=lambda b: b["info"]["sort_key"]):
        sem_info = bucket["info"]
        fbs = bucket["feedbacks"]
        total_fb = len(fbs)
        analyzed, pos, neu, neg = _count_sentiments(fbs)
        pos_pct, neu_pct, neg_pct, sat_idx = _compute_percentages(analyzed, pos, neu, neg)

        sem_topic_counts: Dict[int, Dict] = {}
        for fb in fbs:
            for ft in fb.feedback_topics or []:
                if not ft.topic:
                    continue
                tid = ft.topic.topic_id
                if tid not in sem_topic_counts:
                    sem_topic_counts[tid] = {"topic_id": tid, "topic_name": ft.topic.name, "count": 0}
                sem_topic_counts[tid]["count"] += 1

        topics_list = [
            TopicFrequencyPoint(
                topic_id=tc["topic_id"],
                topic_name=tc["topic_name"],
                count=tc["count"],
                percentage=round((tc["count"] / total_fb) * 100.0, 1) if total_fb > 0 else 0.0,
            )
            for tc in sorted(sem_topic_counts.values(), key=lambda item: (-item["count"], item["topic_name"]))
        ]

        trend_points.append(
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
                satisfaction_index=sat_idx,
                topics=topics_list,
            )
        )

    has_sufficient_trend_data = len(trend_points) >= 2
    trend_message = (
        None
        if has_sufficient_trend_data
        else "At least two semesters of institution-wide data are needed to display a trend."
    )

    # 5. Problem Areas Highlight
    problem_areas: List[ProblemAreaItem] = []
    for d in dept_items:
        if d.problem_level in ("critical", "warning"):
            top_neg_topic = next((t.topic_name for t in d.top_topics if t.negative_count > 0), None)
            detail = (
                f"Top issue: {top_neg_topic}"
                if top_neg_topic
                else f"{d.negative_count} negative of {d.analyzed_feedbacks} analyzed feedbacks"
            )
            problem_areas.append(
                ProblemAreaItem(
                    kind="department",
                    title=d.department_name,
                    severity="high" if d.problem_level == "critical" else "medium",
                    metric_label=f"{d.negative_percentage}% negative",
                    detail=detail,
                )
            )

    for t in top_topics:
        if t.predominant_sentiment == "negative" or t.negative_count >= 2:
            depts_str = ", ".join(t.affected_departments) if t.affected_departments else "Campus Services / General"
            problem_areas.append(
                ProblemAreaItem(
                    kind="topic",
                    title=t.topic_name,
                    severity="high" if t.predominant_sentiment == "negative" else "medium",
                    metric_label=f"{t.negative_count} negative / {t.total_count} total",
                    detail=f"Affects: {depts_str}",
                )
            )

    return InstitutionDashboardResponse(
        overall_sentiment=overall_summary,
        departments=dept_items,
        top_topics=top_topics,
        trends=trend_points,
        has_sufficient_trend_data=has_sufficient_trend_data,
        trend_message=trend_message,
        problem_areas=problem_areas,
    )
