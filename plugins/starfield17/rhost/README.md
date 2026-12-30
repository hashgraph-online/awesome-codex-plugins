# rhost

**Operate SSH-reachable Linux and FreeBSD hosts from coding agents or scripts over standard OpenSSH.**

[![CI](https://github.com/starfield17/rhost/actions/workflows/ci.yml/badge.svg)](https://github.com/starfield17/rhost/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/starfield17/rhost)](https://github.com/starfield17/rhost/releases/latest)
[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD--3--Clause-315276.svg)](LICENSE)

`rhost` gives coding agents (Claude Code, Codex, or any stdio MCP client) and CLI scripts local-like execution semantics over your existing OpenSSH setup: foreground commands, recoverable background Runs, compare-and-swap file edits with rollback, and persistent `tmux` sessions—backed by one capability layer (`CLI`, schema-v10 `JSON`, and stdio `MCP`), with zero remote daemon and zero remote Python.

```text
Claude Code / Codex / CLI / JSON (schema v10)
  -> local OpenSSH (~/.ssh/config, ssh-agent, host keys, ControlMaster)
     -> standalone C99 remote helper / tmux (recoverable Runs, CAS files, PTYs)
```

## Why it's built this way

- **OpenSSH instead of a custom SSH stack**: Reuses `~/.ssh/config` (aliases, `ProxyJump`, `Match`), `ssh-agent`, strict host-key verification, and `ControlMaster` (`ControlPersist=15m`). `rhost` never prompts for passwords, stores keys, or weakens host-key checks.
- **Survives disconnects and timeouts**: Long-running jobs (`run start` / `rhost_run`) execute under a standalone remote monitor with durable state under `~/.local/state/rhost/v5` (`RHOST_REMOTE_STATE`). Client timeouts or cancellations only stop local observation, and uncertain submissions deduplicate safely.
- **Scoped Run options** let a waited Run [use an authorized local HTTP or CONNECT destination](skills/rhost/references/RUNS.md#waited-local-egress) or [stage Linux cwd changes for review](skills/rhost/references/RUNS.md#ephemeral-runs) with `--ephemeral`. [Lazy workspaces](skills/rhost/references/RUNS.md#lazy-workspaces) use `--lazy <local_dir> --wait 30s` to fetch local blocks on demand over SSH.
- Use `--until-match` on a waited start or `run wait` to wake on matching output. Linux Runs can [isolate networking](skills/rhost/references/RUNS.md#unprivileged-network-isolation), limit resources with cgroup v2, and inspect staged changes with `run diff` before applying or discarding them.
- **Bounded reads and safe file edits**: File reads default to **8 KiB** (`8192` bytes) and Run/session log previews default to **4 KiB** (`4096` bytes) with byte cursors (`run watch` follows both streams) instead of flooding agent context. File replacements verify whole-file SHA-256 and record changesets for rollback (`fs undo`).
- **C99 helper instead of remote Python**: Native file operations and recoverable Runs run through a standalone C99 binary (`helper/`) cached privately at `~/.cache/rhost/helper/`. Preparation reuses a valid cache, compiles with an existing remote C99 `cc`, or uploads a SHA-256-verified static Linux musl release binary (`linux-x86_64`, `linux-aarch64`), with no remote daemon and no package installs.

## Install

Release binaries (macOS and Linux on `amd64`/`arm64`; requires local Python 3.11+, verifies SHA-256 before atomic replacement):

```bash
curl -fsSL https://raw.githubusercontent.com/starfield17/rhost/main/scripts/install.sh | bash
```

Use `RHOST_VERSION` to pin a release or `RHOST_INSTALL_DIR` to set the binary directory (defaults to `~/.local/bin`, or an existing writable standalone `rhost` / Homebrew `bin` on macOS `PATH`). Run `rehash` or `hash -r` if an open shell cached a prior path.

From source (Rust `1.88.0+`):

```bash
git clone https://github.com/starfield17/rhost.git
cd rhost
make build-release
install -m 755 target/release/rhost ~/.local/bin/rhost
```

`make build-release` runs `cargo build --locked --release --bin rhost` and stamps commit/build date into `rhost version --json`; `make build` builds the debug binary.

## Connect an agent

Ensure noninteractive OpenSSH works first using an SSH alias, `user@example-host`, or hostname:

```bash
claude mcp add --transport stdio --scope local rhost -- rhost mcp
codex mcp add rhost -- rhost mcp
```

Generic stdio clients launch `rhost` with `["mcp"]` (use an absolute path if a GUI client's `PATH` differs). Filter advertised tools at startup with `rhost mcp --tools runs,files` (default `all`; groups: `runs`, `files`, `sessions`, `diagnostics`).

Install the optional Agent Skill to load workflow and recovery guidance on demand:

```bash
npx skills add starfield17/rhost --skill rhost
```

[plugin.json](plugin.json) and [.codex-plugin/plugin.json](.codex-plugin/plugin.json) package [skills/rhost/SKILL.md](skills/rhost/SKILL.md); they require the `rhost` CLI separately and do not register MCP. See [MCP setup guide](skills/rhost/references/MCP.md) for client configuration, `SSH_AUTH_SOCK`, tool schemas, and cancellation semantics.

## Quick examples

```bash
# Inspect host readiness (read-only) and read or patch a remote file with CAS protection
rhost brief gpu --json
rhost fs read gpu ~/work/project/config.toml --json
rhost fs patch gpu ~/work/project/config.toml --from - --json <<'EOF'
{"edits":[{"old_text":"batch_size = 16","new_text":"batch_size = 32"}]}
EOF

# Start a recoverable background Run and follow output across reconnects
rhost run start gpu --cwd '~/work/project' --command 'cargo test --locked' --json
rhost run watch gpu <run_id> --json

# Device Mode: push a local tree, run remotely, and pull artifacts without remote Git
rhost push ./project gpu --name demo
rhost run --at demo --hosts gpu --command 'make test'
rhost pull gpu output.json ./output.json --at demo

# Foreground command execution
rhost exec gpu --cwd '~/work/project' --command 'uname -a'
```

Single closed JSON requests (`schema_version: 10`, matching MCP `structuredContent`) work via stdin:

```bash
rhost request --from - <<'EOF'
{"schema_version":10,"operation":"fs.read","host":"gpu","params":{"path":"~/work/project/config.toml","max_bytes":4096}}
EOF
```

## Operations and references

| Need | Interface | Reference |
| --- | --- | --- |
| Bounded read/search, CAS edit, changesets | CLI, JSON, MCP `rhost_read`, `rhost_find`, `rhost_edit` | [FILES.md](skills/rhost/references/FILES.md) |
| Recoverable work surviving CLI/MCP exit | CLI, JSON, MCP `rhost_run` | [RUNS.md](skills/rhost/references/RUNS.md) |
| Stateful shell, REPL, debugger (`tmux`) | CLI, JSON, MCP `rhost_term` | [SESSIONS.md](skills/rhost/references/SESSIONS.md) |
| Foreground command, transfers, Device Mode, tunnels | CLI (`exec`, `fs put/get/sync/mirror`, `push/pull`, `tunnel`) | [CLI.md](skills/rhost/references/CLI.md) |
| Host brief, aliases, diagnosis, MCP setup | CLI, JSON, MCP | [MCP.md](skills/rhost/references/MCP.md#discover-and-call-tools) |
| Helper cache/build policy, `error.code` recovery, safety | Policy & recovery tables | [NATIVE.md](skills/rhost/references/NATIVE.md#preparation-policies), [RECOVERY.md](skills/rhost/references/RECOVERY.md), [SAFETY.md](skills/rhost/references/SAFETY.md) |

- **Diagnosis vs. preparation**: `rhost doctor` probes shell tools and resolved `command -v` paths (`ok:true` means the probe completed; inspect `capabilities`). Native `fs.*` and `run.*` prepare the C99 helper automatically; `rhost helper prepare` returns `generation`, `remote_time_unix`, and helper identity explicitly (`rhost helper status` reads an existing namespace without creating one).
- On Linux, `exec` and `doctor` require `/bin/sh`, `bash`, `ps`, `base64`, and either `setsid` or Perl with `POSIX::setsid`. `session` requires `bash`, `tmux`, `flock` (`session attach` is refused with `USAGE_ERROR`); resumable/checksum transfers require `rsync`; native `fs.*` and `run.*` require only POSIX `sh` utilities to bootstrap the C99 helper (no remote Python or `tmux`).
- **Schema and boundaries**: Public JSON uses schema v10 in this tree; branch on `error.code` and `error.recovery`, not prose. See [state discovery and retention](skills/rhost/references/FILES.md#state-discovery-and-retention) for `run.list`, `fs.changeset.list`, `state.list`, `state.usage`, and `state.prune`. `rhost` does not manage SSH credentials, system packages, Git branches/worktrees, or job scheduling.

## FreeBSD remote support

Verified over SSH on FreeBSD 15.2-RC2 amd64. The base system provides the
shell tools and C99 compiler needed for the supported operations. Automatic
helper preparation uses a verified cache or builds locally on the remote
host with `cc`. Release helper downloads remain Linux-only.

| Capability | Status | Behavior |
| --- | --- | --- |
| `exec`, `doctor`, `brief`, connection reuse | Supported | With Bash absent, use POSIX commands under `/bin/sh`. Doctor reports missing tools individually. |
| `observe`, `wait --after-boot`, boot guards | Supported | `kern.boot_id` identifies the boot. Without reliable bytes, observation degrades to `unknown` and cannot satisfy wait. |
| Native file read, write, patch and changeset apply | Supported | Hash guards, no-follow opens and kernel file locking work without a `flock` command. |
| Detached PGID Runs | Supported | Start, poll, wait, read logs with `run read` and cancel with `run signal --sig TERM`. |
| Waited local egress | Supported | Verified HTTP over RH02 with `--egress-via-local` and an explicit allowed destination. |
| Sessions and guarded terminal input | Degraded | Base systems lack tmux, Bash and the flock utility. Create and list report `REMOTE_DEPENDENCY_MISSING`. Only refusal was verified. |
| Run autopsy | Degraded | Terminal records report `wait4` usage. Live Linux procfs inspection returns `UNSUPPORTED_REMOTE_OS`. |
| Network isolation, cgroup containment, ephemeral and lazy workspaces | Unsupported | `UNSUPPORTED` before execution. No fallback to a normal Run. |

## macOS (Darwin) remote support

Remote source-build targets (`darwin-aarch64`, `darwin-x86_64`). Automatic
helper preparation uses a verified cache or compiles locally on the remote
host with `cc` (Xcode Command Line Tools). Release helper downloads remain
Linux-only; offline helper packs (`RHOST_HELPER_PACK_DIR`) also work for
Darwin targets.

**Verification status:** The native `darwin-aarch64` C99 helper build (`clang
-std=c99 -Wall -Wextra -Werror`) and its local acceptance/protocol/Run suites
are verified in CI on `macos-15`, and Darwin target classification,
`kern.bootsessionuuid` observation, `doctor`, `brief`, and boot guards are
covered by offline acceptance tests. End-to-end live verification over SSH
against a real remote macOS host has not yet been recorded (see
[Maintenance policy](docs/MAINTENANCE.md#macos-darwin-remote-verification)).

| Capability | Status | Behavior |
| --- | --- | --- |
| `exec`, `doctor`, `brief`, connection reuse | Implemented (CI / offline tested; real SSH pending) | Uses `/bin/sh` + `perl` `POSIX::setsid` + `bash` (`setsid` is absent on stock macOS). `doctor` reports missing tools individually. |
| `observe`, `wait --after-boot`, boot guards | Implemented (CI / offline tested; real SSH pending) | `kern.bootsessionuuid` (lowercased) identifies the boot in both shell probes and the C99 helper. Missing, malformed, or all-zero values degrade to `unknown` / `CONTEXT_UNAVAILABLE` without falling back to `kern.boottime`. |
| Native file read, write, patch and changeset apply | Implemented (CI native helper tested; real SSH pending) | Hash guards, no-follow opens (`O_NOFOLLOW`), and `flock` work without GNU `flock`; verified transfer checksums fall back to `shasum -a 256`. |
| Detached PGID Runs and waited local egress | Implemented (CI native helper tested; real SSH pending) | Start, poll, wait, read logs, cancel, and RH02 local egress work via the native C99 helper (`wait4` RSS normalized from bytes to KiB). |
| Sessions and guarded terminal input | Degraded | Stock macOS lacks `tmux` and `flock` (and ships BSD `base64` without `-w0`). Create and list report `REMOTE_DEPENDENCY_MISSING` when `tmux` or `flock` is absent. |
| Run autopsy | Degraded | Terminal records report `wait4` usage with controller counters null. Live Linux procfs inspection returns `UNSUPPORTED_REMOTE_OS`. |
| Network isolation, cgroup containment, ephemeral and lazy workspaces | Unsupported | `UNSUPPORTED` before execution. No fallback to a normal Run. |

## Docs, schemas, and verification

- [Architecture and ownership](docs/ARCHITECTURE.md)
- [Contract ledger](docs/CONTRACT.md)
- [Request schema v10](schemas/request-v10.schema.json) and [Result schema v10](schemas/result-v10.schema.json)
- [Agent skill](skills/rhost/SKILL.md)
- [Glama MCP server listing](https://glama.ai/mcp/servers/starfield17/rhost)
- [Contributor rules](AGENTS.md) and [Maintenance policy](docs/MAINTENANCE.md)

```bash
make test-smoke   # offline Rust black-box suite (no network)
make check        # fmt, clippy, unit/contract/structure/portability/packaging checks

# Manual pre-release real-SSH suites (require an explicit target)
RHOST_TEST_HOST=<user>@<host> RHOST_BIN=./target/debug/rhost make test-live
RHOST_TEST_HOST=<user>@<host> RHOST_BIN=./target/debug/rhost make test-live-session
RHOST_TEST_HOST=<user>@<host> RHOST_BIN=./target/debug/rhost make test-live-all
```

`make test-smoke` and `make check` run offline; CI builds the shipping Linux helpers and verifies them against disposable strict-host-key `sshd` fixtures. Real-host `test-live*` and `test-live-helper` runs are optional manual pre-release verification; see [Maintenance policy](docs/MAINTENANCE.md).

## License

`rhost` is released under the [BSD 3-Clause License](LICENSE).
