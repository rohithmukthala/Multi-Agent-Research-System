import asyncio
import logging
import uuid
from typing import Optional

import httpx

from agents.research_graph import ResearchState, _job_queue, research_graph

logger = logging.getLogger(__name__)


class JobStore:
    """Holds one asyncio.Queue per in-flight research job."""

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue] = {}

    def create(self, job_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._queues[job_id] = q
        return q

    def get(self, job_id: str) -> Optional[asyncio.Queue]:
        return self._queues.get(job_id)

    def remove(self, job_id: str) -> None:
        self._queues.pop(job_id, None)


job_store = JobStore()


def create_job(query: str) -> str:
    """Create a queue slot and return the new job_id."""
    job_id = str(uuid.uuid4())
    job_store.create(job_id)
    logger.info("Created research job %s", job_id)
    return job_id


async def _fire_callback(callback_url: str, payload: dict) -> None:
    """POST the completed result back to an n8n (or any) webhook URL."""
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(callback_url, json=payload)
            resp.raise_for_status()
            logger.info("Callback delivered to %s (status %s)", callback_url, resp.status_code)
    except Exception as exc:
        logger.error("Callback to %s failed: %s", callback_url, exc)


async def run_research_job(
    job_id: str,
    query: str,
    callback_url: Optional[str] = None,
) -> None:
    """Run the full LangGraph pipeline, pushing SSE events into the job queue.

    If callback_url is provided (n8n webhook), POST the final result there when done.
    """
    queue = job_store.get(job_id)
    if queue is None:
        logger.error("Queue for job %s not found — aborting", job_id)
        return

    token = _job_queue.set(queue)
    try:
        await queue.put({
            "step": "start",
            "status": "running",
            "message": "Research pipeline started…",
        })

        initial_state: ResearchState = {
            "query": query,
            "sub_topics": [],
            "research_data": {},
            "final_report": "",
        }

        final_state = await research_graph.ainvoke(initial_state)

        completion_event = {
            "step": "complete",
            "status": "complete",
            "message": "Research complete",
            "report": final_state["final_report"],
        }
        await queue.put(completion_event)
        logger.info("Job %s finished successfully", job_id)

        # Notify n8n (or any caller) via webhook callback
        if callback_url:
            await _fire_callback(callback_url, {
                "job_id": job_id,
                "query": query,
                "status": "complete",
                "sub_topics": final_state["sub_topics"],
                "report": final_state["final_report"],
            })

    except Exception as exc:
        logger.exception("Job %s failed: %s", job_id, exc)
        error_event = {"step": "error", "status": "error", "message": f"Research failed: {exc}"}
        await queue.put(error_event)
        if callback_url:
            await _fire_callback(callback_url, {
                "job_id": job_id,
                "query": query,
                "status": "error",
                "error": str(exc),
            })
    finally:
        _job_queue.reset(token)
        await queue.put(None)
        job_store.remove(job_id)
