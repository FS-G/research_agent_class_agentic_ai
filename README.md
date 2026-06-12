# Solar Investment Advisor — Multi-Agent System

A LangGraph multi-agent system that answers questions like:

> "Should a textile factory in Karachi invest PKR 50 million in solar energy in 2026?"

Four specialized agents collaborate with shared state, conditional routing, and a
reflection loop. Everything the agents do (reasoning, handoffs, actions, results)
is streamed live to the frontend.

## Architecture

```
User Query
    │
 Research ──(Qdrant RAG + Tavily)──▶ Analyst ──(NPV/IRR/risks)──▶ Critic
    ▲                                                               │
    └──────────── GapRequest (score < 0.75, loop ≤ 2) ◀────────────┤
                                                                    │ (score ≥ 0.75)
                                                                    ▼
                                                                 Reporter ──▶ Report
```

| Agent | Tools | Output |
|-------|-------|--------|
| Research | Qdrant RAG, Tavily web search | `ResearchResult` (assumptions, sources) |
| Analyst | none (pure reasoning + math) | `AnalysisResult` (NPV, IRR, payback, CO₂, risks) |
| Critic | none | evidence score + `GapRequest` or approval |
| Reporter | Postgres persistence | Markdown report streamed to UI |

## Tech Stack

FastAPI · LangGraph · Gemini 2.5 Pro · Gemini embedding-001 · Qdrant Cloud ·
Tavily · Postgres (Docker) · HTML/CSS/JS frontend.

## Project Layout

```
backend/
  config/        Settings
  schemas/       Pydantic models + SolarState graph state
  embeddings/    Gemini embedder
  llm/           Gemini 2.5 Pro client
  ingestion/     loader, chunker, indexer
  retrieval/     Qdrant retriever (RAG)
  websearch/     Tavily searcher
  agents/        research, analyst, critic, reporter
  graph/         LangGraph builder + router
  persistence/   Postgres report store
  api/           FastAPI server + SSE event stream
  data/          sample knowledge-base documents
  ingest.py      one-shot indexing pipeline
frontend/        streamed real-time UI
docker-compose.yml
```

Each backend folder is one task; each module holds one class with a single public
method (helpers are private `__`), per the project rules.

## Running (two separate processes)

The backend and frontend run independently, **each from inside its own folder**:

- **Backend** (FastAPI, port 8000) — see [`backend/README.md`](backend/README.md)
- **Frontend** (static UI, port 5500) — see [`frontend/README.md`](frontend/README.md)

Quick start:

```bash
# 1. Database (from the project root)
docker compose up -d

# 2. Backend (from the backend/ folder)
cd backend
python -m venv .venv && .venv\Scripts\Activate.ps1   # Windows
pip install -r requirements.txt
copy .env.example .env                                # fill in API keys
python ingest.py                                      # build Qdrant index
uvicorn api.main:app --reload --port 8000

# 3. Frontend (from the frontend/ folder, in a second terminal)
cd frontend
python -m http.server 5500
```

Then open http://localhost:5500 and click **Analyze**. The frontend talks to the
backend at `window.API_BASE` (set in `frontend/index.html`); CORS is enabled on
the backend.

## RAG Configuration

- Collection: `solar_knowledge`
- Vector size: `768` (Gemini embedding-001)
- Distance: Cosine
- Chunking: ~512 tokens with ~64-token overlap

## Notes

- The reflection loop is capped at `MAX_LOOP_DEPTH` (default 2): the Critic
  increments `loop_depth` on each re-entry and force-approves at the cap.
- Reports are persisted to the `reports` table in Postgres.
