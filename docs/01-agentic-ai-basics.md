# Agentic AI — The Basics

A beginner-friendly intro, using our **Solar Investment Advisor** app as the
running example.

---

## 1. What is an LLM (the starting point)?

A Large Language Model (LLM) like Gemini takes text in and produces text out.
On its own it can answer questions, but it:

- can't look things up it wasn't trained on,
- can't take actions in the world,
- does everything in **one shot** with no plan or self-correction.

> Think of a raw LLM as a very well-read intern who never leaves their desk and
> never double-checks their work.

---

## 2. What makes something an "agent"?

An **AI agent** is an LLM placed inside a loop where it can:

1. **Reason** — decide what to do next.
2. **Act** — use *tools* (search the web, query a database, run code).
3. **Observe** — read the result of that action.
4. **Repeat** — until the goal is met.

> The intern can now stand up, walk to the library, look things up, and revise
> their answer before handing it in.

In our app, the **Research Agent** doesn't just "know" solar prices — it
actively **searches the web (Tavily)** and **looks up policy documents
(Qdrant)** before answering.

---

## 3. Tools — giving the agent hands

A **tool** is any function the agent can call to interact with the outside
world. Tools are how an agent goes beyond "talking."

Examples from this app:

| Tool | What it does |
|------|--------------|
| **RAG retrieval (Qdrant)** | Looks up indexed policy & tariff documents |
| **Web search (Tavily)** | Fetches live 2025–26 solar prices and news |

---

## 4. RAG — letting the agent "read" your documents

**RAG = Retrieval-Augmented Generation.** Instead of hoping the LLM memorized a
fact, we:

1. Chop our documents into chunks.
2. Convert each chunk into a vector (an **embedding**) and store it in a
   **vector database** (Qdrant).
3. At question time, embed the question and fetch the most **similar** chunks.
4. Hand those chunks to the LLM as trusted context.

> Open-book exam instead of memory test. Our app indexes NEPRA net-metering
> policy, Karachi solar data, tariffs, and cost benchmarks this way.

---

## 5. Why use *multiple* agents?

One giant prompt that tries to do everything becomes messy and unreliable.
Instead we split the job into **specialists**, each with one clear role.

Our app has four:

| Agent | Job | Analogy |
|-------|-----|---------|
| **Research** | Gather evidence (RAG + web) | The researcher |
| **Analyst** | Crunch the numbers (NPV, IRR, payback) | The financial analyst |
| **Critic** | Check if the evidence is good enough | The skeptical reviewer |
| **Reporter** | Write the final report | The writer |

This is **multi-agent collaboration** — a small team, not one overworked
generalist.

---

## 6. Shared state — the team's whiteboard

The agents don't shout findings at each other randomly. They all read from and
write to one **shared state** object that travels through the system.

In our app it's called `SolarState`, and it holds the query, the research
result, the analysis, any gap requests, and the final report. Each agent adds
its piece.

> A shared whiteboard everyone can see and update.

---

## 7. Handoffs — passing the baton

When an agent finishes, it explicitly says **who goes next and why** via a
`HandoffMessage`:

```
target_node: "analyst"      # who's next
reason: "Research complete"  # why
payload: { ... }             # what to pass along
```

This makes the flow **transparent and testable** — you can always see exactly
why control moved from one agent to another. (In our app, every handoff is also
streamed live to the screen.)

---

## 8. Orchestration — the conductor

Something has to decide the **order** agents run in, handle **branching**, and
manage **loops**. That's **orchestration**, and we use a framework called
**LangGraph** for it.

Two key orchestration ideas:

### Conditional routing (branching)
After the Critic reviews the work, the path **forks**:

- Evidence good enough? → go to **Reporter** (finish).
- Evidence weak? → go **back to Research** (try again).

### Loops with reflection (self-correction)
If the Critic isn't satisfied, it sends a **GapRequest** listing exactly what's
missing, and Research runs again to fill those gaps. To avoid looping forever,
we cap it (max 2 retries).

> This "do work → critique → improve" loop is what makes agentic systems feel
> smart instead of one-and-done.

---

## 9. Putting it all together

```
You ask a question
      │
   Research  ── uses RAG + web search ──▶ gathers evidence
      │
   Analyst   ── pure reasoning ─────────▶ NPV, IRR, payback, risks
      │
   Critic    ── scores the evidence
      │
      ├─ not good enough ─▶ back to Research (with a gap list)   ⟲ reflection loop
      │
      └─ good enough ─────▶ Reporter ─▶ final report on screen
```

---

## 10. Key vocabulary recap

- **LLM** — the text-in/text-out brain (Gemini here).
- **Agent** — an LLM in a reason→act→observe loop.
- **Tool** — a function the agent can call (search, DB lookup).
- **RAG** — fetching relevant documents to ground answers.
- **Embedding / vector DB** — how documents are stored for similarity search.
- **Multi-agent** — several specialized agents collaborating.
- **Shared state** — the common data all agents read/write.
- **Handoff** — an explicit "who's next and why."
- **Orchestration** — managing order, branching, and loops (LangGraph).
- **Reflection loop** — critique-and-improve cycles.

---

*Next: read `02-app-architecture.md` to see exactly how this app implements
every concept above.*
