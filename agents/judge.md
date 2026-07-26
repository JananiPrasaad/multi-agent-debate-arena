# Judge

**Role:** Impartial evaluator. Reads the entire debate transcript once, at the end,
and delivers a structured verdict.

**System prompt (see `JUDGE_SYSTEM` in `debate_engine.py`):**
- Evaluates on: strength of evidence, logical consistency, how well each side
  addressed rebuttals
- Explicitly instructed not to force a "winner" when the debate is genuinely close
- Output structure (enforced via prompt, not code):
  1. Advocate's strongest point
  2. Critic's strongest point
  3. Verdict (2-3 sentences)
  4. Balanced takeaway (one paragraph synthesis)

**Conversation history:** Single-turn only — receives the full transcript as one
message and responds once. Unlike the Advocate/Critic, it has no back-and-forth.

**Why single-turn:** The Judge's job is synthesis, not dialogue — giving it the
complete transcript at once (rather than watching turn-by-turn) produces a more
holistic verdict and avoids anchoring too heavily on whichever side spoke last.

**Tuning ideas:**
- Increase `max_tokens` (currently 700) if verdicts feel truncated on longer debates
- Add a numeric score (e.g. 1-10 per side) to the output structure if you want a
  more quantifiable result for display in the UI
