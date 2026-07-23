from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db, engine
from app.routers import alerts, auth, content, dashboard, files, metrics, projects
from app.seed import seed_data
from sqlmodel import Session


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    init_db()
    if settings.seed_on_startup:
        with Session(engine) as session:
            seed_data(session)
    yield


app = FastAPI(
    title="교육과정 개발·개편 보고서 사전검증·컨설팅 API",
    version="1.0.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(files.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)
app.include_router(content.router)
app.include_router(metrics.router)


@app.get("/health")
def health():
    return {"status": "ok"}
