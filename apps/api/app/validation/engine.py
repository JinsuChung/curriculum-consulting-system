from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Optional

from sqlmodel import Session, select

from app.enums import AlertSeverity, DetectedBy, ReflectionStatus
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


@dataclass
class AlertDraft:
    alert_type: str
    severity: AlertSeverity
    title: str
    description: str
    evidence: str = ""
    recommendation: str = ""
    course_id: Optional[int] = None
    risk_score: int = 0
    detected_by: DetectedBy = DetectedBy.RULE


def _upsert_alerts(session: Session, project_id: int, drafts: list[AlertDraft], rule_prefix: str | None = None) -> int:
    existing = session.exec(select(ValidationAlert).where(ValidationAlert.project_id == project_id)).all()
    if rule_prefix:
        to_remove = [
            a
            for a in existing
            if a.detected_by == DetectedBy.RULE and a.alert_type.startswith(rule_prefix)
        ]
    else:
        to_remove = [a for a in existing if a.detected_by == DetectedBy.RULE]

    for alert in to_remove:
        session.delete(alert)
    session.commit()

    created = 0
    for d in drafts:
        alert = ValidationAlert(
            project_id=project_id,
            course_id=d.course_id,
            alert_type=d.alert_type,
            severity=d.severity,
            title=d.title,
            description=d.description,
            evidence=d.evidence,
            recommendation=d.recommendation,
            detected_by=d.detected_by,
            risk_score=d.risk_score,
        )
        session.add(alert)
        created += 1
    session.commit()
    return created


def validate_curriculum(project: Project, courses: list[Course]) -> list[AlertDraft]:
    drafts: list[AlertDraft] = []
    if project.target_course_count != len(courses):
        drafts.append(
            AlertDraft(
                alert_type="CUR-001",
                severity=AlertSeverity.CRITICAL,
                title="대상 교과목 수 불일치",
                description=(
                    f"초기 등록 교과목 수는 {project.target_course_count}개이나 "
                    f"업로드된 교육과정표에는 {len(courses)}개가 있습니다."
                ),
                recommendation="교육과정표 교과목 수를 초기 등록값과 맞추거나 과제 정보를 수정하십시오.",
                risk_score=10,
            )
        )

    names: list[str] = []
    codes: list[str] = []
    for c in courses:
        names.append(c.course_name)
        if c.course_code:
            codes.append(c.course_code)
        if not c.course_name or not str(c.course_name).strip():
            drafts.append(
                AlertDraft(
                    alert_type="CUR-002",
                    severity=AlertSeverity.CRITICAL,
                    title="교과목명 누락",
                    description="교과목명이 비어 있습니다.",
                    course_id=c.id,
                    risk_score=10,
                )
            )
        missing = []
        if c.grade is None:
            missing.append("학년")
        if c.semester is None:
            missing.append("학기")
        if c.credits is None:
            missing.append("학점")
        if not c.course_type:
            missing.append("이수구분")
        if missing:
            drafts.append(
                AlertDraft(
                    alert_type="CUR-003",
                    severity=AlertSeverity.CRITICAL,
                    title="필수값 누락",
                    description=f"{c.course_name}: {', '.join(missing)} 누락",
                    course_id=c.id,
                    recommendation="학년/학기/학점/이수구분을 입력하십시오.",
                    risk_score=10,
                )
            )
        if c.credits is not None and c.credits <= 0:
            drafts.append(
                AlertDraft(
                    alert_type="CUR-005",
                    severity=AlertSeverity.WARNING,
                    title="학점 이상값",
                    description=f"{c.course_name}: 학점이 {c.credits}입니다.",
                    course_id=c.id,
                    risk_score=3,
                )
            )

    name_counts = Counter(names)
    for name, count in name_counts.items():
        if count > 1:
            drafts.append(
                AlertDraft(
                    alert_type="CUR-004",
                    severity=AlertSeverity.WARNING,
                    title="교과목명 중복",
                    description=f"교과목명 '{name}'이(가) {count}회 중복됩니다.",
                    risk_score=3,
                )
            )
    code_counts = Counter(codes)
    for code, count in code_counts.items():
        if count > 1:
            drafts.append(
                AlertDraft(
                    alert_type="CUR-004",
                    severity=AlertSeverity.WARNING,
                    title="교과목코드 중복",
                    description=f"교과목코드 '{code}'이(가) {count}회 중복됩니다.",
                    risk_score=3,
                )
            )
    return drafts


def validate_specs(courses: list[Course], specs: list[CourseSpecification]) -> list[AlertDraft]:
    drafts: list[AlertDraft] = []
    spec_by_course = {s.course_id: s for s in specs if s.course_id}
    spec_names = {s.course_name for s in specs if s.course_name}
    course_names = {c.course_name for c in courses}

    for c in courses:
        spec = spec_by_course.get(c.id)
        if not spec and c.course_name not in spec_names:
            drafts.append(
                AlertDraft(
                    alert_type="SPEC-001",
                    severity=AlertSeverity.CRITICAL,
                    title="교과목 명세표 미작성",
                    description=f"교육과정표 과목 '{c.course_name}'에 대응되는 명세표가 없습니다.",
                    course_id=c.id,
                    recommendation="해당 과목의 교과목 명세표를 작성·업로드하십시오.",
                    risk_score=8,
                )
            )
            continue
        if not spec:
            continue
        if not spec.objectives or not spec.objectives.strip():
            drafts.append(
                AlertDraft(
                    alert_type="SPEC-002",
                    severity=AlertSeverity.CRITICAL,
                    title="교과목 목표 누락",
                    description=f"{c.course_name}: 교과목 목표가 없습니다.",
                    course_id=c.id,
                    risk_score=8,
                )
            )
        if not spec.assessment_method or not spec.assessment_method.strip():
            drafts.append(
                AlertDraft(
                    alert_type="SPEC-003",
                    severity=AlertSeverity.WARNING,
                    title="평가방법 누락",
                    description=f"{c.course_name}: 평가방법이 없습니다.",
                    course_id=c.id,
                    risk_score=3,
                )
            )
        if spec.contents and len(spec.contents.strip()) < 20:
            drafts.append(
                AlertDraft(
                    alert_type="SPEC-004",
                    severity=AlertSeverity.WARNING,
                    title="수업내용이 지나치게 짧음",
                    description=f"{c.course_name}: 수업내용이 너무 짧습니다.",
                    course_id=c.id,
                    risk_score=3,
                )
            )

    for s in specs:
        name = s.course_name
        if name and name not in course_names and not s.course_id:
            drafts.append(
                AlertDraft(
                    alert_type="SPEC-005",
                    severity=AlertSeverity.WARNING,
                    title="명세표만 존재",
                    description=f"명세표 '{name}'은(는) 교육과정표에 없는 과목입니다.",
                    risk_score=3,
                )
            )
    return drafts


def validate_competencies(
    courses: list[Course],
    competencies: list[Competency],
    mappings: list[CourseCompetencyMapping],
) -> list[AlertDraft]:
    drafts: list[AlertDraft] = []
    mapped_course_ids = {m.course_id for m in mappings}
    mapped_comp_ids = {m.competency_id for m in mappings}
    valid_comp_ids = {c.id for c in competencies}

    for c in courses:
        if c.id not in mapped_course_ids:
            drafts.append(
                AlertDraft(
                    alert_type="COMP-001",
                    severity=AlertSeverity.CRITICAL,
                    title="전공핵심역량 미매칭",
                    description=f"교과목 '{c.course_name}'에 전공핵심역량 매칭이 없습니다.",
                    course_id=c.id,
                    recommendation="역량 매칭표에 해당 과목을 추가하십시오.",
                    risk_score=8,
                )
            )

    for m in mappings:
        if m.competency_id not in valid_comp_ids:
            drafts.append(
                AlertDraft(
                    alert_type="COMP-002",
                    severity=AlertSeverity.CRITICAL,
                    title="정의되지 않은 역량명 사용",
                    description=f"매핑에 정의되지 않은 역량 ID {m.competency_id}가 사용되었습니다.",
                    course_id=m.course_id,
                    risk_score=8,
                )
            )

    if courses and competencies:
        counts = Counter(m.competency_id for m in mappings)
        for cid, count in counts.items():
            ratio = count / max(len(courses), 1)
            if ratio >= 0.8:
                name = next((c.name for c in competencies if c.id == cid), str(cid))
                drafts.append(
                    AlertDraft(
                        alert_type="COMP-003",
                        severity=AlertSeverity.WARNING,
                        title="역량 편중",
                        description=f"역량 '{name}'에 {ratio:.0%} 과목이 편중되어 있습니다.",
                        risk_score=3,
                    )
                )

    for comp in competencies:
        if comp.id not in mapped_comp_ids:
            drafts.append(
                AlertDraft(
                    alert_type="COMP-004",
                    severity=AlertSeverity.WARNING,
                    title="미연결 역량",
                    description=f"역량 '{comp.name}'에 연결된 교과목이 없습니다.",
                    risk_score=3,
                )
            )
    return drafts


def validate_environment(env: EnvironmentAnalysis | None) -> list[AlertDraft]:
    drafts: list[AlertDraft] = []
    if not env or not (env.internal_analysis and env.internal_analysis.strip()):
        drafts.append(
            AlertDraft(
                alert_type="ENV-001",
                severity=AlertSeverity.CRITICAL,
                title="내부 환경 분석 누락",
                description="내부 환경 분석이 없습니다.",
                recommendation="대학 내부 분석 내용을 작성하십시오.",
                risk_score=10,
            )
        )
    if not env or not (env.external_analysis and env.external_analysis.strip()):
        drafts.append(
            AlertDraft(
                alert_type="ENV-002",
                severity=AlertSeverity.CRITICAL,
                title="외부 환경 분석 누락",
                description="외부 환경 분석이 없습니다.",
                recommendation="산업·사회 요구 등 외부 분석을 작성하십시오.",
                risk_score=10,
            )
        )
    if env and (not env.implication or not env.implication.strip()):
        drafts.append(
            AlertDraft(
                alert_type="ENV-003",
                severity=AlertSeverity.WARNING,
                title="시사점 도출 없음",
                description="환경 분석 시사점이 없습니다.",
                risk_score=3,
            )
        )
    if env and (not env.curriculum_direction or not env.curriculum_direction.strip()):
        drafts.append(
            AlertDraft(
                alert_type="ENV-004",
                severity=AlertSeverity.WARNING,
                title="개편 방향 연결 부족",
                description="환경 분석과 교육과정 개편 방향의 연결이 부족합니다.",
                risk_score=3,
            )
        )
    return drafts


def validate_feedback(items: list[FeedbackItem]) -> list[AlertDraft]:
    drafts: list[AlertDraft] = []
    if not items:
        drafts.append(
            AlertDraft(
                alert_type="FB-001",
                severity=AlertSeverity.CRITICAL,
                title="주요 환류사항 누락",
                description="주요 환류사항이 등록되지 않았습니다.",
                recommendation="이전 운영·평가 결과와 개선 요구를 등록하십시오.",
                risk_score=10,
            )
        )
        return drafts

    for item in items:
        if not item.reflected_content or not item.reflected_content.strip():
            drafts.append(
                AlertDraft(
                    alert_type="FB-002",
                    severity=AlertSeverity.CRITICAL,
                    title="환류 반영 내용 없음",
                    description=f"환류사항 '{item.feedback_issue[:40]}...'에 반영 내용이 없습니다."
                    if len(item.feedback_issue) > 40
                    else f"환류사항 '{item.feedback_issue}'에 반영 내용이 없습니다.",
                    risk_score=10,
                )
            )
        elif not item.linked_course_id and item.reflection_status != ReflectionStatus.REFLECTED:
            drafts.append(
                AlertDraft(
                    alert_type="FB-003",
                    severity=AlertSeverity.WARNING,
                    title="연결 교과목 없음",
                    description=f"환류사항 '{item.feedback_issue[:30]}'에 연결 교과목/정책이 없습니다.",
                    risk_score=3,
                )
            )
        if item.reflection_status == ReflectionStatus.NOT_REFLECTED:
            drafts.append(
                AlertDraft(
                    alert_type="FB-005",
                    severity=AlertSeverity.WARNING,
                    title="환류 미반영",
                    description=f"환류사항이 미반영 상태입니다: {item.feedback_issue[:50]}",
                    risk_score=7,
                )
            )
    return drafts


def run_rule_validation(session: Session, project_id: int) -> int:
    project = session.get(Project, project_id)
    if not project:
        return 0
    courses = session.exec(select(Course).where(Course.project_id == project_id)).all()
    specs = session.exec(
        select(CourseSpecification).where(CourseSpecification.project_id == project_id)
    ).all()
    competencies = session.exec(select(Competency).where(Competency.project_id == project_id)).all()
    mappings = session.exec(
        select(CourseCompetencyMapping).where(CourseCompetencyMapping.project_id == project_id)
    ).all()
    env = session.exec(
        select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project_id)
    ).first()
    feedback_items = session.exec(
        select(FeedbackItem).where(FeedbackItem.project_id == project_id)
    ).all()

    drafts: list[AlertDraft] = []
    drafts.extend(validate_curriculum(project, list(courses)))
    drafts.extend(validate_specs(list(courses), list(specs)))
    drafts.extend(validate_competencies(list(courses), list(competencies), list(mappings)))
    drafts.extend(validate_environment(env))
    drafts.extend(validate_feedback(list(feedback_items)))
    return _upsert_alerts(session, project_id, drafts)
