# MCP setup and structured requests

`rhost mcp` runs a local stdio MCP server that dispatches remote operations over system OpenSSH. Your MCP client owns the local server process; remote files, per-Run monitors, and `tmux` own everything persistent.

## Connect a client

Install the `rhost` CLI first and confirm OpenSSH auth/host keys work—`rhost` never prompts for credentials or disables host-key verification. If a GUI client has a different `PATH` or `SSH_AUTH_SOCK` than your shell, configure the absolute path to `rhost`.

Portable stdio launch config:

```json
{"command":"rhost","args":["mcp"]}
```

**Codex CLI** (`~/.codex/config.toml` or project `.codex/config.toml`):

```bash
codex mcp add rhost -- rhost mcp
codex mcp list
```

```toml
[mcp_servers.rhost]
command = "rhost"
args = ["mcp"]
tool_timeout_sec = 360  # keep larger than your longest wait/observation timeout
```

**Claude Code** (project-local scope):

```bash
claude mcp add --transport stdio --scope local rhost -- rhost mcp
claude mcp get rhost
```

See [Codex MCP configuration](https://developers.openai.com/codex/mcp) and [Claude Code MCP configuration](https://code.claude.com/docs/en/mcp) for scopes and client-side tool search. Installing the skill/plugin does not auto-register MCP.

## Discover and call tools

The default `--profile core` exposes **nine flat-argument tools** (< 20 KB serialized inventory). Each tool routes by `action` or input fields:

| Tool | Actions & purpose |
| --- | --- |
| `rhost_brief` | `brief` (default), `hosts` (no `host`), `audit` (local trail, optional `host` filter & `limit`), `doctor`, `connection_status`, `observe`, `wait` (requires `after_boot`, optional `expect_host_key`, `until`, `timeout_ms`). Start here on unfamiliar hosts. |
| `rhost_read` | Bounded file reads by `path` or `paths`. Supports `text`, `image`, and `auto` detection. |
| `rhost_edit` | `patch`, `write`, `changeset_apply`, `changeset_query`, `changeset_recover`, `changeset_list`. Auto-uses last observed hash for CAS; `write`/`patch` accept optional `timeout_ms`. |
| `rhost_find` | Find regular files under a root; add `pattern` for literal text search with hashes. |
| `rhost_run` | `start` (optional `tree`, `network`, `containment`, `memory_max_bytes`, `cpu_max_percent`, `pids_max`, or positive `wait_ms` + `until_match`), `matrix` (same network and cgroup options), `wait` (optional `until_match`, `match_mode` `fixed`\|`regex`, `match_stream` `stdout`\|`stderr`\|`both`, `from_offset`), `watch`, `autopsy`, `diff`, `apply`, `discard`, `read`, `search`, `signal`, `list`. Caller ledger fills omitted identities/cursors. |
| `rhost_exec` | Short foreground shell execution (`command`, optional `cwd`, `env`, `timeout_ms`, `if_boot_id`). |
| `rhost_term` | `create`, `list`, `exec`, `send`, `read`, `recover`, `close`. Read accepts `contains`. Send accepts `if_cursor`, `if_tail_contains` and `if_screen`. Raw byte stream or `mode: "screen"` snapshot. Accepts optional `if_boot_id`. |
| `rhost_transfer` | `put`/`get` (optional `resume`, `checksum`, `mkdir_parents`, `timeout_ms`), `sync`/`mirror` (optional `delete`, `dry_run`, `checksum`, `excludes`, `timeout_ms`), `batch` (`manifest`, optional `timeout_ms`), `push` (publish working tree), `pull` (fetch from tree or Run). Accepts optional `if_boot_id`. |
| `rhost_tunnel` | `open` (`host`, optional `kind` `local`\|`reverse`\|`socks`, `listen`, `destination`, `mode` `ssh`\|`helper`, `allow_exposure`, `if_boot_id`), `list` (local records), `close` (`tunnel_id`). |
| `rhost_admin` | `version` (no `host`), `helper_prepare`, `metadata`, `connection_reset`, `state_list`, `state_usage`, `state_prune`, `run_prune`, `changeset_prune`. Requires `--profile admin` or `full`. |

Example `rhost_read` call:

```json
{"host":"gpu","path":"~/work/project/config.toml","max_bytes":4096}
```

- Everyday calls return compact text (raw output for `exec` and single-file reads; short receipts for writes/patches) alongside the schema-v10 envelope in `structuredContent`. Tool failures always include the full error envelope in text. Pass `debug: true` on a call only when a text-only client needs the full JSON envelope (never inside `rhost request`).

- Image reads return native MCP image items alongside structured metadata (media type and SHA-256).
- Always inspect completion and partial-result fields before retrying—a successful `exec` or `run` observation can still report a nonzero child exit code.
- `rhost_brief` reports boot-keyed facts, live activity, and remote instructions (`refresh: true` forces a fresh probe). You rarely need `helper_prepare` manually; `rhost_run` and file tools prepare the helper automatically.

### Profiles

Select a profile at server startup (restart MCP to change it):

- `--profile core` (default): the 9 core tools above
- `--profile admin`: only `rhost_admin`
- `--profile full`: all 10 tools
- `--with-output-schema`: attaches result-envelope schemas (and emits full JSON text on every call)

Local `policy.toml` rules apply identically across CLI, structured requests, and every MCP profile; see [SAFETY.md](SAFETY.md#local-policy). Note that file reads may prepare the remote helper cache even though they do not mutate user files.

## One JSON request without MCP

Pipe a single closed JSON request (up to 16 MiB) through the CLI:

```bash
rhost request --from - <<'EOF'
{"schema_version":10,"operation":"fs.read","host":"gpu","params":{"path":"~/work/project/config.toml","max_bytes":4096}}
EOF
```

- Outer fields: `schema_version`, `operation`, `params`, plus `host` for remote operations (`version`, `hosts`, `audit`, `run.matrix`, `tunnel.list`, and `tunnel.close` forbid `host`). Unknown or duplicate fields fail before SSH.
- Remote operations (`exec`, `run.*`, `fs.*`, `device.push`/`pull`, `session.*`, `host.brief`, `doctor`, `connection.status`/`observe`/`reset`, `tunnel.open`, `metadata`, `helper.prepare`, `state.*`) accept optional `if_boot_id` to refuse capability effects if the remote `boot_id` changed (private helper cache preparation may still run; local operations and `connection.wait` reject `if_boot_id` before probing).

## Bounded context and continuation

- **Watch without body bloat**: `rhost_run` with `action: "watch"` returns status, completion, and stream counters only. Add `stdout_since`, `stderr_since`, or `max_bytes` (default 4096) for bounded base64 pages, resuming from each stream's `next`. RH02 reuses the verified helper channel across compatible calls.
- **Focused log reads**: `run.read` returns a bounded 4096-byte retained tail by default (`text` or `base64`); `run.search` scans literal matches with context (`since = data.next` with fixed `until`). Retention gaps are unavailable bytes, not empty output.
- **Default page budgets**: 8192 bytes for file content; 4096 bytes for session read/exec. Always copy returned continuation parameters rather than estimating offsets from rendered text length. See [Run containment](RUNS.md#run-containment) for cgroup v2 options.

## Admission limits and cancellation

| Pool | Active slots | Queue capacity |
| --- | :---: | --- |
| Ordinary remote calls | 16 | 32 calls (32 MiB queued args) |
| Control calls (`run.signal`, `session.recover`/`close`, `connection.reset`, `tunnel.close`) | 2 | 8 calls (4 MiB) |
| Local discovery (`hosts`, `version`, `audit`, `tunnel.list`) | 2 | 8 calls |

- Exceeding queue capacity fails fast before dispatch with `MCP_BUSY`. Canceled queued calls are dropped and never submit later.
- Canceling a foreground `rhost_exec` can stop its remote command group.
- Canceling a Run observer or closing stdio EOF never kills the remote Run or tmux pane (though an already-submitted `session exec` timeout is not revoked). Because the MCP SDK may suppress a canceled call's reply, retain identities and re-observe via `watch` or `session list`/`read` before retrying.
