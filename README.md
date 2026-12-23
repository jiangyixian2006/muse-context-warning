# AI Context Warning（AI 降智预警器）

Monitor how crowded an AI agent conversation is getting, warn before quality
degrades, and hand over cleanly to a fresh chat instead of letting context
compaction silently drop details.

为 AI Agent 对话做「上下文拥挤度」预警：分数涨到危险区之前提醒，重置时自动生成交接文档，让新对话从记录继续，而不是靠压缩摘要硬撑。

## What it does

- Scores a conversation 0–100 from real context usage (distance to the
  compaction trigger, not just the window edge), plus capped secondary
  signals: turns, active topics, instruction conflicts.
- Five levels: green / yellow / orange / red / purple, each with one
  recommended action.
- Handover protocol: when a chat gets crowded, generate a compact handover
  (goal, confirmed decisions, done work with evidence, open items, rejected
  options), start a successor chat named `<original>·reset N`, archive the
  old one — never delete it.
- Optional dashboard space: one card per side chat sorted by risk, with
  queue-mode buttons (scan one / scan all side chats / count side chats /
  reset). The main chat is out of scope: it cannot be archived or deleted,
  so it is excluded from the board, scanning and reset management entirely.
  Buttons only enqueue requests; the agent executes them on the next user
  turn, so idle cost is zero.
- Dashboard queue visibility (2026-12-24): a pending-requests banner at
  the top shows how many requests are queued, their type and how long
  each has waited, with two-step-confirm cancel (`cancelPendingRequest`).
  Cards checked more than 24 hours ago grey out and are labelled stale;
  unchecked chats form their own group at the top. One threshold scheme
  everywhere — 70 = reset recommended, 90 = auto-reset — and each card
  shows "x points to reset-recommended". Active chats are searchable by
  name; the archived section is collapsed by default. Deliberately no
  trend/sparkline view.

## Scoring model (v2)

A fresh chat already carries a large baseline (system prompt, memory,
skills), so the baseline (~70k tokens, tune to your setup) is subtracted
first — otherwise every new chat starts yellow.

```
load  = clamp((used - 70000) / (trigger - 70000), 0, 1)
score = min(100, factor * (75*load
                         + 10*min(turns/200, 1)
                         + 10*min(topics/7, 1)
                         +  5*min(conflicts/3, 1)))
factor: loose 0.85, standard 1.00, strict 1.15
```

| Score | Level | Action |
|---|---|---|
| 0–24 | 🟢 Green | Keep going |
| 25–44 | 🟡 Yellow | Confirm key instructions |
| 45–64 | 🟠 Orange | Prepare a handover |
| 65–84 | 🔴 Red | Start a successor chat with handover |
| 85–100 | 🟣 Purple | Save progress and switch first |

Try it:

```bash
python3 skill/scripts/risk.py --used 75633 --trigger 272000 --turns 1 --topics 1 --conflicts 0
# {"score": 3.6, "level": "绿", "action": "放心使用", ...}
```

## Layout

- `skill/SKILL.md` — the agent skill: when to measure, how to score,
  handover and reset protocol, dashboard queue rules.
- `skill/scripts/risk.py` — the scoring script (no dependencies).
- `skill/references/handover-template.md` — handover document template.
- `docs/space-design.md` — design spec for the dashboard space (actions,
  queue protocol, thresholds), enough to rebuild it.

## Notes and limits

- A score is a heuristic, not a measurement of intelligence.
- The skill was built for Muse (it references `session_status`,
  artifact actions and side-chat reset tools); the formula, handover
  template and queue protocol port to other agents, the tool names don't.
- Dashboard buttons cannot wake the agent by themselves on Muse — that is
  why they are queue-mode. Execution happens on the user's next message.

## License

MIT
