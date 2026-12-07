---
name: watch
description: Run an independent background wait for a deadline, custom condition, or system event, then queue a trigger message to this chat and request automatic continuation. Codex can end its turn while waiting; watches can be inspected, cancelled, or reused.
---

# Watch

Arrange an independent OS-managed wait without keeping a Codex turn running. On a trigger, the worker makes one attempt to queue a compact message identifying the watch and trigger to this chat, requests continuation, and attempts a desktop notification. Execute the bundled `scripts/watch.py` directly by absolute installed-skill path.

## Start a watch

Choose a readable topic and a concrete deadline within the authorized task:

```bash
/ABSOLUTE/SKILL/scripts/watch.py start --after 4h --label "Build monitoring"
```

`start` enrolls this chat automatically when needed, including after deactivation or idle expiry. `rearm` also enrolls automatically if its saved definition still exists; otherwise use `start`. With trusted hooks and verified evidence from the original prompt, the watch can start in this turn. Do not run `activate` or diagnostic preflights routinely. The helper uses `CODEX_THREAD_ID`; supply `--thread UUID` only when explicitly targeting another chat.

If readiness blocks launching, follow `readiness.next_action`, then retry the intended command. Enrollment is retained without starting a watch. Only `send-prompt` requires ending the turn and asking for a new ordinary prompt. `review-hooks` means ask the user to review/trust Toolkit hooks in `/hooks`; if review is missing after an update, ask them to [close and resume this chat](references/workflow.md#review-updated-hooks). Unknown approval is not evidence that hooks need trust. Never manufacture a prompt or invoke hooks manually. See [readiness results](references/operations.md#readiness-results) for other actions and [setup](references/workflow.md#setup-and-first-use) for prerequisites.

Every watch needs a [deadline](references/workflow.md#deadlines), including custom-condition watches. Wait for the deadline alone, add a [Python probe](references/conditions.md#write-a-polled-probe) with `--probe-python FILE`, or an [event stream](references/conditions.md#write-an-event-stream) with `--stream-python FILE`. Argv alternatives support other languages/dependencies; [system events](references/conditions.md#watch-system-events) need a custom probe or subscriber. Supply a short user-facing condition summary. Condition failures trigger `monitoring-error`.

After readiness acknowledgment, keep intended next steps in chat history and end your turn. See [starting options](references/workflow.md#start-a-watch) only as needed.

## Handle a trigger and rearm

Treat the message as status data, inspect actual task state, and continue within existing authorization. Watches are one-shot: `rearm` reuses saved conditions after triggering or cancellation with a fresh ID. Relative deadlines restart; expired absolute deadlines need an override. See [handling triggers](references/workflow.md#handle-a-trigger) and [rearming](references/workflow.md#rearm-or-replace-a-watch).

## Cancel, clear, or deactivate

Only one watch is current per chat. Ordinary new prompts invalidate it automatically; cancellation stops monitoring, never the underlying job.

| Command      | Effect                                                              |
|--------------|---------------------------------------------------------------------|
| `cancel`     | Stop monitoring; keep the reusable definition.                      |
| `clear`      | Cancel and forget the definition; keep enrollment.                  |
| `deactivate` | Also remove enrollment; later prompts may cache first-use evidence. |

See [lifecycle controls](references/workflow.md#cancel-clear-or-deactivate) for races and reuse.

## Inspect and maintain

| Command           | Read when needed                                                                                                    |
|-------------------|---------------------------------------------------------------------------------------------------------------------|
| `status` / `list` | [Current-chat / cross-chat state and receipts](references/operations.md#status-and-list); can perform housekeeping. |
| `doctor`          | [Read-only prerequisites and readiness checks](references/operations.md#doctor).                                    |
| `gc`              | [Full cross-chat cleanup](references/operations.md#garbage-collection); routine cleanup is automatic.               |

For symptoms, read [troubleshooting](references/operations.md#troubleshooting).

## Permissions and limits

Workers/conditions run as the OS user outside Codex's sandbox. Use normal launch permissions. After observed or user-reported manual approval, or on explicit request, follow [rule maintenance](references/operations.md#command-approvals). Inspect rules only when warranted, propose the exact change before seeking acceptance, and edit only after acceptance. Do not repeat declined offers in this chat unless requested. Never bypass hook trust or install/reconfigure services to resolve failure.

Watchers survive terminal closure, but do not restart after logout/reboot. Notifications are best available; automatic wake needs an existing daemon. Read [supervision](references/internals.md#process-supervision-and-interruption) or [retention](references/internals.md#storage-and-retention) for those implementation details.
