"""
models.py
Pydantic models used throughout the pipeline.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, EmailStr, HttpUrl


class IndustryType(str, Enum):
    technology = "Technology"
    healthcare = "Healthcare"
    finance = "Finance & Banking"
    retail = "Retail & E-commerce"
    manufacturing = "Manufacturing"
    education = "Education"
    real_estate = "Real Estate"
    logistics = "Logistics & Supply Chain"
    hospitality = "Hospitality & Tourism"
    marketing = "Marketing & Advertising"
    legal = "Legal & Compliance"
    construction = "Construction"
    other = "Other"


class CompanySizeType(str, Enum):
    solo = "1 (Solo founder)"
    small = "2-10"
    medium = "11-50"
    large = "51-200"
    enterprise = "200+"


class LeadSubmission(BaseModel):
    full_name: str
    email: EmailStr
    company_name: str
    company_website: Optional[str] = None
    industry: IndustryType
    company_size: CompanySizeType
    phone: Optional[str] = None
    primary_challenge: Optional[str] = None


class EnrichedCompanyData(BaseModel):
    lead: LeadSubmission

    # Scraped from website
    tagline: Optional[str] = None
    description: Optional[str] = None
    technologies_mentioned: list[str] = []
    social_links: dict[str, str] = {}
    founded_year: Optional[str] = None
    location: Optional[str] = None
    scrape_success: bool = False

    # AI-generated report content
    executive_summary: str = ""
    company_overview: str = ""
    industry_context: str = ""
    digital_presence_analysis: str = ""
    pain_points: list[str] = []
    recommendations: list[dict[str, Any]] = []
    quick_wins: list[str] = []
    next_steps: str = ""

    report_generated_at: str = ""


class LeadRecord(BaseModel):
    """Row written to Google Sheets."""
    full_name: str
    email: str
    company_name: str
    industry: str
    company_size: str
    website: str
    submitted_at: str
    report_status: str
    pdf_path: str = ""
