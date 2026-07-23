from io import BytesIO

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from sqlmodel import select

from app.deps import CurrentUser, SessionDep, require_roles
from app.enums import AlertStatus, UserRole
from app.models import FinalRevisionRequest, Project, User, ValidationAlert
from app.schemas import FinalRevisionIn, MessageOut, MetricsOut
from app.services.deadline_notify import send_deadline_reminders
from app.services.risk import compute_project_metrics

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.post("/deadline-reminders", response_model=MessageOut)
async def trigger_deadline_reminders(
    session: SessionDep,
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.CONSULTANT)),
) -> MessageOut:
    count = await send_deadline_reminders(session)
    return MessageOut(message=f"마감 임박 알림 {count}건을 처리했습니다.")


@router.get("", response_model=MetricsOut)
def get_metrics(session: SessionDep, user: CurrentUser) -> MetricsOut:
    projects = list(session.exec(select(Project)).all())
    if user.role == UserRole.DEPARTMENT_USER:
        projects = [p for p in projects if p.department_name == user.department_name]

    alerts = list(session.exec(select(ValidationAlert)).all())
    project_ids = {p.id for p in projects}
    alerts = [a for a in alerts if a.project_id in project_ids]
    resolved = [a for a in alerts if a.status == AlertStatus.RESOLVED]

    dept_rows = []
    completion_sum = 0.0
    for p in projects:
        m = compute_project_metrics(session, p)
        completion_sum += m["completion_rate"]
        dept_rows.append(
            {
                "department_name": p.department_name,
                "completion_rate": m["completion_rate"],
                "risk_score": m["risk_score"],
                "critical_count": m["critical_count"],
            }
        )

    finals = list(session.exec(select(FinalRevisionRequest)).all())
    finals = [f for f in finals if f.project_id in project_ids]
    final_count = sum(f.request_count for f in finals)

    return MetricsOut(
        total_projects=len(projects),
        total_alerts=len(alerts),
        resolved_alerts=len(resolved),
        alert_resolution_rate=round((len(resolved) / len(alerts) * 100) if alerts else 0, 1),
        avg_completion_rate=round(completion_sum / len(projects), 1) if projects else 0,
        final_revision_requests=final_count,
        departments=dept_rows,
    )


@router.post("/final-revisions", response_model=MessageOut)
def record_final_revision(
    payload: FinalRevisionIn,
    session: SessionDep,
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.CONSULTANT)),
) -> MessageOut:
    session.add(
        FinalRevisionRequest(
            project_id=payload.project_id,
            academic_year=payload.academic_year,
            request_count=payload.request_count,
            notes=payload.notes,
            recorded_by=user.id,
        )
    )
    session.commit()
    return MessageOut(message="최종 제출 후 수정 요청 건수가 기록되었습니다.")


@router.get("/export.xlsx")
def export_excel(session: SessionDep, user: CurrentUser) -> StreamingResponse:
    metrics = get_metrics(session, user)
    wb = Workbook()
    ws = wb.active
    ws.title = "성과지표"
    ws.append(["지표", "값"])
    ws.append(["전체 과제 수", metrics.total_projects])
    ws.append(["전체 알람 수", metrics.total_alerts])
    ws.append(["처리 완료 알람", metrics.resolved_alerts])
    ws.append(["알람 처리율(%)", metrics.alert_resolution_rate])
    ws.append(["평균 완료율(%)", metrics.avg_completion_rate])
    ws.append(["최종 제출 후 수정 요청 건수", metrics.final_revision_requests])

    ws2 = wb.create_sheet("학과별")
    ws2.append(["학과", "완료율", "위험도", "치명알람"])
    for d in metrics.departments:
        ws2.append(
            [d["department_name"], d["completion_rate"], d["risk_score"], d["critical_count"]]
        )

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=metrics.xlsx"},
    )
