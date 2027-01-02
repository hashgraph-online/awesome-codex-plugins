# LogBrew CLI map for debugging

Every command here is in the help of the released `logbrew` CLI. Run
`logbrew --help` or `logbrew <topic> --help` to see the version you have.

## Install and access

If the `logbrew` CLI is not installed, ask the person to install it. The
[CLI guide](https://docs.logbrew.co/guides/cli#install-the-cli) lists the
install methods.

Read access comes from one of 2 sources:

- Account access: a person runs `logbrew login` once. Check it with
  `logbrew status --json`. In a container, CI job, or remote shell where no
  browser can open, use `logbrew login --device --json` (`--no-open` is an
  alias; pass `--provider <name>` to pick a provider other than `github`). It
  prints a verification URL and code on 1 JSON line, waits for browser approval
  on another device, and prints 1 final JSON line on completion.
- A project read key: set `LOGBREW_TOKEN` to a key of kind `read`. Check it
  with `logbrew status --json`: it validates the read key against
  `GET /api/auth/read-key` and exits `0` with `authenticated: true`,
  `credential: "read_key"`, and `project_id`. Telemetry reads (`read logs`,
  `read issues`, `read actions`, `read releases`, `read metrics`, `traces`,
  `read trace`) and `watch` use the read key's single project without
  `--project`. Project-scoped `analytics` subcommands and
  `explain release|metric|span` still require `--project` (or a default
  project from the environment or `.env`): read `project_id` from
  `logbrew status --json`, not `logbrew projects --json` (which returns `403`
  for a read key).

## Default project resolution

When you omit `--project` (or `--project-id`) on project-scoped commands
(`read logs`, `read issues`, `read actions`, `read releases`, `read metrics`,
`traces`, `read trace`, `explain span|release|metric`, `deploy`, `analytics`,
`doctor`, `issues ownership`, `issues assignees`, bulk issue updates, and
`debug-artifacts`), the CLI resolves a default project UUID in this order:

1. Explicit `--project` or `--project-id` flag.
2. Process environment variable `LOGBREW_PROJECT_ID` or `LOGBREW_PROJECT`.
3. Repository `.env.local` or `.env` (written by `logbrew setup`), searching
   upward from the current directory to the Git repository root.

Invalid UUIDs and conflicting `LOGBREW_PROJECT_ID` and `LOGBREW_PROJECT`
values in the same scope fail before any network request. With a project read
key in `LOGBREW_TOKEN`, optional telemetry reads keep the read key's
single-project scope unchanged.

## Commands by step

| Step | Command | Read in the JSON |
| --- | --- | --- |
| Access | `logbrew status --json` | Authentication state (`credential: "read_key"` and `project_id` for a project read key) |
| 1. Find the issue | `logbrew read issues --project "$PROJECT_ID" --environment production --status unresolved --since "$SYMPTOM_START" --json` | Issue IDs, titles, counts, release |
| 1. Start with urgent issues | `logbrew read issues --project "$PROJECT_ID" --status unresolved --priority high --since 24h --json` | Same, filtered by priority |
| 2. Stack and first release | `logbrew investigate issue "$ISSUE_ID" --occurrence recommended --json` | `subject.first_seen_at`, `event.id`, `event.occurred_at`, `occurrence_selection.reason`, `cause.status`, `fix.status`, `correlations.trace`, `impact.user_impact.status`, `impact.affected_subjects`, `evidence.status`, `next_actions` |
| 2. First occurrence | `logbrew investigate issue "$ISSUE_ID" --occurrence first --json` | The earliest retained occurrence |
| 2. Short summary | `logbrew explain issue "$ISSUE_ID" --json` | Same contract as `investigate issue` |
| 3. Trace | `logbrew read trace "$TRACE_ID" --project "$PROJECT_ID" --json` | Spans of 1 trace |
| 3. Trace summary | `logbrew explain trace "$TRACE_ID" --json` | Failure and correlation context |
| 3. Exact span investigation | `logbrew explain span "$TRACE_ID" "$SPAN_ID" --project "$PROJECT_ID" --environment production --release "$RELEASE" --json` | Selected-branch topology, same-release peer baseline, exact-span logs, same-trace signals, explicit limits (does not prove root cause) |
| 3. Logs of the trace | `logbrew read logs --trace "$TRACE_ID" --project "$PROJECT_ID" --since 24h --json` | Logs linked to the trace |
| 3. Logs in a window | `logbrew read logs --project "$PROJECT_ID" --service "$SERVICE" --environment production --since "$WINDOW_START" --until "$WINDOW_END" --json` | Logs around the first event |
| 3. Error logs by text | `logbrew read logs --project "$PROJECT_ID" --severity error --search "$TEXT" --since 24h --json` | Matching error logs |
| 3. Error traces | `logbrew traces --project "$PROJECT_ID" --service "$SERVICE" --status error --since 24h --json` | Failed requests |
| 3. Metric investigation | `logbrew explain metric "$METRIC_NAME" --project "$PROJECT_ID" --service "$SERVICE" --environment production --since 24h --json` | Metric semantics, prior-window comparison, linked trace exemplars, nearby deployments |
| 3. Metric samples | `logbrew read metrics --project "$PROJECT_ID" --name "$METRIC_NAME" --service "$SERVICE" --environment production --since "$WINDOW_START" --until "$WINDOW_END" --json` | Bounded raw metric samples and trace/span links |
| 7. Verify a fix | `logbrew investigate issue "$ISSUE_ID" verify --baseline-occurrence "$OCCURRENCE_ID" --candidate-deployment "$DEPLOYMENT_ID" --json` | `status`: `recurrence_observed`, `no_recurrence_observed`, `insufficient_traffic`, or `unavailable` |
| 7. Watch live | `logbrew watch issues --json` | New issue events as they arrive |
| After approval | `logbrew resolve "$ISSUE_ID" --json` | Changes issue status. Ask first: show the command and wait for a yes |

`--since` takes a duration such as `30m`, `24h`, or `7d`, or an RFC 3339
time. `--until` is an RFC 3339 time and is exclusive. Severity values are
`info`, `warning`, `error`, and `critical`. In CLI `v0.1.104` and newer,
`read issues` accepts `--severity <info|warning|error|critical>` with 1
case-insensitive value, and `--level` is an alias. Those builds also request
`response_version=18` on `investigate issue` and `explain issue` to include
per-kind counts and coverage in `impact.affected_subjects`. LogBrew stores
OpenTelemetry OTLP logs, traces, and metrics in the same way as SDK data
([OpenTelemetry guide](https://docs.logbrew.co/guides/opentelemetry)).

## Local MCP server and connected clients

Use the MCP subcommands below to configure supported AI clients, run a local
stdio MCP server, or manage connected hosted MCP clients:

| Action | Command | Notes |
| --- | --- | --- |
| Preview hosted MCP client config changes | `logbrew mcp install --dry-run --json` | Previews diffs for detected clients without writing files. Repeat `--client "$CLIENT"` to target specific clients. Ask first before writing config files. |
| Configure hosted MCP client | `logbrew mcp install --client "$CLIENT" --yes --json` | Ask first: preview the diff with `--dry-run` and wait for a yes before writing files. Without `--client`, auto-detects clients in the current or home directory. Pass `--yes` when stdout is redirected. Preserves existing servers and settings. Symlinks, malformed files, and a missing `HOME` for user configs fail closed. |
| Run local stdio MCP server | `logbrew mcp serve` | Reuses stored `logbrew login` credentials or `LOGBREW_TOKEN` with no second browser sign-in. Starts read-only by default; repeat `--project "$PROJECT_ID"` to limit projects and pass `--url "$API_URL"` to override `LOGBREW_API_URL`. Advertises static read-only prompts via `prompts/list` and `prompts/get`, exposes a compact Draft 2020-12 `outputSchema` that wraps `{data, error}` on `tools/list`, and supports `output_schema: true` in `search`. Diagnostics stay off stdout to keep JSON-RPC framing clean. |
| Enable write tools on local stdio MCP | `logbrew mcp serve --project "$PROJECT_ID" --allow-write` | Ask first before enabling `--allow-write` for issue triage and project writes. |
| List connected hosted MCP clients | `logbrew mcp grants --json` | Lists active OAuth grants and their grant IDs for the hosted server. Requires account sign-in; project ingest keys are refused. |
| Revoke a connected hosted MCP client | `logbrew mcp revoke "$GRANT_ID" --yes --json` | Ask first: show the grant ID and wait for a yes. Requires `--yes` and account sign-in; project ingest keys are refused. |

Supported `logbrew mcp install` targets and config files:

| Client | `--client` ID | Aliases | Scope | Config file |
| --- | --- | --- | --- | --- |
| Claude Code | `claude` | `claude-code` | Project | `.mcp.json` |
| Cursor and Grok Build | `cursor` | `grok`, `grok-build` | Project | `.cursor/mcp.json` |
| VS Code and GitHub Copilot | `vscode` | `vs-code`, `github-copilot` | Project | `.vscode/mcp.json` |
| Codex | `codex` | none | Project | `.codex/config.toml` |
| OpenCode | `opencode` | none | Project | `opencode.json` |
| Gemini CLI | `gemini-cli` | `gemini` | Project | `.gemini/settings.json` |
| Google Antigravity | `antigravity` | none | User | `~/.gemini/config/mcp_config.json` |
| Windsurf | `windsurf` | none | User | `~/.codeium/windsurf/mcp_config.json` |
| Cline | `cline` | none | User | `~/.cline/data/settings/cline_mcp_settings.json` |
| Kiro | `kiro` | none | User | `~/.kiro/settings/mcp.json` |
| Zed | `zed` | none | User | `~/.config/zed/settings.json` |

## Read every page

A list returns 1 page. Add `--pagination cursor` and continue with
`--cursor-time` and `--cursor-id` from `next_cursor`. Keep the same filters
and `--limit` on each page. Stop when `next_cursor` is `null`.

```bash
logbrew read issues --project "$PROJECT_ID" --status unresolved --since 24h --pagination cursor --limit 100 --json
```

## JSON output and confirmations

CLI `v0.1.103` and newer default to JSON automatically when stdout is
redirected and a coding agent sets `CLAUDECODE`, `CODEX_CI`, `CURSOR_AGENT`,
`GEMINI_CLI`, `OPENCODE`, or `OPENCODE_CLIENT` (ignoring empty values and
`0`, `false`, `no`, or `off`). Set `LOGBREW_OUTPUT=json` or
`LOGBREW_OUTPUT=text` to override the default; `--json` always takes
precedence and stays recommended for portability across terminals, shell
scripts, and older builds.

In those agent sessions, mutating commands (`projects archive`,
`projects keys revoke`, `mcp revoke`, and `mcp install`) require `--yes`,
even in text mode. On `confirmation_required`, read `next` and ask first
before running with `--yes`.

## Exit codes

- `0`: the command ran. A successful JSON result keeps the API shape and
  does not always have an `ok` field.
- `1`: the command failed while it ran.
- `2`: the CLI rejected the command. Read `error` and `next` on standard
  error, fix the syntax, then run it again.

Errors go to standard error. Do not merge standard output and standard error.
