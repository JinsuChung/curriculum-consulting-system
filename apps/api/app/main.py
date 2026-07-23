from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine, init_db
from app.routers import alerts, auth, content, dashboard, files, metrics, projects
from app.seed import seed_data
from sqlmodel import Session

_initialized = False


def ensure_initialized() -> None:
    global _initialized
    if _initialized:
        return
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    init_db()
    if settings.seed_on_startup:
        with Session(engine) as session:
            seed_data(session)
    _initialized = True


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_initialized()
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
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def init_on_request(request: Request, call_next):
    # Vercel serverless에서 lifespan이 생략되는 경우 대비
    ensure_initialized()
    return await call_next(request)


app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(files.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)
app.include_router(content.router)
app.include_router(metrics.router)


@app.get("/")
def root():
    return {
        "service": "curriculum-consulting-api",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
