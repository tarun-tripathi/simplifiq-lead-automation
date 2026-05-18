"""
services/drive_service.py
Archives the generated PDF to Google Drive (bonus feature).
Requires GOOGLE_DRIVE_FOLDER_ID and GOOGLE_SERVICE_ACCOUNT_JSON to be configured.
"""
import json
import logging
from pathlib import Path

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def archive_pdf(pdf_path: str) -> str | None:
    """
    Upload a PDF to the configured Google Drive folder.
    Returns the file ID if successful, None otherwise.
    """
    if not settings.google_drive_folder_id or not settings.google_service_account_json:
        logger.debug("Google Drive not configured, skipping archive")
        return None

    try:
        creds_dict = json.loads(settings.google_service_account_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
        service = build("drive", "v3", credentials=creds)

        file_name = Path(pdf_path).name
        file_metadata = {
            "name": file_name,
            "parents": [settings.google_drive_folder_id],
        }
        media = MediaFileUpload(pdf_path, mimetype="application/pdf")
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id",
        ).execute()

        file_id = file.get("id")
        logger.info("PDF archived to Drive: %s (id=%s)", file_name, file_id)
        return file_id

    except Exception as e:
        logger.warning("Google Drive archive failed: %s", e)
        return None
