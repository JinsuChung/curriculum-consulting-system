from datetime import date

from sqlmodel import Session, select

from app.models import Project
from app.services.email import dispatch_notification, queue_notification
from app.services.risk import compute_project_metrics


async def send_deadline_reminders(session: Session, days: tuple[int, ...] = (7, 3, 1)) -> int:
    """마감 D-7/D-3/D-1 알림을 큐잉하고 발송(로그)한다."""
    projects = session.exec(select(Project)).all()
    sent = 0
    today = date.today()
    for project in projects:
        d_day = (project.deadline - today).days
        if d_day not in days:
            continue
        metrics = compute_project_metrics(session, project)
        subject = f"[교육과정 개편 보고서] {project.department_name} 마감 D-{d_day}"
        body = (
            f"{project.department_name} {project.academic_year}학년도 과제의 마감이 D-{d_day} 남았습니다.\n"
            f"현재 위험도: {metrics['risk_score']}, 치명 알람: {metrics['critical_count']}건\n"
            "시스템에 접속하여 미처리 알람을 확인해 주십시오."
        )
        log = queue_notification(
            session,
            project_id=project.id,
            recipient=project.manager_email,
            subject=subject,
            body=body,
        )
        await dispatch_notification(session, log.id)
        sent += 1
    return sent
