import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.config import settings
from app.core.rate_limiter import limiter
from app.api.v1.api_router import api_router
from app.core.database import engine, Base, SessionLocal
import app.models  # ensure models are registered

from sqlalchemy import inspect, text

# Create DB tables if not yet created (useful for quick start & sqlite)
Base.metadata.create_all(bind=engine)


def _ensure_survey_columns() -> None:
    """Safely add new survey columns to an existing SQLite DB without dropping data."""
    inspector = inspect(engine)
    if "surveys" not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns("surveys")}
    migrations = {
        "description": "ALTER TABLE surveys ADD COLUMN description TEXT",
        "source_type": "ALTER TABLE surveys ADD COLUMN source_type VARCHAR(64) NOT NULL DEFAULT 'SURVEY'",
        "course_id": "ALTER TABLE surveys ADD COLUMN course_id INTEGER",
        "service_id": "ALTER TABLE surveys ADD COLUMN service_id INTEGER",
        "questions": "ALTER TABLE surveys ADD COLUMN questions JSON",
    }
    with engine.begin() as conn:
        for col_name, ddl in migrations.items():
            if col_name not in existing:
                conn.execute(text(ddl))


_ensure_survey_columns()


async def _reminder_scheduler_loop() -> None:
    """Periodically check upcoming survey deadlines and dispatch FastMail reminders."""
    from app.services.reminder_service import check_and_send_survey_reminders

    while True:
        try:
            db = SessionLocal()
            try:
                check_and_send_survey_reminders(db)
            finally:
                db.close()
        except Exception:
            pass
        await asyncio.sleep(settings.REMINDER_CHECK_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(_reminder_scheduler_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Sprint 1: Foundations (Auth & Data Sources) - AI-Enhanced Student Feedback Analysis System",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# Attach slowapi rate limiter to app state and register error handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS configuration
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Include v1 API router
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["Health"])
def root():
    frontend_index = Path(__file__).parent / "frontend" / "dist" / "index.html"
    if frontend_index.is_file():
        return FileResponse(frontend_index)
    return {
        "system": settings.PROJECT_NAME,
        "sprint": "Sprint 1 — Foundations (Auth & Data Sources)",
        "status": "operational",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}


@app.get("/{full_path:path}", include_in_schema=False)
def frontend_fallback(full_path: str):
    """Serve built frontend assets and support React Router deep links."""
    if full_path == "api" or full_path.startswith("api/"):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Not Found")

    frontend_dir = (Path(__file__).parent / "frontend" / "dist").resolve()
    index_file = frontend_dir / "index.html"
    if not index_file.is_file():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Not Found")

    requested_file = (frontend_dir / full_path).resolve()
    if frontend_dir in requested_file.parents and requested_file.is_file():
        return FileResponse(requested_file)
    return FileResponse(index_file)
