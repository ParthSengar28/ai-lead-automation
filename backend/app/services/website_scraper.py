"""
Website scraper — extracts contact emails and social links from business websites.

HOW IT WORKS:
1. Fetches the business homepage (and /contact page if found)
2. Parses HTML with BeautifulSoup
3. Extracts email addresses via regex from mailto: links and plain text
4. Checks for social media presence (Instagram, Facebook, LinkedIn)
5. Scores website quality (has contact info, mobile-friendly meta tags, etc.)

LEGAL NOTE:
- Only fetches publicly visible pages (same as a person visiting in a browser)
- Respects robots.txt is NOT implemented here — for production use add robotparser
- Do not scrape pages that require login or authentication
- Only use contact info for legitimate outreach, comply with CAN-SPAM / GDPR
"""
import re
import httpx
from bs4 import BeautifulSoup
from typing import Optional
from urllib.parse import urljoin, urlparse


# Regex for email addresses — captures standard formats
EMAIL_REGEX = re.compile(
    r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b'
)

# Emails to skip — generic/spam traps
SKIP_EMAILS = {
    'noreply', 'no-reply', 'donotreply', 'webmaster', 'postmaster',
    'mailer-daemon', 'example.com', 'test@', 'admin@', 'abuse@',
    'privacy@', 'legal@', 'press@', 'copyright@',
}

SOCIAL_PATTERNS = {
    'instagram': r'instagram\.com/([A-Za-z0-9_.]+)',
    'facebook': r'facebook\.com/([A-Za-z0-9_.]+)',
    'linkedin': r'linkedin\.com/(?:company|in)/([A-Za-z0-9_.-]+)',
    'twitter': r'(?:twitter|x)\.com/([A-Za-z0-9_]+)',
    'youtube': r'youtube\.com/(?:c/|channel/|@)([A-Za-z0-9_.-]+)',
}

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/124.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
}


async def scrape_website(url: str) -> dict:
    """
    Scrape a business website for contact info.
    Returns dict with emails, social links, and quality score.
    """
    if not url:
        return _empty_result()

    # Normalize URL
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    result = {
        'emails': [],
        'social': {},
        'has_contact_page': False,
        'has_phone_on_site': False,
        'website_quality_score': 0.0,
        'pages_scraped': [],
        'error': None,
    }

    try:
        async with httpx.AsyncClient(
            timeout=12,
            headers=HEADERS,
            follow_redirects=True,
            verify=False,  # Some small business sites have cert issues
        ) as client:
            # 1. Scrape homepage
            home_html = await _fetch_page(client, url)
            if not home_html:
                result['error'] = 'Could not fetch homepage'
                return result

            result['pages_scraped'].append(url)
            emails, socials = _extract_from_html(home_html, url)
            result['emails'].extend(emails)
            result['social'].update(socials)

            # 2. Try /contact page
            contact_urls = _find_contact_links(home_html, url)
            for contact_url in contact_urls[:2]:  # Max 2 contact pages
                contact_html = await _fetch_page(client, contact_url)
                if contact_html:
                    result['pages_scraped'].append(contact_url)
                    more_emails, more_socials = _extract_from_html(contact_html, contact_url)
                    result['emails'].extend(more_emails)
                    result['social'].update(more_socials)
                    result['has_contact_page'] = True

            # 3. Deduplicate and filter emails
            result['emails'] = _filter_emails(result['emails'])

            # 4. Score website quality
            result['website_quality_score'] = _score_website(home_html, result)

    except httpx.TimeoutException:
        result['error'] = 'Timeout — website too slow to respond'
    except httpx.ConnectError:
        result['error'] = 'Could not connect to website'
    except Exception as e:
        result['error'] = f'Scrape error: {str(e)[:100]}'

    return result


async def _fetch_page(client: httpx.AsyncClient, url: str) -> Optional[str]:
    """Fetch a single page, return HTML string or None."""
    try:
        resp = await client.get(url, timeout=10)
        if resp.status_code == 200 and 'text/html' in resp.headers.get('content-type', ''):
            return resp.text
    except Exception:
        pass
    return None


def _extract_from_html(html: str, base_url: str) -> tuple[list, dict]:
    """Extract emails and social links from HTML."""
    soup = BeautifulSoup(html, 'html.parser')
    emails = []
    socials = {}

    # Extract from mailto: links (most reliable)
    for tag in soup.find_all('a', href=True):
        href = tag['href']
        if href.startswith('mailto:'):
            email = href.replace('mailto:', '').split('?')[0].strip().lower()
            if _is_valid_email(email):
                emails.append(email)

    # Extract from raw text (catches obfuscated emails too)
    text = soup.get_text(separator=' ')
    # Also check the raw HTML for emails in JS/data attributes
    raw_text = html + text
    found = EMAIL_REGEX.findall(raw_text)
    for email in found:
        email = email.lower().strip('.')
        if _is_valid_email(email):
            emails.append(email)

    # Extract social links
    page_text = html
    for platform, pattern in SOCIAL_PATTERNS.items():
        match = re.search(pattern, page_text, re.IGNORECASE)
        if match:
            handle = match.group(1).rstrip('/')
            # Skip generic handles like "sharer" or "share"
            if handle.lower() not in ('sharer', 'share', 'dialog', 'plugins'):
                socials[platform] = handle

    return emails, socials


def _find_contact_links(html: str, base_url: str) -> list:
    """Find URLs that look like contact pages."""
    soup = BeautifulSoup(html, 'html.parser')
    contact_urls = []
    contact_keywords = ['contact', 'about', 'reach-us', 'reach us', 'get-in-touch', 'connect']

    for tag in soup.find_all('a', href=True):
        href = tag['href'].lower()
        text = tag.get_text(strip=True).lower()
        if any(k in href or k in text for k in contact_keywords):
            full_url = urljoin(base_url, tag['href'])
            # Only follow links on the same domain
            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                if full_url not in contact_urls:
                    contact_urls.append(full_url)

    return contact_urls


def _filter_emails(emails: list) -> list:
    """Remove duplicates and junk emails, keep best candidates first."""
    seen = set()
    filtered = []
    for email in emails:
        email = email.lower().strip()
        if email in seen:
            continue
        seen.add(email)
        # Skip obvious junk
        if any(skip in email for skip in SKIP_EMAILS):
            continue
        # Skip image files incorrectly matched
        if email.endswith(('.png', '.jpg', '.gif', '.svg', '.css', '.js')):
            continue
        # Must have valid TLD
        parts = email.split('@')
        if len(parts) != 2 or '.' not in parts[1]:
            continue
        filtered.append(email)

    # Prioritize: info@, hello@, contact@ over generic ones
    priority = ['info@', 'hello@', 'contact@', 'enquiries@', 'enquiry@', 'sales@']
    filtered.sort(key=lambda e: (
        0 if any(e.startswith(p) for p in priority) else 1,
        len(e)
    ))
    return filtered[:5]  # Return top 5 best candidates


def _is_valid_email(email: str) -> bool:
    """Basic email validation."""
    if not email or '@' not in email or len(email) > 254:
        return False
    if not EMAIL_REGEX.match(email):
        return False
    domain = email.split('@')[1]
    # Must have at least one dot in domain
    if '.' not in domain:
        return False
    # Skip file extensions that look like emails
    if domain.endswith(('.png', '.jpg', '.gif', '.svg', '.css', '.js', '.php', '.html')):
        return False
    return True


def _score_website(html: str, result: dict) -> float:
    """
    Score website quality 0–100.
    Higher score = more professional = more likely to invest in services.
    Lower score = poor site = more likely to need our help.
    """
    score = 30.0  # Base
    soup = BeautifulSoup(html, 'html.parser')

    # Has email contact info
    if result['emails']:
        score += 20

    # Has social media presence
    score += min(len(result['social']) * 8, 24)

    # Has meta viewport (mobile-friendly)
    if soup.find('meta', attrs={'name': 'viewport'}):
        score += 5

    # Has meta description (basic SEO)
    if soup.find('meta', attrs={'name': 'description'}):
        score += 5

    # Page has reasonable amount of content
    text = soup.get_text()
    if len(text) > 500:
        score += 5
    if len(text) > 2000:
        score += 5

    # Has a contact page link
    if result['has_contact_page']:
        score += 10

    return min(score, 100.0)


def _empty_result() -> dict:
    return {
        'emails': [],
        'social': {},
        'has_contact_page': False,
        'has_phone_on_site': False,
        'website_quality_score': 0.0,
        'pages_scraped': [],
        'error': 'No URL provided',
    }
