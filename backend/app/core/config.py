from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # AI Provider — set to: groq | gemini | cohere | openai
    # Leave blank to use built-in email templates (no AI needed)
    AI_PROVIDER: str = ""

    # Groq (free) — https://console.groq.com
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # Google Gemini (free) — https://aistudio.google.com
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # Cohere (free tier) — https://dashboard.cohere.com
    COHERE_API_KEY: str = ""

    # OpenAI (paid, $5 free credit for new accounts) — https://platform.openai.com
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Google Places API (lead discovery)
    GOOGLE_PLACES_API_KEY: str = ""

    # SMTP (fallback when BREVO_API_KEY is not set)
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    FROM_EMAIL: str = ""
    FROM_NAME: str = "Kahaani Haus"

    # Brevo HTTP API (recommended for cloud hosting — no SMTP port restrictions)
    # Get key: brevo.com → account → SMTP & API → API Keys tab → Generate API key
    BREVO_API_KEY: str = ""

    # Resend HTTP API (alternative to Brevo — resend.com, 3000 free emails/month)
    # Get key: resend.com → API Keys → Create API Key
    RESEND_API_KEY: str = ""

    # SMTP2GO HTTP API (best for Render free tier — smtp2go.com, 1000 free emails/month)
    # Get key: smtp2go.com → Settings → API Keys → Add API Key
    SMTP2GO_API_KEY: str = ""

    # App
    SECRET_KEY: str = "dev-secret-change-me"
    DATABASE_URL: str = "sqlite:///./leads.db"   # overridden to /app/data/leads.db in Docker
    FRONTEND_URL: str = "http://localhost:5173"

    class Config:
        env_file = ".env"


settings = Settings()
