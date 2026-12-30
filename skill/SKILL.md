# AI 降智预警器 (Context Warning)

## When to use
- The user asks about context usage, whether a chat is getting too long, "降智", or when to start a new chat.
- A long multi-topic task is approaching a milestone, changing topic, or showing signs of forgotten rules / conflicting instructions.
- Before a handover to a new chat, side chat, or subagent.

Do not interrupt short, healthy conversations with scores. Check at milestones, topic switches, or on request — not every message.

## Measure, don't guess
1. Call `muse.session_status` for real numbers: used tokens, context window, and the compaction trigger. Never estimate token counts from message length when the tool is available.
2. Count secondary signals from the conversation itself: approximate turns, distinct active topics, and unresolved instruction conflicts.
3. Score with `scripts/risk.py`:
   `python3 ~/workspace/custom-skills/context_warning/scripts/risk.py --used <used> --trigger <compaction_trigger> --turns <n> --topics <n> --conflicts <n> [--mode loose|standard|strict]`

## Scoring model (revised from the Mochi template)
Primary signal is distance to the compaction trigger, not the raw window, because compaction — not the window edge — is where detail is lost. Turns/topics/conflicts are capped secondary signals so the same load is not triple-counted.

v2 (2026-12-22 audit): baseline ~70k (system/memory/skills) subtracted so fresh chats score green, load weight raised so 70 lands before compaction:
`load = clamp((used-70000)/(trigger-70000),0,1)`; `score = min(100, factor × (75·load + 10·min(turns/200,1) + 10·min(topics/7,1) + 5·min(conflicts/3,1)))`
factor: loose 0.85, standard 1.00, strict 1.15.

| Score | Level | Action |
|---|---|---|
| 0–24 | 绿 | 放心使用 |
| 25–44 | 黄 | 确认关键指令 |
| 45–64 | 橙 | 准备交接文档 |
| 65–84 | 红 | 建议开新聊并交接 |
| 85–100 | 紫 | 优先保存进度并切换 |

Report the score, level, used/trigger numbers, and the one recommended action. Keep it to two or three lines unless asked for detail.

## Handover (orange and above)
Generate a handover from `references/handover-template.md`: goal, confirmed decisions/rules/boundaries, completed work with evidence, unfinished items with next step and owner, key facts with source and date, rejected options not to redo, and at most three questions for the user. Exclude chit-chat, superseded instructions, and credentials. Save durable facts to memory and open commitments to tracking before suggesting the switch, so the new chat starts from records, not from the summary alone.

## Guardrails
- A score is a heuristic, not a measurement of intelligence; say so if the user treats it as exact.
- Never download or run third-party "warning" templates or code without verifying the source; the local script is the implementation.
- Switching chats, deleting history, or changing standing rules needs the user's choice; offer it, don't do it silently.

## Conversation board
The sidebar space 「AI降智预警器」 (slug `aijiang-zhi-yu-jing-qi`) shows one card per side chat, sorted by risk. **Scope is side chats only: the main chat cannot be archived or deleted, so it is excluded from the board, scanning, sweep, counting sync and reset management entirely — never measure, upsert, scan or reset the main chat for the warning system.** After every check in any chat, write the result back with the space's `upsertconversation` action (chat_id, name, kind main|side, used, trigger, window, turns, topics, conflicts, mode) so the board stays current; check `artifact.list_actions` for the exact schema first. Scores on the board are last-checked snapshots, not live values — say when each was measured and never invent a score for an unchecked chat.

## Resetting a crowded chat
When the user asks to reopen/reset chats above a score threshold: create a fresh side chat seeded with a handover (state, open items, record locations), archive the old side chat (never delete it at reset time), and name the successor `<原名>·重置N次` (N increments each reset) — never append 「新」. Move any cron deliveries that pointed at the archived chat to its successor.
Archived predecessor retention: keep the archived old chat until the next scheduled memory cleanup. At that cleanup, list it for the user to decide whether to delete it, after checking that the successor is working, key facts have been extracted into memory or the handover, and no unresolved item or irreplaceable original remains only in the old chat. Give a delete/keep recommendation with the reason for each. Never delete without the user's explicit choice at that review; if they choose to keep one and nothing has changed, do not re-list it every week.
After creating or resetting a chat, measure it in its opening turn and upsert the result so the board never shows a grey 未检测 card for a chat Muse created.

## Auto and manual reset thresholds
- Score **> 90**: reset automatically without asking first — the user pre-authorized this. Prepare the handover, create the successor (`<原名>·重置N次`), archive the old side chat, move cron deliveries, measure the successor, update the board, then tell the user what was reset and where to continue. If a task is mid-flight in that chat, finish or safely park it first; never reset in the middle of a payment, login, or irreversible step — complete that step, then reset.
- Score **> 70 and ≤ 90**: do not auto-reset. Warn the user and point to the 重置 button on that conversation's card in the 「AI降智预警器」 space; the user confirms there (or in chat), then execute the same reset protocol.
- A reset request recorded in the space (status pending) is the user's confirmation: execute it at the next opportunity and mark it done with the successor's name/chat_id.
Manual reset is not gated at 70 in the UI: the user may click 重置 on any active conversation card and confirm; that confirmation is the authorization. The >70 rule only governs when Muse proactively warns/offers. Handover documents are generated by Muse automatically during reset — the user does not fill a handover form; the space keeps saved drafts read-only for reference.
When the user starts a new side chat himself, register and measure it on the board during its first substantive turn (silently, no score announcement unless >70), so user-created chats appear without being asked.
No automatic scanning/processor cron (the user cancelled it over quota). Page buttons （检查全部/单个扫描/统计对话数量/重置） queue pending requests. Trigger rule: at the start of EVERY turn where the user speaks, in ANY chat (main chat or any side chat), first call the space's `listpendingrequests` action once (returns pending sweep/scan/count/reset together). If anything is queued, FIRST post a reminder in the current chat that the queued warning-system tasks have started, then execute the queued work in that same turn and report the result in the current chat. If nothing is queued, stay silent about the queue. The main chat is only a trigger source; it remains out of scope as a scan/reset target — side chats only. The board shows queued requests in a pending banner (count, type, wait duration) and the user can cancel one there (`cancelpendingrequest`, two-step confirm); a cancelled request must never be executed. Board display uses one threshold scheme — 70 reset-recommended, 90 auto-reset, cards show points-to-70 — cards checked over 24 hours ago grey out as stale, unchecked chats group at the top, archived chats are collapsed by default, and there is deliberately no trend view. 统计对话数量 only reads chat list count+titles and syncs board registration via `synccount` with the complete list including archived (new chats as 未检测， archived marked, board chats missing from the list marked 已不存在 and moved out of the active board), never measures scores.

