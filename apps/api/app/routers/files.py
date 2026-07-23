from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlmodel import select

from app.deps import CurrentUser, SessionDep
from app.enums import FileCategory, ParseStatus
from app.models import Course, UploadedFile
from app.schemas import CourseOut, ParsePreviewOut, UploadedFileOut
from app.services.access import get_file_or_404, get_project_or_404
from app.services.pipeline import _guess_category, process_uploaded_file
from app.services.storage import save_upload

router = APIRouter(tags=["files"])


@router.post("/projects/{project_id}/files", response_model=ParsePreviewOut)
async def upload_file(
    project_id: int,
    session: SessionDep,
    user: CurrentUser,
    file: UploadFile = File(...),
    category: FileCategory = Form(default=FileCategory.OTHER),
) -> ParsePreviewOut:
    project = get_project_or_404(session, project_id, user)
    try:
        original_name, stored_name, ext, dest = await save_upload(
            file, project.academic_year, project.department_name
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # version
    prev = session.exec(
        select(UploadedFile)
        .where(UploadedFile.project_id == project_id, UploadedFile.file_name == original_name)
        .order_by(UploadedFile.version_number.desc())
    ).first()
    version = (prev.version_number + 1) if prev else 1
    guessed = _guess_category(original_name, category)

    uploaded = UploadedFile(
        project_id=project_id,
        file_name=original_name,
        stored_name=stored_name,
        file_type=ext,
        category=guessed,
        storage_path=str(dest),
        parse_status=ParseStatus.PENDING,
        uploaded_by=user.id,
        version_number=version,
    )
    session.add(uploaded)
    session.commit()
    session.refresh(uploaded)

    try:
        result = process_uploaded_file(session, uploaded.id)
    except Exception as exc:  # noqa: BLE001
        session.refresh(uploaded)
        raise HTTPException(status_code=400, detail=f"파싱 실패: {exc}") from exc

    session.refresh(uploaded)
    courses = session.exec(select(Course).where(Course.project_id == project_id)).all()
    return ParsePreviewOut(
        file=UploadedFileOut.model_validate(uploaded, from_attributes=True),
        courses=[CourseOut.model_validate(c, from_attributes=True) for c in courses],
        extracted_course_count=result["course_count"],
        alerts_created=result["alerts_created"],
        next_recommended_action=result["next_recommended_action"],
        structured_json=result.get("structured") or {},
        sections=result.get("sections") or {},
        raw_text_preview=(result.get("raw_text") or "")[:2000] or None,
    )


@router.get("/projects/{project_id}/files", response_model=list[UploadedFileOut])
def list_files(project_id: int, session: SessionDep, user: CurrentUser) -> list[UploadedFileOut]:
    get_project_or_404(session, project_id, user)
    rows = session.exec(
        select(UploadedFile)
        .where(UploadedFile.project_id == project_id, UploadedFile.is_active == True)  # noqa: E712
        .order_by(UploadedFile.created_at.desc())
    ).all()
    return [UploadedFileOut.model_validate(r, from_attributes=True) for r in rows]


@router.get("/files/{file_id}/download")
def download_file(file_id: int, session: SessionDep, user: CurrentUser) -> FileResponse:
    uploaded = get_file_or_404(session, file_id, user)
    path = Path(uploaded.storage_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="저장 파일을 찾을 수 없습니다.")
    return FileResponse(path, filename=uploaded.file_name)


@router.delete("/files/{file_id}", response_model=UploadedFileOut)
def deactivate_file(file_id: int, session: SessionDep, user: CurrentUser) -> UploadedFileOut:
    uploaded = get_file_or_404(session, file_id, user)
    uploaded.is_active = False
    session.add(uploaded)
    session.commit()
    session.refresh(uploaded)
    return UploadedFileOut.model_validate(uploaded, from_attributes=True)
