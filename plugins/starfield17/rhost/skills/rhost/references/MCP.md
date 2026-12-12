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

The default `--profile core` exposes **eight flat-argument tools** (< 20 KB serialized inventory). Each tool routes by `action` or input fields:

| Tool | Actions & purpose |
| --- | --- |
| `rhost_brief` | `brief` (default), `hosts` (no `host`), `doctor`, `connection_status`, `observe`, `wait` (requires `after_boot`, optional `expect_host_key`, `until`, `timeout_ms`). Start here on unfamiliar hosts. |
| `rhost_read` | Bounded file reads by `path` or `paths`. Supports `text`, `image`, and `auto` detection. |
| `rhost_edit` | `patch`, `write`, `changeset_apply`, `changeset_query`, `changeset_recover`. Auto-uses last observed hash for CAS. |
| `rhost_find` | Find regular files under a root; add `pattern` for literal text search with hashes. |
| `rhost_run` | `start` (optional `tree`), `matrix`, `wait`, `watch`, `autopsy`, `read`, `search`, `signal`, `list`. Caller ledger fills omitted identities/cursors. |
| `rhost_exec` | Short foreground shell execution (`command`, optional `cwd`, `env`, `timeout`, `if_boot_id`). |
| `rhost_term` | `create`, `list`, `exec`, `send`, `read`, `recover`, `close`. Read accepts `contains`. Send accepts `if_cursor`, `if_tail_contains` and `if_screen`. Raw byte stream or `mode: "screen"` snapshot. |
| `rhost_transfer` | `put`/`sync` (local → remote), `get` (remote → local), `push` (publish working tree), `pull` (fetch from tree or Run). |
| `rhost_admin` | `version` (no `host`), `helper_prepare`, `metadata`, `state_list`, `state_usage`, `state_prune`, `run_prune`, `changeset_prune`. Requires `--profile admin` or `full`. |

Example `rhost_read` call:

```json
{"host":"gpu","path":"~/work/project/config.toml","max_bytes":4096}
```

- Every response carries the schema-v9 result envelope in `structuredContent`.
- Image reads return native MCP image items alongside structured metadata (media type and SHA-256).
- Always inspect completion and partial-result fields before retrying—a successful `exec` or `run` observation can still report a nonzero child exit code.
- `rhost_brief` reports boot-keyed facts, live activity, and remote instructions (`refresh: true` forces a fresh probe). You rarely need `helper_prepare` manually; `rhost_run` and file tools prepare the helper automatically.

### Profiles

Select a profile at server startup (restart MCP to change it):

- `--profile core` (default): the 8 core tools above
- `--profile admin`: only `rhost_admin`
- `--profile full`: all 9 tools
- `--with-output-schema`: attaches compact result-envelope schemas

Local `policy.toml` rules apply identically across CLI, structured requests, and every MCP profile; see [SAFETY.md](SAFETY.md#local-policy). Note that file reads may prepare the remote helper cache even though they do not mutate user files.

## One JSON request without MCP

Pipe a single closed JSON request (up to 16 MiB) through the CLI:

```bash
rhost request --from - <<'EOF'
{"schema_version":9,"operation":"fs.read","host":"gpu","params":{"path":"~/work/project/config.toml","max_bytes":4096}}
EOF
```

- Outer fields: `schema_version`, `operation`, `params`, plus `host` for remote operations (`version` and `hosts` forbid `host`). Unknown or duplicate fields fail before SSH.
- Foreground `exec`, native helper, `run`, and `fs` operations accept optional `if_boot_id` to refuse capability effects if Linux `boot_id` changed (private helper cache preparation may still run; other operations reject `if_boot_id` before probing).

## Bounded context and continuation

- **Watch without body bloat**: `rhost_run` with `action: "watch"` returns status, completion, and stream counters only. Add `stdout_since`, `stderr_since`, or `max_bytes` (default 4096) for bounded base64 pages, resuming from each stream's `next`. RH02 reuses the verified helper channel across compatible calls.
- **Focused log reads**: `run.read` returns a bounded 4096-byte retained tail by default (`text` or `base64`); `run.search` scans literal matches with context (`since = data.next` with fixed `until`). Retention gaps are unavailable bytes, not empty output.
- **Default page budgets**: 8192 bytes for file content; 4096 bytes for session read/exec. Always copy returned continuation parameters rather than estimating offsets from rendered text length. See [Run containment](RUNS.md#run-containment) for cgroup v2 options.

## Admission limits and cancellation

| Pool | Active slots | Queue capacity |
| --- | :---: | --- |
| Ordinary remote calls | 16 | 32 calls (32 MiB queued args) |
| Control calls (`run.signal`, session `recover`/`close`) | 2 | 8 calls (4 MiB) |
| Local discovery (`hosts`, `version`) | 2 | 8 calls |

- Exceeding queue capacity fails fast before dispatch with `MCP_BUSY`. Canceled queued calls are dropped and never submit later.
- Canceling a foreground `rhost_exec` can stop its remote command group.
- Canceling a Run observer or closing stdio EOF never kills the remote Run or tmux pane (though an already-submitted `session exec` timeout is not revoked). Because the MCP SDK may suppress a canceled call's reply, retain identities and re-observe via `watch` or `session list`/`read` before retrying.
