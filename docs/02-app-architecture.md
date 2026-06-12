# How This App Works — Agentic Framework & Orchestration

A technical walkthrough of the **Solar Investment Advisor**, focusing on the
multi-agent design and the LangGraph orchestration. Pairs with
`01-agentic-ai-basics.md`.

---

## 1. The problem it solves

Given a real investment question:

> "Should a textile factory in Karachi invest PKR 50 million in solar energy in 2026?"

the system researches evidence, builds a financial model, critiques its own
confidence, optionally digs deeper, and produces a structured Markdown report —
**streaming every step live** to the browser.

---

## 2. The four agents

Each agent is a single class with one public method, `run(state)`, and lives in
its own module under `backend/agents/`.

| Agent | Tools | Reads from state | Writes to state | Hands off to |
|-------|-------|------------------|-----------------|--------------|
| **Research** | Qdrant RAG, Tavily | `query`, `gap_request` | `research_result` | `analyst` |
| **Analyst** | none (pure reasoning) | `research_result` | `analysis` | `critic` |
| **Critic** | none (pure reasoning) | `research_result`, `analysis`, `loop_depth` | `gap_request`, `loop_depth` | `research` *or* `reporter` |
| **Reporter** | Postgres (persist) | `research_result`, `analysis` | `report` | `END` |

Key design choice: **only the Research agent has tools.** Analyst and Critic are
pure reasoning, which keeps them deterministic and easy to test.

---

## 3. Shared state: `SolarState`

All nodes communicate through one typed dictionary that LangGraph threads
through the graph (`backend/schemas/models.py`):

```python
class SolarState(TypedDict, total=False):
    query: str
    research_result: Optional[ResearchResult]
    analysis: Optional[AnalysisResult]
    gap_request: Optional[GapRequest]
    handoff: Optional[HandoffMessage]
    report: Optional[str]
    loop_depth: int
    messages: Annotated[list, add_messages]
```

- Each agent returns a **partial** dict; LangGraph merges it into the state.
- `messages` uses LangGraph's `add_messages` reducer, so message history
  **accumulates** instead of being overwritten.
- `loop_depth` is the loop counter that makes termination guaranteed.

---

## 4. Explicit handoffs

Every agent emits a `HandoffMessage` naming its successor:

```python
class HandoffMessage(BaseModel):
    target_node: str   # "analyst" | "critic" | "research" | "reporter"
    reason: str        # human-readable why
    payload: dict      # structured extras
    loop_depth: int = 0
```

This is the backbone of transparency: the routing decision is **data**, not
hidden control flow. The Critic, for example, sets `target_node` to either
`"research"` or `"reporter"` depending on its evidence score.

---

## 5. Orchestration with LangGraph

The graph is assembled in `backend/graph/builder.py`:

```python
graph = StateGraph(SolarState)
graph.add_node("research", self.__research.run)
graph.add_node("analyst", self.__analyst.run)
graph.add_node("critic", self.__critic.run)
graph.add_node("reporter", self.__reporter.run)

graph.set_entry_point("research")
graph.add_edge("research", "analyst")     # fixed edge
graph.add_edge("analyst", "critic")       # fixed edge
graph.add_conditional_edges(              # branching edge
    "critic",
    self.__router.route,
    {"research": "research", "reporter": "reporter"},
)
graph.add_edge("reporter", END)
```

Two kinds of edges:

- **Fixed edges** — always go to the same place (`research → analyst → critic`).
- **Conditional edge** — after `critic`, a **router function** decides the next
  node by reading `state["handoff"].target_node` (`backend/graph/router.py`):

```python
class Router:
    def route(self, state):
        return state["handoff"].target_node
```

---

## 6. The reflection loop (self-correction)

This is the heart of the "agentic" behavior.

```
        ┌─────────────────────────────────────────────┐
        ▼                                             │
   Research ──▶ Analyst ──▶ Critic ──score?──┐        │
                                             │        │
                          score ≥ 0.75  OR  loop = 2  │
                                             │        │
                         ┌───────────────────┴──────┐ │
                         ▼                          ▼ │
                     Reporter                  GapRequest
                         │                     (missing facts)
                         ▼                          │
                       END                     back to Research ⟲
                                                    └────────────┘
```

How the Critic decides (`backend/agents/critic.py`):

1. Ask the LLM to **score evidence completeness** from 0 to 1 and list missing
   facts.
2. **Approve** if `score ≥ 0.75` **or** `loop_depth` has hit the cap (2).
   → handoff to `reporter`.
3. Otherwise build a **`GapRequest`** with the specific missing facts, increment
   `loop_depth`, and → handoff back to `research`.

On re-entry, Research reads the `GapRequest` and searches **only for the missing
facts** (one focused Tavily query per fact), rather than redoing everything.

The `loop_depth` cap guarantees the graph always terminates — at most two
retries before it force-approves.

---

## 7. Tool layer (how Research acts)

Tools are thin, single-purpose classes, each injected into the Research agent:

- `embeddings/embedder.py` — Gemini `gemini-embedding-001`, 768-dim vectors.
- `retrieval/retriever.py` — embeds the query, calls Qdrant `query_points`,
  returns top-k chunks.
- `websearch/searcher.py` — Tavily search, with a 400-char query clamp
  (`websearch/clamp.py`) to respect Tavily's limit.
- `llm/gemini.py` — single entry point to Gemini 2.5 Pro for all agents.

RAG knowledge lives in Qdrant collection `solar_knowledge` (cosine, 768-dim),
built once by `backend/ingest.py` from the documents in `backend/data/`.

---

## 8. Streaming: making the agents visible

Per the project's transparency rule, **everything the agents do is streamed live**.

Flow (`backend/api/stream.py`):

1. The browser POSTs the query to `/api/analyze`.
2. The server runs the graph with `graph.astream_events(...)`.
3. For each node it emits **two** Server-Sent Events:
   - a **`running`** event *before* the node executes (UI shows a spinner),
   - a **`result`** event *after*, carrying that agent's payload + handoff.
4. A final `done` event (or an `error` event if anything fails).

Every event is **also logged to the terminal** in real time via
`observability/logger.py`, so you can watch the run from either side.

```
[19:46:44] RESEARCH  | Research Agent | Started working...
[19:46:49] RESEARCH  | Research Agent | Completed initial research... -> analyst
[19:46:49] ANALYST   | Analyst Agent  | Started working...
...
```

The frontend (`frontend/app.js`) reads the SSE stream and renders one
timestamped, color-coded card per event — reasoning, payloads, handoff arrows,
and the final report.

---

## 9. Request lifecycle end to end

```
Browser  ──POST /api/analyze──▶  FastAPI (api/server.py)
                                      │
                                 EventStream.run()  ── astream_events ──▶ LangGraph
                                      │                                      │
                                      │   ◀── running/result events ─────────┘
                                      ▼
                              SSE stream + terminal logs
                                      │
Browser  ◀── live agent cards + final Markdown report ──┘
```

Persistence: when the Reporter finishes, the report is saved to Postgres
(`persistence/store.py`, running locally on port 5433 via Docker).

---

## 10. Where each concept lives (cheat sheet)

| Concept | File |
|---------|------|
| Shared state | `backend/schemas/models.py` (`SolarState`) |
| Handoff schema | `backend/schemas/models.py` (`HandoffMessage`) |
| Graph wiring / edges | `backend/graph/builder.py` |
| Conditional routing | `backend/graph/router.py` |
| Reflection loop / scoring | `backend/agents/critic.py` |
| Tool use (RAG + web) | `backend/agents/research.py` |
| Financial reasoning | `backend/agents/analyst.py` |
| Report generation | `backend/agents/reporter.py` |
| Dependency wiring | `backend/composition.py` |
| Live streaming | `backend/api/stream.py` |
| Terminal logging | `backend/observability/logger.py` |
| Frontend rendering | `frontend/app.js` |

---

## 11. Why LangGraph for this?

It demonstrates every core agentic concept in one flow:

- **Multi-agent collaboration** — four specialized nodes.
- **Tool calling** — RAG retrieval and web search in Research.
- **Shared state** — `SolarState` threaded through every node.
- **Conditional routing** — the Critic gates progress.
- **Loops with reflection** — structured `GapRequest` feedback to Research.
- **Explicit handoffs** — every agent names its successor and why.

That combination — specialists + shared state + a critique loop + transparent
routing — is what turns a single LLM call into a genuine agentic system.
