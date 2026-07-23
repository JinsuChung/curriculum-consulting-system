from datetime import datetime

from fastapi import APIRouter, Depends
from sqlmodel import select

from app.deps import CurrentUser, SessionDep, require_roles
from app.enums import AlertStatus, UserRole
from app.models import ConsultingComment, Project, User, ValidationAlert
from app.schemas import AlertOut, AlertStatusUpdate, CommentCreate, CommentOut, MessageOut
from app.services.access import get_alert_or_404, get_project_or_404
from app.services.email import build_revision_email, dispatch_notification, queue_notification
from app.validation.engine import run_rule_validation

router = APIRouter(tags=["alerts"])


@router.get("/projects/{project_id}/alerts", response_model=list[AlertOut])
def list_alerts(project_id: int, session: SessionDep, user: CurrentUser) -> list[AlertOut]:
    get_project_or_404(session, project_id, user)
    rows = session.exec(
        select(ValidationAlert)
        .where(ValidationAlert.project_id == project_id)
        .order_by(ValidationAlert.created_at.desc())
    ).all()
    return [AlertOut.model_validate(r, from_attributes=True) for r in rows]


@router.post("/projects/{project_id}/validate", response_model=MessageOut)
def revalidate(project_id: int, session: SessionDep, user: CurrentUser) -> MessageOut:
    get_project_or_404(session, project_id, user)
    count = run_rule_validation(session, project_id)
    return MessageOut(message=f"규칙 검증 완료. 알람 {count}건 생성/갱신")


@router.patch("/alerts/{alert_id}", response_model=AlertOut)
def update_alert(
    alert_id: int,
    payload: AlertStatusUpdate,
    session: SessionDep,
    user: CurrentUser,
) -> AlertOut:
    alert = get_alert_or_404(session, alert_id, user)
    alert.status = payload.status
    if payload.department_reply is not None:
        alert.department_reply = payload.department_reply
    if payload.status == AlertStatus.RESOLVED:
        alert.resolved_at = datetime.utcnow()
    alert.updated_at = datetime.utcnow()
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return AlertOut.model_validate(alert, from_attributes=True)


@router.post("/alerts/{alert_id}/comments", response_model=CommentOut)
async def add_comment(
    alert_id: int,
    payload: CommentCreate,
    session: SessionDep,
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.CONSULTANT)),
) -> CommentOut:
    alert = get_alert_or_404(session, alert_id, user)
    project = session.get(Project, alert.project_id)
    comment = ConsultingComment(
        alert_id=alert.id,
        project_id=alert.project_id,
        comment=payload.comment,
        created_by=user.id,
        visible_to_department=payload.visible_to_department,
    )
    if payload.send_email and project:
        alert.status = AlertStatus.REVISION_REQUESTED
        alert.updated_at = datetime.utcnow()
        session.add(alert)
        subject, body = build_revision_email(project, [alert.title])
        log = queue_notification(
            session,
            project_id=project.id,
            recipient=project.manager_email,
            subject=subject,
            body=body,
        )
        await dispatch_notification(session, log.id)
        comment.sent_at = datetime.utcnow()
    session.add(comment)
    session.commit()
    session.refresh(comment)
    return CommentOut.model_validate(comment, from_attributes=True)


@router.get("/alerts/{alert_id}/comments", response_model=list[CommentOut])
def list_comments(alert_id: int, session: SessionDep, user: CurrentUser) -> list[CommentOut]:
    alert = get_alert_or_404(session, alert_id, user)
    rows = session.exec(
        select(ConsultingComment)
        .where(ConsultingComment.alert_id == alert.id)
        .order_by(ConsultingComment.created_at.desc())
    ).all()
    if user.role == UserRole.DEPARTMENT_USER:
        rows = [r for r in rows if r.visible_to_department]
    return [CommentOut.model_validate(r, from_attributes=True) for r in rows]
