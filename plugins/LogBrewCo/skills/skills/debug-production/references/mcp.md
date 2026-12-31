# LogBrew MCP map for debugging

The hosted LogBrew MCP server is at `https://logbrew.co/mcp`. It works only
on the projects that the person approved when they connected. The `read`
scope lets it read. The `write` scope also lets it change issues and
projects. The person can decline the `write` scope when they connect.

## Connect

Claude Code:

```bash
claude mcp add --transport http logbrew https://logbrew.co/mcp
claude mcp login logbrew
```

Codex:

```bash
codex mcp add logbrew --url https://logbrew.co/mcp
codex mcp login logbrew
```

Grok Build (formerly Cursor):

```bash
grok mcp add --transport http logbrew https://logbrew.co/mcp
```

Other clients: add `https://logbrew.co/mcp` as a remote HTTP MCP server, or
configure supported clients with the `logbrew` CLI (see
[references/cli.md](cli.md)). See
[Connect an AI agent with MCP](https://docs.logbrew.co/guides/mcp).

Clients can inspect server metadata without a token through the hybrid
SEP-2127 and SEP-1649 MCP Server Card at
`https://logbrew.co/.well-known/mcp/server-card.json` or
`https://logbrew.co/mcp/server-card`. The Server Card returns `repository`,
`protocolVersion`, `supportedProtocolVersions`, `serverInfo`, `capabilities`,
per-host OAuth `authentication`, `remotes`, and compact `tools` definitions
(omitting `outputSchema` and `_meta`).

## URL filters

Restrict the hosted endpoint at `https://logbrew.co/mcp` in the URL when an
agent should only read or only load selected tool groups:

- Read-only endpoint: use `https://logbrew.co/mcp/readonly` (or `?readonly=true`
  or `?readonly=1`) to restrict `tools/list`, `search`, and execution to
  read-only operations. Write calls fail in-band with `permission_denied` even
  when the OAuth grant includes `write`.
- Toolset filter: append `?toolsets=<groups>` (for example,
  `https://logbrew.co/mcp?toolsets=issues,logs`) to restrict `tools/list`,
  `search`, and execution to comma-separated toolsets.
- Canonical toolsets: `actions`, `analytics`, `issues`, `logs`, `metrics`,
  `projects`, `releases`, `spans`, `summary`, and `traces`.
- Combine filters with `?auth=required` when needed, such as
  `https://logbrew.co/mcp/readonly?toolsets=issues,logs`. Unsupported query
  parameters, duplicate parameters, empty values, or unknown toolset names
  return HTTP `400`.

## Tools

The server has 1 tool for each operation. The tool name is the operation
name without its version, with `_` in place of each `.`. For example, the
`issues_list` tool runs `issues.list`.

A tool runs the newest version of its operation. If the version in this table
is older, use the input fields from the tool's input schema. Omit an optional
field; do not send `null`.

All 40 listed operation tools include a compact Draft 2020-12 `outputSchema`
in `tools/list` that wraps each operation's output root type in the
`{data, error, provenance}` result envelope. The full `tools/list` response
stays under 9,500 estimated tokens. The unlisted `search` and `execute`
compatibility tools declare the full shared result envelope `outputSchema`.
Pass `output_schema: true` alongside `operation` in `search` to inspect an
operation's exact `output_schema` JSON Schema before parsing its `data`
payload.

## Prompts

Both the hosted server and the local `logbrew mcp serve` server expose 4
static MCP prompts via `prompts/list` and `prompts/get`. Every prompt uses
read-only catalog operations, so all 4 work on both read-only and read-write
connections. Each argument must be a non-empty string up to 256 bytes without
control characters.

| Prompt | Required arguments | Optional arguments | Purpose |
| --- | --- | --- | --- |
| `debug_production_issue` | `issue_id` | `project_id` | Investigate a production error or regression across issues, traces, logs, and releases. |
| `investigate_slow_trace` | `trace_id` | `project_id` | Break down latency bottlenecks across the trace waterfall, spans, and service metrics. |
| `verify_release_health` | `project_id` | `release`, `environment` | Check post-deploy health across new or regressed issues and signal volume. |
| `analyze_product_funnel` | `project_id` | `since` | Analyze user conversion, navigation paths, and segment differences. |

## Operations by step

| Operation | Input fields | Step |
| --- | --- | --- |
| `projects.list.v2` | none | 1. Find the `project_id` of the approved project. |
| `issues.list.v8` | `project_id`, `environment`, `release`, `service_name`, `status`, `priority`, `severity`, `since`, `until`, `limit` | 1. Find the failing issue. 7. Check the new release. |
| `issues.investigate.v18` | `issue_id`, `selection`, `occurrence_id` | 2. Stack, first-seen release, impact, affected subjects, trace link. `selection` is `recommended`, `first`, or `latest`. |
| `traces.investigate.v3` | `trace_id`, `project_id`, `environment`, `release` | 3. The trace of the failing request. |
| `spans.investigate.v1` | `project_id`, `environment`, `release`, `trace_id`, `span_id` | 3. Exact span branch topology, same-release peer baseline, exact-span logs, and linked issues (`spans_investigate`). |
| `logs.list.v1` | `project_id`, `trace_id`, `service_name`, `environment`, `release`, `severity`, `search`, `since`, `until`, `limit` | 3. Logs of the trace or of a time window. |
| `metrics.investigate.v2` | `project_id`, `name`, `service_name`, `environment`, `release`, `since`, `until`, `interval`, `group_by`, `series_limit` | 3. Metric semantics, prior-window comparison, exemplars, and deployments (`metrics_investigate`). |
| `metrics.list.v1` | `project_id`, `name`, `service_name`, `environment`, `release`, `since`, `until`, `limit` | 3. Bounded raw metric samples and trace/span links (`metrics_list`). |
| `issues.owners.v2` | `issue_id` | 4. Suggested owners of the failing code. |
| `issues.ownership.v2` | `project_id` | 4. Project ownership rules, CODEOWNERS text, unresolved owners, and `auto_assign` (`issues_ownership`). |
| `releases.list.v1` | `project_id`, `environment`, `service_name`, `since`, `until` | 2. Releases and their health around the first event. |
| `summary.volume.v1` | `project_id`, `since`, `until`, `environment`, `release`, `service_name`, `interval` | 7. Event counts before and after a deploy. |
| `issues.resolve.v1` | `issue_id` | After step 7, only when the person asks. **Ask first.** Marks the issue resolved. |

## Read the result

- Each result has `data`, `error`, and `provenance`. An operation error
  returns no data. Follow its `next_action`.
- A list page is not the full population. Send the cursor fields that the
  schema names, such as `cursor_time` and `cursor_id`, from `next_cursor`.
  Keep the same filters on each page.
- To read a fixed window, send `since` and `until` together. `since` is
  inclusive and `until` is exclusive.
- A read of a project that was not approved returns `permission_denied`. Do
  not try another project.
- A tool that changes data, such as `issues_resolve`, needs the `write`
  scope. Without it, write tools are omitted from the tool list and calls
  return `insufficient_scope`.
- The MCP server cannot record deployments. Use the CLI for that, with
  permission.
