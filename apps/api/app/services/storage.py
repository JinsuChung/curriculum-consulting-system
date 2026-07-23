from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.config import get_settings

ALLOWED_EXTENSIONS = {".xlsx", ".csv", ".hwpx", ".pdf", ".docx", ".xls"}
MIME_BY_EXT = {
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".csv": "text/csv",
    ".hwpx": "application/haansofthwpx",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def validate_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"지원하지 않는 파일 형식입니다: {ext}. HWP는 HWPX로 저장 후 업로드해 주세요.")
    return ext


async def save_upload(
    file: UploadFile,
    academic_year: int,
    department_name: str,
    subdir: str = "original",
) -> tuple[str, str, str, Path]:
    settings = get_settings()
    ext = validate_extension(file.filename or "unknown.bin")
    stored_name = f"{uuid4().hex}{ext}"
    dest_dir = settings.upload_path / str(academic_year) / department_name / subdir
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / stored_name

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise ValueError(f"파일 용량이 {settings.max_upload_mb}MB를 초과합니다.")

    dest.write_bytes(content)
    return file.filename or stored_name, stored_name, ext.lstrip("."), dest
