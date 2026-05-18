"""
enrichment/enricher.py
Combines scraped website data with Gemini-generated insights to produce
a fully-populated EnrichedCompanyData object ready for PDF rendering.
"""
import json
import logging
from datetime import datetime, timezone

from google import genai
from google.genai import types

from app.config import get_settings
from app.enrichment.scraper import ScrapedData, scrape_company
from app.models import EnrichedCompanyData, LeadSubmission

logger = logging.getLogger(__name__)
settings = get_settings()

SYSTEM_INSTRUCTION = """You are a senior business analyst preparing a business audit report for a prospect.
Write like an experienced consultant who has studied the company. Use precise, direct language.
Do not use phrases like 'it is clear that', 'it is worth noting', or 'in conclusion'.
Do not start sentences with 'Additionally' or 'Furthermore'.
Base insights on the actual data provided. Where data is missing, draw on industry knowledge and say so briefly.
Return ONLY valid JSON — no preamble, no markdown fences."""

USER_PROMPT_TEMPLATE = """Prepare a business audit for the following prospect.

LEAD INFORMATION
Name:              {full_name}
Email:             {email}
Company:           {company_name}
Website:           {website}
Industry:          {industry}
Size:              {company_size}
Primary Challenge: {primary_challenge}

WEBSITE DATA
Tagline:           {tagline}
Description:       {description}
Technologies:      {technologies}
Social Presence:   {socials}
Founded:           {founded_year}
Location:          {location}
Content excerpt:
{website_content}

Return a JSON object with exactly these keys:

{{
  "executive_summary": "<Three paragraphs. First: who they are and what they do. Second: the core operational or growth challenge they face. Third: why process automation is a practical fit for them at this stage.>",

  "company_overview": "<Two paragraphs covering the company's business model, the market they serve, and their apparent positioning based on available data.>",

  "industry_context": "<Two paragraphs on the current state of the {industry} sector — what is changing, what pressures companies face, and where manual processes tend to create the biggest drag.>",

  "digital_presence_analysis": "<Two paragraphs assessing their website, visible tech stack, and overall digital maturity. Be specific about what you observed, and where there are gaps.>",

  "pain_points": [
    "<Pain point 1 — drawn from their stated challenge and industry context>",
    "<Pain point 2>",
    "<Pain point 3>",
    "<Pain point 4>",
    "<Pain point 5>"
  ],

  "recommendations": [
    {{
      "title": "<Short title>",
      "detail": "<Two to three sentences — specific and actionable, tied to their actual situation>",
      "impact": "High",
      "effort": "Low",
      "timeframe": "<e.g. 2-4 weeks>"
    }},
    {{
      "title": "<Title>",
      "detail": "<detail>",
      "impact": "High",
      "effort": "Medium",
      "timeframe": "<timeframe>"
    }},
    {{
      "title": "<Title>",
      "detail": "<detail>",
      "impact": "Medium",
      "effort": "Low",
      "timeframe": "<timeframe>"
    }},
    {{
      "title": "<Title>",
      "detail": "<detail>",
      "impact": "High",
      "effort": "High",
      "timeframe": "<timeframe>"
    }},
    {{
      "title": "<Title>",
      "detail": "<detail>",
      "impact": "Medium",
      "effort": "Medium",
      "timeframe": "<timeframe>"
    }}
  ],

  "quick_wins": [
    "<Something achievable within one week that would have immediate visible impact>",
    "<Quick win 2>",
    "<Quick win 3>"
  ],

  "next_steps": "<One paragraph. Reference the company by name and their primary challenge. Invite them to book a discovery call with SimplifIQ to scope out a concrete implementation plan.>"
}}"""


def _call_gemini(prompt: str) -> dict:
    """
    Send the prompt to Gemini 2.5 Flash and parse the JSON response.
    response_mime_type forces structured JSON output from the model.
    """
    client = genai.Client(api_key=settings.gemini_api_key)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.4,
            max_output_tokens=8192,
            response_mime_type="application/json",
        ),
    )

    raw = response.text.strip()

    # Strip markdown fences if the model adds them despite the mime type setting
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    return json.loads(raw)


def enrich_lead(lead: LeadSubmission) -> EnrichedCompanyData:
    """
    Run the full enrichment pipeline for a single lead:
      1. Scrape the company website
      2. Build a structured prompt from all available data
      3. Call Gemini and parse the response
      4. Return a populated EnrichedCompanyData object
    """
    logger.info("Starting enrichment for %s (%s)", lead.company_name, lead.company_website)

    scraped: ScrapedData = scrape_company(lead.company_website or "")

    prompt = USER_PROMPT_TEMPLATE.format(
        full_name=lead.full_name,
        email=lead.email,
        company_name=lead.company_name,
        website=lead.company_website or "Not provided",
        industry=lead.industry.value,
        company_size=lead.company_size.value,
        primary_challenge=lead.primary_challenge or "Not specified",
        tagline=scraped.tagline or "Not available",
        description=scraped.description or "Not available",
        technologies=", ".join(scraped.technologies) if scraped.technologies else "None detected",
        socials=str(scraped.social_links) if scraped.social_links else "None detected",
        founded_year=scraped.founded_year or "Unknown",
        location=scraped.location or "Unknown",
        website_content=scraped.combined_text[:3000] if scraped.combined_text else "No content scraped",
    )

    logger.info("Calling Gemini for %s", lead.company_name)
    ai_data = _call_gemini(prompt)

    enriched = EnrichedCompanyData(
        lead=lead,
        tagline=scraped.tagline,
        description=scraped.description,
        technologies_mentioned=scraped.technologies,
        social_links=scraped.social_links,
        founded_year=scraped.founded_year,
        location=scraped.location,
        scrape_success=scraped.success,

        executive_summary=ai_data.get("executive_summary", ""),
        company_overview=ai_data.get("company_overview", ""),
        industry_context=ai_data.get("industry_context", ""),
        digital_presence_analysis=ai_data.get("digital_presence_analysis", ""),
        pain_points=ai_data.get("pain_points", []),
        recommendations=ai_data.get("recommendations", []),
        quick_wins=ai_data.get("quick_wins", []),
        next_steps=ai_data.get("next_steps", ""),

        report_generated_at=datetime.now(timezone.utc).strftime("%B %d, %Y"),
    )

    logger.info("Enrichment complete for %s", lead.company_name)
    return enriched
