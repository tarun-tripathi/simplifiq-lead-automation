"""
enrichment/scraper.py
Scrapes a company website and extracts structured data for use in report generation.
Targets the homepage, /about, and /services pages.
Fails fast on unreachable domains to avoid blocking the pipeline.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
REQUEST_TIMEOUT = 8
MAX_CONTENT_LENGTH = 5_000


@dataclass
class ScrapedData:
    success: bool = False
    tagline: str | None = None
    description: str | None = None
    technologies: list[str] = field(default_factory=list)
    social_links: dict[str, str] = field(default_factory=dict)
    founded_year: str | None = None
    location: str | None = None
    combined_text: str = ""


TECH_KEYWORDS = [
    "React", "Angular", "Vue", "Next.js", "Node.js",
    "Django", "FastAPI", "Flask", "Laravel", "Rails",
    "AWS", "Azure", "GCP", "Kubernetes", "Docker",
    "Salesforce", "HubSpot", "SAP", "Oracle",
    "Python", "TypeScript", "Go", "Rust",
    "Shopify", "WordPress", "Webflow",
    "Stripe", "Twilio", "Zapier",
]

SOCIAL_PATTERNS = {
    "linkedin": r"linkedin\.com/company/[a-zA-Z0-9\-]+",
    "twitter": r"(?:twitter|x)\.com/[a-zA-Z0-9_]+",
    "instagram": r"instagram\.com/[a-zA-Z0-9_.]+",
    "facebook": r"facebook\.com/[a-zA-Z0-9_.]+",
    "youtube": r"youtube\.com/(?:c/|channel/|@)[a-zA-Z0-9_\-]+",
}


def _normalize_url(url: str) -> str:
    if not url:
        return ""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url.rstrip("/")


def _fetch(url: str) -> str | None:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.text
    except requests.exceptions.ConnectionError:
        logger.warning("Could not reach %s", url)
        return None
    except requests.exceptions.HTTPError as e:
        logger.debug("HTTP error for %s: %s", url, e)
        return None
    except Exception as e:
        logger.debug("Fetch failed for %s: %s", url, e)
        return None


def _extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "head"]):
        tag.decompose()
    return " ".join(soup.get_text(separator=" ").split())


def _extract_meta(soup: BeautifulSoup) -> tuple[str | None, str | None]:
    tagline = None
    description = None

    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        tagline = og_title["content"].strip()
    elif soup.title:
        tagline = soup.title.string.strip() if soup.title.string else None

    for attr in [("name", "description"), ("property", "og:description")]:
        tag = soup.find("meta", {attr[0]: attr[1]})
        if tag and tag.get("content"):
            description = tag["content"].strip()
            break

    return tagline, description


def _extract_socials(html: str) -> dict[str, str]:
    found = {}
    for platform, pattern in SOCIAL_PATTERNS.items():
        match = re.search(pattern, html, re.IGNORECASE)
        if match:
            found[platform] = "https://" + match.group(0)
    return found


def _extract_tech(text: str) -> list[str]:
    return [kw for kw in TECH_KEYWORDS if kw.lower() in text.lower()]


def _extract_year(text: str) -> str | None:
    match = re.search(r"\b(19[89]\d|20[012]\d)\b", text)
    return match.group(0) if match else None


def _extract_location(text: str) -> str | None:
    patterns = [
        r"(?:headquartered|located|based)\s+in\s+([A-Z][a-zA-Z\s,]{5,40})",
        r"([A-Z][a-zA-Z]+(?:,\s*[A-Z]{2})?)\s*\d{5}",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def scrape_company(url: str) -> ScrapedData:
    """
    Scrape a company website. Returns a ScrapedData object regardless of success.
    Tries homepage, /about, and /services subpages.
    """
    result = ScrapedData()
    url = _normalize_url(url)

    if not url:
        logger.info("No URL provided, skipping scrape")
        return result

    # Try homepage first
    html = _fetch(url)
    if not html:
        logger.warning("Homepage unreachable for %s", url)
        return result

    result.success = True
    soup = BeautifulSoup(html, "lxml")
    result.tagline, result.description = _extract_meta(soup)
    result.social_links = _extract_socials(html)

    texts = [_extract_text(html)]

    # Try additional subpages
    for path in ["/about", "/about-us", "/services", "/our-story"]:
        subpage_html = _fetch(urljoin(url, path))
        if subpage_html:
            texts.append(_extract_text(subpage_html))

    combined = " ".join(texts)
    result.combined_text = combined[:MAX_CONTENT_LENGTH]
    result.technologies = _extract_tech(combined)
    result.founded_year = _extract_year(combined)
    result.location = _extract_location(combined)

    logger.info(
        "Scraped %s — %d chars, %d technologies detected",
        url, len(combined), len(result.technologies)
    )
    return result
