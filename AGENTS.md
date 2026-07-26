# Agents

This project runs three distinct LLM agents, each with its own system prompt and
its own isolated conversation history. They do not share memory — each agent only
sees what's explicitly passed to it (its own prior turns + the opponent's latest
message), which is what keeps them "in character" and prevents role bleed.

| Agent | File | Role | Sees |
|---|---|---|---|
| **Advocate** | [`agents/advocate.md`](agents/advocate.md) | Argues FOR the topic | Its own history + Critic's latest message |
| **Critic** | [`agents/critic.md`](agents/critic.md) | Argues AGAINST the topic | Its own history + Advocate's latest message |
| **Judge** | [`agents/judge.md`](agents/judge.md) | Evaluates the full debate | Full transcript, once, at the end |

## Orchestration flow

```
Round 1 (opening):     Advocate → Critic
Round 2..N (rebuttal):  Advocate ⇄ Critic  (each responds to the other's last turn)
Final:                  Judge reads everything → verdict
```

Implemented in `debate_engine.py::run_debate()`. The `rounds` parameter controls
total rounds including the opening — `rounds=1` is openings only, `rounds=3` is
openings + 2 rebuttal exchanges.

## Adding a new agent

1. Write its system prompt as a constant in `debate_engine.py` (see `JUDGE_SYSTEM`
   for a simple single-turn example, or `ADVOCATE_SYSTEM`/`CRITIC_SYSTEM` for a
   multi-turn one).
2. Give it its own conversation history list — never share history between agents.
3. Document it here and add a file under `agents/`.
4. If it needs to appear in the mock-mode flow, add its canned response(s) to
   `_MOCK_LINES` in `debate_engine.py`.
