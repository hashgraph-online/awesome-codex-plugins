# Safety, authority, and local policy

`rhost` runs with the exact permissions of your OpenSSH identity. It is not a sandbox, privilege broker, SSH replacement, or remote package manager.

## Secrets, trust, and shell boundaries

- **Never put secrets** in `--command`, `--command-file`, `--env`, `session send` arguments, or audit metadata. Read secrets from a protected file already on the remote host or pass them over a trusted interactive channel.
- **Check local shell quoting** before destructive work—anything outside `--command '...'` runs locally before `rhost` sees it.
- **Never weaken OpenSSH trust**: do not disable host-key checking or persist keys/passwords. Investigate any host-key change before reconnecting (`RHOST_SSH_LOG_LEVEL=VERBOSE` only increases diagnostics).

## File safety and destructive syncs

- **Preview destructive syncs first**: run `fs sync` or `fs mirror` with `--dry-run --delete`, inspect the diff, then remove only `--dry-run`. (`sync` deletes remotely; `mirror` deletes locally.)
- **Broad targets are refused**: `--delete` refuses broad roots like `/` or `$HOME` with no override flag.
- **Native edits are compare-and-swap**: `fs write` (without `--create`) and `fs patch` require an observed whole-file SHA-256, refuse symlinks anywhere in the path, create parents only with `--parents`, and replace atomically within the target directory.
- **Direct `ssh`/`scp` fallback has none of these guards**: if you fall back to raw OpenSSH on a minimal host, inspect paths/contents beforehand and verify afterward. If a task strictly requires CAS/symlink/delete protection, report that the `rhost` operation is unavailable instead of faking it with shell commands.
- **Interrupted transfers**: a failed `put`/`get`/`sync`/`mirror` can leave partial bytes; inspect both sides before retrying.

## Pushed trees and multi-host runs

- `push` never invokes remote `git` and never transfers `.git/`. Pushed working trees stay clean; metadata lives in sibling `.meta/` files outside the tree (do not edit or delete `.meta/` by hand).
- `push --delete` prunes extraneous files strictly inside a named tree root and nowhere else.
- `pull --delete` prunes the local destination and refuses `/` and `$HOME`—always preview with `--dry-run --delete` first.
- Local policy gates `push`, `pull`, and every target host of `run matrix` before any dispatch (first violation refuses the whole request with `POLICY_DENIED`, `not_submitted`).
- `run matrix` resolves the tree across every host before launching any Run: missing or conflicting hashes refuse everything (`TREE_NOT_FOUND`, `TREE_MISMATCH`) rather than running on a subset.

## Sessions and tunnels

- Do not bypass `SESSION_BUSY` or `SESSION_UNHEALTHY` by forcing input into a locked pane. `session recover` sends an interrupt and never guesses a REPL exit command.
- Tunnels bind loopback by default. `--allow-exposure` opens the listener to other machines—confirm bind address and network scope before using it. Closing a tunnel affects only its dedicated master/worker ID.

## Privilege (`sudo`) and remote dependencies

- `rhost` never installs remote packages or guesses which package owns a binary. Check with `command -V <tool>` and the host's package manager (`dpkg -S`, `rpm -qf`, `brew --prefix`) via `exec`.
- Do not expect a `sudo` timestamp to survive between `rhost exec` calls (each call is a fresh non-TTY `bash -lc` session). Remote `sudoers` `secure_path` also strips user `PATH` entries (Homebrew, Conda, Cargo)—use full binary paths or `sudo env PATH="$PATH" <tool>`.
- Group multi-step privileged tasks into one `--command-file` or a `session`. Non-interactive passwords go over stdin (`sudo -S`); interactive passwords belong in a direct OpenSSH PTY (`ssh -t <host> 'sudo ...'`), never in `session send`, CLI args, `--env`, or temp files.
- After changing packages, login shells, or account groups, keep an independent recovery SSH session open, re-verify binary resolution in both ordinary-user and `sudo`/service contexts, run `rhost doctor <host> --fresh`, and run `rhost connection reset <host>` so subsequent calls pick up the updated auth/environment snapshot.

## State directories and audit logs

- **v4 state** (foreground exec pid evidence, sessions, tunnels, audit): remote `${RHOST_REMOTE_STATE:-$HOME/.local/state/rhost/v4}`, local `${RHOST_STATE_DIR:-<platform-state-root>}/v4`.
- **v5 native helper state** (Runs, changesets, search collections): remote `${RHOST_REMOTE_STATE:-$HOME/.local/state/rhost/v5}`. Replacing or restoring a v5 namespace invalidates old deduplication history.
- **Local caller ledger**: best-effort cache only; deleting it never breaks `push`, `run --at`, or `pull` because remote `.meta/` is authoritative. Never commit state roots into a repository.
- **Audit log (`audit.jsonl`)**: local, bounded, fail-open (`RHOST_AUDIT=0` disables writes). Records operation metadata and a bounded command summary—never env maps, file contents, or `session send` payloads (note: remote process argv can still be visible to OS observers).
- **Cancellation boundaries**: canceling a Run observer never kills the Run (use `run signal` or `--deadline`); canceling a session observer never sends a key, though a submitted `session exec` timeout is not revoked. Changeset recovery covers named files only (no workspace snapshot or auto-rollback).

## Local policy

Configure client-side fail-closed guardrails via `RHOST_POLICY` or `$XDG_CONFIG_HOME/rhost/policy.toml` (default `~/.config/rhost/policy.toml`). Missing an explicitly set `RHOST_POLICY` or having malformed TOML fails with `CONFIG_INVALID`; with no default file, all operations are allowed.

```toml
[defaults]
deny_paths = ["~/work/private"]
deny_commands = ["example-destructive-command"]

[hosts."review-*"]
read_only = true
allow_paths = ["~/work/review"]
```

Rule resolution:

- Exact and wildcard host blocks merge with `[defaults]`.
- `read_only` flags are OR-ed. `deny_*` lists union and always beat `allow_paths`; a host's `allow_paths` replaces `[defaults].allow_paths`.
- Paths match lexically by component before SSH; commands match literals or `*` globs against command text or joined Run argv. (Local checks cannot see remote symlinks or shell expansion—enforce real security with remote account permissions.)
- Refusals return `POLICY_DENIED` (`stage: "policy"`, `submission: "not_submitted"`) across CLI, JSON requests, and all MCP profiles.
