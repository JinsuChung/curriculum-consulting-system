from fastapi import HTTPException, status
from sqlmodel import Session

from app.enums import UserRole
from app.models import Project, UploadedFile, User, ValidationAlert


def can_access_project(user: User, project: Project) -> bool:
    if user.role in {UserRole.ADMIN, UserRole.CONSULTANT}:
        return True
    return bool(user.department_name and user.department_name == project.department_name)


def get_project_or_404(session: Session, project_id: int, user: User) -> Project:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="과제를 찾을 수 없습니다.")
    if not can_access_project(user, project):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="해당 과제에 접근할 수 없습니다.")
    return project


def get_file_or_404(session: Session, file_id: int, user: User) -> UploadedFile:
    uploaded = session.get(UploadedFile, file_id)
    if not uploaded or not uploaded.is_active:
        raise HTTPException(status_code=404, detail="파일을 찾을 수 없습니다.")
    get_project_or_404(session, uploaded.project_id, user)
    return uploaded


def get_alert_or_404(session: Session, alert_id: int, user: User) -> ValidationAlert:
    alert = session.get(ValidationAlert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="알람을 찾을 수 없습니다.")
    get_project_or_404(session, alert.project_id, user)
    return alert
