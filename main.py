import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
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
    return {
        "system": settings.PROJECT_NAME,
        "sprint": "Sprint 1 — Foundations (Auth & Data Sources)",
        "status": "operational",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
