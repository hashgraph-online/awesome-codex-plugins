# Recovering from failed calls

Always branch on `ok`, `error.code`, `error.retryable`, `error.recovery`, and operation `data`—never on English error prose. Missing evidence stays unknown; never assume success or safe replay.

Schema v10 includes `error.recovery` with:

- `stage`: `validation`, `preparation`, `submission`, `execution`, `observation`, `operation`, `policy`, or `unknown`
- `submission`: `not_submitted`, `may_have_submitted`, or `confirmed` (note: confirmed submission does not imply successful completion)
- `action`:
  - `retry_request`: safe when nothing was submitted
  - `retry_observation`: safe to repeat a read/poll
  - `retry_same_request`: safe only with the unchanged retained Run/changeset identity and payload
  - `inspect_state`: check remote state first—never replay blindly

Note that private helper cache preparation may happen even when the requested capability stays `not_submitted`. Run `rhost version --json` and `rhost <command> --help` to confirm the installed binary matches this table (`make check` verifies every schema `error.code` appears here).

## Input and internal errors

- `USAGE_ERROR`: local CLI/schema mistake (missing/unknown/conflicting flags, unusable `--command`, or refused operation like `session attach`). Nothing ran remotely—fix the invocation instead of retrying unchanged.
- `CONFIG_INVALID`: invalid value (whitespace-only command, bad env/path/manifest, wrong-side transfer operand, unsafe local cache/state dir) or a remote input refusal such as a duplicate session name. Not retryable; inspect evidence before changing input. If local cache/state paths are unusable, relocate both to private writable directories:

  ```bash
  scratch=$(mktemp -d)
  export RHOST_CACHE_DIR="$scratch/cache" RHOST_STATE_DIR="$scratch/state"
  ```

- `INTERNAL`: local invariant failure (nonce/capture/render error). Not retryable and proves nothing about remote state—preserve `error.message`, inspect remote state before resubmitting, and report the bug.

## Local refusals before SSH

- `PRECONDITION_REQUIRED`: a mutating file call omitted `if_hash` and the local caller ledger has no observed SHA-256 for that host and path (`stage: "validation"`, nothing submitted). Read the file first or pass `--if-hash` from a fresh read.
- `UNSUPPORTED_MEDIA`: `fs read --format image` saw bytes that do not match PNG, JPEG, GIF, or WebP magic headers. Inspect the path or use `--format auto` / `--format text`.
- `POLICY_DENIED`: blocked by local `policy.toml` before SSH (`stage: "policy"`, `submission: "not_submitted"`). Adjust the request or policy deliberately—do not bypass it with raw shell commands.

## Execution and transport

- `SSH_UNREACHABLE`: connection failed (may be retryable for read-only work, never proof that an earlier mutation can be replayed). If the local sandbox blocked outbound SSH, fix local network permission first.
- `SSH_AUTH_FAILED`, `HOST_KEY_FAILED`, `HOST_UNKNOWN`: fix local OpenSSH identity, known_hosts trust, or host config. Never disable host-key checking.
- `SSH_CONTROL_FAILED`: shared ControlMaster state is uncertain. Inspect with `connection status` / `doctor --fresh` and use `connection reset`—do not delete socket files by hand.
- `REMOTE_EXECUTION_UNKNOWN`: no completion evidence bound to this invocation arrived. Not success and not retryable—inspect remote processes and side effects before acting again.
- `REMOTE_COMMAND_TIMEOUT` and `REMOTE_COMMAND_CANCELLED`: remote work may already have had effects. `data.cleanup.status == "confirmed_stopped"` proves only that the managed process group stopped (not detached children or prior side effects). When `unconfirmed`, probe once SSH responds (`rhost exec gpu --command 'ps -eo pid,ppid,pgid,sid,args'`), verify exact process identity before signaling, and inspect actual side effects before resubmitting.
- `OUTPUT_WRITE_FAILED`: local output delivery failed. Preserve returned evidence and check remote state before mutating again.

## Dependencies and sessions

- `REMOTE_DEPENDENCY_MISSING`: target lacks a tool required for the operation—`exec` needs `/bin/sh`, `bash`, `ps`, base64, and `setsid` (or Perl `POSIX::setsid`); sessions need `tmux` and `flock`; `sync`/`mirror`/resumed transfers need `rsync`; native file and Run ops need a compatible C99 helper (remote Python is never required). Keep using other `rhost` operations whose dependencies exist; if `bash` itself is missing, fall back to direct local `ssh`/`scp` (no schema-v10 JSON or CAS guarantees—see [CLI.md](CLI.md) and [SAFETY.md](SAFETY.md)).
- `SESSION_CONFLICT` means a send guard changed under the writer lock. Inspect the returned cursor and bounded pane before deciding what to send. Never automatically replay the input.
- `SESSION_BUSY`: another program owns the pane, so your `session exec` was not submitted. Drive it with `send`/`read`, or call `recover` to interrupt explicitly.
- `SESSION_UNHEALTHY`: helper, lock, pane, or completion evidence became unreliable. After `send`, `read` before repeating input; after `close`, check `session list` before closing again; call `recover` only when interrupting a running pane is intended.
- `SESSION_NOT_FOUND`: session does not exist (never recreated silently). Create a new one only if losing previous state is acceptable.
- If `session create` fails after reaching the host, inspect `data.creation_status` (`not_created`, `unknown`, `created`) and `data.session_id`, then check `session list` before retrying. For `session exec`, check `data.execution.status`, `data.session_preserved`, and `data.output`; paginate `session read` via `--since <data.next>` while `data.more` is true.
- `CONTAINMENT_UNAVAILABLE`: cgroup v2 containment failed pre-exec delegation checks. Review [Run containment](RUNS.md#run-containment).
- `UNSUPPORTED` means the private overlay could not be prepared or its stage cannot be exchanged safely. Check [ephemeral Runs](RUNS.md#ephemeral-runs). Never retry by removing isolation.

## Files and tunnels

- `HASH_REQUIRED`: provide the SHA-256 from a fresh `fs read` before replacing an existing file.
- `FILE_CONFLICT`: target changed since observation—re-read and merge.
- `FILE_NOT_FOUND`, `INVALID_TARGET`, `INVALID_TEXT`, `FILE_TOO_LARGE`, `INVALID_PATCH`: inspect and fix the target or payload. On edits, `INVALID_TARGET` also triggers if any path component is a symlink (pass the real path).
- `SYNC_REJECTED`: destructive sync/mirror target failed safety checks (after remote symlink resolution). Fix the destination; never bypass with shell expansion.
- `TRANSFER_FAILED`: local `scp`/`rsync`/`tar` error (including Device Mode `push`/`pull`). Inspect diagnostics and both endpoints before retrying.
- `TUNNEL_FAILED`: forward state is uncertain and a record may remain if its master is still live—check `tunnel list` before opening another forward. `TUNNEL_NOT_FOUND` means no record exists for that canonical ID. Check `master_alive` and `destination_evidence`.

## Device Mode trees and matrix runs

- `TREE_NOT_FOUND`: target host has no remote metadata for that tree (`stage: "validation"`, `submission: "not_submitted"`, no Run started). Push the tree to that host or fix the name/hash; never fake a directory.
- `TREE_MISMATCH`: named tree resolved to different hashes across hosts, or a pinned hash disagreed with remote metadata (`stage: "validation"`, `submission: "not_submitted"`, no Run started). Re-push consistently or pin the exact hash; never hand-edit `.meta/`.
- Remember `push` returns `reused: true` on matching content-addressed hashes; a mid-transfer `push`/`pull` failure can leave partial files, so inspect both sides before retrying.

## Native helper, Runs, and boot guards

- `HELPER_INCOMPATIBLE`, `HELPER_PREPARATION_FAILED`: inspect identity and [preparation policies](NATIVE.md#preparation-policies). Nothing launched; do not silently bypass deliberate policy pins.
- `HELPER_UNREADY`: helper namespace/metadata was unavailable when resolving an omitted generation, so Run observation did not run (does not prove zero Runs exist). Prepare the helper or pass explicit `--generation`, then inspect state.
- `IDEMPOTENCY_CONFLICT`: the remote Run/changeset key is already bound to a different payload. Inspect the existing record; use a new key for a new intent.
- `RUN_CONFLICT`: local `idempotency_tag` was reused for a different launch intent before expiry (blocked before SSH; nothing submitted). Pick a new tag or replay the exact original intent.
- `NAMESPACE_MISMATCH`, `REQUEST_EXPIRED`, `STATE_UNAVAILABLE`: keep your observed `(generation, key)` and inspect state. Replaced namespaces invalidate prior deduplication; after expiry, poll the existing Run instead of resubmitting.
- `RUN_NOT_FOUND`, `RUN_CONTROL_UNAVAILABLE`: inspect identity and live owner. Never substitute a saved process ID or launch a duplicate side effect.
- `OUTPUT_RANGE_UNAVAILABLE`: requested bytes fell outside the retained 64 MiB prefix. Pick a retained offset and note the gap—this does not mean the command failed.
- `PROTOCOL_ERROR`: check binary/helper compatibility and keep available evidence; missing completion stays unknown.
- `CONTEXT_CHANGED`, `CONTEXT_UNAVAILABLE`: supplied `if_boot_id` disagreed with the host or could not be established. Inspect unguarded metadata and decide which assumptions to rebuild before mutating again.

Extra rules for native operations:

- A dropped RH02 reply or suppressed MCP cancellation reply leaves submitted mutations uncertain—inspect Runs via `watch`/`poll` (deduplicate only with identical still-valid `(generation, key, payload)`), changesets via `query`/`recover`, and sessions via `list`/`read`.
- File errors may include `error.mutation` (`not_applied`, `applied`, `partial`, `unknown`)—an error never proves remote bytes stayed untouched.

## Admission, capacity, and queries

- `MCP_BUSY`: local MCP admission queue was full before dispatch. Retry once capacity frees up, respecting recovery evidence.
- `STATE_CAPACITY_EXCEEDED`: remote helper state hit record or storage caps. Inspect `state.usage` and preview `state.prune` (`dry_run: true`)—never delete project directories to clear helper state.
- `QUERY_EXPIRED`, `QUERY_NOT_FOUND`: search/find collection expired or is gone. Start a fresh query rather than treating missing collections as empty results.

## Safe recovery checklist

1. **Stale connection**: `connection status` → `doctor --fresh` → `connection reset`, then independently verify the earlier operation's result (never replay a mutation just to test connectivity).
2. **Account / package / shell changes**: re-verify command resolution in both ordinary-user and `sudo`/service contexts (different `PATH`), then run `doctor --fresh` and `connection reset`. Do not assume `sudo` timestamps survive across `exec` calls; run interactive `sudo` in a direct OpenSSH PTY (`ssh -t <host> 'sudo ...'`).
3. **Reserved code**: `UNSUPPORTED_REMOTE_OS` is reserved in the closed schema enum and never emitted by the current binary; if encountered, stop and report the target host rather than working around it.
