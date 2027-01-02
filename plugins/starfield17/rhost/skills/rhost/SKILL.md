---
name: rhost
description: "Operate SSH-reachable hosts with rhost: execute recoverable work, inspect or edit files, and drive persistent terminals through available MCP tools or the installed CLI. Use when work belongs remotely and OpenSSH should own authentication and host keys."
---

# rhost

Operate SSH-reachable machines using your existing OpenSSH targets (`alias`, `user@example-host`, or hostname). OpenSSH owns authentication, host keys, and connection reuse; `rhost` adds structured execution, compare-and-swap file editing, recoverable remote Runs, persistent tmux sessions, and Git-free tree sync.

The standalone C99 helper powers `fs` (read/write/patch/find/search/changeset) and `run` (and `tunnel --mode helper`). It bootstraps itself automatically on first use—no remote Python or manual setup is required.

## Pick the right primitive first

Do not funnel everything through `rhost exec`. Choose by what the work actually needs:

| What you need | Use this (CLI / MCP) | Why (and what NOT to do) | Guide |
| --- | --- | --- | --- |
| Read, search, create, or edit remote files | `rhost fs read\|read-many\|write\|patch\|find\|search` (`rhost_read`, `rhost_edit`, `rhost_find`) | **Do not use `exec` + `cat`/`ls`/`sed`/`grep`/heredocs for file inspection or edits.** `fs` gives bounded reads, whole-file hashes, atomic CAS, and multi-file `read-many` with zero boilerplate. | [FILES.md](references/FILES.md) |
| Long-running, build, test, install, or disconnect-sensitive work | `rhost run start` + `rhost run wait` (`rhost_run`) | **Do not hold foreground `exec` for slow or fragile jobs.** Runs survive CLI/MCP exit and SSH drops with separate retained stdout/stderr logs. | [RUNS.md](references/RUNS.md) |
| Short one-off commands, system probes, pipes/stdin, streaming | `rhost exec` (`rhost_exec`) | Best for quick probes and OS commands; leaves remote hosts untouched when the helper is not needed. | [CLI.md](references/CLI.md#foreground-execution) |
| Stateful shell, REPL, debugger, or retained `cwd`/env | `rhost session` (`rhost_term`) | Backed by remote `tmux`; keeps interactive state across invocations. | [SESSIONS.md](references/SESSIONS.md) |
| Publish local code without remote Git, run across hosts, fetch outputs | `rhost push`, `rhost run --at ... --hosts ...`, `rhost pull` (`rhost_transfer`, `rhost_run`) | Content-addressed or named trees with preflight hash pinning across hosts. | [CLI.md](references/CLI.md#device-mode) |
| Host overview, SSH diagnostics, file copy/sync, port forwarding | `rhost brief`, `doctor`, `fs put\|get\|sync\|mirror\|batch`, `tunnel` (`rhost_brief`, `rhost_transfer`, `rhost_tunnel`) | Start unfamiliar hosts with `brief` to inspect capabilities, active work, and remote `AGENTS.md`. | [CLI.md](references/CLI.md) |

## Quick start

Omit `--json` for routine CLI calls (`exec`, single-file `fs` reads/edits, transfers)—the local caller ledger still tracks file hashes, tagged Run IDs, and `last` cursors. Use `--json` when you need structured fields (`brief`, `read-many`, pagination, or recovery). MCP returns compact text by default alongside schema-v10 `structuredContent` (pass `debug: true` only when a text-only client needs the full JSON envelope).

```bash
# 1. Inspect host facts, capabilities, active Runs/sessions, and remote instructions
rhost brief gpu --json

# 2. Read and edit directly. Check coverage and cursors for collections.
rhost fs read gpu '~/work/app.toml'
printf '{"root":"~/work"}\n' | rhost fs find gpu --from - --json
printf '{"root":"~/work","pattern":"TODO"}\n' | rhost fs search gpu --from - --json
printf '{"paths":["~/work/a.toml","~/work/b.toml"]}\n' | rhost fs read-many gpu --from - --json
rhost fs patch gpu '~/work/app.toml' << 'EOF'
{"edits":[{"old":"debug = true","new":"debug = false"}]}
EOF
rhost fs write gpu '~/work/run.sh' --create --parents --mode 0755 << 'EOF'
#!/usr/bin/env bash
set -euo pipefail
make test
EOF

# 3. Capture the Run ID, then stream logs
rhost run start gpu --tag build --cwd '~/work/project' --command 'make test' --json
rhost run wait gpu '<run-id>' --timeout 10m --stream

# 4. Short foreground probe (keep the whole shell program inside --command)
rhost exec gpu --command 'uname -a && df -h'

# 5. File sync / copy (`<host>` first) & Device Mode (`rhost push` is the only `<local>`-first subcommand)
rhost fs sync gpu ./local-dir '~/remote-dir'
rhost fs put gpu ./input.txt '~/remote-dir/input.txt'
rhost fs get gpu '~/remote-dir/out.json' ./out.json
rhost push ./project gpu --name app --json
rhost run --at app --hosts gpu,staging --command 'make check' --json
rhost pull gpu build/report.txt ./report.txt --at app --json
```

Argument order rule: **every CLI subcommand takes `<host>` first, except `rhost push <local> <host>`**. Quote a leading `~` in CLI commands so your local shell does not expand it before `rhost` sees it.

## Operating rules

- **Branch on structured evidence when recovering.** Inspect `error.code`, `error.recovery`, completion, and mutation fields before retrying (on CLI, inspect state with a read-only `--json` call if a plain command fails with uncertain effects).
- **Read before editing existing files.** `fs write` (without `--create`) and `fs patch` enforce compare-and-swap via the last observed hash in the caller ledger or an explicit `--if-hash`. On `FILE_CONFLICT`, re-read and merge.
- **Observation ends separately from execution.** Timing out or canceling `run wait` stops watching—it never kills the remote Run. `session exec` timeout, however, may interrupt the pane. Never guess after an uncertain failure; inspect state first.
- **Trust returned byte cursors.** Stream and file cursors count raw source bytes, not rendered text length. Always advance using the returned `next` cursor and check truncation/gap flags.
- **Respect host boundaries.** OpenSSH owns credentials and host keys; local `policy.toml` gates requests before SSH. Manage project Git branches/worktrees yourself—`rhost` never installs remote packages or mutates Git state.

## Read references only when needed

Do not preload every reference file. Open the specific guide when your task hits it:

- [FILES.md](references/FILES.md) — `fs read`/`write`/`patch`, images, `find`/`search`, `read-many`, named changesets, state usage & pruning
- [RUNS.md](references/RUNS.md) — recoverable Runs, tags, `watch`/`read`/`search`/`signal`, cgroup v2 containment, `run matrix`, explicit identity
- [CLI.md](references/CLI.md) — `brief`, foreground `exec`, `sudo` constraints, `doctor`, direct OpenSSH fallback, `fs put`/`get`/`sync`/`mirror`/`batch`, Device Mode, `tunnel`, `audit`
- [SESSIONS.md](references/SESSIONS.md) — persistent `tmux` sessions, REPL `send`/`read`, screen snapshots, log ranges
- [MCP.md](references/MCP.md) — `rhost mcp` setup, nine core tools, profiles, `rhost request --from -`, cancellation & admission limits
- [NATIVE.md](references/NATIVE.md) — RH01/RH02 helper channels and [preparation policies](references/NATIVE.md#preparation-policies) (offline packs, pinned paths, explicit toolchains)
- [RECOVERY.md](references/RECOVERY.md) — complete `error.code` -> recovery action table
- [SAFETY.md](references/SAFETY.md) — destructive sync/pull guards, `sudo`, secrets, and [local policy](references/SAFETY.md#local-policy)

If installed behavior differs from these guides, check `rhost version --json`, `rhost <command> --help`, or the connected MCP tool list—a symlinked skill can drift from the installed binary.
