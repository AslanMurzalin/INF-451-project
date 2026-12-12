from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-Enhanced Student Feedback Analysis System"
    API_V1_STR: str = "/api/v1"
    
    # Secret Key for JWT encoding & decoding
    SECRET_KEY: str = "super-secret-dev-key-change-in-production-1234567890!@#"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7          # 7 days for refresh token
    
    # Cookie Configuration (Secure, SameSite=Lax for access token)
    COOKIE_SECURE: bool = False  # Set to True in production (HTTPS)
    COOKIE_SAMESITE: str = "lax"
    
    # Secret for registering new Admin users
    ADMIN_REGISTRATION_SECRET: str = "admin-secret-dev-key"
    
    # Database (SQLite by default, or Cloud PostgreSQL e.g. Neon, Supabase, Render)
    DATABASE_URL: str = "sqlite:///./feedback_system.db"
    
    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: str) -> str:
        # Render and several cloud providers provide postgres:// or postgresql://.
        # Select the installed psycopg2 driver explicitly so SQLAlchemy 2.1 does not
        # try to load psycopg (v3), which is not part of this project's dependencies.
        if isinstance(v, str) and v.startswith("postgres://"):
            return v.replace("postgres://", "postgresql+psycopg2://", 1)
        if isinstance(v, str) and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+psycopg2://", 1)
        return v
    
    # Redis URL (for future distributed caching and rate limiting)
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # SlowAPI Rate Limiting Defaults
    DEFAULT_RATE_LIMIT: str = "100/minute"
    AUTH_RATE_LIMIT: str = "10/minute"

    # Email / FastMail (SMTP) Configuration
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = "noreply@university.edu"
    MAIL_FROM_NAME: str = "AI Student Feedback System"
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.fastmail.com"
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    MAIL_USE_CREDENTIALS: bool = True
    MAIL_VALIDATE_CERTS: bool = True
    MAIL_SUPPRESS_SEND: bool = False

    # Notification & Alert Thresholds
    SENTIMENT_DROP_THRESHOLD: float = 0.25
    REMINDER_HOURS_BEFORE_DEADLINE: int = 48
    REMINDER_CHECK_INTERVAL_SECONDS: int = 3600

    # AI Service Feature Flag (graceful degradation to raw feedback when False)
    AI_SERVICE_ENABLED: bool = True

    # CORS - Local development frontend origins (Required for credentials/cookies to work)
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
