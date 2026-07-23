from datetime import datetime

from fastapi import APIRouter
from sqlmodel import select

from app.deps import CurrentUser, SessionDep
from app.models import (
    Competency,
    Course,
    CourseCompetencyMapping,
    CourseSpecification,
    EnvironmentAnalysis,
    FeedbackItem,
    RevisionHistory,
)
from app.schemas import (
    CompetencyIn,
    CourseOut,
    CourseSpecIn,
    EnvironmentAnalysisIn,
    FeedbackItemIn,
    MappingIn,
    MessageOut,
)
from app.services.access import get_project_or_404
from app.services.llm import run_llm_review
from app.validation.engine import run_rule_validation

router = APIRouter(tags=["content"])


@router.get("/projects/{project_id}/courses", response_model=list[CourseOut])
def list_courses(project_id: int, session: SessionDep, user: CurrentUser) -> list[CourseOut]:
    get_project_or_404(session, project_id, user)
    rows = session.exec(select(Course).where(Course.project_id == project_id)).all()
    return [CourseOut.model_validate(r, from_attributes=True) for r in rows]


@router.post("/projects/{project_id}/specs", response_model=MessageOut)
def upsert_spec(
    project_id: int, payload: CourseSpecIn, session: SessionDep, user: CurrentUser
) -> MessageOut:
    get_project_or_404(session, project_id, user)
    existing = None
    if payload.course_id:
        existing = session.exec(
            select(CourseSpecification).where(
                CourseSpecification.project_id == project_id,
                CourseSpecification.course_id == payload.course_id,
            )
        ).first()
    if existing:
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(existing, k, v)
        existing.updated_at = datetime.utcnow()
        session.add(existing)
    else:
        session.add(CourseSpecification(project_id=project_id, **payload.model_dump()))
    session.commit()
    run_rule_validation(session, project_id)
    return MessageOut(message="명세표가 저장되었습니다.")


@router.get("/projects/{project_id}/specs")
def list_specs(project_id: int, session: SessionDep, user: CurrentUser):
    get_project_or_404(session, project_id, user)
    return session.exec(
        select(CourseSpecification).where(CourseSpecification.project_id == project_id)
    ).all()


@router.post("/projects/{project_id}/competencies", response_model=MessageOut)
def add_competency(
    project_id: int, payload: CompetencyIn, session: SessionDep, user: CurrentUser
) -> MessageOut:
    get_project_or_404(session, project_id, user)
    session.add(Competency(project_id=project_id, **payload.model_dump()))
    session.commit()
    run_rule_validation(session, project_id)
    return MessageOut(message="역량이 등록되었습니다.")


@router.get("/projects/{project_id}/competencies")
def list_competencies(project_id: int, session: SessionDep, user: CurrentUser):
    get_project_or_404(session, project_id, user)
    return session.exec(select(Competency).where(Competency.project_id == project_id)).all()


@router.post("/projects/{project_id}/mappings", response_model=MessageOut)
def add_mapping(
    project_id: int, payload: MappingIn, session: SessionDep, user: CurrentUser
) -> MessageOut:
    get_project_or_404(session, project_id, user)
    session.add(CourseCompetencyMapping(project_id=project_id, **payload.model_dump()))
    session.commit()
    run_rule_validation(session, project_id)
    return MessageOut(message="역량 매칭이 저장되었습니다.")


@router.get("/projects/{project_id}/mappings")
def list_mappings(project_id: int, session: SessionDep, user: CurrentUser):
    get_project_or_404(session, project_id, user)
    return session.exec(
        select(CourseCompetencyMapping).where(CourseCompetencyMapping.project_id == project_id)
    ).all()


@router.put("/projects/{project_id}/environment", response_model=MessageOut)
def upsert_environment(
    project_id: int, payload: EnvironmentAnalysisIn, session: SessionDep, user: CurrentUser
) -> MessageOut:
    get_project_or_404(session, project_id, user)
    env = session.exec(
        select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project_id)
    ).first()
    if not env:
        env = EnvironmentAnalysis(project_id=project_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(env, k, v)
    env.updated_at = datetime.utcnow()
    session.add(env)
    session.commit()
    run_rule_validation(session, project_id)
    return MessageOut(message="환경 분석이 저장되었습니다.")


@router.get("/projects/{project_id}/environment")
def get_environment(project_id: int, session: SessionDep, user: CurrentUser):
    get_project_or_404(session, project_id, user)
    return session.exec(
        select(EnvironmentAnalysis).where(EnvironmentAnalysis.project_id == project_id)
    ).first()


@router.post("/projects/{project_id}/feedback-items", response_model=MessageOut)
def add_feedback(
    project_id: int, payload: FeedbackItemIn, session: SessionDep, user: CurrentUser
) -> MessageOut:
    get_project_or_404(session, project_id, user)
    session.add(FeedbackItem(project_id=project_id, **payload.model_dump()))
    session.commit()
    run_rule_validation(session, project_id)
    return MessageOut(message="환류사항이 등록되었습니다.")


@router.get("/projects/{project_id}/feedback-items")
def list_feedback(project_id: int, session: SessionDep, user: CurrentUser):
    get_project_or_404(session, project_id, user)
    return session.exec(select(FeedbackItem).where(FeedbackItem.project_id == project_id)).all()


@router.get("/projects/{project_id}/revisions")
def list_revisions(project_id: int, session: SessionDep, user: CurrentUser):
    get_project_or_404(session, project_id, user)
    return session.exec(
        select(RevisionHistory)
        .where(RevisionHistory.project_id == project_id)
        .order_by(RevisionHistory.version_number.desc())
    ).all()


@router.post("/projects/{project_id}/llm-review")
async def llm_review(
    project_id: int,
    session: SessionDep,
    user: CurrentUser,
    force: bool = False,
):
    get_project_or_404(session, project_id, user)
    result = await run_llm_review(session, project_id, force=force)
    return result
