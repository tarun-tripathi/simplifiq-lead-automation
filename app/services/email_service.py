"""
services/email_service.py
Sends the generated PDF report to the prospect via Gmail SMTP.
Retries up to 3 times with exponential backoff.
"""
import logging
import smtplib
import time
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

MAX_RETRIES = 3
RETRY_DELAY = 5


def _build_email(to_email: str, company_name: str, first_name: str, pdf_path: str) -> MIMEMultipart:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Your Business Intelligence Report — {company_name}"
    msg["From"] = f"{settings.email_from_name} <{settings.smtp_user}>"
    msg["To"] = to_email

    html_body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: Georgia, 'Times New Roman', serif; background: #f5f5f5; margin: 0; padding: 0; }}
    .wrapper {{ max-width: 620px; margin: 40px auto; background: #ffffff; border-radius: 4px; overflow: hidden; }}
    .header {{ background: #1a1a2e; padding: 40px 48px; }}
    .header h1 {{ color: #ffffff; font-size: 22px; margin: 0; font-weight: 600; letter-spacing: 0.5px; }}
    .header p {{ color: #9b9ec0; font-size: 14px; margin: 8px 0 0; }}
    .body {{ padding: 40px 48px; color: #333333; line-height: 1.7; font-size: 15px; }}
    .body p {{ margin: 0 0 18px; }}
    .cta {{ margin: 32px 0; text-align: center; }}
    .cta a {{
      background: #4f46e5; color: #ffffff; padding: 14px 32px;
      border-radius: 4px; text-decoration: none; font-size: 15px;
      font-family: -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    .footer {{ border-top: 1px solid #eeeeee; padding: 24px 48px; color: #888888; font-size: 13px; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="header">
      <h1>SimplifIQ</h1>
      <p>Business Intelligence Report</p>
    </div>
    <div class="body">
      <p>Hi {first_name},</p>
      <p>Thank you for your interest in SimplifIQ. Attached is your personalised business audit for <strong>{company_name}</strong>.</p>
      <p>The report covers your current operational landscape, relevant industry pressures, and a set of recommendations we think would make a meaningful difference based on what we found. We have also flagged a few things your team could act on right away.</p>
      <p>If any of this resonates, the next step would be a short discovery call where we can look at your specific workflows and put together a more detailed plan. No obligation — just a focused conversation.</p>
      <div class="cta">
        <a href="https://simplifiq.io/call">Book a Discovery Call</a>
      </div>
      <p>Looking forward to talking,<br><strong>The SimplifIQ Team</strong></p>
    </div>
    <div class="footer">
      SimplifIQ &mdash; AI-powered automation for growing businesses<br>
      career@simplifiq.io
    </div>
  </div>
</body>
</html>"""

    msg.attach(MIMEText(html_body, "html"))

    with open(pdf_path, "rb") as f:
        pdf_attachment = MIMEApplication(f.read(), _subtype="pdf")
        pdf_attachment.add_header(
            "Content-Disposition",
            "attachment",
            filename=Path(pdf_path).name,
        )
        msg.attach(pdf_attachment)

    return msg


def send_report(to_email: str, company_name: str, first_name: str, pdf_path: str) -> bool:
    """
    Send the report PDF to the prospect. Returns True if successful.
    """
    msg = _build_email(to_email, company_name, first_name, pdf_path)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
                server.sendmail(settings.smtp_user, to_email, msg.as_string())
            logger.info("Email sent to %s for %s", to_email, company_name)
            return True
        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP authentication failed — check SMTP_USER and SMTP_PASSWORD in .env")
            return False
        except Exception as e:
            logger.warning("Email attempt %d/%d failed: %s", attempt, MAX_RETRIES, e)
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY * attempt)

    logger.error("All email attempts failed for %s", to_email)
    return False
