"""
services/pdf_generator.py
Renders the Jinja2 report template and converts it to a PDF using WeasyPrint.
"""
import logging
import os
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(exist_ok=True)


def generate_pdf(data) -> str:
    """
    Render report.html with the enriched company data and convert to PDF.
    Returns the absolute path to the generated PDF file.
    """
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
    template = env.get_template("report.html")

    html_content = template.render(
        lead=data.lead,
        tagline=data.tagline,
        description=data.description,
        technologies_mentioned=data.technologies_mentioned,
        social_links=data.social_links,
        founded_year=data.founded_year,
        location=data.location,
        scrape_success=data.scrape_success,
        executive_summary=data.executive_summary,
        company_overview=data.company_overview,
        industry_context=data.industry_context,
        digital_presence_analysis=data.digital_presence_analysis,
        pain_points=data.pain_points,
        recommendations=data.recommendations,
        quick_wins=data.quick_wins,
        next_steps=data.next_steps,
        report_generated_at=data.report_generated_at,
    )

    safe_name = data.lead.company_name.replace(" ", "_").replace("/", "-")
    pdf_path = REPORTS_DIR / f"SimplifIQ_Report_{safe_name}.pdf"

    HTML(string=html_content, base_url=str(TEMPLATES_DIR)).write_pdf(str(pdf_path))

    logger.info("PDF generated: %s (%d bytes)", pdf_path, pdf_path.stat().st_size)
    return str(pdf_path.resolve())
