import asyncio
import json
import logging
import os
import re
from contextvars import ContextVar
from typing import TypedDict

from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

logger = logging.getLogger(__name__)

# Injected per-job so each node can push live SSE events without touching state
_job_queue: ContextVar[asyncio.Queue | None] = ContextVar("job_queue", default=None)


class ResearchState(TypedDict):
    query: str
    sub_topics: list[str]
    research_data: dict[str, str]
    final_report: str


# ── helpers ──────────────────────────────────────────────────────────────────

async def _push(event: dict) -> None:
    queue = _job_queue.get()
    if queue is not None:
        await queue.put(event)


def _get_llm():
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-4o-mini", api_key=openai_key)
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if anthropic_key:
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model="claude-sonnet-4-6", api_key=anthropic_key, max_tokens=2048)
    raise EnvironmentError("Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env")


def _mock_search(query: str) -> str:
    return (
        f"### Mock Research: {query}\n\n"
        f"**Key Finding 1:** Significant developments observed in *{query}* over the past year.\n\n"
        f"**Key Finding 2:** Experts predict continued growth and innovation in this area.\n\n"
        f"**Key Finding 3:** Multiple studies confirm the strategic importance of {query}.\n\n"
        f"**Statistics:** 73% of organisations report increased focus on {query}-related initiatives."
    )


def _tavily_search(query: str) -> str:
    tavily_key = os.getenv("TAVILY_API_KEY")
    if not tavily_key:
        return _mock_search(query)
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=tavily_key)
        resp = client.search(query=query, max_results=3)
        parts = [
            f"**{r.get('title', '')}**\n{r.get('content', '')}"
            for r in resp.get("results", [])
        ]
        return "\n\n".join(parts) if parts else _mock_search(query)
    except Exception as exc:
        logger.warning("Tavily search failed (%s) — using mock", exc)
        return _mock_search(query)


# ── nodes ─────────────────────────────────────────────────────────────────────

async def planner_node(state: ResearchState) -> dict:
    logger.info("Planner: decomposing query '%s'", state["query"])
    await _push({"step": "planner", "status": "running", "message": "Breaking query into research sub-topics…"})

    try:
        llm = _get_llm()
        prompt = (
            "Break the following research query into exactly 3 specific, distinct sub-topics.\n\n"
            f"Query: {state['query']}\n\n"
            'Return ONLY a JSON array of 3 strings. Example: ["topic A", "topic B", "topic C"]'
        )
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        raw = response.content.strip()
        match = re.search(r"\[.*?\]", raw, re.DOTALL)
        sub_topics: list[str] = json.loads(match.group() if match else raw)
        if not isinstance(sub_topics, list) or len(sub_topics) != 3:
            raise ValueError("Expected exactly 3 sub-topics")
    except Exception as exc:
        logger.warning("Planner LLM failed (%s) — using fallback sub-topics", exc)
        q = state["query"]
        sub_topics = [f"{q} — Overview", f"{q} — Current Trends", f"{q} — Future Outlook"]

    await _push({
        "step": "planner",
        "status": "complete",
        "message": f"Identified {len(sub_topics)} research sub-topics",
        "data": {"sub_topics": sub_topics},
    })
    return {"sub_topics": sub_topics}


async def researcher_node(state: ResearchState) -> dict:
    logger.info("Researcher: gathering data for %d sub-topics", len(state["sub_topics"]))
    research_data: dict[str, str] = {}

    for i, topic in enumerate(state["sub_topics"]):
        await _push({
            "step": "researcher",
            "status": "searching",
            "message": f"Searching: {topic}",
            "data": {"topic": topic, "index": i, "total": len(state["sub_topics"])},
        })
        # Run blocking search in a thread so the event loop stays responsive
        results = await asyncio.to_thread(_tavily_search, topic)
        research_data[topic] = results
        await _push({
            "step": "researcher",
            "status": "found",
            "message": f"Data collected for: {topic}",
            "data": {"topic": topic, "index": i},
        })

    return {"research_data": research_data}


async def writer_node(state: ResearchState) -> dict:
    logger.info("Writer: synthesizing final report")
    await _push({"step": "writer", "status": "running", "message": "Synthesizing research into a report…"})

    try:
        llm = _get_llm()
        sections = "\n\n".join(
            f"### Sub-Topic: {topic}\n{data}"
            for topic, data in state["research_data"].items()
        )
        prompt = (
            f"You are a professional research analyst. Write a comprehensive markdown report on: **{state['query']}**\n\n"
            f"Research data:\n{sections}\n\n"
            "Structure the report with:\n"
            "- ## Executive Summary\n"
            "- ## [Section per sub-topic]\n"
            "- ## Key Findings\n"
            "- ## Conclusion\n\n"
            "Use proper markdown: headings, bullet points, **bold** for emphasis, tables if helpful."
        )
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        final_report = response.content
    except Exception as exc:
        logger.warning("Writer LLM failed (%s) — using fallback report", exc)
        final_report = f"# Research Report: {state['query']}\n\n"
        for topic, data in state["research_data"].items():
            final_report += f"## {topic}\n\n{data}\n\n"

    await _push({
        "step": "writer",
        "status": "complete",
        "message": "Report ready",
        "data": {"word_count": len(final_report.split())},
    })
    return {"final_report": final_report}


# ── graph ─────────────────────────────────────────────────────────────────────

def build_research_graph():
    g = StateGraph(ResearchState)
    g.add_node("planner", planner_node)
    g.add_node("researcher", researcher_node)
    g.add_node("writer", writer_node)
    g.set_entry_point("planner")
    g.add_edge("planner", "researcher")
    g.add_edge("researcher", "writer")
    g.add_edge("writer", END)
    return g.compile()


research_graph = build_research_graph()
