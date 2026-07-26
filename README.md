# 🎙️ Multi-Agent Debate Arena

A proof-of-concept AI agent system where two LLM agents argue opposite sides of any topic,
across multiple rebuttal rounds, and a third agent judges the debate and delivers a
synthesized verdict.

## Why this exists

Most "AI demos" are single-turn Q&A. This project demonstrates **agent orchestration** —
multiple AI agents with distinct roles, memory of the conversation, and turn-based
interaction — which is closer to how real agentic systems (research assistants,
autonomous workflows) are actually built.

## Architecture

```
Topic
  │
  ├─► Advocate (argues FOR)  ──┐
  │                            │  N rounds of rebuttal
  └─► Critic   (argues AGAINST)┘  (each agent sees & responds to the other)
                │
                ▼
            Judge (reads full transcript, delivers verdict)
```

Each agent is a separate Claude API call with its own system prompt and its own
conversation history — this is what makes it "multi-agent" rather than one model
just talking to itself in one context.

## Run it

```bash
pip install -r requirements.txt
```

### Option A — Mock mode (no API key, no cost)

Test the full flow and UI with canned responses, no Anthropic account needed:

```bash
export MOCK_MODE=1
streamlit run app.py
```

### Option B — Real agents

```bash
export ANTHROPIC_API_KEY=your_key_here

# CLI version
python debate_engine.py "Should AI-generated code require human review before merging?"

# UI version
streamlit run app.py
```

## Sample topics to try

- "Should companies mandate return-to-office over remote work?"
- "Is AI-assisted test automation making QA engineers less rigorous?"
- "Should junior engineers be allowed to use AI coding assistants unsupervised?"

## Tech stack

- Python
- Anthropic Claude API (`claude-sonnet-4-5`)
- Streamlit (UI)

## What I learned building this

- Designing distinct, stable personas via system prompts (avoiding role bleed between agents)
- Managing separate conversation histories per agent so each stays "in character"
  while still responding to the other's arguments
- Structuring a judge prompt to produce a genuinely balanced verdict instead of
  defaulting to "both sides have a point"
