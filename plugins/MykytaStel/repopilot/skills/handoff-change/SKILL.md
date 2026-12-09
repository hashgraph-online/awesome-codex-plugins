---
name: handoff-change
description: Use when the user asks for a handoff, status transfer, or next-agent brief for code work. Summarize the revision, open findings, completed checks, and next action.
---

# Hand off a change

1. Resolve the handoff scope. Capture the branch, `git rev-parse HEAD`, relevant changed paths, and session ID or base ref. If the intended change is unclear, ask one concise question.
2. With MCP, call `repopilot_context` for the package or repository. Pass the latest review's `analysis_handle` when available so context is tied to that revision. Without MCP, run `repopilot ai context <path>` and `repopilot review <path> --since-snapshot --session-id <id> --detail full`, or use the agreed `--base <ref>` for a branch; record the current Git revision alongside the result.
3. If no fresh review exists, obtain one with `repopilot_review_change` or the CLI command above. Include only current findings, checks actually executed and their outcomes, unresolved decisions, and one concrete next action. If edits occurred after the review, rerun it before handing off.
4. Until H08 provides a dedicated handoff contract, use RepoPilot context as an orientation brief and write the transfer in the current conversation. It is not a persisted handoff record or a complete review receipt.

If the MCP handle is rejected as stale, regenerate context and review at the current revision. Never carry forward an old clean result as current.

Reference: [CLI guide](../../../../../docs/cli.md), [MCP tools](../../../../../docs/mcp.md), [plugin setup](../../README.md).
