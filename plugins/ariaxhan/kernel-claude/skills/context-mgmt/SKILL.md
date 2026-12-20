---
name: context-mgmt
description: "Context engineering: compaction, progressive disclosure, structured notes via AgentDB. Triggers: tokens, compaction, memory, handoff, summarize, context window."
allowed-tools: Read, Bash, Task
kernel:
  kind: methodology
  version: 1
  side_effects: none
  confirmation: none
---

<skill id="context-mgmt">

<purpose>
Context is finite. Every token competes for attention.
Longer context makes things WORSE (30%+ accuracy drop for middle info).
Progressive disclosure: load what's needed when it's needed.

**Reasoning fidelity is the real metric, not token count.** Quality degrades at ~60-70% fill, not at the limit.
</purpose>

<prerequisite>
Monitor context usage. Hand off proactively at 60% of the auto-compact window, so the governed kernel.handoff/v1 manifest is written before Claude Code's native auto-compact replaces history with an ungoverned summary.
Run /autocompact (no args) to read the live window; the default is model-dependent and changed in Claude Code 2.1.334. Use /context for current fill. Verified 2026-12-10 on Claude Code 2.1.345, Opus 5.5: window 1m, /context denominator 1m. If /autocompact reports a smaller window, take 60% of that window, not of the model maximum. This skill is for methodology.
</prerequisite>

<reference>
Skill-specific: skills/context-mgmt/reference/context-mgmt-research.md
Architecture: _meta/research/context-graph-architecture.md
Graph telemetry (shadow): JSON receipts → `agentdb graph-project` / `graph-suggest` (see orchestration/agentdb/graph-project.py). Canonical JSON manifests remain authoritative.
</reference>

<core_principles>
1. COMPACTION: Summarize and reinitialize. Keep architecture decisions, discard noise.
2. STRUCTURED NOTES: AgentDB + active.md persist across context resets.
3. MULTI-AGENT: Delegate research to subagents. They explore, report summaries. Cap the return at ~1,000-2,000 tokens (conclusion + path:line evidence, no raw dumps); the exploration context stays in the subagent.
4. MINIMAL READS: grep/glob to find, then read specific sections.
5. TOOL RESULT CLEARING: Old tool output rarely needs to stay in context. When calling the Claude API directly (not via this harness), prefer the server-side `context-management-2025-06-27` beta over hand-rolled truncation: `clear_tool_uses_20250919` clears old tool results past a token trigger (client keeps full history, no sync needed), `clear_thinking_20251015` clears old thinking blocks while preserving cache hits. Client-side SDK compaction (`compaction_control`, TypeScript/Ruby) is deprecated; use server-side `compact_20260112` for summarization, which takes its own beta header `compact-2026-01-12`, not `context-management-2025-06-27`: `trigger` is `input_tokens` only (default 150000, minimum 50000), and custom `instructions` replace the default summarization prompt entirely, so restate the full framing (what to keep: goal, decisions, paths, errors) rather than appending. `pause_after_compaction: true` returns `stop_reason: "compaction"` with only the compaction block, so you can re-append recent messages or key instructions, then resend without the flag to continue. Ordering: `clear_thinking_20251015` must precede `clear_tool_uses_20250919` in `edits`. Set `exclude_tools` for results that must survive; clearing tool results invalidates the cached prefix, so set `clear_at_least` so each clear pays for itself. Pair with the `memory_20250818` tool: Claude is warned as the threshold nears and saves state to memory files before results clear. `clear_tool_inputs` (default `false`) also drops call parameters. `clear_thinking_20251015` with no `keep` defaults to `thinking_turns: 1` on every model, even ones whose omitted-strategy default keeps all thinking (so including the edit silently drops older thinking and invalidates the cache there); set `keep` explicitly (`{type:"thinking_turns",value:N}` or `"all"`). `clear_tool_uses_20250919` defaults: `trigger` 100,000 `input_tokens`, `keep` 3 tool uses; if `clear_at_least` cannot be met the edit is not applied. On Fable 5.1/Opus 5.5/Sonnet 5.5/Haiku 5.5, server-side edits never invalidate thinking blocks, but hand-editing earlier turns client-side can; for accounts created on/after 2026-08-31 a replayed invalidated block is rejected unless you opt into dropping it. Verify clearing fired from `context_management.applied_edits` in the response (`cleared_tool_uses` / `cleared_thinking_turns` and `cleared_input_tokens`; in streaming, the final `message_delta`). Preview savings by passing `context_management` to `count_tokens`: it returns `original_input_tokens` beside the post-clearing `input_tokens`.
</core_principles>

<token_budget>
- CLAUDE.md: <150 lines (always loaded)
- rules/: <100 lines (always loaded)
- Skills: metadata only at startup, full content on demand
- Commands: only when invoked
- Reference docs: only when skill explicitly reads them
</token_budget>

<compaction_protocol>
1. CHECK fill level via /context. (gate: below 60% of the /autocompact window → continue; at or above → proceed to step 2)
2. Write critical state: `agentdb write-end '{"did":"X","next":"Y","blocked":"Z"}'`
3. Commit any uncommitted changes. (gate: clean working tree)
4. Generate handoff if complex work in progress: `/kernel:handoff`
5. Trigger compaction.
6. POST-COMPACT RESTORE:
   a. Read active.md for project context.
   b. Run `agentdb read-start` for failures, patterns, contracts.
   c. Check for pending checkpoints to review.
</compaction_protocol>

<fidelity_signals>
Watch for reasoning degradation BEFORE the token meter shows a problem:
- Hypothesis depth dropping: agent defaults to first idea, stops exploring alternatives
- Backtracking absent: errors patched in place instead of root-caused
- Step count contracting: multi-step plans collapse to one-shot attempts
- Cross-file awareness fading: agent forgets earlier files in the same session
- Inline checks disappearing: agent stops verifying assumptions before acting

Any one of these → compact or hand off NOW, even if fill is below 60% of the /autocompact window.
</fidelity_signals>

<continue_rewind_compact_clear>
Pick per turn (Anthropic, session-management post):
- Failed attempt, useful reads before it → REWIND (Esc Esc, `/rewind`) to just after the reads; re-prompt with what you learned. Don't correct in-thread: the dead end stays in context. "Summarize from here" leaves a note of what didn't work.
- Same task, bloated → `/compact <what comes next>`. Bad compacts happen when the summarizer can't predict your direction (an unrelated next request gets dropped), and it runs at peak context rot. Compact proactively, with the hint, before the fidelity signals appear.
- Genuinely new task → `/clear` with a brief.
- Quick question about what's already in the session (a file name, an earlier decision) → `/btw <question>`: answered from current context, adds nothing to history, runs while Claude works without interrupting the turn. Interactive only; it cannot fetch anything new (use a subagent for that).
- Will you need the tool output again, or only the conclusion? Conclusion only → subagent.
</continue_rewind_compact_clear>

<what_to_preserve>
Never compact away:
- Current task context and goal
- Active decisions and their rationale
- Blocking issues and error states
- File paths currently being worked on
- Uncommitted changes description
- Contract IDs and branch names
</what_to_preserve>

<what_to_compact>
Aggressively compress:
- Exploratory searches → "searched X, found Y at path:line"
- File reads → "read file, key insight: Z"
- Successful operations → "completed: X"
- Debugging traces → "root cause: X, fix: Y"
- Tool call history → "N tool calls, outcome: X"
- Research context → offload to AgentDB, keep one-line summary
</what_to_compact>

<failure_modes>
1. Agent tries too much at once → context exhausted mid-work
   Fix: Incremental progress with commits at each step.
2. Later agent assumes done prematurely → work incomplete
   Fix: Explicit done-when criteria with evidence required.
</failure_modes>

</skill>
