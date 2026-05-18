"""
main.py
FastAPI application — serves the lead intake form and handles submissions.
"""
import logging

from fastapi import BackgroundTasks, FastAPI
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates

from app.models import LeadSubmission
from app.pipeline import run_lead_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(title="SimplifIQ Lead Automation", version="1.0.0")
templates = Jinja2Templates(directory="app/templates")


@app.get("/")
async def form_page(request: Request):
    return templates.TemplateResponse(request, "form.html")


@app.post("/submit")
async def submit_lead(lead: LeadSubmission, background_tasks: BackgroundTasks):
    background_tasks.add_task(run_lead_pipeline, lead)
    return JSONResponse({
        "status": "success",
        "message": (
            f"Thank you, {lead.full_name.split()[0]}. Your report is being prepared "
            f"and will be sent to {lead.email} within a few minutes."
        ),
    })


@app.get("/health")
async def health():
    return {"status": "ok"}
