from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from app.enums import AlertSeverity, AlertStatus, ReflectionStatus
from app.models import (
    Competency,
    Course,
    CourseCompetencyMapping,
    CourseSpecification,
    EnvironmentAnalysis,
    FeedbackItem,
    Project,
    ValidationAlert,
)


def _d_day(deadline: date) -> int:
    return (deadline - date.today()).days


def compute_project_metrics(session: Session, project: Project) -> dict:
    courses = session.exec(select(Course).where(Course.project_id == project.id)).all()
    specs = session.exec(
        select(CourseSpecification).where(CourseSpecification.project_id == project.id)
    ).all()
    mappings = session.exec(
        select(CourseCompetencyMapping).where(CourseCompetencyMapping.project_id == project.id)
    ).all()
    env = session.exec(
        select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project.id)
    ).first()
    feedback_items = session.exec(
        select(FeedbackItem).where(FeedbackItem.project_id == project.id)
    ).all()
    alerts = session.exec(
        select(ValidationAlert).where(ValidationAlert.project_id == project.id)
    ).all()

    course_count = len(courses)
    spec_course_ids = {s.course_id for s in specs if s.course_id}
    mapped_course_ids = {m.course_id for m in mappings}
    spec_done = len(spec_course_ids) if course_count else 0
    # also count by name match
    if course_count:
        named = {s.course_name for s in specs if s.course_name}
        for c in courses:
            if c.id in spec_course_ids or c.course_name in named:
                pass
        spec_done = sum(1 for c in courses if c.id in spec_course_ids or c.course_name in named)
    competency_done = sum(1 for c in courses if c.id in mapped_course_ids)

    critical = [a for a in alerts if a.severity == AlertSeverity.CRITICAL and a.status != AlertStatus.RESOLVED]
    warning = [a for a in alerts if a.severity == AlertSeverity.WARNING and a.status != AlertStatus.RESOLVED]

    missing_required = sum(1 for a in critical if a.alert_type.startswith(("CUR-002", "CUR-003", "ENV-001", "ENV-002", "FB-001")))
    spec_missing = sum(1 for a in critical if a.alert_type.startswith("SPEC-001"))
    comp_missing = sum(1 for a in critical if a.alert_type.startswith("COMP-001"))
    env_under = 0
    if not env or not env.internal_analysis or not env.external_analysis:
        env_under = 2
    elif env.quality_score is not None and env.quality_score < 70:
        env_under = 1
    elif any(a.alert_type.startswith("ENV-") for a in warning + critical):
        env_under = 1

    feedback_unreflected = sum(
        1
        for f in feedback_items
        if f.reflection_status in {ReflectionStatus.NOT_REFLECTED, ReflectionStatus.UNKNOWN}
        or not f.reflected_content
    )
    if not feedback_items:
        feedback_unreflected = 1

    deadline_score = 0
    dday = _d_day(project.deadline)
    if dday <= 1:
        deadline_score = 3
    elif dday <= 3:
        deadline_score = 2
    elif dday <= 7:
        deadline_score = 1

    stale_score = 1 if project.last_activity_at < datetime.utcnow() - timedelta(days=7) else 0

    risk = (
        missing_required * 10
        + spec_missing * 8
        + comp_missing * 8
        + env_under * 6
        + feedback_unreflected * 7
        + deadline_score * 5
        + stale_score * 5
    )

    gates = 0
    total_gates = 6
    if course_count and course_count == project.target_course_count and not any(
        a.alert_type.startswith("CUR-") for a in critical
    ):
        gates += 1
    if course_count and spec_done == course_count:
        gates += 1
    if course_count and competency_done == course_count:
        gates += 1
    if env and env.internal_analysis and env.external_analysis:
        gates += 1
    if feedback_items and feedback_unreflected == 0:
        gates += 1
    if not critical:
        gates += 1
    completion = round((gates / total_gates) * 100, 1)

    if not env:
        env_status = "미작성"
    elif env.quality_score is not None and env.quality_score < 70:
        env_status = "보완 필요"
    elif env.internal_analysis and env.external_analysis and env.curriculum_direction:
        env_status = "적정"
    else:
        env_status = "보완 필요"

    if not feedback_items:
        feedback_status = "미작성"
    else:
        reflected = sum(1 for f in feedback_items if f.reflection_status == ReflectionStatus.REFLECTED)
        rate = reflected / len(feedback_items)
        feedback_status = "적정" if rate >= 0.8 else ("보완" if rate >= 0.4 else "미흡")

    reflection_rate = 0.0
    if feedback_items:
        reflection_rate = round(
            sum(1 for f in feedback_items if f.reflected_content) / len(feedback_items) * 100,
            1,
        )

    next_actions: list[str] = []
    for a in sorted(critical, key=lambda x: x.risk_score, reverse=True)[:3]:
        next_actions.append(a.recommendation or a.title)

    return {
        "recognized_course_count": course_count,
        "spec_done": spec_done,
        "competency_done": competency_done,
        "env_status": env_status,
        "feedback_status": feedback_status,
        "feedback_reflection_rate": reflection_rate,
        "critical_count": len(critical),
        "warning_count": len(warning),
        "risk_score": risk,
        "d_day": dday,
        "completion_rate": completion,
        "next_actions": next_actions,
        "spec_label": f"{spec_done}/{course_count or project.target_course_count}",
        "comp_label": f"{competency_done}/{course_count or project.target_course_count}",
    }
