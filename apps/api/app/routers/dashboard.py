from fastapi import APIRouter, Query
from sqlmodel import select

from app.deps import CurrentUser, SessionDep
from app.enums import UserRole
from app.models import Project
from app.schemas import DashboardRow, ProjectOut, ProjectSummary
from app.services.access import get_project_or_404
from app.services.risk import compute_project_metrics

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/consultant", response_model=list[DashboardRow])
def consultant_dashboard(
    session: SessionDep,
    user: CurrentUser,
    sort: str = Query(default="risk"),
    critical_only: bool = False,
    due_within_days: int | None = None,
) -> list[DashboardRow]:
    if user.role == UserRole.DEPARTMENT_USER:
        projects = session.exec(
            select(Project).where(Project.department_name == user.department_name)
        ).all()
    else:
        projects = session.exec(select(Project)).all()

    rows: list[DashboardRow] = []
    for p in projects:
        m = compute_project_metrics(session, p)
        if critical_only and m["critical_count"] == 0:
            continue
        if due_within_days is not None and m["d_day"] > due_within_days:
            continue
        rows.append(
            DashboardRow(
                project_id=p.id,
                department_name=p.department_name,
                academic_year=p.academic_year,
                completion_rate=m["completion_rate"],
                risk_score=m["risk_score"],
                critical_count=m["critical_count"],
                warning_count=m["warning_count"],
                spec_done=m["spec_label"],
                competency_done=m["comp_label"],
                env_status=m["env_status"],
                feedback_status=m["feedback_status"],
                deadline=p.deadline,
                d_day=m["d_day"],
                status=p.status,
            )
        )

    if sort == "deadline":
        rows.sort(key=lambda r: r.d_day)
    else:
        rows.sort(key=lambda r: r.risk_score, reverse=True)
    return rows


@router.get("/projects/{project_id}/summary", response_model=ProjectSummary)
def project_summary(project_id: int, session: SessionDep, user: CurrentUser) -> ProjectSummary:
    project = get_project_or_404(session, project_id, user)
    m = compute_project_metrics(session, project)
    return ProjectSummary(
        project=ProjectOut.model_validate(project, from_attributes=True),
        recognized_course_count=m["recognized_course_count"],
        spec_done=m["spec_done"],
        competency_done=m["competency_done"],
        env_status=m["env_status"],
        feedback_reflection_rate=m["feedback_reflection_rate"],
        critical_count=m["critical_count"],
        warning_count=m["warning_count"],
        risk_score=m["risk_score"],
        d_day=m["d_day"],
        completion_rate=m["completion_rate"],
        next_actions=m["next_actions"],
    )
