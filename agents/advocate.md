# Advocate

**Role:** Argues in favor of the debate topic.

**System prompt (see `ADVOCATE_SYSTEM` in `debate_engine.py`):**
- Persuasive but intellectually honest — no strawmanning, no fabricated statistics
- Each turn: 2-4 concise paragraphs
- In rebuttal rounds, must directly address the Critic's strongest point before advancing its own
- Stays in character — never breaks to acknowledge it's an AI

**Conversation history:** Own turns only, plus the Critic's latest message injected
as context for each rebuttal. Does not see the Judge or the Judge's instructions.

**Turn sequence:**
1. Opening argument in favor (round 1)
2. Rebuttal, responding to Critic's most recent point (rounds 2+)

**Tuning ideas:**
- Adjust `max_tokens` in `call_agent()` if arguments feel cut off
- Sharpen the system prompt with topic-specific constraints (e.g. "cite only
  verifiable, non-fabricated facts") for higher-stakes topics
