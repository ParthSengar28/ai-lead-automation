from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class LeadStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    REPLIED = "replied"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class ServiceCategory(str, enum.Enum):
    SEO_CONTENT     = "seo_content"
    SOCIAL_MEDIA    = "social_media"
    WEB_DESIGN      = "web_design"
    BRAND_STRATEGY  = "brand_strategy"
    VIDEO_EDITING   = "video_editing"
    GRAPHIC_DESIGN  = "graphic_design"
    AI_AUTOMATION   = "ai_automation"
    AI_CHATBOT      = "ai_chatbot"
    LEAD_GENERATION = "lead_generation"


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    business_name = Column(String(255), nullable=False)
    website = Column(String(500))
    email = Column(String(255))
    phone = Column(String(50))
    address = Column(Text)
    city = Column(String(100))
    country = Column(String(100))
    industry = Column(String(150))
    description = Column(Text)
    contact_name = Column(String(200))   # verified contact person name

    # Lead quality
    score = Column(Float, default=0.0)
    needs_identified = Column(Text)  # JSON list of needs
    suggested_services = Column(Text)  # JSON list of services

    # CRM
    status = Column(Enum(LeadStatus), default=LeadStatus.NEW)
    source = Column(String(100))  # google_places, manual, scrape
    notes = Column(Text)
    assigned_to = Column(String(100))

    # Social proof checks
    has_website = Column(Boolean, default=False)
    has_social_media = Column(Boolean, default=False)
    website_quality_score = Column(Float, default=0.0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    emails = relationship("EmailDraft", back_populates="lead", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="lead", cascade="all, delete-orphan")


class EmailDraft(Base):
    __tablename__ = "email_drafts"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    subject = Column(String(500))
    body = Column(Text)
    service_focus = Column(String(100))
    status = Column(String(50), default="draft")  # draft, sent, opened, replied
    sent_at = Column(DateTime(timezone=True))
    opened_at = Column(DateTime(timezone=True))
    replied_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    lead = relationship("Lead", back_populates="emails")


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    action = Column(String(200))
    details = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    lead = relationship("Lead", back_populates="activities")


class SearchJob(Base):
    __tablename__ = "search_jobs"

    id = Column(Integer, primary_key=True, index=True)
    query = Column(String(500))
    location = Column(String(200))
    industry = Column(String(200))
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    leads_found = Column(Integer, default=0)
    error = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
