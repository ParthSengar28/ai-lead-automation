"""
Email sending service.

Uses Brevo HTTP API (not SMTP) — works on all cloud hosts including Render free tier.
SMTP ports 25/465/587 are blocked on many cloud providers. HTTP API has no such restriction.

Setup:
  1. Sign up at brevo.com
  2. Go to account → SMTP & API → API Keys tab → Generate API key
  3. Set BREVO_API_KEY in your environment variables
  4. Verify your sender email in Brevo → Senders & IP → Senders

Fallback:
  If BREVO_API_KEY is not set, tries SMTP as backup.
"""
import httpx
import aiosmtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from app.core.config import settings

logger = logging.getLogger(__name__)


async def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send email via Brevo HTTP API, falling back to SMTP if no API key."""

    if settings.BREVO_API_KEY:
        return await _send_via_brevo_api(to_email, subject, body)
    elif settings.SMTP_USER and settings.SMTP_PASSWORD:
        return await _send_via_smtp(to_email, subject, body)
    else:
        return {
            "success": False,
            "error": "No email provider configured. Set BREVO_API_KEY (recommended) or SMTP credentials.",
        }


async def _send_via_brevo_api(to_email: str, subject: str, body: str) -> dict:
    """Send using Brevo's HTTP API — works on Render free tier."""

    # Build HTML version
    html_body = body.replace("\n", "<br>")

    payload = {
        "sender": {
            "name": settings.FROM_NAME,
            "email": settings.FROM_EMAIL or settings.SMTP_USER,
        },
        "to": [{"email": to_email}],
        "subject": subject,
        "textContent": body,
        "htmlContent": (
            f"<html><body style='font-family:Arial,sans-serif;"
            f"line-height:1.6;max-width:600px;margin:0 auto;padding:20px'>"
            f"{html_body}</body></html>"
        ),
    }

    logger.info(f"Sending email to {to_email} via Brevo HTTP API")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={
                    "api-key": settings.BREVO_API_KEY,
                    "Content-Type": "application/json",
                },
                json=payload,
            )

            if resp.status_code in (200, 201):
                logger.info(f"Email sent successfully to {to_email} via Brevo API")
                return {
                    "success": True,
                    "sent_at": datetime.now(timezone.utc).isoformat(),
                    "provider": "brevo_api",
                }
            else:
                error = f"Brevo API error {resp.status_code}: {resp.text}"
                logger.error(error)
                return {"success": False, "error": error}

    except httpx.TimeoutException:
        return {"success": False, "error": "Brevo API request timed out"}
    except Exception as e:
        return {"success": False, "error": f"Brevo API error: {str(e)}"}


async def _send_via_smtp(to_email: str, subject: str, body: str) -> dict:
    """Fallback SMTP sender (may not work on cloud hosts that block SMTP ports)."""

    smtp_password = settings.SMTP_PASSWORD.replace(" ", "")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.FROM_NAME} <{settings.FROM_EMAIL or settings.SMTP_USER}>"
    msg["To"] = to_email
    msg.attach(MIMEText(body, "plain"))
    html_body = body.replace("\n", "<br>")
    msg.attach(MIMEText(
        f"<html><body style='font-family:Arial,sans-serif;line-height:1.6;max-width:600px'>"
        f"{html_body}</body></html>",
        "html",
    ))

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=smtp_password,
            start_tls=True,
            timeout=30,
        )
        return {
            "success": True,
            "sent_at": datetime.now(timezone.utc).isoformat(),
            "provider": "smtp",
        }
    except Exception as e:
        return {"success": False, "error": f"SMTP error: {str(e)}"}
