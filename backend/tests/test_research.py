import asyncio
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")

from agents.research_graph import (
    ResearchState,
    _mock_search,
    planner_node,
    researcher_node,
    writer_node,
    research_graph,
)


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def base_state() -> ResearchState:
    return {"query": "quantum computing applications", "sub_topics": [], "research_data": {}, "final_report": ""}


@pytest.fixture
def state_with_topics() -> ResearchState:
    return {
        "query": "quantum computing applications",
        "sub_topics": ["quantum cryptography", "quantum ML", "quantum hardware"],
        "research_data": {},
        "final_report": "",
    }


@pytest.fixture
def state_with_research() -> ResearchState:
    return {
        "query": "quantum computing applications",
        "sub_topics": ["quantum cryptography", "quantum ML", "quantum hardware"],
        "research_data": {
            "quantum cryptography": "Quantum computers threaten current encryption standards.",
            "quantum ML": "Quantum ML offers potential exponential speedups.",
            "quantum hardware": "Superconducting qubits are the leading hardware approach.",
        },
        "final_report": "",
    }


# ── planner ───────────────────────────────────────────────────────────────────

async def test_planner_returns_three_topics(base_state):
    mock_resp = MagicMock()
    mock_resp.content = '["topic A", "topic B", "topic C"]'
    with patch("agents.research_graph._get_llm") as mock_llm_fn:
        llm = AsyncMock()
        llm.ainvoke = AsyncMock(return_value=mock_resp)
        mock_llm_fn.return_value = llm
        result = await planner_node(base_state)
    assert result["sub_topics"] == ["topic A", "topic B", "topic C"]


async def test_planner_fallback_on_llm_error(base_state):
    with patch("agents.research_graph._get_llm", side_effect=EnvironmentError("no key")):
        result = await planner_node(base_state)
    assert len(result["sub_topics"]) == 3
    for topic in result["sub_topics"]:
        assert base_state["query"] in topic


async def test_planner_fallback_on_bad_json(base_state):
    mock_resp = MagicMock()
    mock_resp.content = "not json at all"
    with patch("agents.research_graph._get_llm") as mock_llm_fn:
        llm = AsyncMock()
        llm.ainvoke = AsyncMock(return_value=mock_resp)
        mock_llm_fn.return_value = llm
        result = await planner_node(base_state)
    assert len(result["sub_topics"]) == 3


# ── researcher ────────────────────────────────────────────────────────────────

async def test_researcher_populates_all_topics(state_with_topics):
    with patch("agents.research_graph._tavily_search", side_effect=_mock_search):
        result = await researcher_node(state_with_topics)
    assert set(result["research_data"].keys()) == set(state_with_topics["sub_topics"])
    for data in result["research_data"].values():
        assert len(data) > 10


async def test_researcher_handles_empty_topics():
    state: ResearchState = {"query": "x", "sub_topics": [], "research_data": {}, "final_report": ""}
    result = await researcher_node(state)
    assert result["research_data"] == {}


# ── writer ────────────────────────────────────────────────────────────────────

async def test_writer_uses_llm_output(state_with_research):
    mock_resp = MagicMock()
    mock_resp.content = "# Report\n\nFull synthesized report content."
    with patch("agents.research_graph._get_llm") as mock_llm_fn:
        llm = AsyncMock()
        llm.ainvoke = AsyncMock(return_value=mock_resp)
        mock_llm_fn.return_value = llm
        result = await writer_node(state_with_research)
    assert "# Report" in result["final_report"]


async def test_writer_fallback_includes_all_topics(state_with_research):
    with patch("agents.research_graph._get_llm", side_effect=EnvironmentError("no key")):
        result = await writer_node(state_with_research)
    for topic in state_with_research["sub_topics"]:
        assert topic in result["final_report"]


# ── mock search ───────────────────────────────────────────────────────────────

def test_mock_search_contains_query():
    result = _mock_search("blockchain security")
    assert "blockchain security" in result
    assert len(result) > 50


# ── full pipeline ─────────────────────────────────────────────────────────────

async def test_full_pipeline_end_to_end():
    planner_resp = MagicMock()
    planner_resp.content = '["AI in healthcare", "AI in finance", "AI in education"]'
    writer_resp = MagicMock()
    writer_resp.content = "# AI Research Report\n\nComprehensive analysis."

    with patch("agents.research_graph._get_llm") as mock_llm_fn, \
         patch("agents.research_graph._tavily_search", side_effect=_mock_search):
        llm = AsyncMock()
        llm.ainvoke = AsyncMock(side_effect=[planner_resp, writer_resp])
        mock_llm_fn.return_value = llm

        initial: ResearchState = {"query": "Artificial Intelligence", "sub_topics": [], "research_data": {}, "final_report": ""}
        result = await research_graph.ainvoke(initial)

    assert result["query"] == "Artificial Intelligence"
    assert len(result["sub_topics"]) == 3
    assert len(result["research_data"]) == 3
    assert "# AI Research Report" in result["final_report"]
