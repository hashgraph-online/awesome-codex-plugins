# Watch operations

Read this to inspect watches, understand receipts, diagnose problems or request cleanup. For lifecycle changes, read the relevant [workflow section](workflow.md); implementation explanations live in [internals](internals.md).

- [Status and list](#status-and-list)
- [Doctor](#doctor)
- [Readiness results](#readiness-results)
- [Garbage collection](#garbage-collection)
- [Delivery receipts and notifications](#delivery-receipts-and-notifications)
- [Troubleshooting](#troubleshooting)
- [Command approvals](#command-approvals)

## Status and list

Codex calls the installed helper directly:

```bash
/ABSOLUTE/SKILL/scripts/watch.py status
/ABSOLUTE/SKILL/scripts/watch.py list
```

`status` reports the current chat (or an explicitly selected `--thread UUID`). `list` returns a `watches` array for registered chats in the active Codex home's Watch state, including saved definitions and completed receipts. It is not limited to running workers.

| Field        | Interpretation                                                                                              |
|--------------|-------------------------------------------------------------------------------------------------------------|
| `thread`     | Exact owning chat UUID.                                                                                     |
| `activated`  | The chat has an activation marker.                                                                          |
| `hook_ready` | The required prompt-hook revision and genuine-prompt observation match.                                     |
| `saved`      | A reusable definition exists.                                                                               |
| `valid`      | The generation is still current and has not been invalidated; this does not mean a worker is still waiting. |
| `admitted`   | The current generation's event passed the prompt hook; this does not establish successful development work. |
| `receipt`    | Latest execution/delivery record, or null if absent.                                                        |

Use the receipt's `id` and `label` (topic) to identify the execution, and its `phase` to distinguish waiting, queued, cancelled, failed or interrupted work. Delivery outcomes include `queued`, `submission-failed` and `submission-uncertain`. Inspect errors/diagnostics and the queue/wake fields when present; validity alone is not proof of delivery or event admissibility.

Both commands perform opportunistic housekeeping and may report `maintenance.interrupted` or `maintenance.diagnostics`. `status` also refreshes this enrolled chat's activity timestamp, which can extend saved-definition retention; completed receipt expiry remains fixed. For a read-only prerequisite check, use [doctor](#doctor). See [storage and retention](internals.md#storage-and-retention) for expiry details.

## Doctor

```bash
/ABSOLUTE/SKILL/scripts/watch.py doctor
```

`doctor` checks the native manager and required Codex queue options, reports the notification backend and state location, and reports activation/readiness for the selected chat. It also queries the existing local Codex daemon's hook inventory when available. It does not enroll a chat, start a timer, send a message, run cleanup or migrate Watch state. Missing prerequisites produce a diagnostic instead of a successful report.

The chat defaults to `CODEX_THREAD_ID`; without a selected chat, activation/readiness fields are false. Supply `--codex /ABSOLUTE/PATH/codex` when Codex is not on the launch PATH. Do not interpret prerequisite success as proof of actual idle wake or desktop presentation. Follow the [readiness result](#readiness-results); never simulate the hook.

## Readiness results

`activate`, `status` and `doctor` return a `readiness` object. A refused `start`/`rearm` also returns it alongside `error`. Follow `readiness.next_action` and its human-readable `message`; the older `hook_ready` field describes only the prompt handshake, not Codex hook trust. `list` retains its inexpensive state-only report without querying every chat.

Call `start` or `rearm` directly without an activation or diagnostic preflight. Both commands enroll automatically when needed, retaining enrollment if readiness blocks launching. Explicit `activate` is optional preparation.

A readiness refusal has exit status 1 and includes `error` plus `readiness`. Resolve its next action, then retry the intended command. `readiness.activated` reports enrollment independently from hook trust and prompt observation. In read-only diagnostics, `activated: false` is informational: with otherwise usable hooks, `code: not-activated` and `next_action: start` mean the intended start will enroll and check readiness. Hook-repair actions take precedence. `start` does not refuse solely because enrollment is missing. Runtime prerequisite failures and prompt/deactivation races are separate errors; an obsolete operation must stop and continue from the current prompt.

| `code`              | `next_action`   | Meaning and response                                                                                                                                                                     |
|---------------------|-----------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `no-chat`           | `select-thread` | Select the intended chat UUID.                                                                                                                                                           |
| `hooks-need-review` | `review-hooks`  | Fresh discovery reports untrusted/modified Toolkit hooks. Ask the user to review/trust them. Use [close-and-resume recovery](workflow.md#review-updated-hooks) if review is not offered. |
| `hooks-disabled`    | `enable-hooks`  | Required hooks are disabled. Ask the user to enable them, then check again.                                                                                                              |
| `hooks-missing`     | `inspect-hooks` | This installed helper's hooks are missing from the loaded-chat or directory inventory. Investigate plugin selection/configuration.                                                       |
| `hooks-changed`     | `resume-chat`   | Loaded declarations, enablement or trust differ from the directory configuration. Ask the user to close/resume and complete review if prompted, then check again.                        |
| `not-activated`     | `start`         | Start directly; automatic enrollment checks first-use readiness. Diagnostics remain unenrolled.                                                                                          |
| `needs-prompt`      | `send-prompt`   | Ask for a genuine ordinary prompt after enrollment, then retry the intended command. If that still fails, investigate hook failures instead of repeatedly requesting prompts.            |
| `ready`             | `start`         | A genuine prompt executed the current helper revision while enrolled, or its first-use receipt was verified for the current turn. Starting is permitted.                                 |

`readiness.hooks.state` is `trusted`, `needs-review`, `disabled`, `missing`, `changed` or `unknown`. An unavailable, unsupported, ambiguous or timed-out API check reports `unknown` with a diagnostic. Unknown never means untrusted: enrollment and the genuine-prompt handshake still determine the next action, and a completed handshake can still permit starting. Actual hook-approval failures take precedence over a prior successful check. Do not bypass trust, invoke hooks manually, or start/reconfigure a server to obtain a diagnostic.

The query has a six-second total budget and connects only to the existing local daemon. Remote-only, in-process (`--no-daemon`) or unloaded chats may not be queryable and use the unknown fallback. Results describe the daemon's selected loaded chat and fresh directory configuration; session overrides may differ from directory defaults. See [hook inspection limits](internals.md#hook-readiness-inspection) for cached approval and update limitations.

Starting during the original first-use turn requires a recent receipt matching the current helper revision, trusted hook inspection and the selected chat's current running turn. It shares the inspection budget; `start`/`rearm` continue to arming immediately on success. Explicit `activate` instead reports `start`. Missing, evicted, expired or unverifiable evidence falls back to `send-prompt` with an explanation. Diagnostics never consume receipts or enroll chats. Already-enrolled chats retain their genuine-prompt path even if inspection is unavailable. See [first-use evidence](internals.md#first-use-evidence).

## Garbage collection

```bash
/ABSOLUTE/SKILL/scripts/watch.py gc
```

Routine helper use already performs bounded cross-chat maintenance. `gc` requests a full sweep: reconcile registered executions and ownership, expire eligible definitions/receipts/markers, retry deferred service/notification cleanup, prune or repair the disposable first-use cache, and reclaim database space. Active work and pending delivery remain protected. Native calls are individually bounded, but a full sweep has no single short overall maintenance budget.

Cleanup is opportunistic, not a periodic daemon or boot task; it does not depend on chats acknowledging triggers. Failed native cleanup retains ownership for a later retry. Neither maintenance nor reboot recovery replays delivery or rearms old work. See [retention](internals.md#storage-and-retention) and [maintenance budgets](internals.md#maintenance-budgets).

## Delivery receipts and notifications

A trigger causes one queue-submission attempt. `queue_accepted` distinguishes acceptance from failed or uncertain submission; `wake_clean` distinguishes a clean resume request from a warning. A queued receipt or admitted event does not establish that a model turn ran or completed its intended work. Investigate actual task state before continuing. Open the chat manually if wake is unavailable; do not retry an uncertain submission and risk duplication. For persistence and recovery, see [delivery internals](internals.md#delivery-and-recovery).

Native notifications use the title `Codex Watch: <topic>`, a readable trigger explanation, a delivery status, and `Open chat: codex resume UUID`. A deadline says "The wait deadline was reached." A custom condition says `Condition met: <summary>`, falling back to a readable event name or "The watched condition was met." A condition execution/protocol error says "Monitoring the condition failed." Supplied topics and summaries retain their spelling; generated prose uses sentence capitalization and punctuation. Exact event identifiers, raw phases and diagnostics stay in the chat/receipt.

| Delivery outcome                              | Notification status                                                        |
|-----------------------------------------------|----------------------------------------------------------------------------|
| Chat message accepted; wake request succeeded | Codex was asked to resume working.                                         |
| Chat message accepted; wake unconfirmed       | Chat message queued. Open the chat to check whether Codex resumed working. |
| Submission failed                             | Chat message could not be sent. Open the chat to check.                    |
| Submission uncertain                          | Chat message delivery could not be confirmed. Open the chat to check.      |

An internal Watch failure says "Something went wrong. Open the chat to check what happened." and includes any known delivery result, without presenting a known successful delivery as a failure. Tracked persistent alerts and transient fallback alerts use the same presentation. Open the chat with the displayed command; if Codex is still idle, ask it to continue the approved task. Cancellation, supersession, and interruption discovered after reboot do not post desktop alerts. Notification-backend failures remain in receipts without recursively generating alerts.

Linux requests resident, non-expiring Freedesktop notifications through `gdbus`; persistence remains desktop-controlled. macOS uses `osascript`; enable alerts in macOS notification settings if desired. Neither adapter changes settings or installs dependencies. Notification failure does not undo queue delivery.

Notifications are an attention aid, not the durable delivery receipt. Clearing/replacement limitations are explained under [notification ownership](internals.md#notification-ownership).

## Troubleshooting

| Symptom                                                              | Next step                                                                                                                                                                                                  |
|----------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Starting is refused or `needs_prompt` is true                        | Follow `readiness.next_action`. False prompt readiness alone says nothing about hook trust. See [readiness results](#readiness-results).                                                                   |
| `plugin contents changed; hook approval required` appears            | Follow [updated-hook recovery](#updated-hooks-need-user-review). The user may need to close and resume the current chat to get the startup review prompt.                                                  |
| Native manager, queue command or notification backend is unavailable | Run [doctor](#doctor), follow its diagnostic and respect existing installation permissions. Do not bypass hook trust or install/reconfigure services to force a start.                                     |
| A condition fails or a stream ends before readiness                  | Inspect the receipt's diagnostics and check [protocol/failure rules](conditions.md#event-protocol-and-failures), timeouts and [execution context](conditions.md#files-dependencies-and-execution-context). |
| A message is queued but the chat stays idle                          | Check the queue/wake receipt and existing daemon availability; open the chat manually. Queue acceptance is separate from wake success.                                                                     |
| A delayed event is blocked                                           | Compare its ID with the current receipt. Cancelled, superseded, duplicate, modified and expired events are intentionally blocked; see [invalidation](internals.md#hooks-and-invalidation).                 |
| Work was interrupted after logout/reboot                             | Inspect the receipt and actual job state, then explicitly [rearm](workflow.md#rearm-or-replace-a-watch) if still authorized.                                                                               |
| Cleanup reports remaining diagnostics                                | Use [gc](#garbage-collection) when a full sweep is needed; failed cleanup ownership is preserved for retry.                                                                                                |

### Updated hooks need user review

`Hook failed` with `plugin contents changed; hook approval required` comes from Codex's [plugin-trust check](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/hooks/src/engine/plugin_trust.rs#L42), not from `watch.py`. Codex [rejects the hook before launching its command](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/hooks/src/engine/command_runner.rs#L230), so Watch cannot replace that failure text or display its own recovery message at that point.

Ask the user to review and trust the updated Toolkit hooks. If `/hooks` offers no review after the update, use the [close-and-resume procedure](workflow.md#review-updated-hooks). Watch's readiness diagnostic gives this guidance when fresh discovery reports an approval problem. Repeating helper commands does not approve the hooks.

## Command approvals

### When to offer

Offer maintenance of the [optional exact-path rule](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/plugins/installation.md#optional-auto-allow-the-watch-helper) only after Codex observes actual manual approval of a helper command, the user reports approving it, or the user explicitly requests rule maintenance. A sandbox-escalation request or command failure alone is not evidence that the user manually approved anything. Do not routinely inspect rules just because Watch is invoked or a rule might be missing. Do not repeat an offer declined in this chat unless the user requests it.

### Inspect and propose

When warranted, resolve the active `${CODEX_HOME:-~/.codex}/rules/default.rules`, the exact active installed `watch.py` path, and the actual command argv. Read the rules file if present and check existing coverage before proposing a change. Identify obsolete candidates by the same Codex home, marketplace, plugin, skill and helper, with only the version directory differing. Never match by filename alone.

| Existing policy                                                       | Proposed action                                                                                              |
|-----------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------|
| One plain equivalent obsolete exact-script `allow` rule               | Propose replacing its version-specific path with the active path.                                            |
| No matching helper rule and no existing coverage                      | Propose adding the exact active script-path `allow` rule.                                                    |
| A correct rule already covers the invocation                          | Add no duplicate. If approval still occurred, investigate the actual invocation and stricter policy instead. |
| Multiple candidates, customized restrictions or conflicting decisions | Explain the ambiguity and ask before choosing a change.                                                      |

Show the concrete rule-file path and proposed change before seeking acceptance. The rule covers all helper arguments, including custom OS-user conditions. Never broaden it to a directory, shell or Python interpreter. Codex executes the helper directly to match the rule. Hook trust through `/hooks` remains separate.

### Apply and verify

Edit only after the user accepts the concrete change. Re-read before writing and preserve unrelated rules and comments. If the correct rule appeared meanwhile, make no change. If the accepted proposal is no longer unambiguous, reconcile it with the user.

Validate the candidate and saved file against the intended command without executing it. For example, `codex execpolicy check --rules ~/.codex/rules/default.rules -- /EXACT/INSTALLED/PATH/watch.py status` tests the selected rules file. Substitute the actual rules path and command argv. Check the matching helper rule and final decision. Other active or managed policies may still require approval or forbid execution. Explain remaining restrictions rather than adding duplicate allows or relaxing stricter policy. See [Codex command rules](https://learn.chatgpt.com/docs/agent-configuration/rules).

Restart Codex after changing rules. A rule trusts the file at its literal path, not a content hash. Same-path refreshes retain that permission. These are instructions for an acceptance-controlled Codex edit, not an automatic rule manager or background check.
