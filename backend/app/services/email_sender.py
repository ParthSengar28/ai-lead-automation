"""
Email sending service.

Provider priority (first one configured wins):
  1. SMTP2GO  — HTTP API, works on Render free tier, sends from your own domain
  2. Resend   — HTTP API, works on Render free tier, needs verified domain
  3. Brevo    — HTTP API, works on Render free tier, needs verified domain
  4. SMTP     — works locally (Docker), blocked on Render free tier

For cloud (Render): set SMTP2GO_API_KEY
For local (Docker): set SMTP_USER + SMTP_PASSWORD (Hostinger or Gmail)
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
    if settings.SMTP2GO_API_KEY:
        return await _send_via_smtp2go(to_email, subject, body)
    if settings.RESEND_API_KEY:
        return await _send_via_resend(to_email, subject, body)
    if settings.BREVO_API_KEY:
        return await _send_via_brevo(to_email, subject, body)
    if settings.SMTP_USER and settings.SMTP_PASSWORD:
        return await _send_via_smtp(to_email, subject, body)
    return {
        "success": False,
        "error": (
            "No email provider configured. "
            "For cloud: set SMTP2GO_API_KEY. "
            "For local: set SMTP_USER and SMTP_PASSWORD."
        ),
    }


# ------------------------------------------------------------------
# SMTP2GO — HTTP API, works on Render free tier
# Sign up: smtp2go.com | 1,000 free emails/month
# ------------------------------------------------------------------
async def _send_via_smtp2go(to_email: str, subject: str, body: str) -> dict:
    html_body = body.replace("\n", "<br>")
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.smtp2go.com/v3/email/send",
                json={
                    "api_key": settings.SMTP2GO_API_KEY,
                    "to": [to_email],
                    "sender": f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>",
                    "subject": subject,
                    "text_body": body,
                    "html_body": (
                        f"<html><body style='font-family:Arial,sans-serif;"
                        f"line-height:1.6;max-width:600px;margin:0 auto;padding:20px'>"
                        f"{html_body}</body></html>"
                    ),
                },
            )
        data = resp.json()
        if resp.status_code == 200 and data.get("data", {}).get("succeeded") == 1:
            logger.info(f"Email sent via SMTP2GO to {to_email}")
            return {
                "success": True,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "provider": "smtp2go",
            }
        error = data.get("data", {}).get("error", resp.text)
        logger.error(f"SMTP2GO error: {error}")
        return {"success": False, "error": f"SMTP2GO: {error}"}
    except Exception as e:
        return {"success": False, "error": f"SMTP2GO error: {str(e)}"}


# ------------------------------------------------------------------
# Resend — HTTP API
# Sign up: resend.com | 3,000 free emails/month
# ------------------------------------------------------------------
async def _send_via_resend(to_email: str, subject: str, body: str) -> dict:
    html_body = body.replace("\n", "<br>")
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>",
                    "to": [to_email],
                    "subject": subject,
                    "text": body,
                    "html": (
                        f"<html><body style='font-family:Arial,sans-serif;"
                        f"line-height:1.6;max-width:600px'>{html_body}</body></html>"
                    ),
                },
            )
        if resp.status_code in (200, 201):
            return {
                "success": True,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "provider": "resend",
            }
        return {"success": False, "error": f"Resend error {resp.status_code}: {resp.text}"}
    except Exception as e:
        return {"success": False, "error": f"Resend: {str(e)}"}


# ------------------------------------------------------------------
# Brevo — HTTP API
# Sign up: brevo.com | 300 free emails/day
# ------------------------------------------------------------------
async def _send_via_brevo(to_email: str, subject: str, body: str) -> dict:
    html_body = body.replace("\n", "<br>")
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={
                    "api-key": settings.BREVO_API_KEY,
                    "Content-Type": "application/json",
                },
                json={
                    "sender": {"name": settings.FROM_NAME, "email": settings.FROM_EMAIL},
                    "to": [{"email": to_email}],
                    "subject": subject,
                    "textContent": body,
                    "htmlContent": (
                        f"<html><body style='font-family:Arial,sans-serif;"
                        f"line-height:1.6;max-width:600px'>{html_body}</body></html>"
                    ),
                },
            )
        if resp.status_code in (200, 201):
            return {
                "success": True,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "provider": "brevo",
            }
        return {"success": False, "error": f"Brevo error {resp.status_code}: {resp.text}"}
    except Exception as e:
        return {"success": False, "error": f"Brevo: {str(e)}"}


# ------------------------------------------------------------------
# SMTP — works locally (Docker), blocked on Render free tier
# Supports Hostinger, Gmail (with App Password), any SMTP provider
# ------------------------------------------------------------------
async def _send_via_smtp(to_email: str, subject: str, body: str) -> dict:
    # Strip spaces — Gmail App Passwords are shown with spaces but work without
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
        logger.info(f"Sending to {to_email} via SMTP ({settings.SMTP_HOST})")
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
            "provider": "smtp",
        }
    except aiosmtplib.SMTPAuthenticationError:
        return {
            "success": False,
            "error": (
                f"Authentication failed for {settings.SMTP_USER}. "
                f"Check SMTP_PASSWORD in your .env file."
            ),
        }
    except aiosmtplib.SMTPConnectError as e:
        return {
            "success": False,
            "error": (
                f"Cannot connect to {settings.SMTP_HOST}:{settings.SMTP_PORT}. "
                f"Port may be blocked on this network. Detail: {str(e)}"
            ),
        }
    except Exception as e:
        return {"success": False, "error": f"{type(e).__name__}: {str(e)}"}
