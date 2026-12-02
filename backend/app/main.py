from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine
from app.routers import leads

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Lead Generation API",
    description="Automated lead discovery and outreach for digital marketing agencies",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173",
        "http://localhost:3000",
        "https://*.vercel.app",   # all Vercel preview deployments
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(leads.router)


@app.get("/health")
def health():
    from app.services.email_writer import get_provider_info
    return {"status": "ok", "version": "1.0.0", "ai": get_provider_info()}


@app.get("/test-email")
async def test_email():
    """Test SMTP email sending — shows exact error if it fails."""
    from app.services.email_sender import send_email
    from app.core.config import settings
    result = await send_email(
        to_email=settings.SMTP_USER,   # send test to yourself
        subject="LeadFlow — SMTP Test",
        body="If you receive this, email sending is working correctly from Render.",
    )
    return {
        "smtp_user": settings.SMTP_USER,
        "smtp_host": settings.SMTP_HOST,
        "smtp_port": settings.SMTP_PORT,
        "password_set": bool(settings.SMTP_PASSWORD),
        "password_length": len(settings.SMTP_PASSWORD),
        "result": result,
    }
    """Test AI provider directly — shows raw result or error."""
    from app.services.email_writer import draft_email, _detect_provider
    provider = _detect_provider()
    result = await draft_email(
        business_name="Test Cafe",
        industry="restaurant",
        city="Mumbai",
        needs=["No website — needs web design"],
        suggested_services=["web_design", "social_media"],
        has_website=False,
        description="Local cafe with no online presence",
        service_focus="web_design",
    )
    return {"provider_detected": provider, "result": result}
