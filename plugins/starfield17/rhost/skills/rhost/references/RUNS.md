# Recoverable execution (Runs)

Use a Run for any non-interactive command that takes more than a few seconds or must survive CLI/MCP exit, timeouts, or SSH drops (builds, test suites, package installs, training jobs). Quick one-off probes belong in foreground [`exec`](CLI.md#foreground-execution); interactive shells and REPLs belong in [sessions](SESSIONS.md).

Each Run spawns an independent remote monitor process backed by durable files under the private native helper namespace. No daemon, scheduler, or remote Python is required, and the helper prepares itself automatically on first launch.

## Everyday workflow (caller-assisted defaults)

Omit `--generation` and `--key` in normal work—`rhost` prepares the namespace, draws a key from the remote clock, and tracks the Run in the local caller ledger.

```bash
# Start a durable Run (--tag deduplicates retries of the same intent; default --ttl 1h)
rhost run start gpu --tag build-check --cwd '~/work/project' --command 'make check' --json

# Stream output until exit (local timeout/Ctrl-C stops watching—never kills the Run)
rhost run wait gpu '<run-id>' --timeout 10m --stream
```

- `run wait` exits with the remote command's exit status when it completes. Use `--json` for the structured terminal snapshot or `--stream` for raw stdout/stderr.
- Reusing an active `--tag` with a different command/payload fails locally with `RUN_CONFLICT` before opening SSH.
- Need to detach immediately and check later? `run start` already defaults to `--wait 0` and returns the `run_id` right away.

## Observing, reading, searching, and signaling

### Watch without downloading full logs

```bash
rhost run watch gpu '<run-id>' --wait 30s --json
```

Without stream offsets, `watch` returns only `status`, `completion`, and byte counters—ideal for polling without burning context window. To stream bounded base64 log pages as you watch, pass `--stdout-since`, `--stderr-since`, or `--max-bytes` (default 4096 bytes/stream, starting at 0; use `last` or the returned `next` cursor to resume).

### Focused log reads and literal search

```bash
# Tail or slice a single stream (--format text|base64; default is bounded tail)
rhost run read gpu '<run-id>' --output-stream stderr --max-bytes 4096 --json
rhost run read gpu '<run-id>' --output-stream stdout --since 0 --until 16384 --format text --json

# Search retained logs with context lines
rhost run search gpu '<run-id>' --output-stream stderr --pattern 'ERROR' --max-matches 20 --context-lines 2 --json
```

- Continue `run search` with `--since <data.next>` and the same `--until` to scan a fixed window. `text` requires valid UTF-8; `base64` preserves arbitrary bytes.
- Legacy `run poll` remains available when you want both streams in one call.

### Signal and stop a live Run

```bash
rhost run signal gpu '<run-id>' --sig TERM --json   # INT | TERM | KILL
```

Signals are delivered only by the live monitor process. If the leader has already exited or the monitor is gone, `run signal` refuses rather than signaling a stale PID/PGID.

## Interpreting Run evidence

- **`data.run.status`**: `accepted`, `starting`, `running`, `exited`, or `lost`. Only `exited` carries `data.run.completion.exit_code` or `.signal`.
- **`ok: true` means observation succeeded**, even if the child exited nonzero—always inspect `data.run.completion`.
- **Stream objects (`data.stdout`, `data.stderr`)**: each carries `from`, `next`, `observed_bytes`, `content_base64`, displayed `content`, `open`, `incomplete`, and `unavailable_after` (bytes discarded past the 64 MiB/stream retention cap).
- **Cursors count raw source bytes.** Never compute offsets from displayed text length; always advance using `next`.
- **Leader exit ≠ stream EOF.** A child can exit while a descendant still holds stdout/stderr open (draining up to 2s after leader exit), and conversely stream closure does not guarantee whole-tree completion.
- **Never turn missing evidence into success or a free retry.** `lost`, SSH failure, or missing output never permits starting a second side effect.

## Run matrix

Run one pinned working tree across 1–32 hosts in parallel:

```bash
rhost run --at project --hosts gpu,staging --command 'make check' --json
rhost run matrix --at '<tree-hash>' --hosts gpu,staging --subdir build --detach --command 'make test' --json
```

Shared launch flags match `run start` (`--argv-json`, `--shell`, `--login`, `--env`, `--inherit-env`, `--deadline`, `--containment`, `--tag`, `--ttl`, `--timeout`, `--max-bytes`, `--detach`/`--no-wait`, `--json`). `--subdir` must be relative with no `..` or NUL.

Preflight is **fail-closed** before any host starts:

1. Local policy is checked for every host (`POLICY_DENIED`, `submission: "not_submitted"` on first violation).
2. The pushed tree is resolved on every host: missing metadata fails with `TREE_NOT_FOUND`; mismatched `tree_hash` across hosts (or against a pinned hash) fails with `TREE_MISMATCH`.

Accepted work fans out across up to 8 hosts in parallel via normal recoverable Runs. By default the command waits for all hosts (local timeout/interrupt stops observation only); `--detach`/`--no-wait` returns per-host `run_id` and `generation` immediately.

The envelope is hostless (`host` omitted) with `data.hosts[]` in requested order (`host`, `ok`, `remote_path`, `tree_hash`, `generation`, `run_id`, `status`, `exit_code`, `signal`, `stdout`, `stderr`, truncation flags, `error`) and `data.failed`. Exit code is `0` when `data.failed == 0`, else `255`.

## MCP submission (`rhost_run`)

```json
{"host":"gpu","action":"start","idempotency_tag":"project-test","cwd":"~/work/project","program":{"argv":["make","test"]}}
```

- Use the returned `run_id` with `action: "wait"` or `"watch"`, passing `stdout_since: "last"` / `stderr_since: "last"` to resume from locally retained cursors.
- Pass optional `tree` on `action: "start"` to pin a pushed tree, or use `action: "matrix"` with `hosts` + `tree` for multi-host runs:

```json
{"action":"matrix","hosts":["gpu","staging"],"tree":"project","program":{"argv":["make","test"]}}
```

## Run containment

By default, `--containment pgid` manages the child's process group (descendants that escape the group are not contained).

On Linux with an operator-delegated cgroup v2 subtree, pass `--containment cgroup` (JSON `"containment": "cgroup"`) and set `RHOST_CGROUP_ROOT` to the absolute remote subtree path (either in the helper environment or your local invocation):

- The SSH account needs permission to create the Run leaf, move the child into it, and write `cgroup.kill`. Otherwise execution refuses up front with `CONTAINMENT_UNAVAILABLE`.
- `data.run.containment` reports the active mode; `data.run.containment_populated` reports last observed membership (boolean or `null`).
- `INT` and `TERM` signal the live leader's process group; `KILL` and remote `--deadline` escalation kill the whole cgroup leaf (the monitor stays outside the leaf).

## Environment and reproducibility

- Environment inheritance defaults to `true` (`--inherit-env` makes it explicit). For reproducible commands, use absolute executable paths and explicit `--env KEY=VALUE`.
- Shell programs use `--command`, an absolute `--shell` (default `/bin/sh`), and optional `--login`. `argv` execution loads no shell profile.

## Explicit identity, cross-client recovery, and pruning

Use explicit `--generation` and `--key` when a retry or observation must work from a different client or without the local caller ledger:

```bash
rhost helper prepare gpu --json   # returns generation, remote_time_unix, boot_id, helper SHA
rhost helper status gpu --json    # read-only; refuses an absent namespace
```

Generate a key before submitting: `<expiry-unix-seconds>-<64-lowercase-hex-random-chars>` (expiry derived from remote time, at most 7 days ahead), and retain `(generation, key, payload)`:

```bash
rhost run start gpu --generation '<generation>' --key '<expiring-key>' \
  --cwd '~/work/project' --argv-json '["/bin/sh","-c","printf finished"]' \
  --wait 10s --deadline 30m --json
rhost run poll gpu '<run-id>' --generation '<generation>' \
  --wait 30s --stdout-since 0 --stderr-since 0 --max-bytes 4096 --json
rhost run list gpu --generation '<generation>' --limit 64 --json
rhost run prune gpu --generation '<generation>' --json
```

- **Safe deduplication**: an uncertain submission can be retried *only* with the exact same still-valid `(generation, key, payload)`. A modified payload returns `IDEMPOTENCY_CONFLICT`; after expiry, poll the existing Run instead of resubmitting. Replacing/restoring the remote namespace invalidates old deduplication history.
- **Listing & pruning**: `run list` returns a paginated `{items, next_cursor}` object (1–256 items/page). `run prune` removes only eligible expired completed records; there is no background GC or auto-restart. See [FILES.md](FILES.md#state-discovery-and-retention) for full namespace usage and prune previews.
