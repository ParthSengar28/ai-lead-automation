# LeadFlow — AI Lead Generation Platform

An AI-powered lead generation and CRM dashboard for digital marketing agencies. Finds businesses that need your services, qualifies them, drafts personalized cold emails, and lets you manage the whole pipeline from one dashboard.

## Services Covered
- SEO & Content Marketing
- Social Media Management
- Web Design & Development
- Brand Strategy
- Video Editing
- Graphic Design
- AI Automation & Chatbots

## Features
- **AI Lead Discovery** — Search Google Places for local businesses needing your services
- **Lead Scoring** — Auto-score each lead 0–100 based on industry, online presence, and growth potential
- **Need Analysis** — Automatically identify which services each business needs
- **AI Email Drafting** — GPT-4o-mini writes personalized cold emails per lead + service focus
- **Email Templates** — 6 service-specific fallback templates when no OpenAI key is set
- **CRM Pipeline** — Track leads through New → Contacted → Replied → Qualified → Proposal → Won/Lost
- **Activity Log** — Full history of every action on each lead
- **Email Sending** — Send directly from the dashboard via Gmail SMTP
- **Dashboard** — Pipeline charts, email stats, recent leads at a glance

---

## Quick Start

### 1. Configure environment
```bash
cd backend
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start everything
```powershell
.\start.ps1
```

Or manually:
```powershell
# Terminal 1 — Backend
cd backend
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

### 3. Open the dashboard
Visit **http://localhost:5173**

API docs: **http://localhost:8000/docs**

---

## Configuration (`.env`)

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Optional | GPT-4o-mini email drafting. Falls back to built-in templates if not set. |
| `GOOGLE_PLACES_API_KEY` | Optional | Live business search. Demo data returned if not set. |
| `SMTP_USER` | Optional | Gmail address for sending emails |
| `SMTP_PASSWORD` | Optional | Gmail App Password (not your regular password) |
| `FROM_EMAIL` | Optional | Sender email address |
| `FROM_NAME` | Optional | Your agency name shown in sent emails |

> **Works without any API keys** — demo leads are returned and email templates are used automatically.

### Getting a Gmail App Password
1. Go to Google Account → Security → 2-Step Verification → App passwords
2. Create one for "Mail" on "Other device"
3. Use that 16-character password as `SMTP_PASSWORD`

---

## Workflow

1. **Find Leads** — Go to "Find Leads", pick a business type + city, hit Search
2. **CRM** — View all discovered leads, filter by status, click any lead to open detail
3. **Draft Email** — Inside a lead, click "Draft Email" — AI writes a personalized cold email
4. **Review & Edit** — Edit subject/body inline before sending
5. **Send** — Click Send (requires email address on lead + SMTP configured)
6. **Track** — Move leads through the pipeline stages as they respond

---

## Project Structure

```
AI-lead-automation/
├── backend/
│   ├── app/
│   │   ├── core/          # Config, database
│   │   ├── models/        # SQLAlchemy models (Lead, EmailDraft, Activity)
│   │   ├── routers/       # FastAPI routes
│   │   └── services/      # Lead finder, email writer, email sender
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── src/
│       ├── pages/         # Dashboard, Leads CRM, Lead Detail, Email Center, Find Leads
│       ├── components/    # Layout, StatusBadge, ScoreBar, ServiceTag
│       └── services/      # API client
└── start.ps1
```
