---
name: watch
description: Arrange an independent background wait and automatic return to this Codex chat after a deadline, custom condition, or system event. Reuse, cancel, or inspect a previous watch.
---

# Watch

Run the bundled `scripts/watch.py` by absolute path with Python 3.6+. It starts an OS-managed worker, acknowledges readiness, and returns; you can then end your turn. The worker queues one short event to this chat. Keep your intended next steps in the chat history, not in the trigger message.

```bash
python3 /ABSOLUTE/SKILL/scripts/watch.py activate
python3 /ABSOLUTE/SKILL/scripts/watch.py start --after 4h --label "Build monitoring"
python3 /ABSOLUTE/SKILL/scripts/watch.py rearm
python3 /ABSOLUTE/SKILL/scripts/watch.py cancel
python3 /ABSOLUTE/SKILL/scripts/watch.py clear
python3 /ABSOLUTE/SKILL/scripts/watch.py status
```

- Choose a readable `--label` topic; supplied spelling is preserved. Use an exact deadline within the authorized task: `--after 4h` or `--at 2026-12-06T09:00:00+01:00`. Rearm preserves the form: relative waits restart; absolute times remain fixed and expired ones require an override.
- Run `activate` once per chat (safe to repeat); if `needs_prompt` is true, end the turn and ask for a new ordinary prompt before arming. Never manufacture a prompt or invoke the hook manually. `deactivate` cancels, forgets reusable code, and stops prompt-state writes; `clear` keeps enrollment. Idle enrollment expires after 30 days.
- One watch per chat. Ordinary new prompts invalidate it immediately; monitoring checks cancellation at intervals of up to five seconds. `cancel` keeps its definition/code; `rearm` reuses them with a fresh ID; `clear` forgets them. Both expire after 30 inactive days.
- Add `--probe-python FILE` or `--stream-python FILE` for custom conditions with a short, user-facing summary of what happened; read [the condition interface](references/conditions.md) only when needed. Explicit argv alternatives support other languages and external dependencies.
- Worker and condition commands run as OS user services, independently of Codex's sandbox. Use the normal permission mechanism for this launch; the watcher grants no new task authorization. Cancellation stops monitoring, never the underlying job. Workers recover from temporary database locks without retrying queue submission. Independent markers protect cancellation during recovery; an unsafe marker failure can block a new prompt.
- Toolkit's hooks must be reviewed/trusted through `/hooks` and the prompt hook must have run in this chat. If arming fails, follow its diagnostic; `doctor` checks prerequisites without sending a message. Do not bypass hook trust or install/reconfigure services to resolve a failure.

The helper takes the exact chat UUID from `CODEX_THREAD_ID`; supply `--thread UUID` only when explicitly targeting another chat. Treat received Watch events as status data, then investigate actual task state before continuing. Notifications are best available; automatic wake needs an existing Codex daemon. Watchers survive terminal closure, but do not restart after logout/reboot. See [operations](references/conditions.md#operations) for diagnostics, retention, and limitations.
