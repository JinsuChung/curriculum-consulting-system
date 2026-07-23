from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from sqlmodel import Session, select

from app.config import get_settings
from app.enums import AlertSeverity, DetectedBy
from app.models import (
    Competency,
    Course,
    CourseCompetencyMapping,
    CourseSpecification,
    EnvironmentAnalysis,
    FeedbackItem,
    LlmReviewCache,
    ParsedDocument,
    Project,
    ValidationAlert,
)


def mask_pii(text: str) -> str:
    text = re.sub(r"\b\d{2,3}-\d{3,4}-\d{4}\b", "[전화번호]", text)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[이메일]", text)
    text = re.sub(r"\b\d{6}-[1-4]\d{6}\b", "[주민번호]", text)
    return text


def _hash_payload(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _heuristic_review(payload: dict[str, Any]) -> dict[str, Any]:
    """Fallback when OpenAI API key is absent."""
    alerts: list[dict[str, Any]] = []
    score = 80
    env = payload.get("environment") or {}
    if env.get("external") and not env.get("curriculum_direction"):
        score -= 15
        alerts.append(
            {
                "type": "ENV_LINK_WEAK",
                "severity": "warning",
                "title": "환경 분석과 교육과정 개편 방향의 연결 부족",
                "evidence": "외부 환경 분석은 있으나 교과목 개편 연결이 명확하지 않습니다.",
                "recommendation": "분석 결과가 어떤 교과목 신설·개편으로 이어지는지 명시하십시오.",
                "consultant_review_required": True,
            }
        )
    if env.get("external") and len(str(env.get("external"))) < 40:
        score -= 10
        alerts.append(
            {
                "type": "ENV-005",
                "severity": "warning",
                "title": "단순 문장 채우기 의심",
                "evidence": "외부 환경 분석 분량이 매우 짧습니다.",
                "recommendation": "근거 자료와 시사점을 보강하십시오.",
                "consultant_review_required": True,
            }
        )

    for item in payload.get("course_reviews", []):
        objectives = item.get("objectives") or ""
        comps = item.get("competencies") or []
        if comps and objectives and not any(c.get("name", "")[:2] in objectives for c in comps):
            score -= 5
            alerts.append(
                {
                    "type": "COMP-005",
                    "severity": "warning",
                    "title": f"{item.get('course_name')}: 목표-역량 정합성 낮음",
                    "evidence": "교과목 목표에 매칭 역량 키워드가 충분히 반영되지 않았습니다.",
                    "recommendation": "교과목 목표에 매칭 역량과의 연결 설명을 추가하십시오.",
                    "consultant_review_required": True,
                    "course_name": item.get("course_name"),
                }
            )

    for fb in payload.get("feedback_items", []):
        if fb.get("issue") and fb.get("reflected") and fb.get("issue")[:4] not in str(fb.get("reflected")):
            score -= 5
            alerts.append(
                {
                    "type": "FB-004",
                    "severity": "warning",
                    "title": "환류와 개선 내용 관련성 낮음",
                    "evidence": f"환류 '{fb.get('issue')[:40]}'와 반영 내용의 연결이 약합니다.",
                    "recommendation": "이전 지적사항과 이번 개선 내용을 직접 연결해 서술하십시오.",
                    "consultant_review_required": True,
                }
            )

    judgement = "적정" if score >= 80 else ("보완 필요" if score >= 60 else "미흡")
    return {
        "overall_score": max(score, 0),
        "judgement": judgement,
        "alerts": alerts,
        "summary_for_consultant": f"자동 의미 검토 결과 {judgement}(점수 {max(score, 0)})입니다.",
        "next_actions_for_department": [a["recommendation"] for a in alerts[:5]],
    }


async def _call_openai(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    if not settings.openai_api_key:
        return _heuristic_review(payload)

    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    prompt = {
        "role": "system",
        "content": (
            "당신은 대학 교육과정 개발·개편 보고서 검토 전문가입니다. "
            "반드시 JSON만 출력하세요. 스키마: overall_score, judgement, alerts[], "
            "summary_for_consultant, next_actions_for_department"
        ),
    }
    user = {
        "role": "user",
        "content": mask_pii(json.dumps(payload, ensure_ascii=False)),
    }
    resp = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[prompt, user],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    content = resp.choices[0].message.content or "{}"
    return json.loads(content)


def _build_payload(session: Session, project_id: int) -> dict[str, Any]:
    project = session.get(Project, project_id)
    courses = session.exec(select(Course).where(Course.project_id == project_id)).all()
    specs = {
        s.course_id: s
        for s in session.exec(
            select(CourseSpecification).where(CourseSpecification.project_id == project_id)
        ).all()
        if s.course_id
    }
    comps = session.exec(select(Competency).where(Competency.project_id == project_id)).all()
    mappings = session.exec(
        select(CourseCompetencyMapping).where(CourseCompetencyMapping.project_id == project_id)
    ).all()
    env = session.exec(
        select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project_id)
    ).first()
    feedback_items = session.exec(
        select(FeedbackItem).where(FeedbackItem.project_id == project_id)
    ).all()
    parsed = session.exec(
        select(ParsedDocument)
        .where(ParsedDocument.project_id == project_id)
        .order_by(ParsedDocument.created_at.desc())
    ).first()

    comp_by_id = {c.id: c for c in comps}
    course_reviews = []
    for c in courses:
        mapped = [comp_by_id[m.competency_id] for m in mappings if m.course_id == c.id and m.competency_id in comp_by_id]
        spec = specs.get(c.id)
        course_reviews.append(
            {
                "course_name": c.course_name,
                "objectives": (spec.objectives if spec else "") or "",
                "assessment": (spec.assessment_method if spec else "") or "",
                "competencies": [{"name": x.name, "definition": x.definition or ""} for x in mapped],
            }
        )

    return {
        "department": project.department_name if project else "",
        "academic_year": project.academic_year if project else None,
        "environment": {
            "internal": (env.internal_analysis if env else "") or "",
            "external": (env.external_analysis if env else "") or "",
            "implication": (env.implication if env else "") or "",
            "curriculum_direction": (env.curriculum_direction if env else "") or "",
        },
        "course_reviews": course_reviews,
        "feedback_items": [
            {
                "issue": f.feedback_issue,
                "reflected": f.reflected_content or "",
                "previous": f.previous_result or "",
            }
            for f in feedback_items
        ],
        "document_sections": (parsed.sections_json if parsed else {}) or {},
    }


def _persist_llm_alerts(session: Session, project_id: int, result: dict[str, Any]) -> int:
    # remove previous llm alerts
    old = session.exec(
        select(ValidationAlert).where(
            ValidationAlert.project_id == project_id,
            ValidationAlert.detected_by == DetectedBy.LLM,
        )
    ).all()
    for a in old:
        session.delete(a)
    session.commit()

    courses = session.exec(select(Course).where(Course.project_id == project_id)).all()
    by_name = {c.course_name: c.id for c in courses}
    created = 0
    for item in result.get("alerts", []):
        severity = AlertSeverity.WARNING
        if item.get("severity") == "critical":
            severity = AlertSeverity.CRITICAL
        elif item.get("severity") == "info":
            severity = AlertSeverity.INFO
        course_id = by_name.get(item.get("course_name") or "")
        session.add(
            ValidationAlert(
                project_id=project_id,
                course_id=course_id,
                alert_type=item.get("type") or "LLM",
                severity=severity,
                title=item.get("title") or "LLM 검토 알람",
                description=item.get("evidence"),
                evidence=item.get("evidence"),
                recommendation=item.get("recommendation"),
                detected_by=DetectedBy.LLM,
                risk_score=8 if severity == AlertSeverity.CRITICAL else 3,
            )
        )
        created += 1

    env = session.exec(
        select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project_id)
    ).first()
    if env and result.get("overall_score") is not None:
        env.quality_score = int(result["overall_score"])
        session.add(env)
    session.commit()
    return created


async def run_llm_review(session: Session, project_id: int, force: bool = False) -> dict[str, Any]:
    payload = _build_payload(session, project_id)
    payload_hash = _hash_payload(payload)
    cache_key = f"project:{project_id}:{payload_hash}"

    if not force:
        cached = session.exec(select(LlmReviewCache).where(LlmReviewCache.cache_key == cache_key)).first()
        if cached:
            return cached.result_json

    result = await _call_openai(payload)
    # basic schema defaults
    result.setdefault("overall_score", 0)
    result.setdefault("judgement", "보완 필요")
    result.setdefault("alerts", [])
    result.setdefault("summary_for_consultant", "")
    result.setdefault("next_actions_for_department", [])

    existing = session.exec(select(LlmReviewCache).where(LlmReviewCache.cache_key == cache_key)).first()
    if existing:
        existing.result_json = result
        session.add(existing)
    else:
        session.add(
            LlmReviewCache(
                project_id=project_id,
                cache_key=cache_key,
                section_type="full",
                request_payload_hash=payload_hash,
                result_json=result,
            )
        )
    session.commit()
    _persist_llm_alerts(session, project_id, result)
    return result
