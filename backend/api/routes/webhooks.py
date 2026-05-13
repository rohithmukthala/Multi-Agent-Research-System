"""
n8n ↔ FastAPI webhook integration.

Typical flow
------------
1. n8n HTTP Request node  POST /api/webhooks/research
   Body: { "query": "...", "callback_url": "http://n8n-host/webhook/abc123" }

2. FastAPI starts the LangGraph pipeline in the background and immediately
   returns { "job_id": "...", "status": "started" }.

3. When the pipeline finishes, FastAPI POSTs the result back to callback_url:
   {
     "job_id": "...",
     "query": "...",
     "status": "complete" | "error",
     "sub_topics": [...],
     "report": "markdown string"   // only on success
     "error": "message"            // only on failure
   }

4. n8n's Webhook node receives the result and drives downstream actions
   (send email, post to Slack, save to Notion, etc.)
"""

import logging
import os

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException
from pydantic import BaseModel, Field, HttpUrl

from services.research_service import create_job, run_research_job

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])

# Optional shared secret — set N8N_WEBHOOK_SECRET in .env to require it
_WEBHOOK_SECRET = os.getenv("N8N_WEBHOOK_SECRET", "")


def _verify_secret(x_webhook_secret: str | None) -> None:
    if _WEBHOOK_SECRET and x_webhook_secret != _WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")


class N8nResearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500, description="Research topic")
    callback_url: HttpUrl = Field(..., description="n8n webhook URL to POST the result to")
    metadata: dict | None = Field(None, description="Arbitrary metadata echoed back in the callback")


class N8nResearchResponse(BaseModel):
    job_id: str
    status: str
    message: str


@router.post("/research", response_model=N8nResearchResponse)
async def n8n_trigger_research(
    body: N8nResearchRequest,
    background_tasks: BackgroundTasks,
    x_webhook_secret: str | None = Header(None),
):
    """
    Endpoint for n8n to trigger a research job.

    n8n config:
    - Method: POST
    - URL: http://localhost:8000/api/webhooks/research
    - Body (JSON): { "query": "...", "callback_url": "..." }
    - Header (optional): X-Webhook-Secret: <your_secret>
    """
    _verify_secret(x_webhook_secret)

    job_id = create_job(body.query)
    background_tasks.add_task(
        run_research_job,
        job_id,
        body.query,
        str(body.callback_url),
    )
    logger.info("n8n triggered research job %s — callback: %s", job_id, body.callback_url)
    return N8nResearchResponse(
        job_id=job_id,
        status="started",
        message="Research pipeline queued. Result will be POSTed to callback_url.",
    )


@router.get("/health")
async def webhook_health():
    """Quick sanity check for n8n HTTP Request node."""
    return {"status": "ok", "secret_required": bool(_WEBHOOK_SECRET)}
