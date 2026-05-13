# Multi-Agent Research System

> **An autonomous AI research engine** — type a topic, watch three specialized AI agents plan, search the web, and write a professional report in real-time.


---

## Highlights

- **Autonomous multi-agent pipeline** — a Planner, Researcher, and Writer agent collaborate using LangGraph to produce structured research reports without human intervention
- **Real-time streaming UI** — every agent step streams live to the browser via Server-Sent Events (SSE), so you watch the AI think, search, and write as it happens
- **Dual-trigger architecture** — trigger research from the browser UI *or* from automated n8n workflows (Slack, email, schedulers, CRMs — anything)
- **Production-grade backend** — FastAPI + async Python, structured JSON logging, dependency injection, and background task isolation per job
- **LLM-agnostic** — runs on OpenAI (GPT-4o-mini) or Anthropic (Claude Sonnet), falls back gracefully if no key is set
- **Fully tested** — pytest async test suite covering every agent node, fallback paths, and the end-to-end pipeline

---

## Demo

| Research Form | Live Agent Timeline | Final Report |
|---|---|---|
| Type any research topic | Watch planner → researcher → writer | Structured markdown report |

**End-to-end flow (browser):**
```
User types query → FastAPI queues job → LangGraph pipeline runs →
SSE streams updates → Report renders in UI
```

**End-to-end flow (n8n automation):**
```
n8n webhook fires → FastAPI runs pipeline →
Callback POSTs report → n8n sends email/Slack
```

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Tech Stack](#tech-stack)
5. [Getting Started](#getting-started)
6. [Usage Examples](#usage-examples)
7. [Project Structure](#project-structure)
8. [Running Tests](#running-tests)
9. [Skills Demonstrated](#skills-demonstrated)

---

## Overview

Most AI tools give you a single LLM response. This system uses **three coordinated AI agents** running as a directed graph (LangGraph) to produce research that is deeper, more structured, and more reliable.

When you submit a topic like *"Future of quantum computing"*, the **Planner agent** breaks it into 3 focused sub-topics, the **Researcher agent** searches the web in parallel for each one using Tavily, and the **Writer agent** synthesizes everything into a professional markdown report with executive summary, sections, key findings, and conclusion.

The system is designed for two audiences: **end users** who want a clean browser UI with live progress feedback, and **automation engineers** who want to trigger research from any tool (n8n, Zapier, custom scripts) and receive results via webhook callbacks.

---

## Features

- **Planner Agent** — uses an LLM to decompose any query into 3 focused research sub-topics
- **Researcher Agent** — runs parallel Tavily web searches for each sub-topic; falls back to mock data if no key is set
- **Writer Agent** — synthesizes all research data into a structured markdown report via LLM
- **Live SSE Streaming** — real-time progress events pushed from server to browser (no polling)
- **n8n Webhook Integration** — trigger research via HTTP, receive the completed report via callback
- **Job Queue Isolation** — each research job gets its own `asyncio.Queue` via Python ContextVar, keeping concurrent jobs fully isolated
- **Graceful Fallbacks** — every LLM call has a fallback so the pipeline never crashes even without API keys
- **Structured JSON Logging** — every service logs in JSON format for easy ingestion by log aggregators
- **CORS-ready** — configurable origin policy for safe cross-domain frontend/backend separation
- **Docker support** — `Dockerfile` + `docker-compose.yml` for containerized deployment

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        BROWSER UI                           │
│   Next.js (App Router) + Tailwind + shadcn/ui               │
│   ResearchForm → AgentTimeline → ReportViewer               │
└────────────────────┬────────────────────────────────────────┘
                     │  POST /api/research
                     │  GET  /api/research/stream  (SSE)
┌────────────────────▼────────────────────────────────────────┐
│                     FASTAPI BACKEND                         │
│                                                             │
│  ┌─────────────┐   ┌──────────────────────────────────┐    │
│  │  /api/      │   │       LangGraph Pipeline          │    │
│  │  research   │──▶│                                   │    │
│  │  (routes)   │   │  [Planner] ──▶ [Researcher] ──▶  │    │
│  └─────────────┘   │              [Writer]             │    │
│                    └──────────────────────────────────┘    │
│  ┌─────────────┐            │  ContextVar Queue            │
│  │  /api/      │            │  (SSE events)                │
│  │  webhooks   │   ┌────────▼─────────┐                   │
│  │  (n8n)      │   │   JobStore       │                   │
│  └─────────────┘   │  asyncio.Queue   │                   │
│         │          └──────────────────┘                   │
│         │  callback_url POST                              │
└─────────┼───────────────────────────────────────────────────┘
          │
┌─────────▼───────────────────────────────────────────────────┐
│                        n8n (Docker)                         │
│                                                             │
│  Webhook Trigger ──▶ Trigger FastAPI ──▶ Respond to Caller │
│                                                             │
│  Research Complete Callback ──▶ Success? ──▶ Email / Slack │
└─────────────────────────────────────────────────────────────┘
```

**Key design decisions:**

- **ContextVar for queue injection** — LangGraph nodes need to push SSE events but the state schema must stay clean. A Python `ContextVar` injects the per-job queue into nodes without polluting the `TypedDict` state, making the graph reusable across both SSE and n8n flows.
- **BackgroundTasks** — FastAPI's `BackgroundTasks` runs the LangGraph pipeline asynchronously so the HTTP response returns immediately, enabling the SSE stream to receive updates in real-time.
- **Dual-trigger, single pipeline** — the same `run_research_job()` function serves both the browser (SSE) and n8n (webhook callback) flows. The optional `callback_url` parameter is the only difference.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 14 (App Router), TypeScript, Tailwind CSS, shadcn/ui |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, Uvicorn |
| **AI Agents** | LangGraph (StateGraph), LangChain |
| **LLMs** | OpenAI GPT-4o-mini / Anthropic Claude Sonnet (configurable) |
| **Web Search** | Tavily Search API |
| **Streaming** | Server-Sent Events via `sse-starlette` |
| **Automation** | n8n (self-hosted, Docker) |
| **Testing** | pytest, pytest-asyncio |
| **Containerisation** | Docker, Docker Compose |
| **HTTP Client** | httpx (async) |

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- API keys: [OpenAI](https://platform.openai.com) and [Tavily](https://tavily.com) (free tier available)

### 1. Clone the repo

```bash
git clone https://github.com/your-username/multi-agent-research-system.git
cd multi-agent-research-system
```

### 2. Backend setup

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:
```env
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...
FRONTEND_ORIGIN=http://localhost:3000
N8N_WEBHOOK_SECRET=your-secret-here
```

Start the API:
```bash
uvicorn main:app --reload --port 8000
```

Health check: `http://localhost:8000/health` → `{"status": "ok"}`

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open: `http://localhost:3000`

### 4. n8n integration (optional)

Import the workflow:
1. Open n8n at `http://localhost:5678`
2. **Workflows** → **Import from file** → select `n8n/research_workflow.json`
3. **Activate** the workflow (toggle top-right)

Trigger research via n8n:
```bash
curl -X POST http://localhost:5678/webhook/trigger-research \
  -H "Content-Type: application/json" \
  -d '{"query": "Future of quantum computing"}'
```

### 5. Docker (backend only)

```bash
docker-compose up --build
```

---

## Usage Examples

### Browser UI

1. Open `http://localhost:3000`
2. Type any research topic (e.g. *"Impact of AI on healthcare"*)
3. Click **Research** and watch the three agents run live
4. Download the finished markdown report

### REST API

**Start a research job:**
```bash
curl -X POST http://localhost:8000/api/research \
  -H "Content-Type: application/json" \
  -d '{"query": "Climate change solutions"}'
# → {"job_id": "abc-123", "message": "Research started"}
```

**Stream live updates (SSE):**
```bash
curl -N "http://localhost:8000/api/research/stream?job_id=abc-123"
# → event: update
# → data: {"step": "planner", "status": "complete", "message": "Identified 3 sub-topics", ...}
# → event: update
# → data: {"step": "researcher", "status": "found", "message": "Data collected for: ...", ...}
# → event: done
```

### n8n Webhook (automation)

```bash
# Trigger from any system — get job_id immediately, receive full report via callback
curl -X POST http://localhost:5678/webhook/trigger-research \
  -H "Content-Type: application/json" \
  -d '{"query": "Renewable energy trends 2025"}'
# → {"job_id": "xyz-456", "status": "started", "message": "Research pipeline queued..."}
# n8n then emails/Slacks the report when done
```

---

## Project Structure

```
multi-agent-research-system/
├── backend/
│   ├── agents/
│   │   └── research_graph.py      # LangGraph pipeline: Planner, Researcher, Writer
│   ├── api/
│   │   └── routes/
│   │       ├── research.py        # POST /api/research + GET /api/research/stream
│   │       └── webhooks.py        # POST /api/webhooks/research (n8n trigger)
│   ├── services/
│   │   └── research_service.py    # JobStore, run_research_job, callback
│   ├── tests/
│   │   └── test_research.py       # pytest async test suite
│   ├── main.py                    # FastAPI app, CORS, router mounts
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── page.tsx               # Landing page
│   │   └── research/page.tsx      # Main research UI (SSE orchestrator)
│   ├── components/
│   │   ├── ResearchForm.tsx        # Search input
│   │   ├── AgentTimeline.tsx       # 3-step live progress stepper
│   │   ├── ReportViewer.tsx        # Markdown report with download
│   │   └── SkeletonLoader.tsx      # Loading state
│   └── lib/
│       └── api.ts                  # startResearch() + createResearchStream()
├── n8n/
│   └── research_workflow.json      # Importable n8n workflow (8 nodes)
├── docker-compose.yml
└── README.md
```

---

## Running Tests

```bash
cd backend
pytest tests/ -v
```

Test coverage includes:
- Planner node — LLM success path + fallback sub-topics
- Researcher node — Tavily success path + mock fallback
- Writer node — LLM success path + fallback report
- Full end-to-end pipeline with mock LLM and search
- SSE event queue isolation per job

---

## Skills Demonstrated

This project was built from scratch and showcases the following engineering competencies:

| Skill | How it's demonstrated |
|---|---|
| **AI / LLM Engineering** | LangGraph multi-agent state machine; prompt engineering for structured JSON output; LLM-agnostic design (OpenAI + Anthropic) |
| **Agentic Systems Design** | Three-agent DAG (Planner → Researcher → Writer) with typed state, fallback handling, and tool use (Tavily) |
| **Backend Engineering** | Production FastAPI with async background tasks, dependency injection, Pydantic v2 validation, structured logging |
| **Real-time Systems** | Server-Sent Events streaming with per-job asyncio.Queue isolation via Python ContextVar |
| **API Design** | RESTful endpoints + SSE stream + webhook pattern; clean separation of concerns across routes, services, and agents |
| **Frontend Engineering** | Next.js 14 App Router, TypeScript, Tailwind CSS, real-time SSE client, loading/error/empty states |
| **Workflow Automation** | n8n integration with webhook trigger + async callback pattern; handles email and Slack notifications |
| **DevOps** | Docker + Docker Compose for containerised deployment; environment-based config via `.env` |
| **Testing** | Async pytest suite with mocking, fallback coverage, and end-to-end pipeline tests |
| **System Design** | Dual-trigger architecture (browser + n8n) from a single pipeline; graceful degradation without API keys |

---

## Why This Project Matters

The hardest part of building AI agents isn't prompting — it's **the infrastructure around them**: streaming live state to a UI, isolating concurrent jobs, connecting to external automation tools, and making the system reliable when an LLM call fails.

This project solves all of that. It's not a Jupyter notebook demo. It's a full-stack, production-shaped system that a team could deploy, extend, and trust.

---

