"""
services/sheets_service.py
Logs each lead submission to a Google Sheet (bonus feature).
Requires GOOGLE_SHEETS_ID and GOOGLE_SERVICE_ACCOUNT_JSON to be configured.
"""
import json
import logging
from datetime import datetime, timezone

import gspread
from google.oauth2.service_account import Credentials

from app.config import get_settings
from app.models import LeadRecord

logger = logging.getLogger(__name__)
settings = get_settings()

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

SHEET_HEADERS = [
    "Name", "Email", "Company", "Industry", "Size",
    "Website", "Submitted At", "Report Status", "PDF Path",
]


def log_lead(record: LeadRecord) -> bool:
    """
    Append a lead record to the configured Google Sheet.
    Returns False silently if Sheets is not configured.
    """
    if not settings.google_sheets_id or not settings.google_service_account_json:
        logger.debug("Google Sheets not configured, skipping log")
        return False

    try:
        creds_dict = json.loads(settings.google_service_account_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
        client = gspread.authorize(creds)
        sheet = client.open_by_key(settings.google_sheets_id).sheet1

        if sheet.row_count == 0 or not sheet.row_values(1):
            sheet.append_row(SHEET_HEADERS)

        sheet.append_row([
            record.full_name,
            record.email,
            record.company_name,
            record.industry,
            record.company_size,
            record.website,
            record.submitted_at,
            record.report_status,
            record.pdf_path,
        ])

        logger.info("Lead logged to Google Sheets: %s", record.company_name)
        return True

    except Exception as e:
        logger.warning("Google Sheets logging failed: %s", e)
        return False
