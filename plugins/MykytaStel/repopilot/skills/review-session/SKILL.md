---
name: review-session
description: Use after code edits when the user asks to review a change or before work is called complete. Review the agreed session or Git diff, report the decision and strongest evidence, explain one finding, and repeat after fixes.
---

# Review a change session

1. Resolve whether the user means the hook's session boundary, the current working-tree diff, or a branch against a base ref. If more than one fits, ask one concise scope question.
2. For a session, use its snapshot or hook-provided ID with `repopilot review --since-snapshot --session-id <id> --detail full`. Keep the same ID after edits. A missing, corrupt, or incompatible record returns a recovery action; follow it without silently creating a new baseline.
3. With MCP, call `repopilot_review_change` for the agreed current diff or explicit `base`. MCP currently reviews working-tree vs `HEAD` by default and does not accept a session ID; use it as a session review only when those scopes match. Without MCP, use the CLI command above for a session or `repopilot review <path> --base <ref>` for a confirmed branch scope.
4. Report the decision and its strongest evidence: path and line, finding or signal ID, and why it matters. Explain one leading finding with `repopilot_explain_finding` (`source: "last-review"`); use `repopilot_explain_review_signal` for a signal. On CLI, use `--detail full` for finding evidence or `--explain-signal <id>` for a signal.
5. After any fix, rerun the review with the same agreed scope and report what changed in the result. An MCP `analysis_handle` belongs to one workspace revision; after edits, start a fresh review instead of reusing it.

When integrity, broken-caller, security, or taint signals appear, follow the remediation guidance in the [review reference](../../../../../docs/agent-guardrail.md). Treat quiet-fallback signals as candidates to verify, not proof of harm. An execution check does not erase a finding about a weakened test: explain the changed check or restore it.

Reference: [CLI guide](../../../../../docs/cli.md), [MCP tools](../../../../../docs/mcp.md).
