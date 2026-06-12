# Backend — Solar Investment Advisor API

FastAPI + LangGraph multi-agent backend. **Run every command below from inside
this `backend/` folder.**

## Layout

Each folder is one task; each module holds one class with a single public method
(helpers are private `__`), per the project rules.

```
config/        Settings
schemas/       Pydantic models + SolarState graph state
embeddings/    Gemini embedder (google-genai)
llm/           Gemini 2.5 Pro client (google-genai)
ingestion/     loader, chunker, indexer
retrieval/     Qdrant retriever (RAG)
websearch/     Tavily searcher
agents/        research, analyst, critic, reporter
graph/         LangGraph builder + router
persistence/   Postgres report store
api/           FastAPI server + SSE event stream
data/          sample knowledge-base documents
ingest.py      one-shot indexing pipeline
```

## 1. Create a virtual environment (inside backend/)

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

## 2. Install dependencies

```bash
pip install -r requirements.txt
```

## 3. Configure environment

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

Fill in `GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `TAVILY_API_KEY`.
Settings are loaded from `backend/.env` (the folder you run from).

## 4. Start Postgres (Docker, compose file lives in the project root)

```bash
docker compose -f ../docker-compose.yml up -d
```

Postgres listens on **port 5433** (not 5432) to avoid clashing with a local
PostgreSQL install that may already be running on your machine.

## 5. Verify Qdrant Cloud credentials

```bash
python -m qdrant.check
```

If you see `403 Forbidden`, check:

- `QDRANT_URL` must end with `:6333` (e.g. `https://xxx.aws.cloud.qdrant.io:6333`)
- `QDRANT_API_KEY` must be the **full** key from **Cluster → API Keys → Create**
  (copy it exactly when shown — do not mix cluster ID and API key)
- Regenerate the API key if unsure

On Windows SSL errors, set `QDRANT_VERIFY_SSL=false` in `.env`.

## 6. Build the Qdrant index

Indexes everything in `data/` (drop your own NEPRA / tariff / cost PDFs there):

```bash
python ingest.py
```

## 7. Run the API

```bash
uvicorn api.main:app --reload --port 8000
```

- Health check: http://localhost:8000/api/health
- Streaming endpoint: `POST http://localhost:8000/api/analyze` with
  `{ "query": "..." }` returns a `text/event-stream`.

CORS is open (`*`) so the separately-served frontend can call it.

## RAG configuration

- Collection: `solar_knowledge`
- Vector size: `768` (Gemini `gemini-embedding-001`, `output_dimensionality=768`)
- Distance: Cosine
- Chunking: ~512 tokens with ~64-token overlap
