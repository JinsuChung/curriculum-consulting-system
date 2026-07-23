from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select

from app.deps import CurrentUser, SessionDep, require_roles
from app.enums import UserRole
from app.models import Project, ReportTemplateVersion, User
from app.schemas import ProjectCreate, ProjectOut, ProjectUpdate, TemplateOut
from app.services.access import get_project_or_404

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/templates", response_model=list[TemplateOut])
def list_templates(session: SessionDep, user: CurrentUser) -> list[TemplateOut]:
    rows = session.exec(
        select(ReportTemplateVersion).where(ReportTemplateVersion.is_active == True)  # noqa: E712
    ).all()
    return [TemplateOut.model_validate(r, from_attributes=True) for r in rows]


@router.get("", response_model=list[ProjectOut])
def list_projects(session: SessionDep, user: CurrentUser) -> list[ProjectOut]:
    rows = list(session.exec(select(Project).order_by(Project.deadline)).all())
    if user.role == UserRole.DEPARTMENT_USER:
        rows = [r for r in rows if r.department_name == user.department_name]
    return [ProjectOut.model_validate(r, from_attributes=True) for r in rows]


@router.post("", response_model=ProjectOut)
def create_project(
    payload: ProjectCreate,
    session: SessionDep,
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.CONSULTANT)),
) -> ProjectOut:
    exists = session.exec(
        select(Project).where(
            Project.academic_year == payload.academic_year,
            Project.department_name == payload.department_name,
        )
    ).first()
    if exists:
        raise HTTPException(status_code=400, detail="동일 학년도·학과 과제가 이미 존재합니다.")
    project = Project(**payload.model_dump())
    session.add(project)
    session.commit()
    session.refresh(project)
    return ProjectOut.model_validate(project, from_attributes=True)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, session: SessionDep, user: CurrentUser) -> ProjectOut:
    project = get_project_or_404(session, project_id, user)
    return ProjectOut.model_validate(project, from_attributes=True)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    session: SessionDep,
    user: CurrentUser,
) -> ProjectOut:
    if user.role == UserRole.DEPARTMENT_USER:
        raise HTTPException(status_code=403, detail="과제 수정 권한이 없습니다.")
    project = get_project_or_404(session, project_id, user)
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(project, k, v)
    project.updated_at = datetime.utcnow()
    session.add(project)
    session.commit()
    session.refresh(project)
    return ProjectOut.model_validate(project, from_attributes=True)
