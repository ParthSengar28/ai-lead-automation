"""
Lead discovery service using Google Places API + web scraping fallback.
Identifies businesses likely needing digital marketing services.
"""
import httpx
import json
import re
from typing import List, Dict, Any, Optional
from app.core.config import settings

# Business types that often need digital marketing services
TARGET_INDUSTRIES = [
    "restaurant", "cafe", "retail store", "salon", "spa", "gym", "fitness",
    "real estate", "dental", "medical clinic", "law firm", "accounting",
    "hotel", "travel agency", "photography", "interior design", "construction",
    "plumber", "electrician", "cleaning service", "landscaping", "auto repair",
    "florist", "bakery", "clothing store", "jewelry store", "pet shop",
    "consulting", "coaching", "startup", "e-commerce", "local business"
]

NEEDS_KEYWORDS = {
    "no_website": ["no website", "website needed", "web presence"],
    "poor_social": ["social media", "instagram", "facebook", "marketing"],
    "chatbot_needed": ["customer service", "inquiries", "booking", "appointments"],
    "seo_needed": ["google ranking", "search visibility", "online presence"],
    "branding_needed": ["brand", "logo", "identity"],
    "content_needed": ["content", "blog", "articles", "video"],
}


async def search_google_places(
    query: str,
    location: str,
    max_results: int = 20
) -> List[Dict[str, Any]]:
    """Search for businesses using Google Places API (New)."""
    if not settings.GOOGLE_PLACES_API_KEY:
        return _mock_leads(query, location)

    leads = []

    async with httpx.AsyncClient(timeout=30) as client:
        # Use the new Places API (Text Search)
        resp = await client.post(
            "https://places.googleapis.com/v1/places:searchText",
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": settings.GOOGLE_PLACES_API_KEY,
                "X-Goog-FieldMask": (
                    "places.displayName,places.formattedAddress,"
                    "places.nationalPhoneNumber,places.websiteUri,"
                    "places.types,places.rating,places.id"
                ),
            },
            json={
                "textQuery": f"{query} in {location}",
                "maxResultCount": min(max_results, 20),
            },
        )

        if resp.status_code != 200:
            # Fall back to demo data if API fails
            return _mock_leads(query, location)

        data = resp.json()
        for place in data.get("places", []):
            website = place.get("websiteUri", "")
            leads.append({
                "business_name": place.get("displayName", {}).get("text", ""),
                "website": website,
                "phone": place.get("nationalPhoneNumber", ""),
                "address": place.get("formattedAddress", ""),
                "industry": ", ".join(place.get("types", [])[:3]),
                "description": "",
                "has_website": bool(website),
                "rating": place.get("rating", 0),
                "source": "google_places",
                "email": "",
            })

    return leads[:max_results]


def _mock_leads(query: str, location: str) -> List[Dict[str, Any]]:
    """Return sample leads for demo/testing when no API key is set."""
    samples = [
        {
            "business_name": f"Golden Spoon Restaurant",
            "website": "",
            "phone": "+1-555-0101",
            "address": f"123 Main St, {location}",
            "industry": "restaurant, food",
            "description": "Local family restaurant with no online presence",
            "has_website": False,
            "rating": 4.2,
            "source": "demo",
            "email": "",
        },
        {
            "business_name": f"Bright Smiles Dental Clinic",
            "website": "http://brightsmiles.example.com",
            "phone": "+1-555-0102",
            "address": f"456 Oak Ave, {location}",
            "industry": "dental, healthcare",
            "description": "Dental clinic with outdated website, no social media",
            "has_website": True,
            "rating": 4.5,
            "source": "demo",
            "email": "info@brightsmiles.example.com",
        },
        {
            "business_name": f"TrendSetters Hair Salon",
            "website": "",
            "phone": "+1-555-0103",
            "address": f"789 Elm St, {location}",
            "industry": "salon, beauty",
            "description": "Popular salon with no website or social media management",
            "has_website": False,
            "rating": 4.7,
            "source": "demo",
            "email": "",
        },
        {
            "business_name": f"Peak Performance Gym",
            "website": "http://peakgym.example.com",
            "phone": "+1-555-0104",
            "address": f"321 Fitness Blvd, {location}",
            "industry": "gym, fitness, sports",
            "description": "Local gym with basic website, needs content and social strategy",
            "has_website": True,
            "rating": 4.3,
            "source": "demo",
            "email": "hello@peakgym.example.com",
        },
        {
            "business_name": f"Sunrise Real Estate",
            "website": "http://sunriserealty.example.com",
            "phone": "+1-555-0105",
            "address": f"555 Property Lane, {location}",
            "industry": "real estate",
            "description": "Real estate agency needing lead gen automation and SEO",
            "has_website": True,
            "rating": 4.0,
            "source": "demo",
            "email": "contact@sunriserealty.example.com",
        },
        {
            "business_name": f"Pixel Perfect Photography",
            "website": "",
            "phone": "+1-555-0106",
            "address": f"888 Creative St, {location}",
            "industry": "photography, creative",
            "description": "Wedding photographer with no digital presence",
            "has_website": False,
            "rating": 4.9,
            "source": "demo",
            "email": "",
        },
        {
            "business_name": f"TechStart Solutions",
            "website": "http://techstart.example.com",
            "phone": "+1-555-0107",
            "address": f"999 Innovation Ave, {location}",
            "industry": "technology, startup",
            "description": "Early stage startup needing brand strategy and AI chatbot",
            "has_website": True,
            "rating": 3.8,
            "source": "demo",
            "email": "hi@techstart.example.com",
        },
        {
            "business_name": f"Luxe Interior Design",
            "website": "http://luxeinteriors.example.com",
            "phone": "+1-555-0108",
            "address": f"77 Design Plaza, {location}",
            "industry": "interior design, home",
            "description": "Interior design studio needing video portfolio and social content",
            "has_website": True,
            "rating": 4.6,
            "source": "demo",
            "email": "studio@luxeinteriors.example.com",
        },
    ]
    return samples


def analyze_needs(lead_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze a lead's business data to identify service needs and score them."""
    needs = []
    suggested_services = []
    score = 50.0  # Base score

    has_website = lead_data.get("has_website", False)
    industry = (lead_data.get("industry") or "").lower()
    description = (lead_data.get("description") or "").lower()
    rating = lead_data.get("rating", 0) or 0
    has_social = lead_data.get("has_social_media", False)

    # --- Website ---
    if not has_website:
        needs.append("No website found — custom website development would establish their online presence")
        suggested_services.append("web_design")
        score += 20
    else:
        needs.append("Has a website — SEO and content strategy could improve their Google visibility")
        suggested_services.append("seo_content")
        score += 10

    # --- AI Chatbot ---
    if any(k in industry for k in ["dental", "medical", "clinic", "hospital", "spa", "salon",
                                    "gym", "fitness", "real estate", "hotel", "law", "consulting",
                                    "accounting", "beauty", "wellness", "physiotherapy"]):
        needs.append("Appointment or enquiry-driven business — AI chatbot could handle initial contact 24/7")
        suggested_services.append("ai_chatbot")
        score += 15

    # --- AI Automation ---
    if any(k in industry for k in ["real estate", "insurance", "consulting", "accounting", "law",
                                    "recruitment", "agency", "logistics", "manufacturing", "retail"]):
        needs.append("Process-heavy sector — AI automation could reduce manual admin workload")
        suggested_services.append("ai_automation")
        score += 10

    # --- Lead Generation ---
    if any(k in industry for k in ["consulting", "coaching", "b2b", "agency", "insurance",
                                    "real estate", "recruitment", "software", "it", "technology"]):
        needs.append("Client acquisition-dependent business — lead generation automation could maintain pipeline")
        suggested_services.append("lead_generation")
        score += 10

    # --- Social Media ---
    if any(k in industry for k in ["restaurant", "cafe", "salon", "spa", "gym", "retail",
                                    "bakery", "cafe", "florist", "photography", "hotel",
                                    "fashion", "clothing", "beauty", "food"]):
        needs.append("Consumer-facing business — social media management could build brand awareness")
        suggested_services.append("social_media")
        score += 10

    # --- Brand Strategy ---
    if any(k in industry for k in ["startup", "consulting", "photography", "design",
                                    "interior", "architecture", "creative", "coaching"]):
        needs.append("Creative or positioning-sensitive sector — brand strategy could sharpen identity")
        suggested_services.append("brand_strategy")
        score += 8

    # --- Video / Graphic ---
    if any(k in industry for k in ["restaurant", "gym", "salon", "real estate", "interior",
                                    "travel", "hotel", "photography", "fashion", "event"]):
        needs.append("Visual industry — video and graphic content could strengthen online presence")
        suggested_services.append("video_editing")
        score += 5

    # Always worth noting graphic design
    suggested_services.append("graphic_design")

    # Rating influence
    if rating >= 4.5:
        score += 10
    elif rating < 3.5 and rating > 0:
        score -= 10

    # Deduplicate services, preserve order
    seen = set()
    deduped = []
    for s in suggested_services:
        if s not in seen:
            seen.add(s)
            deduped.append(s)

    return {
        "needs": needs,
        "suggested_services": deduped,
        "score": min(round(score, 1), 100.0),
    }
