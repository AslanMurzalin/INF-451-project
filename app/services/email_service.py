import asyncio
import logging
from datetime import datetime
from typing import List
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from app.core.config import settings

logger = logging.getLogger(__name__)


def is_mail_configured() -> bool:
    """Return True when real SMTP credentials are provided and sending is not suppressed."""
    return bool(
        not settings.MAIL_SUPPRESS_SEND
        and settings.MAIL_USERNAME.strip()
        and settings.MAIL_PASSWORD.strip()
    )


def get_mail_config() -> ConnectionConfig:
    """Build FastMail ConnectionConfig from application settings."""
    suppress = 0 if is_mail_configured() else 1
    return ConnectionConfig(
        MAIL_USERNAME=settings.MAIL_USERNAME or "noreply@university.edu",
        MAIL_PASSWORD=settings.MAIL_PASSWORD or "placeholder",
        MAIL_FROM=settings.MAIL_FROM,
        MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_STARTTLS=settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
        USE_CREDENTIALS=settings.MAIL_USE_CREDENTIALS and bool(settings.MAIL_USERNAME),
        VALIDATE_CERTS=settings.MAIL_VALIDATE_CERTS,
        SUPPRESS_SEND=suppress,
    )


async def send_email(recipients: List[str], subject: str, html_body: str) -> bool:
    """Send an HTML email to one or more recipients using FastMail."""
    clean_recipients = [r.strip() for r in recipients if r and r.strip()]
    if not clean_recipients:
        return False

    config = get_mail_config()
    fm = FastMail(config)
    message = MessageSchema(
        subject=subject,
        recipients=clean_recipients,
        body=html_body,
        subtype=MessageType.html,
    )

    try:
        await fm.send_message(message)
        mode = "SMTP" if is_mail_configured() else "SUPPRESSED (no SMTP credentials)"
        logger.info("FastMail [%s] -> %s | Subject: %s", mode, clean_recipients, subject)
        return True
    except Exception as exc:
        logger.warning("FastMail failed to send to %s: %s", clean_recipients, exc)
        return False


def send_email_sync(recipients: List[str], subject: str, html_body: str) -> bool:
    """Synchronous wrapper for sending emails from sync endpoints or CRUD hooks."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # Schedule as a task on the active event loop without blocking
        loop.create_task(send_email(recipients, subject, html_body))
        return True

    return asyncio.run(send_email(recipients, subject, html_body))


def build_sentiment_drop_html(
    entity_type: str,
    entity_name: str,
    previous_avg: float,
    recent_avg: float,
    drop_delta: float,
    trigger_reason: str,
) -> str:
    return f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #1f2937; line-height: 1.5;">
        <h2 style="color: #dc2626;">Sentiment Drop Alert: {entity_type.title()} &mdash; {entity_name}</h2>
        <p>The AI Sentiment Monitor detected a sharp drop in student sentiment:</p>
        <ul>
          <li><strong>Target:</strong> {entity_type.title()} &mdash; {entity_name}</li>
          <li><strong>Previous Baseline Score:</strong> {previous_avg:.2f}</li>
          <li><strong>Recent Score:</strong> {recent_avg:.2f}</li>
          <li><strong>Drop:</strong> -{drop_delta:.2f}</li>
        </ul>
        <p><strong>Details:</strong> {trigger_reason}</p>
        <p>Please review the latest student feedback in the Admin Dashboard to respond quickly.</p>
      </body>
    </html>
    """


def build_survey_reminder_html(
    student_name: str,
    survey_title: str,
    end_date: datetime,
    hours_remaining: float,
) -> str:
    deadline_str = end_date.strftime("%Y-%m-%d %H:%M UTC")
    return f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #1f2937; line-height: 1.5;">
        <h2 style="color: #2563eb;">Reminder: Survey Deadline Approaching</h2>
        <p>Hello {student_name},</p>
        <p>
          You have an upcoming evaluation/survey deadline for
          <strong>{survey_title}</strong>.
        </p>
        <ul>
          <li><strong>Deadline:</strong> {deadline_str}</li>
          <li><strong>Time Remaining:</strong> ~{max(1, int(round(hours_remaining)))} hour(s)</li>
        </ul>
        <p>Please submit your feedback before the deadline so your voice is heard.</p>
      </body>
    </html>
    """
