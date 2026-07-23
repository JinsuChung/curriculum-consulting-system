from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from app.enums import FileCategory, ParseStatus, ReflectionStatus
from app.models import (
    Competency,
    Course,
    CourseCompetencyMapping,
    CourseSpecification,
    EnvironmentAnalysis,
    FeedbackItem,
    ParsedDocument,
    Project,
    RevisionHistory,
    UploadedFile,
)
from app.parsers.curriculum_excel import parse_curriculum_excel
from app.parsers.document_parser import parse_document
from app.validation.engine import run_rule_validation


def _touch_project(session: Session, project: Project) -> None:
    project.last_activity_at = datetime.utcnow()
    project.updated_at = datetime.utcnow()
    session.add(project)
    session.commit()


def _guess_category(filename: str, declared: FileCategory | None) -> FileCategory:
    if declared and declared != FileCategory.OTHER:
        return declared
    name = filename.lower()
    if any(k in name for k in ["교육과정", "curriculum", "교과목목록"]):
        return FileCategory.CURRICULUM
    if any(k in name for k in ["명세", "spec"]):
        return FileCategory.SPECIFICATION
    if any(k in name for k in ["역량", "competenc"]):
        return FileCategory.COMPETENCY
    if any(k in name for k in ["환류", "feedback"]):
        return FileCategory.FEEDBACK
    if any(k in name for k in ["보고서", "report", "hwpx", "pdf", "docx"]):
        return FileCategory.REPORT
    return FileCategory.OTHER


def persist_structured(
    session: Session,
    project_id: int,
    source_file_id: int,
    structured: dict[str, Any],
    replace_courses: bool = True,
) -> None:
    if replace_courses and structured.get("curriculum_courses"):
        old_courses = session.exec(select(Course).where(Course.project_id == project_id)).all()
        old_ids = [c.id for c in old_courses]
        if old_ids:
            for m in session.exec(
                select(CourseCompetencyMapping).where(CourseCompetencyMapping.project_id == project_id)
            ).all():
                session.delete(m)
            for s in session.exec(
                select(CourseSpecification).where(CourseSpecification.project_id == project_id)
            ).all():
                if s.course_id in old_ids:
                    session.delete(s)
            for c in old_courses:
                session.delete(c)
            session.commit()

        for row in structured["curriculum_courses"]:
            session.add(
                Course(
                    project_id=project_id,
                    course_code=row.get("course_code"),
                    course_name=row["course_name"],
                    grade=row.get("grade"),
                    semester=row.get("semester"),
                    credits=row.get("credits"),
                    course_type=row.get("course_type"),
                    source_file_id=source_file_id,
                )
            )
        session.commit()

    courses = session.exec(select(Course).where(Course.project_id == project_id)).all()
    by_name = {c.course_name: c for c in courses}

    if structured.get("course_specs"):
        for row in structured["course_specs"]:
            course = by_name.get(row.get("course_name") or "")
            existing = None
            if course:
                existing = session.exec(
                    select(CourseSpecification).where(
                        CourseSpecification.project_id == project_id,
                        CourseSpecification.course_id == course.id,
                    )
                ).first()
            if existing:
                existing.objectives = row.get("objectives") or existing.objectives
                existing.contents = row.get("contents") or existing.contents
                existing.assessment_method = row.get("assessment_method") or existing.assessment_method
                existing.teaching_method = row.get("teaching_method") or existing.teaching_method
                existing.source_file_id = source_file_id
                session.add(existing)
            else:
                session.add(
                    CourseSpecification(
                        project_id=project_id,
                        course_id=course.id if course else None,
                        course_name=row.get("course_name"),
                        objectives=row.get("objectives"),
                        contents=row.get("contents"),
                        assessment_method=row.get("assessment_method"),
                        teaching_method=row.get("teaching_method"),
                        source_file_id=source_file_id,
                    )
                )
        session.commit()

    comp_by_name: dict[str, Competency] = {
        c.name: c
        for c in session.exec(select(Competency).where(Competency.project_id == project_id)).all()
    }
    for row in structured.get("competencies") or []:
        if row["name"] in comp_by_name:
            c = comp_by_name[row["name"]]
            c.definition = row.get("definition") or c.definition
            session.add(c)
        else:
            c = Competency(
                project_id=project_id,
                name=row["name"],
                definition=row.get("definition"),
            )
            session.add(c)
            session.commit()
            session.refresh(c)
            comp_by_name[c.name] = c
    session.commit()

    if structured.get("course_competency_mappings"):
        existing_pairs = {
            (m.course_id, m.competency_id)
            for m in session.exec(
                select(CourseCompetencyMapping).where(CourseCompetencyMapping.project_id == project_id)
            ).all()
        }
        for row in structured["course_competency_mappings"]:
            course = by_name.get(row.get("course_name") or "")
            comp = comp_by_name.get(row.get("competency_name") or "")
            if not course or not comp:
                continue
            if (course.id, comp.id) in existing_pairs:
                continue
            session.add(
                CourseCompetencyMapping(
                    project_id=project_id,
                    course_id=course.id,
                    competency_id=comp.id,
                )
            )
            existing_pairs.add((course.id, comp.id))
        session.commit()

    for row in structured.get("feedback_items") or []:
        linked = by_name.get(row.get("linked_course_name") or "")
        reflected = row.get("reflected_content")
        status = ReflectionStatus.REFLECTED if reflected else ReflectionStatus.NOT_REFLECTED
        session.add(
            FeedbackItem(
                project_id=project_id,
                previous_result=row.get("previous_result"),
                feedback_issue=row["feedback_issue"],
                reflected_content=reflected,
                linked_course_id=linked.id if linked else None,
                reflection_status=status,
                source_file_id=source_file_id,
            )
        )
    session.commit()

    env_data = structured.get("environment_analysis")
    if env_data:
        env = session.exec(
            select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project_id)
        ).first()
        if not env:
            env = EnvironmentAnalysis(project_id=project_id)
        env.internal_analysis = env_data.get("internal") or env.internal_analysis
        env.external_analysis = env_data.get("external") or env.external_analysis
        env.implication = env_data.get("implication") or env.implication
        env.curriculum_direction = env_data.get("curriculum_direction") or env.curriculum_direction
        env.source_file_id = source_file_id
        session.add(env)
        session.commit()


def apply_document_sections(session: Session, project_id: int, sections: dict[str, str], file_id: int) -> None:
    if not sections:
        return
    env = session.exec(
        select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project_id)
    ).first()
    if not env:
        env = EnvironmentAnalysis(project_id=project_id)
    if sections.get("environment_internal"):
        env.internal_analysis = sections["environment_internal"]
    if sections.get("environment_external"):
        env.external_analysis = sections["environment_external"]
    if sections.get("implication"):
        env.implication = sections["implication"]
    if sections.get("curriculum_direction"):
        env.curriculum_direction = sections["curriculum_direction"]
    env.raw_text = "\n\n".join(sections.values())
    env.source_file_id = file_id
    session.add(env)
    session.commit()


def process_uploaded_file(session: Session, file_id: int) -> dict[str, Any]:
    uploaded = session.get(UploadedFile, file_id)
    if not uploaded:
        raise ValueError("file not found")
    project = session.get(Project, uploaded.project_id)
    if not project:
        raise ValueError("project not found")

    uploaded.parse_status = ParseStatus.PROCESSING
    session.add(uploaded)
    session.commit()

    path = Path(uploaded.storage_path)
    try:
        result = parse_document(path)
        structured = result.get("structured") or {}
        if uploaded.file_type in {"xlsx", "xls", "csv"} and not structured:
            structured = parse_curriculum_excel(path)
            result["structured"] = structured

        replace_courses = uploaded.category in {FileCategory.CURRICULUM, FileCategory.OTHER} and bool(
            structured.get("curriculum_courses")
        )
        if structured:
            persist_structured(
                session,
                project.id,
                uploaded.id,
                structured,
                replace_courses=replace_courses,
            )

        sections = result.get("sections") or {}
        if uploaded.category == FileCategory.REPORT or uploaded.file_type in {"hwpx", "pdf", "docx"}:
            apply_document_sections(session, project.id, sections, uploaded.id)

        parsed = ParsedDocument(
            project_id=project.id,
            uploaded_file_id=uploaded.id,
            document_type=result.get("document_type") or uploaded.file_type,
            raw_text=(result.get("raw_text") or "")[:200000],
            structured_json=structured,
            sections_json=sections,
        )
        session.add(parsed)

        # revision history
        latest = session.exec(
            select(RevisionHistory)
            .where(RevisionHistory.project_id == project.id)
            .order_by(RevisionHistory.version_number.desc())
        ).first()
        version = (latest.version_number + 1) if latest else uploaded.version_number
        session.add(
            RevisionHistory(
                project_id=project.id,
                uploaded_file_id=uploaded.id,
                version_number=version,
                summary=f"{uploaded.file_name} 업로드 및 파싱",
                changed_items_json=list((structured or {}).keys()) or list(sections.keys()),
            )
        )

        uploaded.parse_status = ParseStatus.SUCCESS
        uploaded.parse_error_message = None
        session.add(uploaded)
        session.commit()

        alerts_created = run_rule_validation(session, project.id)
        _touch_project(session, project)

        course_count = len(
            session.exec(select(Course).where(Course.project_id == project.id)).all()
        )
        next_action = "검증 알람을 확인하고 누락 항목을 보완하십시오."
        if course_count < project.target_course_count:
            next_action = f"누락 교과목 {project.target_course_count - course_count}개를 보완하십시오."
        elif alerts_created:
            next_action = f"생성된 알람 {alerts_created}건을 처리하십시오."

        return {
            "alerts_created": alerts_created,
            "course_count": course_count,
            "structured": structured,
            "sections": sections,
            "raw_text": result.get("raw_text") or "",
            "next_recommended_action": next_action,
        }
    except Exception as exc:  # noqa: BLE001
        uploaded.parse_status = ParseStatus.FAILED
        uploaded.parse_error_message = str(exc)
        session.add(uploaded)
        session.commit()
        raise
