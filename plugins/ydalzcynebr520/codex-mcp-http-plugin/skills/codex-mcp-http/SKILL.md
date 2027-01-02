---
name: codex-mcp-http
version: 1.2.0
description: Guide Codex and any Streamable HTTP MCP client to use the codex_http_tools MCP server exposed by the local Codex MCP HTTP plugin, including Codex task and session tools.
author:
  name: ydalzcynebr520
  url: https://github.com/ydalzcynebr520
---

# Codex MCP HTTP

Use the `codex_http_tools` MCP server when the user wants to inspect or control the Windows machine that runs the plugin, or to invoke and manage local Codex tasks and sessions.

## Tools (17)

### Windows host tools

- `get_system_info` — hostname, OS version, CPU, memory and disk summary.
- `run_powershell` — run a PowerShell command and return stdout and stderr.
- `read_file` / `write_file` — read or write text files.
- `list_directory` — list files and folders.
- `take_screenshot` — capture the current desktop session to a PNG file.
- `clipboard` — read or write the Windows clipboard.
- `http_fetch` — fetch an HTTP or HTTPS URL and return its body.
- `open_url` — open a URL in the default browser.

### Codex task and session tools

- `codex_run_task` — run a Codex task synchronously (`codex exec --json`) in a working directory, or resume an existing session with `session_id`. Returns `session_id`, final message, usage and exit code.
- `codex_start_task` — start a Codex task in the background and return `task_id` / `session_id`; logs and metadata persist under `data/codex-tasks/`.
- `codex_task_status` — query a background task's status, PID, `session_id`, final message, usage and log tail.
- `codex_task_list` — list background tasks and status counts.
- `codex_task_cancel` — cancel a background task and terminate its process tree.
- `codex_session_list` — list local Codex sessions (id, title, time, cwd, model) with optional `query` / `cwd` filters.
- `codex_session_history` — read recent user/assistant messages of a session by UUID or session name.
- `codex_cli_status` — discover the local Codex CLI, report version, daemon status, redacted model config summary and task stats.

## Guidance

1. Call `get_system_info` first when you need quick host details; call `codex_cli_status` before running Codex tasks if the CLI path or model config is uncertain.
2. Keep `run_powershell` commands small and non-destructive; confirm with the user before writing or deleting files outside the task workspace.
3. Prefer `http_fetch` when only text content from a URL is needed.
4. For long-running Codex work use `codex_start_task`, then poll `codex_task_status`; use `codex_run_task` for short synchronous tasks.
5. Use `session_id` with `codex_run_task` to continue an existing session; avoid `full_auto: true` unless the user explicitly authorizes bypassing approvals/sandbox.
6. Summarize large tool output or task logs instead of pasting them verbatim.