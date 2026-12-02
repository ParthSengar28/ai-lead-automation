from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime, timezone
import json

from app.core.database import get_db
from app.models.lead import Lead, LeadStatus, EmailDraft, Activity, SearchJob
from app.services.lead_finder import search_google_places, analyze_needs
from app.services.email_writer import draft_email, get_provider_info
from app.services.email_sender import send_email
from app.services.website_scraper import scrape_website

router = APIRouter(prefix="/leads", tags=["leads"])


# ---------- Schemas ----------

class LeadCreate(BaseModel):
    business_name: str
    website: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = None
    contact_name: Optional[str] = None
    notes: Optional[str] = None


class LeadUpdate(BaseModel):
    status: Optional[LeadStatus] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    contact_name: Optional[str] = None
    notes: Optional[str] = None
    assigned_to: Optional[str] = None
    website: Optional[str] = None
    description: Optional[str] = None


class SearchRequest(BaseModel):
    query: str
    location: str
    max_results: int = 20


class EmailRequest(BaseModel):
    lead_id: int
    service_focus: Optional[str] = None          # primary service (kept for compatibility)
    services: Optional[List[str]] = None          # multiple services to pitch
    keywords: Optional[List[str]] = None          # custom keywords e.g. ["chatbot", "booking system"]
    regenerate: bool = False


class SendEmailRequest(BaseModel):
    email_id: int


# ---------- Endpoints ----------

@router.get("/")
def list_leads(
    db: Session = Depends(get_db),
    status: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
):
    query = db.query(Lead)

    if status:
        query = query.filter(Lead.status == status)

    if search:
        query = query.filter(
            or_(
                Lead.business_name.ilike(f"%{search}%"),
                Lead.email.ilike(f"%{search}%"),
                Lead.industry.ilike(f"%{search}%"),
                Lead.city.ilike(f"%{search}%"),
            )
        )

    total = query.count()
    leads = query.order_by(Lead.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "results": [_serialize_lead(l) for l in leads],
    }


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    total = db.query(Lead).count()
    by_status = dict(
        db.query(Lead.status, func.count(Lead.id)).group_by(Lead.status).all()
    )
    emails_sent = db.query(EmailDraft).filter(EmailDraft.status == "sent").count()
    emails_replied = db.query(EmailDraft).filter(EmailDraft.status == "replied").count()
    emails_draft = db.query(EmailDraft).filter(EmailDraft.status == "draft").count()
    recent = db.query(Lead).order_by(Lead.created_at.desc()).limit(5).all()

    return {
        "total_leads": total,
        "by_status": by_status,
        "emails": {
            "sent": emails_sent,
            "replied": emails_replied,
            "draft": emails_draft,
            "reply_rate": round(emails_replied / emails_sent * 100, 1) if emails_sent else 0,
        },
        "recent_leads": [_serialize_lead(l) for l in recent],
    }


@router.get("/{lead_id}")
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    result = _serialize_lead(lead)
    result["emails"] = [_serialize_email(e) for e in lead.emails]
    result["activities"] = [_serialize_activity(a) for a in lead.activities]
    return result


@router.post("/")
def create_lead(data: LeadCreate, db: Session = Depends(get_db)):
    lead = Lead(**data.model_dump())
    analysis = analyze_needs(data.model_dump())
    lead.score = analysis["score"]
    lead.needs_identified = json.dumps(analysis["needs"])
    lead.suggested_services = json.dumps(analysis["suggested_services"])
    db.add(lead)
    db.commit()
    db.refresh(lead)
    _log_activity(db, lead.id, "Lead created", "Added manually")
    return _serialize_lead(lead)


@router.patch("/{lead_id}")
def update_lead(lead_id: int, data: LeadUpdate, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    old_status = lead.status
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(lead, field, value)

    db.commit()
    db.refresh(lead)

    if data.status and data.status != old_status:
        _log_activity(db, lead.id, "Status changed", f"{old_status} → {data.status}")

    return _serialize_lead(lead)


@router.delete("/{lead_id}")
def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    db.delete(lead)
    db.commit()
    return {"ok": True}


# ---------- Lead Discovery ----------

@router.post("/search/start")
async def start_search(request: SearchRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    job = SearchJob(query=request.query, location=request.location, status="running")
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(
        _run_search_job, job.id, request.query, request.location, request.max_results
    )
    return {"job_id": job.id, "status": "running"}


@router.get("/search/job/{job_id}")
def get_search_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(SearchJob).filter(SearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "job_id": job.id,       # included for frontend compatibility
        "query": job.query,
        "location": job.location,
        "status": job.status,
        "leads_found": job.leads_found,
        "error": job.error,
        "created_at": job.created_at,
        "completed_at": job.completed_at,
    }


async def _run_search_job(job_id: int, query: str, location: str, max_results: int):
    from app.core.database import SessionLocal
    import asyncio
    db = SessionLocal()
    try:
        raw_leads = await search_google_places(query, location, max_results)

        # Filter out already-existing leads first
        new_leads = []
        for raw in raw_leads:
            existing = db.query(Lead).filter(Lead.business_name == raw["business_name"]).first()
            if not existing:
                new_leads.append(raw)

        # Scrape all websites in parallel with a hard 8s timeout per site
        async def scrape_safe(raw):
            website = raw.get("website", "")
            if not website or raw.get("email"):
                return raw, None
            try:
                result = await asyncio.wait_for(scrape_website(website), timeout=8.0)
                return raw, result
            except (asyncio.TimeoutError, Exception):
                return raw, None

        scrape_tasks = [scrape_safe(raw) for raw in new_leads]
        scrape_results = await asyncio.gather(*scrape_tasks)

        count = 0
        for raw, scrape_result in scrape_results:
            email = raw.get("email", "")
            website_quality = 0.0
            has_social = False

            if scrape_result:
                if scrape_result.get("emails") and not email:
                    email = scrape_result["emails"][0]
                website_quality = scrape_result.get("website_quality_score", 0.0)
                has_social = bool(scrape_result.get("social"))

            analysis = analyze_needs({**raw, "has_social_media": has_social})
            lead = Lead(
                business_name=raw.get("business_name", ""),
                website=raw.get("website", ""),
                email=email,
                phone=raw.get("phone", ""),
                address=raw.get("address", ""),
                city=location,
                industry=raw.get("industry", ""),
                description=raw.get("description", ""),
                has_website=raw.get("has_website", False),
                has_social_media=has_social,
                website_quality_score=website_quality,
                score=analysis["score"],
                needs_identified=json.dumps(analysis["needs"]),
                suggested_services=json.dumps(analysis["suggested_services"]),
                source=raw.get("source", "search"),
            )
            db.add(lead)
            count += 1

        job = db.query(SearchJob).filter(SearchJob.id == job_id).first()
        job.status = "completed"
        job.leads_found = count
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as e:
        job = db.query(SearchJob).filter(SearchJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error = str(e)
            db.commit()
    finally:
        db.close()


# ---------- Email Drafting ----------

@router.post("/email/draft")
async def create_email_draft(request: EmailRequest, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == request.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Resolve which services to use:
    # Priority: request.services > request.service_focus > lead's suggested_services
    selected_services = request.services or (
        [request.service_focus] if request.service_focus else []
    )
    primary_service = selected_services[0] if selected_services else None
    keywords = request.keywords or []

    if not request.regenerate:
        # Build a cache key from services + keywords combo
        cache_key = ",".join(sorted(selected_services)) + "|" + ",".join(sorted(keywords))
        existing = db.query(EmailDraft).filter(
            EmailDraft.lead_id == request.lead_id,
            EmailDraft.service_focus == cache_key,
            EmailDraft.status == "draft",
        ).first()
        if existing:
            return _serialize_email(existing)

    needs = json.loads(lead.needs_identified or "[]")
    services = json.loads(lead.suggested_services or "[]")

    # Merge selected services into the lead's services list (selected ones go first)
    if selected_services:
        merged = selected_services + [s for s in services if s not in selected_services]
    else:
        merged = services

    # Build previous outreach summary
    previous_emails = [e for e in lead.emails if e.status in ("sent", "replied")]
    outreach_history = ""
    if previous_emails:
        lines = []
        for e in previous_emails[-3:]:
            sent = e.sent_at.strftime("%d %b %Y") if e.sent_at else "unknown date"
            lines.append(f"Email sent {sent} re: {e.service_focus or 'general'} — status: {e.status}")
        outreach_history = "\n".join(lines)

    result = await draft_email(
        business_name=lead.business_name,
        industry=lead.industry or "",
        city=lead.city or "",
        needs=needs,
        suggested_services=merged,
        has_website=lead.has_website or False,
        description=lead.description or "",
        service_focus=primary_service,
        services=selected_services,
        keywords=keywords,
        website_url=lead.website or "",
        contact_name=lead.contact_name or "",
        score=lead.score or 0.0,
        previous_outreach=outreach_history,
    )

    # Store services + keywords as the service_focus key for reference
    focus_label = ",".join(selected_services) if selected_services else result.get("service_focus", "")
    if keywords:
        focus_label += " | keywords: " + ", ".join(keywords)

    draft = EmailDraft(
        lead_id=lead.id,
        subject=result["subject"],
        body=result["body"],
        service_focus=focus_label[:100],   # cap at 100 chars for DB column
        status="draft",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    _log_activity(
        db, lead.id, "Email drafted",
        f"Services: {focus_label}"
    )
    return _serialize_email(draft)


@router.patch("/email/{email_id}")
def update_email_draft(email_id: int, data: dict, db: Session = Depends(get_db)):
    draft = db.query(EmailDraft).filter(EmailDraft.id == email_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Email not found")
    for field in ["subject", "body"]:
        if field in data:
            setattr(draft, field, data[field])
    db.commit()
    db.refresh(draft)
    return _serialize_email(draft)


@router.post("/email/{email_id}/send")
async def send_email_endpoint(email_id: int, db: Session = Depends(get_db)):
    draft = db.query(EmailDraft).filter(EmailDraft.id == email_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Email not found")

    lead = db.query(Lead).filter(Lead.id == draft.lead_id).first()
    if not lead or not lead.email:
        raise HTTPException(status_code=400, detail="Lead has no email address")

    result = await send_email(lead.email, draft.subject, draft.body)
    if result["success"]:
        draft.status = "sent"
        draft.sent_at = datetime.now(timezone.utc)
        lead.status = LeadStatus.CONTACTED
        db.commit()
        _log_activity(db, lead.id, "Email sent", f"Subject: {draft.subject}")
        return {"ok": True, "sent_at": result["sent_at"]}
    else:
        # Return full error detail so it shows in the frontend toast
        error_msg = result.get("error", "Send failed")
        raise HTTPException(
            status_code=500,
            detail=f"Email send failed: {error_msg}"
        )


# ---------- Website Scraping ----------

@router.post("/{lead_id}/scrape")
async def scrape_lead_website(lead_id: int, db: Session = Depends(get_db)):
    """Scrape a lead's website to extract email, social links, and quality score."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if not lead.website:
        raise HTTPException(status_code=400, detail="Lead has no website URL")

    result = await scrape_website(lead.website)

    # Update lead with scraped data
    if result["emails"] and not lead.email:
        lead.email = result["emails"][0]
    lead.has_social_media = bool(result["social"])
    lead.website_quality_score = result.get("website_quality_score", 0.0)
    db.commit()
    db.refresh(lead)

    _log_activity(
        db, lead_id, "Website scraped",
        f"Found {len(result['emails'])} email(s), {len(result['social'])} social profiles. "
        f"Pages checked: {len(result['pages_scraped'])}"
    )

    return {
        "emails_found": result["emails"],
        "social_profiles": result["social"],
        "website_quality_score": result["website_quality_score"],
        "pages_scraped": result["pages_scraped"],
        "has_contact_page": result["has_contact_page"],
        "error": result.get("error"),
        "lead_email_updated": result["emails"][0] if result["emails"] and not lead.email else None,
    }


# ---------- Activity ----------

@router.post("/{lead_id}/activity")
def add_activity(lead_id: int, data: dict, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _log_activity(db, lead_id, data.get("action", "Note"), data.get("details", ""))
    return {"ok": True}


# ---------- Helpers ----------

def _log_activity(db: Session, lead_id: int, action: str, details: str = ""):
    activity = Activity(lead_id=lead_id, action=action, details=details)
    db.add(activity)
    db.commit()


def _serialize_lead(lead: Lead) -> dict:
    return {
        "id": lead.id,
        "business_name": lead.business_name,
        "website": lead.website,
        "email": lead.email,
        "phone": lead.phone,
        "address": lead.address,
        "city": lead.city,
        "country": lead.country,
        "industry": lead.industry,
        "description": lead.description,
        "contact_name": lead.contact_name,
        "score": lead.score,
        "needs_identified": json.loads(lead.needs_identified or "[]"),
        "suggested_services": json.loads(lead.suggested_services or "[]"),
        "status": lead.status,
        "source": lead.source,
        "notes": lead.notes,
        "assigned_to": lead.assigned_to,
        "has_website": lead.has_website,
        "created_at": lead.created_at,
        "updated_at": lead.updated_at,
    }


def _serialize_email(email: EmailDraft) -> dict:
    return {
        "id": email.id,
        "lead_id": email.lead_id,
        "subject": email.subject,
        "body": email.body,
        "service_focus": email.service_focus,
        "status": email.status,
        "sent_at": email.sent_at,
        "opened_at": email.opened_at,
        "replied_at": email.replied_at,
        "created_at": email.created_at,
    }


def _serialize_activity(a: Activity) -> dict:
    return {
        "id": a.id,
        "action": a.action,
        "details": a.details,
        "created_at": a.created_at,
    }
