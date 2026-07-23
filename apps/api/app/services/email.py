from __future__ import annotations

import asyncio
from datetime import datetime

from sqlmodel import Session

from app.config import get_settings
from app.models import NotificationLog, Project


async def send_email(to: str, subject: str, body: str) -> tuple[bool, str | None]:
    settings = get_settings()
    if not settings.smtp_host:
        # Dev mode: log only
        return True, None
    try:
        import aiosmtplib
        from email.message import EmailMessage

        msg = EmailMessage()
        msg["From"] = settings.smtp_from
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user or None,
            password=settings.smtp_password or None,
            start_tls=settings.smtp_use_tls,
        )
        return True, None
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def queue_notification(
    session: Session,
    *,
    project_id: int | None,
    recipient: str,
    subject: str,
    body: str,
) -> NotificationLog:
    log = NotificationLog(
        project_id=project_id,
        recipient=recipient,
        subject=subject,
        body=body,
        status="queued",
    )
    session.add(log)
    session.commit()
    session.refresh(log)
    return log


async def dispatch_notification(session: Session, log_id: int) -> NotificationLog:
    log = session.get(NotificationLog, log_id)
    if not log:
        raise ValueError("notification not found")
    ok, err = await send_email(log.recipient, log.subject, log.body)
    log.status = "sent" if ok else "failed"
    log.error_message = err
    session.add(log)
    session.commit()
    session.refresh(log)
    return log


def build_revision_email(project: Project, alert_titles: list[str]) -> tuple[str, str]:
    subject = f"[교육과정 개편 보고서] {project.department_name} 보완 요청 {len(alert_titles)}건"
    lines = [
        f"{project.department_name} {project.academic_year}학년도 교육과정 개편 보고서에서 다음 보완 사항이 확인되었습니다.",
        "",
    ]
    for i, title in enumerate(alert_titles, 1):
        lines.append(f"{i}. {title}")
    lines.append("")
    lines.append("시스템에 접속하여 상세 피드백을 확인해 주십시오.")
    return subject, "\n".join(lines)


def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            return asyncio.ensure_future(coro)
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)
