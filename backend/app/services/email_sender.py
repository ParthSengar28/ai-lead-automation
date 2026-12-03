"""
Email sending service via Gmail SMTP.
Works perfectly on local Docker. Gmail App Password required.
"""
import aiosmtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from app.core.config import settings

logger = logging.getLogger(__name__)


async def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send email — uses SMTP locally, HTTP API if key is set for cloud."""

    # Cloud API providers (for hosted deployments)
    if settings.RESEND_API_KEY:
        return await _send_via_resend(to_email, subject, body)
    if settings.BREVO_API_KEY:
        return await _send_via_brevo(to_email, subject, body)

    # Gmail SMTP (works locally with Docker)
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        return {
            "success": False,
            "error": "SMTP_USER and SMTP_PASSWORD not set in .env",
        }

    # Strip spaces from App Password — Google shows them with spaces for readability
    smtp_password = settings.SMTP_PASSWORD.replace(" ", "")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>"
    msg["To"] = to_email
    msg.attach(MIMEText(body, "plain"))
    html_body = body.replace("\n", "<br>")
    msg.attach(MIMEText(
        f"<html><body style='font-family:Arial,sans-serif;line-height:1.6;"
        f"max-width:600px;margin:0 auto;padding:20px'>{html_body}</body></html>",
        "html",
    ))

    try:
        logger.info(f"Sending to {to_email} via Gmail SMTP")
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=smtp_password,
            start_tls=True,
            timeout=30,
        )
        logger.info(f"Email sent successfully to {to_email}")
        return {
            "success": True,
            "sent_at": datetime.now(timezone.utc).isoformat(),
            "provider": "gmail_smtp",
        }
    except aiosmtplib.SMTPAuthenticationError:
        return {
            "success": False,
            "error": "Gmail authentication failed. Check your App Password in .env — make sure it has no spaces and is the 16-character App Password, not your regular Gmail password.",
        }
    except aiosmtplib.SMTPConnectError as e:
        return {
            "success": False,
            "error": f"Could not connect to Gmail SMTP: {str(e)}",
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"{type(e).__name__}: {str(e)}",
        }


async def _send_via_resend(to_email: str, subject: str, body: str) -> dict:
    """Resend HTTP API — for cloud deployments with a verified domain."""
    import httpx
    html_body = body.replace("\n", "<br>")
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}", "Content-Type": "application/json"},
                json={
                    "from": f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>",
                    "to": [to_email],
                    "subject": subject,
                    "text": body,
                    "html": f"<html><body style='font-family:Arial,sans-serif;line-height:1.6;max-width:600px'>{html_body}</body></html>",
                },
            )
        if resp.status_code in (200, 201):
            return {"success": True, "sent_at": datetime.now(timezone.utc).isoformat(), "provider": "resend"}
        return {"success": False, "error": f"Resend error {resp.status_code}: {resp.text}"}
    except Exception as e:
        return {"success": False, "error": f"Resend: {str(e)}"}


async def _send_via_brevo(to_email: str, subject: str, body: str) -> dict:
    """Brevo HTTP API — for cloud deployments with a verified domain."""
    import httpx
    html_body = body.replace("\n", "<br>")
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={"api-key": settings.BREVO_API_KEY, "Content-Type": "application/json"},
                json={
                    "sender": {"name": settings.FROM_NAME, "email": settings.FROM_EMAIL},
                    "to": [{"email": to_email}],
                    "subject": subject,
                    "textContent": body,
                    "htmlContent": f"<html><body style='font-family:Arial,sans-serif;line-height:1.6;max-width:600px'>{html_body}</body></html>",
                },
            )
        if resp.status_code in (200, 201):
            return {"success": True, "sent_at": datetime.now(timezone.utc).isoformat(), "provider": "brevo"}
        return {"success": False, "error": f"Brevo error {resp.status_code}: {resp.text}"}
    except Exception as e:
        return {"success": False, "error": f"Brevo: {str(e)}"}
