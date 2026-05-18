"""
pipeline.py
Orchestrates the full lead automation pipeline:
  1. Enrich lead (web scrape + Gemini AI)
  2. Generate PDF report
  3. Send email with PDF attachment
  4. Log to Google Sheets (optional)
  5. Archive PDF to Google Drive (optional)
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.enrichment.enricher import enrich_lead
from app.models import LeadRecord, LeadSubmission
from app.services.drive_service import archive_pdf
from app.services.email_service import send_report
from app.services.pdf_generator import generate_pdf
from app.services.sheets_service import log_lead

logger = logging.getLogger(__name__)


def run_lead_pipeline(lead: LeadSubmission) -> None:
    """
    Run the complete pipeline for a submitted lead.
    Each stage is wrapped independently — a failure in one stage does not
    stop the others from executing.
    """
    logger.info("Pipeline started for %s <%s>", lead.company_name, lead.email)
    submitted_at = datetime.now(timezone.utc).isoformat()
    pdf_path = ""
    status = "failed"

    # Stage 1: Enrich
    try:
        enriched = enrich_lead(lead)
        logger.info("Stage 1 complete — enrichment done")
    except Exception as e:
        logger.exception("Stage 1 failed (enrichment): %s", e)
        _log_failure(lead, submitted_at)
        return

    # Stage 2: Generate PDF
    try:
        pdf_path = generate_pdf(enriched)
        logger.info("Stage 2 complete — PDF at %s", pdf_path)
    except Exception as e:
        logger.exception("Stage 2 failed (PDF generation): %s", e)
        _log_failure(lead, submitted_at)
        return

    # Stage 3: Send email
    try:
        first_name = lead.full_name.split()[0]
        email_sent = send_report(lead.email, lead.company_name, first_name, pdf_path)
        if email_sent:
            status = "sent"
            logger.info("Stage 3 complete — email delivered to %s", lead.email)
        else:
            status = "email_failed"
            logger.warning("Stage 3 — email delivery failed for %s", lead.email)
    except Exception as e:
        logger.exception("Stage 3 failed (email): %s", e)
        status = "email_failed"

    # Stage 4: Google Sheets logging (optional)
    try:
        log_lead(LeadRecord(
            full_name=lead.full_name,
            email=lead.email,
            company_name=lead.company_name,
            industry=lead.industry.value,
            company_size=lead.company_size.value,
            website=lead.company_website or "",
            submitted_at=submitted_at,
            report_status=status,
            pdf_path=pdf_path,
        ))
    except Exception as e:
        logger.warning("Stage 4 skipped (Sheets): %s", e)

    # Stage 5: Google Drive archive (optional)
    try:
        if pdf_path:
            archive_pdf(pdf_path)
    except Exception as e:
        logger.warning("Stage 5 skipped (Drive): %s", e)

    logger.info("Pipeline complete for %s — status: %s", lead.company_name, status)


def _log_failure(lead: LeadSubmission, submitted_at: str) -> None:
    try:
        log_lead(LeadRecord(
            full_name=lead.full_name,
            email=lead.email,
            company_name=lead.company_name,
            industry=lead.industry.value,
            company_size=lead.company_size.value,
            website=lead.company_website or "",
            submitted_at=submitted_at,
            report_status="failed",
            pdf_path="",
        ))
    except Exception:
        pass
