# rhost CLI reference

Omit `--json` for routine `exec`, single-file `fs` reads/edits, and transfers to keep output clean and compact; pass `--json` when you need schema-v10 fields (`brief`, `read-many`, pagination cursors, or `error.code`/`error.recovery`). The installed binary's `--help` is the source of truth for commands and flags (request help without `--json`; `--help --json` is a `USAGE_ERROR`). All `--json` responses use schema v10 (`schema_version`, `operation`, `ok`, `data`, `error`). Branch on `error.code`, never English text—see [RECOVERY.md](RECOVERY.md). After upgrading or hitting a flag mismatch, check `rhost version --json` and `rhost <command> --help`, since a symlinked skill can drift from the binary.

## Host brief

Start an unfamiliar session with `brief` to inspect OS/hardware facts, tool availability, active Runs/sessions/changesets, and remote `~/.config/rhost/AGENTS.md` instructions (read-only; never installs the helper):

```bash
rhost brief gpu --json
rhost brief gpu --refresh --max-instructions-bytes 4096 --json
```

Static facts are cached per remote `boot_id` unless `--refresh` is passed. Remote instructions default to 8192 bytes (max 32768).

## Foreground execution

Use `rhost exec` for short one-off commands, read-only system probes, stdin pipes, or live streaming output. For remote file edits use [`rhost fs`](FILES.md); for long/disconnect-sensitive jobs use [`rhost run`](RUNS.md).

```bash
rhost exec gpu --command '<shell-program>'
rhost exec gpu --command-file ./inspect.sh
rhost exec gpu --cwd '<remote-dir>' --env KEY=value --command '<shell-program>'
rhost exec gpu --timeout 30s --command '<shell-program>'
rhost exec gpu --fresh --command '<shell-program>'
```

How `exec` works:

- **One program per call**: pass either `--command` (`-c`) or a regular local `--command-file` (<= 64 KiB; `-` and process substitution are not supported). Never leave `;`, pipes, or redirections outside the quoted `--command` string, or your local shell will eat them.
- **Streams & budgets**: human mode forwards stdin and streams stdout/stderr. JSON mode captures both streams separately (1 MiB/stream default; `--max-output-bytes 0` lifts the cap); `--stream` mirrors live output to local stderr while keeping stdout a single JSON document. There is no default `exec` deadline.
- On Linux the bootstrap starts `bash -lc` via `setsid` or Perl. On FreeBSD it verifies the SSH session and process group and uses `/bin/sh -c` if Bash is absent. Use POSIX syntax there. `--fresh` opens a new SSH connection and retains the remote environment.
- **Key JSON fields**:
  - `data.execution.status`: `completed`, `unknown`, or `not_started` (`exit_code` only when `completed`)
  - `data.output`: `kind == "streams"` with `stdout` and `stderr` (`content`, `bytes`, `truncated`; `bytes` counts all observed source bytes even when truncated)
  - `data.cleanup.status`: `not_attempted`, `confirmed_stopped`, or `unconfirmed`
  - `data.cancel_signal`: set when local SIGINT/SIGTERM stopped the call

Do not conflate `REMOTE_COMMAND_TIMEOUT` (the managed remote process group exceeded its deadline and may have already produced side effects) with `TRANSFER_FAILED` (a local `scp`/`rsync` failure).

### Multi-line probes and local scripts

`--command` accepts literal newlines, which works cleanly for independent read-only probes (note: later lines still run if an earlier probe fails, and the exit code is the last command's):

```bash
rhost exec gpu --command '
uname -a
getconf _NPROCESSORS_ONLN
df -h
'
```

For a diagnostic capture with live progress, keep the script in a local file and save the envelope separately. Stdin stays free for the remote program.

```bash
rhost exec gpu --json --stream --command-file ./inspect.sh > result.json
jq -r '.data.output.stdout.content' result.json
```

### Privileged execution (`sudo`)

Each `rhost exec` runs in its own non-TTY session.

- **No `sudo` timestamp caching across calls** when the remote host uses `tty_tickets`.
- **`secure_path` strips user `PATH`** (Homebrew, Conda, Cargo). Call privileged tools by full path (`sudo /usr/bin/apt-get update`) or via `sudo env PATH="$PATH" <tool>`.
- **Multi-step privileged work**: group it into one `--command-file` or run it inside an [`rhost session`](SESSIONS.md).
- **Passwords**: non-interactive input uses `sudo -S` on stdin; interactive entry uses direct OpenSSH with a PTY (`ssh -t <host> 'sudo ...'`). Never put passwords in commands, args, or `--env`.

### Recoverable background work

For builds, tests, or installs that must survive CLI exit or disconnects, use [`rhost run`](RUNS.md) instead of manually juggling `nohup`/PID files. Use an external scheduler for recurring or auto-restarted services.

## Hosts, connections, and diagnosis

```bash
rhost hosts --json                      # lists ~/.ssh/config aliases locally (no network)
rhost connection status gpu --json      # checks ControlMaster state
rhost doctor gpu --json                 # probes shell capabilities and connection reuse
rhost doctor gpu --fresh --json         # tests an independent new SSH handshake
rhost connection reset gpu --json       # stops shared master accepting new channels
```

`rhost` uses OpenSSH `ControlMaster=auto` and `ControlPersist=15m` (15-minute persistence). An empty `hosts` list does not stop you from targeting `user@example-host` directly; adding a `Host` block in `~/.ssh/config` is optional convenience.

```sshconfig
Host gpu
    HostName example-host
    User user
```

To diagnose slow repeated calls, check `connection status` and `doctor <host> --json` (look at `data.connection_reused`, `data.master_status`, `data.capabilities`, `data.capability_paths`, `data.state_dir`). Save `doctor --fresh` for testing a brand-new connection.

Default operation budgets (when `--timeout` is omitted or `0`):

| Operation | Default budget |
| --- | --- |
| `doctor` | 60 s |
| `fs put`/`get`/`sync`/`mirror`, each `fs batch` entry | 5 min (per entry) |
| `fs read`/`write`/`patch` | 60 s |
| `session create`, `session exec` | 60 s |
| `session list`/`send`/`read`/`recover`/`close` | 30 s |

## Direct OpenSSH on a minimal host

If a target lacks dependencies needed by `rhost` (e.g., no `base64`), fall back directly to local OpenSSH tools:

```bash
ssh user@example-host 'sh -c "uname -a"'
ssh user@example-host                    # interactive login in a local PTY (use -tt if needed)
scp ./local-file user@example-host:/path/to/file
scp user@example-host:/path/to/file ./local-file
```

Direct `ssh`/`scp` gives raw terminal text (no schema-v10 JSON, no CAS editing, no durable `rhost session`, and a PTY is never a reliable byte-transfer channel). Inspect source/destination before mutations and check [SAFETY.md](SAFETY.md).

## Sessions

See [SESSIONS.md](SESSIONS.md) for persistent `tmux` terminals, REPL interaction, screen snapshots, and byte cursors (`session attach` is refused with `USAGE_ERROR`).

## Files: copy, sync, mirror, and batch

For native file reading, searching, CAS editing, and changesets, see [FILES.md](FILES.md). Whole-file copies and directory syncs are CLI commands backed by `scp`/`rsync`:

```bash
rhost fs put gpu ./local-file '~/remote-file' [--parents] [--resume] [--checksum]
rhost fs get gpu '~/remote-file' ./local-file [--resume] [--checksum]
rhost fs sync gpu ./local-dir '~/remote-dir' --dry-run
rhost fs mirror gpu '~/remote-dir' ./local-dir --dry-run
```

- Quote leading `~`. Plain `put`/`get` use `scp`; `--resume` or `--checksum` switches to `rsync`.
- `sync` pushes local → remote; `mirror` pulls remote → local. Both accept repeated `--exclude` (source-relative), `--checksum`, `--delete`, `--dry-run`, and `--timeout`.
- **Always preview destructive sync/mirror first**: run `--dry-run --delete`, inspect the plan, then drop only `--dry-run`.

### Batch manifest

Run a serial list of transfers from a local JSON manifest (`copies.json`; local operands resolve locally, remote operands resolve on the target host):

```json
[
  {"op": "put", "source": "./upload.txt", "destination": "~/work/upload.txt"},
  {"op": "get", "source": "~/work/result.txt", "destination": "./download.txt"}
]
```

```bash
rhost fs batch gpu --manifest ./copies.json --json
```

Each entry supports optional `resume` and `checksum` booleans (default `false`); parent directories must exist. Entries execute serially and continue past failures. A finished batch reports top-level `ok: true` even when items fail—check `data.failed` and `data.items[].ok`/`error` (the process exits `255` if any item failed).

## Device Mode

Ship a local working tree to remote hosts, run against it, and pull outputs back—with zero remote Git usage:

```bash
rhost push ./project gpu --json
rhost push ./project gpu --name project --exclude '*.log' --json
rhost push ./project gpu --name project --checksum --dry-run --json
rhost push ./project gpu --no-gitignore --json

rhost run --at project --hosts gpu,staging --command 'make check' --json
rhost run matrix --at '<tree-hash>' --hosts gpu,staging --subdir build --detach --command 'make test' --json
rhost run start gpu --at project --command 'make check' --json

rhost pull gpu build/report.txt ./report.txt --at project --json
rhost pull gpu . ./tree-copy --run '<run-id>' --dry-run --json
```

- **`push`**: walks the local directory (respecting `.gitignore` unless `--no-gitignore`, then `--exclude`), computes a deterministic `tree_hash`, skips `.git/` and symlinks (`skipped_symlinks`), and stores trees under `${XDG_STATE_HOME:-$HOME/.local/state}/rhost/trees/` with sibling `.meta/` records (zero dotfiles inside the working tree). Uses `rsync` for named trees when available on both sides, otherwise a deterministic POSIX `tar` stream over OpenSSH. Content-addressed pushes skip transfer and report `reused: true` on matching hash; `--delete` is valid only with `--name`.
- **`run --at` / `run matrix`**: pins the tree hash across all hosts before starting any Run (refuses with `TREE_NOT_FOUND` or `TREE_MISMATCH` on drift). See [RUNS.md](RUNS.md#run-matrix).
- **`pull`**: fetches a single file or directory relative to `--at <tree>` or `--run <run-id>` (`.` means the anchor root; path traversal outside the anchor is rejected; `--run` requires a helper that recorded the Run's resolved `cwd`). `--delete` prunes locally and refuses `/` and `$HOME`—preview with `--dry-run --delete` first.
- Remote `.meta/` is authoritative (deleting the local caller ledger never breaks `push`, `run --at`, or `pull`). Local policy gates `push`, `pull`, and every host in `run matrix` before dispatch.

## Tunnels and audit

```bash
rhost tunnel open gpu --kind local --listen localhost:8080 --destination localhost:8000 --json
rhost tunnel open gpu --kind socks --listen localhost:1080 --mode helper --json
rhost tunnel list --json
rhost tunnel close <tunnel-id> --json
rhost audit --json --limit 20 --host gpu
```

- Tunnels bind loopback by default (`--allow-exposure` explicitly exposes them).
- `--mode ssh` (default) uses a dedicated OpenSSH master (`destination_evidence: "unknown"`); `--mode helper` forwards `local`/`socks` over the RH02 helper channel and reports observed `destination_evidence` (`unknown`, `reachable`, or `refused`).
- `master_alive` checks liveness; track `data.tunnel_id` (`data.tunnels[].tunnel_id` in `list`).
- Local audit logging is bounded and fail-open (`RHOST_AUDIT=0` disables writes).

## Observe and wait across boots

```bash
rhost observe gpu --json
rhost wait gpu --after-boot "$boot_id" --expect-host-key "$fingerprint" --until helper --timeout 2m --json
```

Save `data.boot_id` and `data.host_key_fingerprint` from `connection.observe` before a planned reboot. Both operations use fresh strict OpenSSH sessions. An unknown boot returns `unknown` and a reason. A fingerprint pin adds a check to OpenSSH trust. A mismatch returns `HOST_KEY_FAILED` without updating known hosts.

`connection.wait` defaults to two minutes and `shell`. Both `ssh` and `shell` require a different boot. The former runs the POSIX probe through the login shell. The latter also exercises `sh -s`. Only `helper` also checks the verified, already prepared helper on that boot. Use `rhost helper prepare gpu` before reboot if needed. Check `master_cleanup` for `absent`, `stopped`, `removed` or `unknown`.

On FreeBSD, use the opaque ID from `kern.boot_id`. If it is unavailable,
`observe` returns `unknown`. Neither a wall-clock timestamp nor a persistent
host UUID provides reliable evidence of a new boot.
