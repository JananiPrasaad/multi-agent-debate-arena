# Concepts — Agents, Orchestration & This Project

Reference notes on the core ideas behind this project, for your own understanding
and for anyone reviewing the repo.

## What is an "agent"?

An LLM **agent** is a model given:
1. A defined **role/persona** (via a system prompt)
2. **Memory** of its own conversation (so it stays consistent across turns)
3. Usually, the ability to **act** — call tools, use data, make decisions — not
   just answer one question and stop

A single Claude API call answering one question is *not* an agent — it's a
completion. It becomes agent-like when it has a persistent role and operates
across multiple turns or steps toward a goal.

## What is "multi-agent"?

A **multi-agent system** runs two or more agents, each with a distinct role and
its own isolated memory/context, that interact with each other — as opposed to
one model doing everything in a single context window.

Why bother, instead of one big prompt asking a model to "argue both sides"?
- **Role purity** — an agent whose only job is "argue for X" stays sharper and
  more consistent than a single model juggling both sides in one context
- **Isolation** — each agent only sees what it should see, which prevents it
  from "peeking" at instructions meant for the other role
- **Composability** — agents can be swapped, tuned, or replaced independently
  (e.g. swap the Judge for a stricter one without touching the Advocate)

## What is "orchestration"?

**Orchestration** is the logic that decides *which agent runs when*, *what each
agent sees*, and *how their outputs feed into each other*. It's the "conductor"
— not an agent itself, just code.

In this project, orchestration = `run_debate()` in `debate_engine.py`:
- Decides turn order (Advocate → Critic → repeat → Judge)
- Passes each agent only its own history + the opponent's latest message
- Decides when the debate ends and hands the full transcript to the Judge

## Pros and cons of multi-agent systems

**Pros:**
- Higher quality on complex tasks that benefit from specialization (debate,
  code-review-then-fix, research-then-critique)
- Easier to reason about and debug — each agent's behavior is isolated
- More controllable — you can constrain, test, or replace one role without
  destabilizing the others

**Cons:**
- **More expensive** — N agents means roughly N× the API calls/tokens vs. one
  well-prompted single call
- **Slower** — sequential agent calls add latency (this project's debate takes
  several sequential API round-trips)
- **Coordination complexity** — bugs in orchestration (e.g. this project's
  earlier "rounds" off-by-one) are easy to introduce and can be subtle
- **Not always better** — for simple tasks, one well-prompted single-agent call
  is often just as good and much cheaper/faster. Multi-agent is a tool for
  tasks that genuinely benefit from separation of roles, not a default upgrade.

## What we implemented here

A **3-agent, sequential (non-autonomous) system**:
- **Advocate** and **Critic** — argue opposite sides, alternating turns, each
  responding to the other's most recent point
- **Judge** — single-turn, reads the full transcript, delivers a synthesized verdict

This is **not** an autonomous agent system — there's no planning loop, no tool
use, no agent deciding its own next step. The orchestration (turn order, number
of rounds) is fixed in code, not decided by the agents themselves. This is
sometimes called a **"pipeline" or "choreographed" multi-agent system**, as
opposed to a fully **autonomous multi-agent system** where agents plan and
delegate dynamically (e.g. a manager agent deciding which sub-agent to call next).

## Key terminology glossary

| Term | Meaning |
|---|---|
| **System prompt** | Fixed instructions given to a model that define its role/persona for the whole conversation |
| **Context window** | How much conversation history a model can see at once; each agent here has its own, separate window |
| **Conversation history** | The running list of messages an agent has seen/sent — its "memory" for that session |
| **Orchestration** | The code/logic that sequences agent calls and routes information between them |
| **Turn** | One agent's single response in the sequence |
| **Rebuttal round** | A cycle where both agents respond to each other's prior point |
| **Grounding** | Constraining a model's output to specific provided information (not used heavily here, but central to RAG-style systems) |
| **Token** | The unit LLMs process text in; API cost and `max_tokens` limits are measured in tokens |
| **Mock mode** | Running the full code flow with fake/canned responses instead of real API calls — for testing logic/UI without cost |

## Tech stack used in this project

| Tool | What it's for | Why |
|---|---|---|
| **Python** | Core language | Simple, and the `anthropic` SDK is first-class here |
| **Anthropic API (`anthropic` package)** | Calls Claude models | Powers all three agents |
| **Claude Sonnet model** | The underlying LLM | Balance of quality and cost for this use case |
| **Streamlit** | Web UI framework | Fastest way to get an interactive Python UI with no separate frontend/backend split |
| **Markdown (`.md`)** | Documentation format | Renders natively on GitHub — no extra tooling needed for docs |

## Further reading

- Anthropic's docs on building with Claude: https://docs.claude.com
- Anthropic's guide on agents specifically covers when multi-agent is (and isn't)
  worth the added complexity — worth a read before adding agents to future
  projects by default.
