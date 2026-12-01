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


@app.get("/test-ai")
async def test_ai():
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
