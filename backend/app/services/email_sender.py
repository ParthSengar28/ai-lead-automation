"""
Email sending service.
Supports Gmail SMTP and Brevo SMTP relay.
"""
import aiosmtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from app.core.config import settings

logger = logging.getLogger(__name__)


async def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send an email via SMTP and return status with detailed error info."""

    # Validate config
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        return {
            "success": False,
            "error": "SMTP_USER or SMTP_PASSWORD not set in environment variables",
        }

    if not settings.FROM_EMAIL:
        return {
            "success": False,
            "error": "FROM_EMAIL not set in environment variables",
        }

    # Strip spaces from password (Gmail App Passwords are shown with spaces)
    smtp_password = settings.SMTP_PASSWORD.replace(" ", "")

    # Log attempt (without password)
    logger.info(f"Sending email to {to_email} via {settings.SMTP_HOST}:{settings.SMTP_PORT} as {settings.SMTP_USER}")

    # Build message
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>"
    msg["To"] = to_email

    text_part = MIMEText(body, "plain")
    html_body = body.replace("\n", "<br>")
    html_part = MIMEText(
        f"<html><body style='font-family:Arial,sans-serif;line-height:1.6;max-width:600px'>"
        f"{html_body}</body></html>",
        "html",
    )
    msg.attach(text_part)
    msg.attach(html_part)

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=smtp_password,
            start_tls=True,
            timeout=60,  # 60 second timeout (up from 30)
        )
        logger.info(f"Email sent successfully to {to_email}")
        return {
            "success": True,
            "sent_at": datetime.now(timezone.utc).isoformat(),
        }

    except aiosmtplib.SMTPAuthenticationError as e:
        error = f"Authentication failed — wrong SMTP username or password. Detail: {str(e)}"
        logger.error(error)
        return {"success": False, "error": error}

    except aiosmtplib.SMTPConnectError as e:
        error = f"Could not connect to {settings.SMTP_HOST}:{settings.SMTP_PORT} — port may be blocked by host. Detail: {str(e)}"
        logger.error(error)
        return {"success": False, "error": error}

    except aiosmtplib.SMTPException as e:
        error = f"SMTP error: {str(e)}"
        logger.error(error)
        return {"success": False, "error": error}

    except Exception as e:
        error = f"Unexpected error: {type(e).__name__}: {str(e)}"
        logger.error(error)
        return {"success": False, "error": error}
