---
name: verify-change
description: Use when the user asks to run checks or verify a code change. Show configured checks relevant to the agreed scope, run the selected checks, and report execution separately from static review.
---

# Verify a change

1. Resolve the Git scope first: package or paths plus the session ID, base, or working-tree diff being verified. If that choice is ambiguous, ask one concise question before running checks.
2. Read the active `repopilot.toml` verification entries. Show available IDs and commands, mark those relevant to this scope, and select only checks requested or agreed. Do not infer a passing check from a RepoPilot decision.
3. With MCP, call `repopilot_review_change` with the agreed `verify` IDs when the scope is its current diff or a base ref. MCP does not select a session ID; use CLI for an exact session scope. Each selected command requires the client's one-time form consent; if MCP reports a check skipped or consent is unavailable, report that state. The MCP process has the host user's permissions.
4. Without MCP, run `repopilot review <path>` with the same scope and one `--verify <id>` per selected check. For a session, retain `--since-snapshot --session-id <id>`; for a branch, retain the agreed `--base <ref>`.
5. Report RepoPilot's static decision and evidence separately from each executed check's result. Name checks as passed, failed, skipped, or not run; never describe static analysis alone as tests passing.

If the checkout or files change after a result, that result is stale: re-resolve the same scope and rerun the review and selected checks. If the MCP `analysis_handle` is stale, start a fresh `repopilot_review_change` call.

Reference: [verification configuration](../../../../../docs/configuration.md#explicit-local-verification), [CLI guide](../../../../../docs/cli.md), [MCP tools](../../../../../docs/mcp.md).
