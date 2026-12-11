# Watch trigger authoring

Read this to choose or code a custom condition. For activation and lifecycle commands, use [workflow](workflow.md); for diagnosis, use [operations](operations.md). The helper requires only Python 3.6+ and its standard library; external commands use their own installed runtime and dependencies.

- [Choose a condition](#choose-a-condition)
- [Write a polled probe](#write-a-polled-probe)
- [Write an event stream](#write-an-event-stream)
- [Watch system events](#watch-system-events)
- [Event protocol and failures](#event-protocol-and-failures)
- [Files, dependencies, and execution context](#files-dependencies-and-execution-context)

## Choose a condition

Supply one condition, or none for a deadline-only wait. Every watch still requires a [deadline](workflow.md#deadlines). Use a probe for a testable state, or a stream for a long-lived subscriber that emits readiness when an event arrives.

| Option                     | Execution and reuse                                                                                                |
|----------------------------|--------------------------------------------------------------------------------------------------------------------|
| `--probe-python FILE`      | Snapshot a self-contained UTF-8 Python file, up to 64 KiB; execute with the helper's interpreter in isolated mode. |
| `--stream-python FILE`     | Snapshot a Python event subscriber, using the stream protocol below.                                               |
| `--probe-argv JSON_ARRAY`  | Execute a command directly; retain its arguments and resolved executable for rearm.                                |
| `--stream-argv JSON_ARRAY` | Execute an event subscriber directly and retain its invocation.                                                    |

## Write a polled probe

Polled commands print one JSON object and exit zero. The first probe runs immediately, then every `--poll` interval (default `30s`). `--probe-timeout` defaults to `20s`. Pending probes emit `{"ready": false}`; a ready record triggers the watch.

For example, check a result file belonging to the intended execution:

```python
import json
import pathlib

print(json.dumps({"ready": pathlib.Path("build-result.json").exists(), "trigger": "build-finished", "summary": "Result file available"}))
```

```bash
/ABSOLUTE/SKILL/scripts/watch.py start --after 4h --label "Build monitoring" --probe-python /durable/ready.py
```

Choose a result path or job identity specific to the intended run; an old file or reused PID is not evidence that the current job finished. Keep the condition within existing authorization.

## Write an event stream

Stream commands remain open and print newline-delimited objects, flushing after each. `{"ready": false}` is optional pending/heartbeat output. The first ready event wins:

```json
{"ready":true,"trigger":"deployment-finished","summary":"Execution ended"}
```

A subscriber's callback can emit a record with this integration fragment:

```python
import json


def report_ready(summary):
    print(json.dumps({"ready": True, "trigger": "event-received", "summary": summary}), flush=True)
```

Connect that function to your actual event source; the fragment alone is not a subscriber. For a self-contained Python subscriber, use `--stream-python FILE`. Use `--stream-argv JSON_ARRAY` for an external subscriber or adapter that already emits the Watch protocol. See [system events](#watch-system-events) for the adapter boundary.

## Watch system events

System events use the same probe/stream interfaces; Watch has no built-in catalog of native event subscriptions. Choose a probe when a portable state check is sufficient. Choose a stream when an existing OS/application event source can notify a subscriber.

An event-source adapter subscribes to the source, selects the event relevant to the intended task, and emits a ready JSON record with a concise user-facing summary. If a native command emits another format, write an adapter rather than passing its raw output to Watch. An already protocol-compatible producer can be used directly with argv, for example:

```bash
/ABSOLUTE/SKILL/scripts/watch.py start --after 4h --label "System event monitoring" --stream-argv '["/absolute/event-subscriber", "--json"]'
```

That path represents an existing protocol-compatible subscriber, not a tool supplied by Watch. Verify the source, executable, dependencies and desktop-session access on the actual host. OS-specific subscriptions belong in the condition; do not assume one native command works on both Linux and macOS or install dependencies without authorization. External dependencies use [argv execution](#files-dependencies-and-execution-context).

## Event protocol and failures

`ready` must be boolean. Optional `trigger` is 1-64 ASCII letters, digits, dots, underscores or hyphens, beginning with a letter or digit; its default is `condition`. Custom trigger identifiers may also be `deadline` or `monitoring-error`; internal receipt metadata distinguishes their origin without changing the chat event. Optional `summary` is normalized to a single line and capped at 160 characters. Write it as a short, user-facing explanation of what happened; desktop notifications prefer it over the event identifier. Supplied topics and summaries retain their spelling and capitalization. Each record is at most 4096 bytes. Probe output has a 64 KiB limit; streams continuously drain stderr into a rolling 64 KiB tail, so cumulative stderr logging alone does not end monitoring. At most the last 4 KiB is retained as a diagnostic. Do not print logs to stdout. Stream pending records are drained rather than accumulated.

Protocol output must be valid UTF-8; blank lines are not JSON records. Stream errors retain a bounded stderr tail for diagnosis. Invalid output, nonzero exit, probe timeout, or stream EOF without a trigger immediately sends `monitoring-error`. No condition is retried or restarted. Stream lifetime follows the wall-clock deadline, including forward/backward clock adjustments; per-probe execution timeouts use monotonic time. The independent watcher checks its deadline and cancellation while custom code runs and terminates condition descendants when monitoring ends.

## Files, dependencies, and execution context

Python snapshots persist in the saved definition, so rearm does not require the original source file. They cannot import sibling files implicitly. For external dependencies, use argv pointing to durable files; the helper does not copy their dependency tree. New relative condition executables (including relative PATH entries) resolve under `--cwd`; a relative `--codex` executable resolves under the helper's launch directory. Executables are saved as absolute paths without changing symlink identity. Rearm retains those executables when `--cwd` changes unless a new command is supplied; relative command arguments continue to use the condition directory. No shell is implicit. Use read-only conditions within the task's authorization. Arbitrary custom code retains its normal OS permissions.

Starting/rearming uses fresh runtime scratch space and the saved `--cwd` (default: initial working directory); custom persistent cursors must be managed explicitly outside that scratch space. A readiness test must identify the intended job/execution, rather than assuming a reused PID identifies it.

The worker forwards only PATH, locale, desktop-session variables, and its pinned Codex home; custom commands needing other environment must arrange it explicitly, without embedding secrets in saved arguments.

For process-group cleanup and supervised ownership, read [process supervision](internals.md#process-supervision-and-interruption); for saved-code expiry, read [storage and retention](internals.md#storage-and-retention).

## Commands

Lifecycle commands are documented in [workflow](workflow.md); inspection and maintenance commands are documented in [operations](operations.md).

## Operations

For diagnostics and delivery outcomes, read [operations](operations.md). For hooks, supervision, recovery and retention, read the relevant [internals section](internals.md).
