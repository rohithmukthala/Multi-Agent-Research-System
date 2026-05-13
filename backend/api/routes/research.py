import asyncio
import json
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.requests import Request
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from services.research_service import create_job, job_store, run_research_job

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/research", tags=["research"])


class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)


class ResearchResponse(BaseModel):
    job_id: str
    message: str


@router.post("", response_model=ResearchResponse)
async def start_research(body: ResearchRequest, background_tasks: BackgroundTasks):
    job_id = create_job(body.query)
    background_tasks.add_task(run_research_job, job_id, body.query)
    logger.info("Queued research job %s for: %s", job_id, body.query)
    return ResearchResponse(job_id=job_id, message="Research started")


@router.get("/stream")
async def stream_research(job_id: str, request: Request):
    queue = job_store.get(job_id)
    if queue is None:
        raise HTTPException(status_code=404, detail="Job not found or already completed")

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    logger.info("Client disconnected from job %s", job_id)
                    break

                try:
                    event = await asyncio.wait_for(queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    # Keep-alive ping so the connection stays open
                    yield {"event": "ping", "data": ""}
                    continue

                if event is None:
                    yield {"event": "done", "data": json.dumps({"step": "done"})}
                    break

                yield {"event": "update", "data": json.dumps(event)}

        except asyncio.CancelledError:
            logger.info("SSE stream cancelled for job %s", job_id)

    return EventSourceResponse(event_generator())
