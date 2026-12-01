"""
AI-powered email drafting for Kahaani Haus.

Supports:
  - Multiple services selected per email (primary + supporting mentions)
  - Custom keywords (e.g. "chatbot", "booking system") woven naturally into the email
  - 4-part structure: Opening → Opportunity → Solution → CTA
  - Kahaani Haus signature on every email always
  - 100-180 words excluding signature
  - Groq, Gemini, Cohere, OpenAI — auto-detected from .env
  - Branded templates as fallback when no AI key is set
"""

import json
import httpx
from typing import List, Optional
from app.core.config import settings

# ------------------------------------------------------------------
# Agency identity
# ------------------------------------------------------------------
AGENCY = {
    "name":    "Kahaani Haus",
    "owner":   "Parth Sengar",
    "phone":   "+91 9598564881",
    "website": "https://kahaanihaus.in",
}

SIGNATURE = (
    "Best Regards,\n"
    f"{AGENCY['owner']}\n"
    f"Owner | {AGENCY['name']}\n"
    f"Phone: {AGENCY['phone']}\n"
    f"Website: {AGENCY['website']}"
)

# ------------------------------------------------------------------
# Full service catalogue
# ------------------------------------------------------------------
SERVICES = {
    "web_design": {
        "label":   "Professional Website Development",
        "detail":  "Custom business websites that are fast, mobile-friendly, and built to convert visitors into enquiries.",
        "outcome": "stronger online presence and more inbound enquiries",
    },
    "ai_chatbot": {
        "label":   "AI Chatbot Development",
        "detail":  "Intelligent chatbots for websites and WhatsApp that answer questions, capture leads, and book appointments 24/7.",
        "outcome": "fewer missed enquiries and reduced manual follow-up",
    },
    "ai_automation": {
        "label":   "AI-Powered Business Automation",
        "detail":  "Workflow automation that handles repetitive tasks — follow-ups, reminders, data entry — so your team focuses on work that matters.",
        "outcome": "reduced manual workload and faster response times",
    },
    "seo_content": {
        "label":   "SEO and Digital Marketing",
        "detail":  "Search engine optimisation and content strategy that improves Google rankings and brings in qualified organic traffic.",
        "outcome": "higher visibility on Google and more qualified leads",
    },
    "lead_generation": {
        "label":   "Lead Generation Automation",
        "detail":  "Automated systems that find, qualify, and follow up with potential customers so your pipeline stays active without manual effort.",
        "outcome": "a consistent flow of qualified prospects",
    },
    "social_media": {
        "label":   "Social Media Management",
        "detail":  "Consistent, on-brand content across Instagram, Facebook, and LinkedIn that builds audience and drives enquiries.",
        "outcome": "greater brand awareness and more engagement from potential customers",
    },
    "brand_strategy": {
        "label":   "Brand Strategy",
        "detail":  "Visual identity, messaging, and positioning that make a business memorable and consistent across every touchpoint.",
        "outcome": "a clearer, more professional brand that builds trust",
    },
    "video_editing": {
        "label":   "Video Production and Editing",
        "detail":  "Professional video content for social media, advertising, and websites that communicates clearly and engages audiences.",
        "outcome": "higher engagement and stronger storytelling",
    },
    "graphic_design": {
        "label":   "Graphic Design",
        "detail":  "Logos, marketing materials, social graphics, and presentations that look professional and consistent.",
        "outcome": "a polished visual presence across all channels",
    },
}

# ------------------------------------------------------------------
# Prompt builder — handles multiple services + keywords
# ------------------------------------------------------------------
def _build_prompt(
    business_name: str,
    industry: str,
    city: str,
    needs: List[str],
    suggested_services: List[str],
    has_website: bool,
    description: str,
    website_url: str,
    contact_name: str,
    score: float,
    previous_outreach: str,
    service_focus: Optional[str],
    services: Optional[List[str]] = None,
    keywords: Optional[List[str]] = None,
) -> str:

    # Resolve services list
    all_selected = services or ([service_focus] if service_focus else [])
    if not all_selected and suggested_services:
        all_selected = suggested_services[:1]
    primary_key = all_selected[0] if all_selected else "web_design"
    secondary_keys = [s for s in all_selected[1:] if s in SERVICES]
    primary_svc = SERVICES.get(primary_key, SERVICES["web_design"])

    # Secondary services block
    secondary_block = ""
    if secondary_keys:
        lines = "\n".join(
            f"  - {SERVICES[s]['label']}: {SERVICES[s]['detail']}"
            for s in secondary_keys
        )
        secondary_block = f"""
Secondary services (mention briefly — one sentence only, do not expand):
{lines}"""

    # Keywords block
    keywords_block = ""
    if keywords:
        kw_formatted = "\n".join(f"  - {kw}" for kw in keywords)
        keywords_block = f"""
Specific gaps/features observed for this prospect (custom keywords):
{kw_formatted}

Instructions for keywords:
- Mention each keyword as a natural observation, NOT as a list.
- Example: keyword "booking system" → write "I noticed there's no online booking on the site"
- Example: keyword "chatbot" → write "customers reaching out after hours may not be getting a response"
- Example: keyword "WhatsApp integration" → write "adding a WhatsApp button could make it easier for customers to reach you"
- Never say "I see you are missing X". Frame as an opportunity, not a deficiency."""

    # Multi-service instruction
    multi_instruction = ""
    if secondary_keys:
        sec_labels = ", ".join(SERVICES[s]["label"] for s in secondary_keys)
        multi_instruction = f"""
Multi-service note: The primary pitch is {primary_svc['label']}.
Secondary services ({sec_labels}) may appear as ONE brief supporting sentence only —
e.g. "Beyond the website, we also handle SEO and social media for businesses like yours."
Do not expand on secondary services. Keep the email focused on the primary service."""

    # Context fields
    needs_text = "\n".join(f"  - {n}" for n in needs) if needs else "  - No specific needs identified yet"
    website_status = f"Yes — {website_url}" if (has_website and website_url) else ("Yes — URL not available" if has_website else "No website found")
    outreach_note = (f"\nPrevious outreach:\n  {previous_outreach}" if previous_outreach else "\nNo previous outreach.")
    contact_line = (f"Contact person (verified): {contact_name}" if contact_name else "Contact person: Not verified — address the business")

    return f"""You are writing a cold outreach email on behalf of Kahaani Haus, a digital services agency.

=== AGENCY ===
Name: {AGENCY['name']}
Owner: {AGENCY['owner']}
Phone: {AGENCY['phone']}
Website: {AGENCY['website']}

=== PROSPECT ===
Business: {business_name}
Industry: {industry or 'Not specified'}
Location: {city or 'Not specified'}
Website: {website_status}
Description: {description or 'Not available'}
Lead Score: {score}/100
{contact_line}

Identified needs:
{needs_text}
{outreach_note}

=== SERVICES TO PITCH ===
Primary (main focus):
  {primary_svc['label']}
  What it does: {primary_svc['detail']}
  Outcome: {primary_svc['outcome']}
{secondary_block}
{keywords_block}
{multi_instruction}

=== EMAIL STRUCTURE ===

A. PERSONALIZED OPENING
- Use first name if contact is verified. Otherwise address the business.
- Reference something specific: their industry, location, or a research observation.
- Forbidden openers: "Hope you are doing well", "I am reaching out to introduce",
  "We are the best", "I wanted to connect", "My name is X and I work at Y".

B. BUSINESS OPPORTUNITY
- State one genuine, specific observation from the data above.
- If keywords are provided, convert each into a natural observation sentence (see keyword instructions).
- Do not fabricate. Only state what the data supports.
- Frame as opportunity, not problem.

C. OUR SOLUTION
- Lead with the primary service: {primary_svc['label']}
- Connect it directly to the opportunity from section B.
- State the outcome: {primary_svc['outcome']}
- If secondary services exist, add ONE sentence only.
- No feature lists. No bullet points in this section.

D. CALL TO ACTION
- One low-friction question only.
- Invite a reply or short call.
- No urgency, no pressure, no "limited time" language.

=== RULES ===
- Length: 100-180 words EXCLUDING the signature.
- Tone: professional, natural, conversational. Match the industry.
- No banned phrases: "game-changer", "skyrocket", "next level", "revolutionary", "best-in-class".
- No fabricated testimonials, statistics, or client names.
- No pretending to have met or previously contacted this prospect.
- Unique subject line: specific to this business, no !!! or ALL CAPS.

=== SIGNATURE (copy exactly, do not change) ===
Best Regards,
{AGENCY['owner']}
Owner | {AGENCY['name']}
Phone: {AGENCY['phone']}
Website: {AGENCY['website']}

=== OUTPUT ===
Return ONLY valid JSON, nothing else:
{{"subject": "...", "body": "..."}}

The body field must include the full email AND the signature, separated by two newlines."""


# ------------------------------------------------------------------
# Provider: Groq
# ------------------------------------------------------------------
async def _draft_via_groq(prompt: str) -> dict:
    async with httpx.AsyncClient(timeout=40) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.GROQ_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a professional B2B cold email writer. "
                            "You write concise, personalized, honest outreach emails. "
                            "You never fabricate data. You always follow the brief exactly. "
                            "You always return valid JSON only."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.65,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        return json.loads(resp.json()["choices"][0]["message"]["content"])


# ------------------------------------------------------------------
# Provider: Gemini
# ------------------------------------------------------------------
async def _draft_via_gemini(prompt: str) -> dict:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    async with httpx.AsyncClient(timeout=40) as client:
        resp = await client.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.65, "responseMimeType": "application/json"},
                "systemInstruction": {
                    "parts": [{"text": "You are a professional B2B cold email writer. Return valid JSON only."}]
                },
            },
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


# ------------------------------------------------------------------
# Provider: Cohere
# ------------------------------------------------------------------
async def _draft_via_cohere(prompt: str) -> dict:
    async with httpx.AsyncClient(timeout=40) as client:
        resp = await client.post(
            "https://api.cohere.com/v2/chat",
            headers={"Authorization": f"Bearer {settings.COHERE_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": "command-r",
                "messages": [
                    {"role": "system", "content": "You are a professional B2B cold email writer. Return valid JSON only."},
                    {"role": "user", "content": prompt},
                ],
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        return json.loads(resp.json()["message"]["content"][0]["text"])


# ------------------------------------------------------------------
# Provider: OpenAI
# ------------------------------------------------------------------
async def _draft_via_openai(prompt: str) -> dict:
    async with httpx.AsyncClient(timeout=40) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a professional B2B cold email writer. Return valid JSON only."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.65,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        return json.loads(resp.json()["choices"][0]["message"]["content"])


# ------------------------------------------------------------------
# Provider auto-detection
# ------------------------------------------------------------------
def _detect_provider() -> Optional[str]:
    explicit = settings.AI_PROVIDER.lower().strip()
    if explicit in ("groq", "gemini", "cohere", "openai"):
        return explicit
    if settings.GROQ_API_KEY:    return "groq"
    if settings.GEMINI_API_KEY:  return "gemini"
    if settings.COHERE_API_KEY:  return "cohere"
    if settings.OPENAI_API_KEY:  return "openai"
    return None


# ------------------------------------------------------------------
# Main entry point
# ------------------------------------------------------------------
async def draft_email(
    business_name: str,
    industry: str,
    city: str,
    needs: List[str],
    suggested_services: List[str],
    has_website: bool,
    description: str = "",
    service_focus: Optional[str] = None,
    services: Optional[List[str]] = None,
    keywords: Optional[List[str]] = None,
    website_url: str = "",
    contact_name: str = "",
    score: float = 0.0,
    previous_outreach: str = "",
) -> dict:

    # Resolve primary service key
    all_selected = services or ([service_focus] if service_focus else [])
    primary_service = all_selected[0] if all_selected else (suggested_services[0] if suggested_services else "web_design")
    provider = _detect_provider()

    # Need at least some context to write a meaningful email
    has_enough_context = any([industry, description, needs, city, has_website, keywords])
    if not has_enough_context:
        return {
            "subject": "",
            "body": "",
            "service_focus": primary_service,
            "ai_generated": False,
            "provider": "blocked",
            "error": "Insufficient lead data. Add industry, city, description, or keywords first.",
        }

    if not provider:
        return _apply_template(primary_service, business_name, industry, city, keywords or [])

    prompt = _build_prompt(
        business_name=business_name,
        industry=industry,
        city=city,
        needs=needs,
        suggested_services=suggested_services,
        has_website=has_website,
        description=description,
        service_focus=service_focus,
        services=services,
        keywords=keywords,
        website_url=website_url,
        contact_name=contact_name,
        score=score,
        previous_outreach=previous_outreach,
    )

    try:
        if provider == "groq":      result = await _draft_via_groq(prompt)
        elif provider == "gemini":  result = await _draft_via_gemini(prompt)
        elif provider == "cohere":  result = await _draft_via_cohere(prompt)
        elif provider == "openai":  result = await _draft_via_openai(prompt)
        else:
            return _apply_template(primary_service, business_name, industry, city, keywords or [])

        subject = result.get("subject", "").strip()
        body    = result.get("body", "").strip()

        # Safety net — if AI dropped the signature, append it
        if AGENCY["phone"] not in body:
            body = body.rstrip() + "\n\n" + SIGNATURE

        return {
            "subject": subject,
            "body": body,
            "service_focus": primary_service,
            "ai_generated": True,
            "provider": provider,
        }

    except Exception as e:
        result = _apply_template(primary_service, business_name, industry, city, keywords or [])
        result["fallback_reason"] = str(e)[:200]
        return result


# ------------------------------------------------------------------
# Branded fallback templates (used when no AI key is configured)
# ------------------------------------------------------------------
def _apply_template(
    service: str,
    business_name: str,
    industry: str,
    city: str,
    keywords: List[str],
) -> dict:
    svc = SERVICES.get(service, SERVICES["web_design"])
    location = city or "your area"
    sector = industry or "your sector"

    # Build keyword observation sentences
    kw_sentences = ""
    if keywords:
        observations = []
        for kw in keywords:
            kw_lower = kw.lower()
            if "chatbot" in kw_lower:
                observations.append("customer enquiries arriving outside business hours may not be getting a timely response")
            elif "booking" in kw_lower:
                observations.append("there's no online booking option visible on the site")
            elif "whatsapp" in kw_lower:
                observations.append("adding a WhatsApp contact option could make it easier for customers to reach you")
            elif "seo" in kw_lower or "google" in kw_lower:
                observations.append("the business may not be appearing prominently in local Google searches")
            elif "social" in kw_lower:
                observations.append("the social media presence could be more consistent")
            else:
                observations.append(f"there may be an opportunity around {kw}")
        if observations:
            kw_sentences = " I also noticed that " + " and ".join(observations[:2]) + "."

    templates = {
        "web_design": (
            f"Your {sector} business in {location} — are customers finding you online?",
            f"I came across {business_name} while researching {sector} businesses in {location}.\n\n"
            f"Most customers today check a business online before making contact.{kw_sentences} "
            f"Without a clear web presence, that first impression simply doesn't happen.\n\n"
            f"At Kahaani Haus, we build custom websites for {sector} businesses that are focused on "
            f"generating real enquiries — not just looking good.\n\n"
            f"Would it make sense to have a brief conversation about what that could look like for {business_name}?\n\n"
            + SIGNATURE
        ),
        "ai_chatbot": (
            f"Is {business_name} responding to every enquiry — including the ones after hours?",
            f"I was looking at {sector} businesses in {location} and their customer enquiry flow.\n\n"
            f"A significant number of potential customers reach out outside business hours and don't "
            f"follow up if they get no response.{kw_sentences}\n\n"
            f"Kahaani Haus builds AI chatbots for websites and WhatsApp that handle initial questions, "
            f"qualify leads, and book appointments automatically — without requiring anyone on your team "
            f"to be available around the clock.\n\n"
            f"Would a short call to explore whether this fits {business_name} be worth your time?\n\n"
            + SIGNATURE
        ),
        "seo_content": (
            f"How easy is it to find {business_name} on Google right now?",
            f"I was researching {sector} businesses in {location} and checked how several appear in "
            f"Google search results.{kw_sentences}\n\n"
            f"Visibility on Google remains one of the most reliable ways for local businesses to attract "
            f"customers who are actively looking for what they offer.\n\n"
            f"At Kahaani Haus, we work on SEO and content strategy for businesses like {business_name} "
            f"to improve search rankings and bring in more qualified traffic.\n\n"
            f"I'm happy to put together a quick audit of where {business_name} stands currently — "
            f"would that be of interest?\n\n"
            + SIGNATURE
        ),
        "ai_automation": (
            f"How much of {business_name}'s day goes into work that could run automatically?",
            f"I was looking at {sector} businesses in {location} and how much time typically goes into "
            f"repetitive tasks — follow-ups, reminders, manual data entry.{kw_sentences}\n\n"
            f"Kahaani Haus builds AI automation systems that handle these recurring tasks reliably, "
            f"freeing your team to focus on higher-value work.\n\n"
            f"I'd be happy to walk through a few specific examples relevant to {business_name} — "
            f"would you be open to a short call?\n\n"
            + SIGNATURE
        ),
        "lead_generation": (
            f"Does {business_name} have a consistent system for finding new clients?",
            f"I came across {business_name} while researching {sector} businesses in {location}.{kw_sentences}\n\n"
            f"One pattern I see often in this sector is that client acquisition relies heavily on "
            f"referrals — which works until it doesn't.\n\n"
            f"Kahaani Haus builds automated lead generation systems that keep a consistent pipeline "
            f"active without requiring significant manual effort each week.\n\n"
            f"Would it be worth a brief conversation to see whether that could apply to {business_name}?\n\n"
            + SIGNATURE
        ),
        "social_media": (
            f"What does {business_name}'s social media presence say about the business right now?",
            f"I was looking at {sector} businesses in {location} and their presence on Instagram "
            f"and LinkedIn.{kw_sentences}\n\n"
            f"For businesses in this sector, social media is often the first place a potential customer "
            f"checks before making contact — and an inconsistent profile can quietly affect perception.\n\n"
            f"Kahaani Haus handles social media management for businesses like {business_name}, "
            f"keeping content consistent, on-brand, and focused on building the right audience.\n\n"
            f"Would you be interested in seeing what a structured content plan could look like?\n\n"
            + SIGNATURE
        ),
        "default": (
            f"A quick note for {business_name}",
            f"I came across {business_name} while researching {sector} businesses in {location}.{kw_sentences}\n\n"
            f"At Kahaani Haus, we work with businesses on digital services including website development, "
            f"AI chatbots, automation, SEO, and social media — focused on practical outcomes.\n\n"
            f"Would a brief conversation make sense?\n\n"
            + SIGNATURE
        ),
    }

    subject, body = templates.get(service, templates["default"])
    return {
        "subject": subject,
        "body": body,
        "service_focus": service,
        "ai_generated": False,
        "provider": "template",
    }


# ------------------------------------------------------------------
# Provider info (for dashboard)
# ------------------------------------------------------------------
def get_provider_info() -> dict:
    provider = _detect_provider()
    info = {
        "groq":   {"name": "Groq (GPT-OSS 120B)",    "free": True,  "speed": "Very fast"},
        "gemini": {"name": "Google Gemini Flash",      "free": True,  "speed": "Fast"},
        "cohere": {"name": "Cohere Command-R",         "free": True,  "speed": "Medium"},
        "openai": {"name": "OpenAI GPT-4o-mini",       "free": False, "speed": "Medium"},
        None:     {"name": "Kahaani Haus Templates",   "free": True,  "speed": "Instant"},
    }
    details = info.get(provider, info[None])
    return {"provider": provider or "template", **details}
