from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "curriculum",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.task_routes = {"app.worker.*": {"queue": "default"}}


@celery_app.task(name="app.worker.process_file_task")
def process_file_task(file_id: int) -> dict:
    from app.database import engine
    from app.services.pipeline import process_uploaded_file
    from sqlmodel import Session

    with Session(engine) as session:
        return process_uploaded_file(session, file_id)


@celery_app.task(name="app.worker.llm_review_task")
def llm_review_task(project_id: int) -> dict:
    import asyncio

    from app.database import engine
    from app.services.llm import run_llm_review
    from sqlmodel import Session

    with Session(engine) as session:
        return asyncio.run(run_llm_review(session, project_id, force=True))
