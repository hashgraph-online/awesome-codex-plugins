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

## Streaming condition wakeup (`--until-match`)

Wait for a readiness log line without killing or interrupting the detached remote Run:

```bash
# Start a server and wake as soon as stdout or stderr matches a literal pattern
rhost run start gpu --wait 30s --until-match 'Serving HTTP' --command 'python3 -u -m http.server 8080' --json

# Or wait on an existing Run with a POSIX ERE regex on stderr, resuming after a prior cursor
rhost run wait gpu '<run-id>' --timeout 60s --until-match 'listening on :[0-9]{4}' \
  --match-regex --match-stream stderr --from-offset last --json
```

- **Flags & JSON/MCP fields**: `--until-match <pattern>` (`until_match`, 1–4096 bytes, no CR/LF/NUL), `--match-mode fixed|regex` (`match_mode`, default `fixed`; CLI shorthand `--match-regex`), `--match-stream stdout|stderr|both` (`match_stream`, default `both`), and on `run wait`, `--from-offset <bytes|last>` (`from_offset`, mutually exclusive with `--stdout-since`/`--stderr-since`) or existing `--stdout-since`/`--stderr-since` cursors.
- **On match**: returns immediately (`ok: true`, CLI exit `0`) while the remote Run stays alive, with `data.match` (`matched: true`, `pattern`, `mode`, `stream`, raw byte `offset`, `next` cursor right after the matched line, bounded `line` up to 1024 bytes, `truncated`) and advances `data.<stream>.next` and the caller ledger to `match.next` so subsequent `last` waits continue strictly after the matched line.
- **Exit or timeout before match**: if the Run finishes before matching, returns `ok: true` with `data.match.matched: false` and terminal status/exit code; if `run wait --timeout` expires while still running, returns `ok: false` (`REMOTE_COMMAND_TIMEOUT`, exit `124`) with the latest running snapshot, `data.match.matched: false`, and preserved `next` cursors; if `run start --wait` expires while still running, returns `ok: true` with `run.status: "running"`, `data.match.matched: false`, and preserved cursors.
- **Pre-SSH refusals (`USAGE_ERROR`)**: invalid POSIX ERE regex, empty pattern, `--until-match` on a non-waited `run start` (`wait_ms: 0` or omitted `--wait`), `run wait --timeout 0`, modifier flags without `--until-match`, or combining `until_match` with `lazy`/`egress_via_local`.

If a matched start confirms submission and subsequent observation fails,
recover with `data.run.generation` and `data.run.run_id`. The snapshot has
`data.stale: true`. Resume observation with `run wait` to avoid a duplicate launch.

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
- Optional cgroup v2 limits require `--containment cgroup` (otherwise refused before SSH with `CONFIG_INVALID`):
  - `--memory-max <bytes-or-size>` (JSON `memory_max_bytes`, e.g. `64M`, `64MiB`, `67108864`): writes `memory.max` (and sets `memory.swap.max` to `0` when present).
  - `--cpu-max <percent-or-quota>` (JSON `cpu_max_percent` `1..=100000`, e.g. `50%`, `200%`, or `"50000 100000"`): writes `cpu.max` as `<N*1000> 100000`.
  - `--pids-max <int>` (JSON `pids_max` `1..=4194304`): writes `pids.max`.
- If any requested controller is not delegated or cannot be applied to the leaf, execution refuses before exec with `CONTAINMENT_UNAVAILABLE`—limits are never silently ignored.
- `data.run.containment` reports the active mode; `data.run.containment_populated` reports last observed membership (boolean or `null`).
- `INT` and `TERM` signal the live leader's process group; `KILL` and remote `--deadline` escalation kill the whole cgroup leaf (the monitor stays outside the leaf).

## Unprivileged network isolation

Pass `--network none` (JSON `"network": "none"`; default `"inherit"`) to isolate a Linux Run in an unprivileged user + network namespace (`CLONE_NEWUSER` + `CLONE_NEWNET`) with only a private loopback interface and zero external or host-loopback routes:

- Works with `--ephemeral`, `--containment cgroup` (and resource limits), and `--egress-via-local`.
- With `--egress-via-local --egress-allow <host:port>`, the RH02 tunnel owns a private loopback listener inside the isolated namespace. The listener closes when the waited start ends or disconnects, even if the Run continues.
- Non-Linux hosts or Linux hosts where unprivileged user/network namespaces are disabled refuse before execution with `UNSUPPORTED` and never fall back to host networking.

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

## Live autopsy and terminal resources

`rhost run autopsy gpu "$run_id" --json` samples Linux process membership, parent IDs, resident memory, wait channels and pipe or socket descriptors. Match `data.live.links[].peer_pids` against `data.live.processes[].pid`. TCP addresses use kernel hexadecimal notation. Open descriptors identify possible peers. The snapshot cannot prove a particular blocking syscall. It covers at most 128 processes and 512 descriptors. Check `partial` for limits or inaccessible entries. PGID sampling excludes descendants that left the group.

After leader exit, `live` is null. `data.run.resources.rusage` records CPU microseconds and peak RSS in KiB. Delegated cgroup Runs also report available `memory_peak_bytes`, `memory_events` (`oom`, `oom_kill`, `high`), and `cpu_stat` (`usage_usec`, `user_usec`, `system_usec`, `nr_throttled`, `throttled_usec`) at leader exit. Unavailable counters are null. `data.run.resources.oom_killed` is `true` only when cgroup `memory.events` recorded `oom_kill > 0`, distinguishing kernel OOM killer termination from ordinary `SIGKILL` (a signal alone never sets `oom_killed`).

## Waited local egress

```bash
rhost run start gpu --wait 30s --egress-via-local --egress-allow example.org:443 --command 'curl -fsS https://example.org/' --json
```

Use a trusted remote host. Other users on that host can reach the temporary
loopback listener. The local client accepts one explicitly authorized DNS name
or IPv4 address and TCP port. HTTP absolute requests and CONNECT use this
destination. HTTP connections request close after a response. The client sets
no upstream credentials. The child receives HTTP_PROXY, HTTPS_PROXY, ALL_PROXY
and their lowercase variants. Tools that ignore these variables or honor
NO_PROXY may still connect directly.

The proxy requires a positive start wait (up to five minutes). It closes on
leader exit, wait expiry, cancellation or client disconnect. The ordinary
remote Run can outlive observation. Polling or retrying cannot restore its proxy.
MCP and request clients use `egress_via_local`, `egress_allow` and `wait_ms`.

## Ephemeral Runs

```bash
rhost run start gpu --cwd '~/work/project' --ephemeral --wait 30s --command 'make generate' --json
rhost run poll gpu '<run-id>' --json
# Inspect staged overlay changes and unified diff hunks before deciding
rhost run diff gpu '<run-id>' --max-bytes 8192 --json
rhost run diff gpu '<run-id>' --path src/generated.rs --offset-bytes 0 --max-bytes 8192 --json
# Review data.receipt and diff, then choose one
rhost run discard gpu '<run-id>' --json
rhost run apply gpu '<run-id>' --json
```

With either scoped option, `rhost run gpu` is shorthand for `rhost run start gpu`.

Use an explicit project directory outside helper state. Linux must permit
unprivileged user and mount namespaces and a private overlayfs mount.
A failed probe returns `UNSUPPORTED` before exec. The overlay covers the
resolved cwd only. Commands retain account access elsewhere and inherit the
network by default. Use `--network none` for isolation. Use trusted programs and avoid background writers.

An exited start or poll includes a Blast-Radius Receipt in `data.receipt`.
Its `ephemeral_id` equals the Run ID. Inspect `exit_code` (null for a signal),
`changes` with relative paths, operations and signed byte deltas, `truncated`
and `incomplete`. Directory changes count as zero payload bytes. The receipt
records content and mode differences at leader exit, up to 256 entries.
Incomplete stages can only be discarded. The receipt remains historical
after a decision. Decide before expired Run state is pruned.

Before `apply` or `discard`, call `rhost run diff` (request `run.diff`, MCP
`rhost_run` action `diff`) to inspect the retained overlay (`upper` vs `lower`)
read-only without mutating the working directory or stage. It returns bounded
structured `changes` (`added`, `modified`, `deleted`, entry `kind`, `binary`,
`whiteout`, `before_bytes`, `after_bytes`, `byte_delta`; up to 256 entries)
and bounded unified diff hunks in `data.diff` respecting `--max-bytes` (default
8192, min 4, max 1048576). Use `--path <relpath>` to restrict to one relative file or
directory subtree, and resume truncated diffs with `--offset-bytes <data.coverage.next>`
(or execute `data.coverage.next_request`) while `data.coverage.more` is true.
Non-ephemeral Runs and non-Linux hosts refuse with `UNSUPPORTED`; running or
already finalized (`applied`/`discarded`) Runs refuse with `STATE_UNAVAILABLE`;
offsets past the end refuse with `OUTPUT_RANGE_UNAVAILABLE`. Respects
`--generation` and `--if-boot-id`.

Inspection refuses subtrees that overlap denied paths and older stages
without a recorded lower-directory identity. A change to root permissions
appears as `.`. File comparisons and hunks share a 64 MiB read budget per
request, with a 2 MiB limit per file side. Check `data.incomplete` before
relying on the result, since unreadable or oversized files can omit changes.

Use a small project on the same filesystem as the private Run state for
atomic apply. The snapshot supports up to 4096 entries including the root,
48 nested levels and 64 MiB of regular files. Use account-owned files and
directories with the primary group, UTF-8 names, ordinary permissions and
no extended attributes, symlinks, hard-linked files or special files.
Apply verifies both the staged tree and the original tree before exchanging
directory names atomically. Drift returns `FILE_CONFLICT`. Quiesce writers
during apply because the final check and exchange are distinct system calls.
Existing open descriptors still refer to old inodes. MCP actions `diff`, `apply` and
`discard` take `run_id`, as do requests `run.diff`, `run.apply` and `run.discard`.

## Lazy workspaces

Run a short command against a local directory without pre-uploading its contents.

```sh
rhost run start gpu --lazy ./project --wait 30s --command 'cat input > output' --json
```

For `run.start` and MCP `rhost_run` action `start`, set `lazy` to the local directory
and `wait_ms` to 1–300000. Use pgid containment. The workspace supplies the cwd
and owns the channel, so omit cwd, tree, subdir, ephemeral and local egress.
The Linux client (x86-64 or arm64 with procfs) indexes metadata for totals.
The remote Linux helper requires usable `/dev/fuse` and `fusermount3`. A failed
mount returns `UNSUPPORTED` before execution. No packages are installed.

Only share a directory whose contents the destination may read. This includes
hidden and Git-ignored files. The provider skips symlinks, special files, names
`.env`, `.ssh`, `.aws` and the `.pem` suffix. Keep sources stable during the Run.
The helper requests directory pages and 64 KiB file blocks over private RH02.
Reads can include kernel read-ahead. The scratch cache and all workspace writes
expire at leader exit, wait expiry, cancellation or disconnect. The monitor keeps
running. Further workspace I/O can fail. Use a remote deadline to bound execution. Absolute paths and paths outside the mount still access
the remote system. This feature provides no command sandbox.

Read `data.receipt.workspace` on an exited start or poll. Compare `fetched_files`
and `fetched_bytes` with `total_files` and `total_bytes`. Counts measure file
payload and exclude metadata and framing. `changes` lists up to 256 additions,
modifications and deletions with byte deltas. Check `truncated` and `incomplete`.
Lease loss before leader exit marks the receipt incomplete. The receipt survives reconnect. There is no apply, discard or pull of workspace
contents. Use a fresh Run key to execute again after local edits.

The filesystem supports regular files, directory listing, mkdir, rmdir, reads,
writes, truncation and unlink. Workflows requiring rename, links or extended
attributes are outside this subset. Paths must be UTF-8. The client indexes up
to one million entries, 128 levels and 4095 path bytes. The mount tracks up to
131072 nodes and 262144 scratch blocks per Run.
