"""Database-backed email queue. Each worker claims one ready job transactionally."""
import logging
import smtplib
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.connection import get_engine
from app.models import EmailJob

logger = logging.getLogger("app.worker")


def send_email(job, settings):
    message = EmailMessage()
    message["From"] = settings.smtp_sender
    message["To"] = job.recipient
    message["Subject"] = job.subject
    message["Message-ID"] = f"<orbit-job-{job.id}@localhost>"
    message.set_content(job.body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_starttls:
            smtp.starttls()
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        smtp.send_message(message)


def process_one(db, settings):
    now = datetime.now(timezone.utc)
    job = db.scalar(select(EmailJob).where(EmailJob.state == "pending", EmailJob.available_at <= now)
                    .order_by(EmailJob.id).limit(1).with_for_update(skip_locked=True))
    if job is None:
        return False
    job.attempts += 1
    try:
        send_email(job, settings)
        job.state = "sent"
    except (OSError, smtplib.SMTPException, ValueError):
        logger.warning("Email job %s failed on attempt %s", job.id, job.attempts)
        job.state = "failed" if job.attempts >= 5 else "pending"
        job.available_at = now + timedelta(seconds=min(300, 2 ** job.attempts * 5))
    db.commit()
    return True


def main():
    settings = get_settings()
    configure_logging(settings.log_level)
    if not settings.smtp_host:
        raise RuntimeError("SMTP_HOST must be configured for the email worker.")
    while True:
        try:
            with Session(get_engine()) as db:
                processed = process_one(db, settings)
        except Exception:
            logger.exception("Email worker iteration failed")
            processed = False
        if not processed:
            time.sleep(2)


if __name__ == "__main__":
    main()
