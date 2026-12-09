---
name: prepare-change
description: Use when the user asks to prepare, scope, or plan a code change before editing. Identify the target package, gather RepoPilot context, find related tests, and capture the requested outcome.
---

# Prepare a change

1. Resolve the repository, current diff or named session/base, target package or paths, and intended outcome. Check `git status --short` and changed path names so existing work is not silently included. If two scopes are plausible, ask one concise question before scanning broadly.
2. Keep a one-sentence statement of the user's intent, target paths, and relevant behavior in the task notes. Reuse it as MCP review's bounded `intent` when available; for CLI, use an existing intent TOML if supplied rather than creating one implicitly.
3. With MCP, call `repopilot_context` using the package directory as `path`; use `repopilot_explain_file` on the likely entry point when its role or rules matter. Find tests from the local tree with `rg --files` and targeted references.
4. Without MCP, run `repopilot ai context <package-path>` and use the same targeted `rg` searches for tests and callers. If the package path is unclear, ask; use `.` only when the repository itself is the stated scope.
5. Return the resolved Git scope, package context, candidate tests, and captured intent. Context is orientation; it does not prove tests passed or authorize edits beyond the stated scope.

If an MCP context request using `analysis_handle` says the workspace changed, discard that context and request a fresh one for the same path. Re-check Git scope after edits begin.

Reference: [CLI guide](../../../../../docs/cli.md), [MCP tools](../../../../../docs/mcp.md), [plugin setup](../../README.md).
