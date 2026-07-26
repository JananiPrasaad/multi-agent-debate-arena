# Critic

**Role:** Argues against the debate topic.

**System prompt (see `CRITIC_SYSTEM` in `debate_engine.py`):**
- Persuasive but intellectually honest — no strawmanning, no fabricated statistics
- Each turn: 2-4 concise paragraphs
- In rebuttal rounds, must directly address the Advocate's strongest point before advancing its own
- Stays in character — never breaks to acknowledge it's an AI

**Conversation history:** Own turns only, plus the Advocate's latest message
injected as context for each rebuttal. Does not see the Judge or the Judge's
instructions.

**Turn sequence:**
1. Opening argument against, written after seeing the Advocate's opening (round 1)
2. Rebuttal, responding to Advocate's most recent point (rounds 2+)

**Note:** The Critic always speaks second in each round — it reacts to the
Advocate rather than acting fully independently. This is deliberate: it keeps
the debate adversarial/responsive rather than two parallel monologues.
