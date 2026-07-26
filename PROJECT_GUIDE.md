# Project File Guide

A quick map of every file in this repo and what it's for.

| File | What it does |
|---|---|
| `debate_engine.py` | The core logic. Defines the three agent system prompts (`ADVOCATE_SYSTEM`, `CRITIC_SYSTEM`, `JUDGE_SYSTEM`), the `call_agent()` function that hits the Claude API (or returns mock text), and `run_debate()` which orchestrates the full multi-round flow. Also runnable directly as a CLI (`python debate_engine.py "topic"`). |
| `app.py` | The Streamlit UI. Renders the topic input, round slider, random-test-topic button, and streams each agent's turn into the page live as `run_debate()` produces it. Imports everything from `debate_engine.py` — contains no debate logic itself. |
| `requirements.txt` | The two Python packages the project needs: `anthropic` (Claude API client) and `streamlit` (UI framework). Install with `pip3 install -r requirements.txt`. |
| `README.md` | Project overview for anyone landing on the repo — what it is, why it exists, architecture diagram, how to run it (mock mode vs real mode), sample topics, tech stack. This is your GitHub front page. |
| `AGENTS.md` | Index of the three agents, what each one does, and the turn-by-turn orchestration flow. Links out to the individual agent files below. |
| `agents/advocate.md` | Deep-dive on the Advocate agent — its prompt design, what conversation history it sees, and tuning notes. |
| `agents/critic.md` | Same, for the Critic agent. |
| `agents/judge.md` | Same, for the Judge agent — including why it's single-turn instead of multi-turn like the other two. |
| `CONCEPTS.md` | Background reference — what an agent/multi-agent system/orchestration actually mean, pros and cons, and the tech stack terms used in this project. For your own understanding and for anyone reviewing the repo who's new to agentic AI. |

## How the pieces connect

```
app.py  ──imports──>  debate_engine.py  ──calls──>  Claude API (or mock)
   │                        │
   UI/display          agent prompts +
   only                orchestration logic

AGENTS.md ──links to──> agents/*.md   (documentation only, not imported by code)
```

## If you're extending this project

- **New agent?** → edit `debate_engine.py` (prompt + history handling), document it in `AGENTS.md` + a new `agents/*.md` file
- **New UI element?** → edit `app.py` only
- **New dependency?** → add to `requirements.txt`
