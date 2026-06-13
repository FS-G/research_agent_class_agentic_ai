# Types of AI Agents

A simple tour of the common kinds of agents you'll hear about in agentic AI.
No code — just the ideas, with examples from our **Solar Investment Advisor**.

Pairs with `01-agentic-ai-basics.md` and `02-app-architecture.md`.

---

## First, two ways to group agents

There are many "types" of agents, but they really fall into two questions:

1. **How does the agent think?** (its behavior style)
2. **How do agents work together?** (single vs. team)

We'll cover both.

---

## Part A — Agents grouped by *how they think*

### 1. Simple reflex agent
Acts on the **current input only**, using fixed rules. No memory, no planning.

- "If temperature > 30, turn on the fan."
- Fast and predictable, but can't handle anything new.

> Like a thermostat. Not really "smart."

### 2. Model-based agent
Keeps an internal **picture of the world** (state), so it can act even when it
can't see everything at once.

- A robot vacuum remembering which rooms it already cleaned.

> Has a memory of "how things are right now."

### 3. Goal-based agent
Acts to **reach a goal**, choosing actions that move it closer.

- A GPS picking turns to get you to a destination.

> Knows *where it wants to end up* and plans toward it.

### 4. Utility-based agent
Like goal-based, but weighs **how good** each option is, not just whether it
reaches the goal. Picks the *best* trade-off.

- A GPS choosing the route that's fastest **and** cheapest on tolls.

> Optimizes for "best," not just "done."

### 5. Learning agent
**Improves over time** from feedback and experience.

- A recommendation system getting better as you use it.

> Gets smarter the more it works.

---

## Part B — The modern "LLM agent" types

These are the ones you'll actually build today, powered by an LLM.

### 6. Tool-using agent
An LLM that can **call tools** (search, databases, APIs) instead of relying on
memory alone.

- **In our app:** the **Research Agent** uses web search (Tavily) and document
  retrieval (Qdrant).

### 7. Reasoning / planning agent
An LLM that **thinks step by step** and works out an answer through pure
reasoning — no external tools needed.

- **In our app:** the **Analyst Agent** calculates NPV, IRR, and payback purely
  by reasoning over the gathered data.

### 8. Reflection (critic) agent
An agent whose job is to **review and judge** other work, then ask for
improvements. This is what enables self-correction.

- **In our app:** the **Critic Agent** scores the evidence and, if it's weak,
  sends the team back to gather more.

### 9. Terminal / output agent
Produces the **final deliverable** and ends the process.

- **In our app:** the **Reporter Agent** writes the final Markdown report.

---

## Part C — Agents grouped by *how they work together*

### Single-agent system
**One** agent does everything in a loop. Simple, but can get messy for big
jobs.

### Multi-agent system
**Several specialized agents** collaborate, each with one clear role — passing
work between them.

- **Our app is multi-agent:** Research → Analyst → Critic → Reporter, each a
  specialist, with a self-correction loop in the middle.

> A team of specialists beats one overloaded generalist.

---

## How our four agents map to these types

| Our agent | Type it represents |
|-----------|--------------------|
| **Research** | Tool-using agent |
| **Analyst** | Reasoning / planning agent |
| **Critic** | Reflection (critic) agent |
| **Reporter** | Terminal / output agent |

Together they form a **multi-agent system**.

---

## Quick recap

- **By thinking style:** reflex → model-based → goal-based → utility-based →
  learning (increasing sophistication).
- **By modern role:** tool-using, reasoning, reflection/critic, terminal.
- **By teamwork:** single-agent vs. multi-agent.

Our app deliberately combines a **tool-user**, a **reasoner**, a **critic**, and
a **reporter** into one **multi-agent** flow — which is why it's a good example
of agentic AI in practice.
