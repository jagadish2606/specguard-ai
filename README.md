# SpecGuard AI

**An AI Design Review Board that finds expensive software mistakes before development begins.**

Built for the **Microsoft Agents League Hackathon — Reasoning Agents track**.

SpecGuard AI is a multi-agent reasoning system that reviews software requirements and
specification documents *before a single line of code is written*. Four specialized
agents — Requirement, Security, Scalability, and Judge — independently analyze a
specification, ground their reasoning in curated knowledge via **Microsoft Foundry IQ**,
and synthesize their findings into a confidence-scored, fully-explained risk report
powered by **Microsoft Foundry / Azure OpenAI**.

---

## Table of contents

1. [What it does](#what-it-does)
2. [Architecture](#architecture)
3. [Multi-agent design](#multi-agent-design)
4. [Reasoning contract](#reasoning-contract)
5. [Project structure](#project-structure)
6. [Getting started (local development)](#getting-started-local-development)
7. [Running with Docker](#running-with-docker)
8. [API reference](#api-reference)
9. [Microsoft Foundry & Foundry IQ integration](#microsoft-foundry--foundry-iq-integration)
10. [Azure deployment](#azure-deployment)
11. [Environment variables](#environment-variables)

---

## What it does

Upload a requirements/specification document (PDF, DOCX, or TXT) and SpecGuard AI's
Design Review Board will:

- **Detect contradictory requirements** — statements that cannot both be true.
- **Identify missing requirements** — critical categories the spec is silent on
  (error handling, audit logging, data retention, accessibility, etc.).
- **Flag ambiguous requirements** — language vague enough that two engineers would
  build two different systems from it.
- **Surface security risks** — authentication, authorization, sensitive-data handling,
  and OWASP Top 10-grounded best-practice gaps.
- **Surface scalability & availability risks** — traffic-assumption mismatches,
  database bottlenecks, single points of failure, and availability concerns.
- **Produce a confidence-scored, explainable reasoning report** — an executive summary,
  an overall risk score (0–100), and a confidence score, with every finding traced
  through *evidence → reasoning → impact → recommendation*.

---

## Architecture

```
┌──────────────┐      ┌────────────────────┐      ┌──────────────────────────────┐
│   Frontend   │─────▶│      Backend        │─────▶│   AI Layer                    │
│ React + Vite │ REST │  FastAPI + Python   │      │  Azure OpenAI (Foundry)       │
│ Tailwind+TS  │◀─────│  SQLAlchemy + Postgres│◀───│  Foundry IQ (knowledge)       │
└──────────────┘      └────────────────────┘      └──────────────────────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │  Azure App       │
                     │  Service         │
                     │  (deployment)    │
                     └─────────────────┘
```

- **Frontend**: React 18 + Vite + TypeScript + TailwindCSS — a dark-mode, blue/purple
  gradient "enterprise AI" dashboard.
- **Backend**: FastAPI (Python 3.12) + SQLAlchemy 2.0 + PostgreSQL, organized by clean
  architecture layers (`api`, `agents`, `services`, `models`, `schemas`, `utils`).
- **AI layer**: Azure OpenAI via Microsoft Foundry-hosted deployments, grounded by
  Foundry IQ knowledge retrieval.
- **Deployment**: containerized for Azure App Service (Linux containers / Web App for
  Containers), with PostgreSQL on Azure Database for PostgreSQL Flexible Server.

---

## Multi-agent design

SpecGuard AI's "Design Review Board" is four agents that each perform multi-step,
grounded reasoning and return strictly-structured JSON.

### 1. Requirement Agent
Extracts requirements and detects **contradictions**, **missing requirements**, and
**ambiguities**.

```json
{
  "contradictions": [ /* reasoning blocks */ ],
  "missing_requirements": [ /* reasoning blocks */ ],
  "ambiguities": [ /* reasoning blocks */ ]
}
```

### 2. Security Agent
Performs **authentication**, **authorization**, **sensitive-data**, and
**security-best-practice** analysis, grounded in OWASP Top 10 and security design
principles.

```json
{
  "critical_security_risks": [ /* reasoning blocks */ ],
  "high_risks": [ /* reasoning blocks */ ],
  "recommendations": [ "..." ]
}
```

### 3. Scalability Agent
Analyzes **traffic assumptions**, **database bottlenecks**, **single points of
failure**, and **availability concerns**, grounded in scalability best practices and
architecture patterns.

```json
{
  "scalability_risks": [ /* reasoning blocks */ ],
  "availability_risks": [ /* reasoning blocks */ ],
  "recommendations": [ "..." ]
}
```

### 4. Judge Agent
Aggregates the three specialists' outputs, assigns confidence-weighted severity,
computes an overall risk score, and writes the executive summary — the board's
final verdict.

```json
{
  "overall_risk_score": 0,
  "confidence_score": 0.0,
  "critical_findings": [ /* reasoning blocks */ ],
  "high_findings": [ /* reasoning blocks */ ],
  "summary": "..."
}
```

The pipeline runs the three specialists **concurrently**, each independently grounding
itself via Foundry IQ before reasoning, and the Judge synthesizes their outputs as a
final step — a genuine multi-step, multi-agent reasoning chain
(see [`backend/app/agents/orchestrator.py`](backend/app/agents/orchestrator.py)).

---

## Reasoning contract

Every finding produced anywhere in the system — by any agent — is a **reasoning
block** with five explainable fields, so a reviewer always sees *why* a finding
matters, not just *that* it exists:

| Field | Meaning |
|---|---|
| `finding` | A short, specific statement of the issue |
| `evidence` | The exact spec text (quoted) — or what's missing |
| `reasoning` | The chain of logic connecting evidence to risk |
| `impact` | The concrete consequence if left unaddressed |
| `recommendation` | A specific, actionable fix |
| `confidence` | The agent's confidence in this finding (0.0–1.0) |

**Example** (the canonical case this system is designed to catch):

> **Requirement:** "System should support 100,000 users."
> **Architecture:** "Single PostgreSQL instance."
>
> **Reasoning:** Expected write throughput exceeds the likely capacity of a single
> relational instance, especially under concurrent writes.
> **Impact:** Performance degradation and possible downtime under peak load.
> **Recommendation:** Introduce read replicas and partition write-heavy tables.

This contract is enforced end-to-end: the Pydantic schemas in
[`backend/app/schemas/agent_outputs.py`](backend/app/schemas/agent_outputs.py) define
it, the prompts in [`backend/app/agents/prompts.py`](backend/app/agents/prompts.py)
instruct the model to honor it, and the React `ReasoningCard` component
([`frontend/src/components/ReasoningCard.tsx`](frontend/src/components/ReasoningCard.tsx))
renders it.

---

## Project structure

```
specguard-ai/
├── frontend/                     # React + Vite + TypeScript + TailwindCSS
│   └── src/
│       ├── components/           # StatWidget, RiskScoreGauge, ReasoningCard, FindingsPanel, ...
│       ├── pages/Dashboard.tsx   # Main dashboard page
│       ├── lib/                  # api client, formatting helpers
│       └── types/api.ts          # TS types mirroring backend Pydantic schemas
│
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI routers (health, projects, documents, analyses)
│   │   ├── agents/               # 4 reasoning agents + orchestrator + prompt templates
│   │   ├── services/             # extraction, storage, Azure OpenAI, Foundry IQ
│   │   ├── models/               # SQLAlchemy ORM models (User, Project, Document, Analysis, Finding)
│   │   ├── schemas/              # Pydantic request/response + structured-output contracts
│   │   ├── utils/                # shared exceptions
│   │   ├── config.py             # environment-driven settings
│   │   ├── database.py           # SQLAlchemy engine/session
│   │   └── main.py               # FastAPI app entrypoint
│   ├── alembic/                  # database migrations
│   └── requirements.txt
│
├── docs/                         # additional documentation (Azure deployment, architecture notes)
├── docker-compose.yml            # local dev stack: postgres + backend + frontend
└── README.md
```

---

## Getting started (local development)

### Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL 16 (or use Docker — see below)

### 1. Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env: set DATABASE_URL and (optionally) Azure OpenAI / Foundry IQ credentials.
# SpecGuard runs in a fully-functional offline/demo mode without AI credentials —
# agents fall back to deterministic, clearly-labeled stub reasoning so the full
# pipeline (upload → analyze → persisted findings → dashboard) works end-to-end.

alembic upgrade head        # create the schema
uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000` (interactive docs at `/docs`).

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env       # optional — defaults to the dev proxy at /api
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` to `http://localhost:8000` in dev
(see `vite.config.ts`), so no CORS configuration is needed locally.

### 3. Try it out

1. Create a project from the project switcher in the top-right corner.
2. Drag a requirements document (PDF/DOCX/TXT) onto the upload panel.
3. Watch the Design Review Board run — Requirement, Security, and Scalability agents
   reason concurrently, then the Judge synthesizes a verdict.
4. Explore the risk score, confidence score, critical/high findings, and the full
   reasoning report — every finding expands into its evidence, reasoning, impact,
   and recommendation.

---

## Running with Docker

The included `docker-compose.yml` runs the full stack — PostgreSQL, the FastAPI
backend (with migrations applied automatically on startup), and the frontend served
via nginx (which proxies `/api` to the backend container).

```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your Azure OpenAI / Foundry IQ credentials (optional — see above).

docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000 (docs at `/docs`)
- PostgreSQL: localhost:5432 (`specguard` / `specguard`)

---

## API reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness check + AI-dependency configuration status |
| `GET` | `/projects` | List projects in the workspace |
| `POST` | `/projects` | Create a project |
| `POST` | `/upload-document?project_id=...` | Upload a spec (PDF/DOCX/TXT); extracts text |
| `POST` | `/analyze` | Run the 4-agent pipeline on a document (`{"document_id": "..."}`) |
| `GET` | `/analysis/{id}` | Fetch a full analysis, including findings & raw agent outputs |
| `GET` | `/analyses?project_id=...` | List analysis history for a project |

All responses are validated Pydantic schemas (see `backend/app/schemas/`); interactive
documentation is available at `/docs` (Swagger UI) and `/redoc`.

---

## Microsoft Foundry & Foundry IQ integration

### Microsoft Foundry (Azure OpenAI)
[`backend/app/services/azure_openai_service.py`](backend/app/services/azure_openai_service.py)
wraps the Azure OpenAI-compatible chat-completions API that Microsoft Foundry exposes.
Every agent calls it with **JSON-mode structured output**, validated against the
Pydantic contracts in `app/schemas/agent_outputs.py`. Retries use exponential backoff
via `tenacity`.

### Foundry IQ (grounded knowledge retrieval)
[`backend/app/services/foundry_iq_service.py`](backend/app/services/foundry_iq_service.py)
implements the **knowledge-retrieval layer**: before any agent reasons about a
specification, it queries Foundry IQ for grounding passages from four curated
knowledge sources:

- OWASP Top 10
- Software Architecture Patterns
- Scalability Best Practices
- Security Design Principles

Retrieved passages are formatted into a citation-friendly grounding block and injected
into the agent's prompt — so findings are anchored in established practice, not just
the model's parametric memory. This is genuine **retrieval-augmented, multi-step
reasoning**: retrieve → reason → synthesize → score.

> **Offline/demo mode:** if `FOUNDRY_IQ_ENDPOINT`/`FOUNDRY_IQ_API_KEY` or
> `AZURE_OPENAI_*` are not configured, the system degrades gracefully — Foundry IQ
> falls back to a curated local knowledge base covering the same four sources, and
> agents fall back to deterministic, clearly-labeled stub reasoning. This keeps the
> full upload → analyze → dashboard flow demoable without live cloud credentials.

### Prompt templates
All prompts live in one auditable module:
[`backend/app/agents/prompts.py`](backend/app/agents/prompts.py). Each agent's system
prompt defines its role, its specialization areas, the shared "reasoning block"
contract (finding/evidence/reasoning/impact/recommendation/confidence), and the exact
JSON shape it must return.

---

## Azure deployment

See [`docs/azure-deployment.md`](docs/azure-deployment.md) for full step-by-step
instructions (resource group, Azure Database for PostgreSQL, Azure OpenAI / Foundry
resource + deployment, Foundry IQ knowledge source setup, and deploying both
containers to Azure App Service for Containers).

---

## Environment variables

See [`backend/.env.example`](backend/.env.example) and
[`frontend/.env.example`](frontend/.env.example) for the full list with descriptions.
Key variables:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `AZURE_OPENAI_ENDPOINT` / `AZURE_OPENAI_API_KEY` | Microsoft Foundry / Azure OpenAI credentials |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Name of the deployed chat model (e.g. `gpt-4o`) |
| `FOUNDRY_IQ_ENDPOINT` / `FOUNDRY_IQ_API_KEY` | Foundry IQ knowledge-retrieval credentials |
| `FOUNDRY_IQ_INDEX_NAME` | Name of the configured Foundry IQ knowledge index |
| `CORS_ORIGINS` | Comma-separated list of allowed frontend origins |
| `VITE_API_BASE_URL` | (frontend) Base URL of the deployed backend API |

---

*SpecGuard AI — because the most expensive bug is the one you ship a design for.*
