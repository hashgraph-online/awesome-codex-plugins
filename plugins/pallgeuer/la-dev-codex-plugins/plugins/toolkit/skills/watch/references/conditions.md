# Watch condition interface

Read this when authoring a condition or troubleshooting a watch. Resolve `scripts/watch.py` from this installed skill, never an assumed checkout path. All helpers require only Python 3.6+ and its standard library; custom commands use their own installed runtime and dependencies.

## Conditions

Supply one condition, or none for a timer:

| Option                     | Execution and reuse                                                                                                |
|----------------------------|--------------------------------------------------------------------------------------------------------------------|
| `--probe-python FILE`      | Snapshot a self-contained UTF-8 Python file, up to 64 KiB; execute with the helper's interpreter in isolated mode. |
| `--stream-python FILE`     | Snapshot a Python event subscriber, using the stream protocol below.                                               |
| `--probe-argv JSON_ARRAY`  | Execute a command directly; retain its arguments and resolved executable for rearm.                                |
| `--stream-argv JSON_ARRAY` | Execute an event subscriber directly and retain its invocation.                                                    |

Python snapshots persist in the saved definition, so rearm does not require the original source file. They cannot import sibling files implicitly. For external dependencies, use argv pointing to durable files; the helper does not copy their dependency tree. New relative condition executables (including relative PATH entries) resolve under `--cwd`; a relative `--codex` executable resolves under the helper's launch directory. Executables are saved as absolute paths without changing symlink identity. Rearm retains those executables when `--cwd` changes unless a new command is supplied; relative command arguments continue to use the condition directory. No shell is implicit. Use read-only conditions within the task's authorization. Arbitrary custom code retains its normal OS permissions.

Polled commands print one JSON object and exit zero. The first probe runs immediately, then every `--poll` interval (default `30s`). `--probe-timeout` defaults to `20s`.

```python
import json
import pathlib

print(json.dumps({"ready": pathlib.Path("build-result.json").exists(), "trigger": "build-finished", "summary": "Result file available"}))
```

Stream commands remain open and print newline-delimited objects, flushing after each. `{"ready": false}` is optional pending/heartbeat output. The first ready event wins:

```json
{"ready":true,"trigger":"deployment-finished","summary":"Execution ended"}
```

`ready` must be boolean. Optional `trigger` is 1-64 ASCII letters, digits, dots, underscores or hyphens, beginning with a letter or digit; its default is `condition`. Custom trigger identifiers may also be `deadline` or `monitoring-error`; internal receipt metadata distinguishes their origin without changing the chat event. Optional `summary` is normalized to a single line and capped at 160 characters. Write it as a short, user-facing explanation of what happened; desktop notifications prefer it over the event identifier. Supplied topics and summaries retain their spelling and capitalization. Each record is at most 4096 bytes. Probe output has a 64 KiB limit; streams continuously drain stderr into a rolling 64 KiB tail, so cumulative stderr logging alone does not end monitoring. At most the last 4 KiB is retained as a diagnostic. Do not print logs to stdout. Stream pending records are drained rather than accumulated.

Protocol output must be valid UTF-8; blank lines are not JSON records. Stream errors retain a bounded stderr tail for diagnosis. Invalid output, nonzero exit, probe timeout, or stream EOF without a trigger immediately sends `monitoring-error`. No condition is retried or restarted. Stream lifetime follows the wall-clock deadline, including forward/backward clock adjustments; per-probe execution timeouts use monotonic time. The independent watcher checks its deadline and cancellation while custom code runs and terminates condition descendants when monitoring ends. Starting/rearming uses fresh runtime scratch space and the saved `--cwd` (default: initial working directory); custom persistent cursors must be managed explicitly outside that scratch space. A readiness test must identify the intended job/execution, rather than assuming a reused PID identifies it.

## Commands

```bash
python3 /ABSOLUTE/SKILL/scripts/watch.py activate
python3 /ABSOLUTE/SKILL/scripts/watch.py start --after 4h --label "Deployment" --probe-python /durable/ready.py
python3 /ABSOLUTE/SKILL/scripts/watch.py start --at 2026-12-06T09:00:00Z --label "System event" --stream-argv '["/absolute/event-subscriber", "--json"]'
python3 /ABSOLUTE/SKILL/scripts/watch.py rearm
python3 /ABSOLUTE/SKILL/scripts/watch.py rearm --after 1h
python3 /ABSOLUTE/SKILL/scripts/watch.py cancel
python3 /ABSOLUTE/SKILL/scripts/watch.py clear
python3 /ABSOLUTE/SKILL/scripts/watch.py deactivate
python3 /ABSOLUTE/SKILL/scripts/watch.py status
python3 /ABSOLUTE/SKILL/scripts/watch.py list
python3 /ABSOLUTE/SKILL/scripts/watch.py gc
python3 /ABSOLUTE/SKILL/scripts/watch.py doctor
```

Durations accept positive seconds or `s`, `m`, `h`, `d` suffixes. Absolute deadlines use whole-second RFC 3339 timestamps with `Z` or an explicit `HH:MM` offset. Deadlines include sleep and follow wall-clock adjustments; an overdue watcher fires after wake, without waking the machine. Rearm retains relative/absolute intent and refuses expired absolute deadlines. A new `start` replaces the definition; `rearm` can override deadline, label, directory, condition, polling interval, timeout, or Codex executable. Each arm gets a new UUID. Failed validation leaves an existing watch intact; a service launch failure after replacement leaves a failed receipt rather than restoring the superseded run.

## Operations

State is local to `${CODEX_HOME:-~/.codex}/toolkit/watchers/`: private SQLite state, small per-chat invalidation markers, and temporary private runtime directories. Ordinary prompts advance their marker before opening SQLite, so database contention cannot make an earlier event valid again. If a marker cannot be written while Watch state may exist, the prompt is blocked with an error; otherwise a database failure can warn while allowing the prompt. Explicit cancellation likewise writes its marker first. Owned paths are indexed before creation. Markers and their single fixed interrupted-write file are reaped together; expiry is serialized with activation and prompt updates. One saved definition and latest receipt are kept per chat. Definitions expire after 30 inactive days; completed receipts expire 30 days after completion without inspection or cancellation extending that timestamp. Admission enforces receipt age atomically even if housekeeping has not run. A watch running for over 30 days can still deliver a newly generated event. Payloads disappear when execution ends; later helper use reaps abandoned executions/registrations, expires definitions and receipts across chats, and reclaims database space. `clear` removes reusable code immediately; the small latest receipt remains until expiry or replacement so delayed events can be classified. State migrations have explicit additive revision numbers and run atomically with ownership backfills. The compatible layout major remains readable by already-running worker snapshots; unknown revisions fail without overwriting data. Read-only diagnostics do not migrate state. No transcripts, credentials, or full shell environment are saved. The worker forwards only PATH, locale, desktop-session variables, and its pinned Codex home; custom commands needing other environment must arrange it explicitly, without embedding secrets in saved arguments.

Enrollment is explicit: `activate` is idempotent and never resets an existing watch or readiness. A new enrollment requires the trusted hook to observe a subsequent real ordinary prompt. Unenrolled hooks do not create or write Watch state. `clear` preserves enrollment; `deactivate` cancels and forgets reusable code and removes enrollment. Enrollment expires after 30 inactive days while active work and pending delivery are protected.

Hooks run synchronously before prompts. A whole JSON object containing the exact integer marker `"toolkit_watch":1` is reserved for Watch events, even with extra fields such as a question. Ordinary prompts, including ordinary text containing event JSON, invalidate the current generation. Reserved envelopes must exactly match the current receipt and be unconsumed. Invalid, modified, old, cancelled, duplicate, and expired events are blocked before model work. Invalidation preserves completed queue/wake outcomes and any late delivery results instead of replacing their phase with cancelled. Watch event admission fails closed. Ordinary prompts may proceed after a database error only when their independent invalidation marker was written safely, or when there was no existing Watch state. Hooks add no ordinary model context and do not cancel on turn end or compaction. Review/trust them through `/hooks`; changed hook code requires renewed trust. Arming requires the current `UserPromptSubmit` hook revision to have executed in this chat; session startup alone does not establish readiness. Keep the hooks enabled while using Watch; that check cannot prevent someone disabling them later.

The worker submits one compact JSON event using `codex queue --thread UUID --message TEXT --resume`. No workflow instructions or raw condition output are appended. Receipt fields distinguish queue acceptance, a clean wake request, submission failure, and uncertainty. CLI exit zero with a resume warning still means queued; it does not prove a model turn ran. No submission is retried, including timeout cases where acceptance is uncertain. Transient SQLite locks are retried while independent generation markers preserve cancellation and replacement. Observed triggers and delivery/notification outcomes are journaled privately until persistence succeeds; permanent storage errors independently attempt a failure record and a current-generation alert. Successfully posted alerts retain ownership journals. If journaling is unavailable, the fallback requests a transient alert (ten seconds on Linux); native desktop settings, especially macOS notification style, still control presentation. Recovery never replays queue delivery after worker death or reboot. Open the chat manually if necessary. Automatic wake requires an existing daemon; the helper neither starts nor reconfigures one. Only local Codex sessions are supported in this version.

Ubuntu 18.04+ uses transient systemd user services; macOS 14+ uses one-shot launchd jobs outside login-start directories. Missing managers cause an explicit failure, without detached-process fallback. On macOS, each custom-condition attempt is also a separately tracked one-shot launchd job. Its supervisor checks the watcher service, cancellation marker, and deadline; an absent watcher ends the condition. Every command uses a process-group guardian that keeps its group ID reserved until cleanup and selects on controller-pipe closure and POSIX child-exit notification, with a five-second fallback check. It terminates descendants if the controller dies. Native condition ownership and payloads remain tracked until result consumption and confirmed service removal. Neither service restarts, survives reboot, nor installs startup automation. Terminal closure is supported; desktop logout or manager shutdown can interrupt execution. External SIGTERM/SIGINT before delivery is recorded as interruption, distinct from deliberate generation cancellation; already known delivery outcomes remain intact. A later helper invocation reports interrupted watches without queueing old work or rearming them. `rearm` is an explicit new start.

Notification ownership is carried across successive rearms. Confirmed clearing records a short-lived ownership acknowledgment so stale execution copies cannot clear a reused desktop ID; these acknowledgments expire automatically after 30 days. Failed service removal retains execution ownership for later maintenance rather than deleting its retry record.

Native notifications use the title `Codex Watch: <topic>`, a readable trigger explanation, a delivery status, and `Open chat: codex resume UUID`. A deadline says "The wait deadline was reached." A custom condition says "Condition met: <summary>", falling back to a readable event name or "The watched condition was met." A condition execution/protocol error says "Monitoring the condition failed." Supplied topics and summaries retain their spelling; generated prose uses sentence capitalization and punctuation. Exact event identifiers, raw phases and diagnostics stay in the chat/receipt.

| Delivery outcome                              | Notification status                                                        |
|-----------------------------------------------|----------------------------------------------------------------------------|
| Chat message accepted; wake request succeeded | Codex was asked to resume working.                                         |
| Chat message accepted; wake unconfirmed       | Chat message queued. Open the chat to check whether Codex resumed working. |
| Submission failed                             | Chat message could not be sent. Open the chat to check.                    |
| Submission uncertain                          | Chat message delivery could not be confirmed. Open the chat to check.      |

An internal Watch failure says "Something went wrong. Open the chat to check what happened." and includes any known delivery result, without presenting a known successful delivery as a failure. Tracked persistent alerts and transient fallback alerts use the same presentation. Open the chat with the displayed command; if Codex is still idle, ask it to continue the approved task. Cancellation, supersession, and interruption discovered after reboot do not post desktop alerts. Notification-backend failures remain in receipts without recursively generating alerts.

Linux requests resident, non-expiring Freedesktop notifications through `gdbus`; persistence remains desktop-controlled. macOS uses `osascript`; enable alerts in macOS notification settings if desired. Neither adapter changes settings or installs dependencies. Notification failure does not undo queue delivery. Linux notification IDs are scoped to the bus and unique notification-server owner before clearing/replacement; macOS does not promise programmatic clearing or replacement. Notifications are an attention aid, not the durable delivery receipt.

Cancellation invalidates a generation immediately; monitoring checks cancellation at intervals of up to five seconds. Workers wake earlier for probes and deadlines. An already-started queue submission may finish after cancellation; hooks block its obsolete event. Notification clearing has a one-second shared budget and failed clearing is queued for later housekeeping. Posting and clearing use one private lock so cleanup cannot close a concurrently replaced notification. Automatic cross-chat maintenance reads indexed batches, advances each item before external work, and uses a one-second work budget; session-start maintenance gets two seconds. Targeted cancellation runs first. Explicit `gc` performs a full sweep with bounded individual native calls. `doctor` does not run cleanup. Prompt hooks share one four-second internal budget including marker locks and notification cleanup; session hooks share eight seconds, leaving headroom below their external timeouts.

Queue delivery uses the durable Watch state directory, so removal of the condition directory does not prevent returning to the chat.

Use `doctor` for prerequisite checks and `status`/`list` for receipts. Cancel/clear watches before disabling or removing Toolkit. The watcher only monitors: it neither guarantees survival of the underlying command nor interprets its result as permission for further work.
