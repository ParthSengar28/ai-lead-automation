"""
Email sending service via SMTP (supports Gmail App Passwords).
"""
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from app.core.config import settings


async def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send an email via SMTP and return status."""
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        return {
            "success": False,
            "error": "SMTP credentials not configured. Set SMTP_USER and SMTP_PASSWORD in .env",
        }

    # Gmail App Passwords work with or without spaces — strip them to be safe
    smtp_password = settings.SMTP_PASSWORD.replace(" ", "")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>"
    msg["To"] = to_email

    text_part = MIMEText(body, "plain")
    html_body = body.replace("\n", "<br>")
    html_part = MIMEText(
        f"<html><body style='font-family:Arial,sans-serif;line-height:1.6;max-width:600px'>{html_body}</body></html>",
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
        )
        return {"success": True, "sent_at": datetime.now(timezone.utc).isoformat()}
    except Exception as e:
        return {"success": False, "error": str(e)}
