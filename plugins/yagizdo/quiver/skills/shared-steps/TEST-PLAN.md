# Test Plan -- shared-steps

**Trigger:** Reference skill -- not directly invoked. Read by `/quiver:ship` and `/quiver:flow` at the steps that name `skills/shared-steps/SKILL.md`.

**Setup:**
- The research, fresh-session, and review-finding setups in `skills/ship/TEST-PLAN.md`.
- The review-stage setup (4) and the closing-check setup (10) in `skills/flow/TEST-PLAN.md`.

**Expected behavior:**
1. Both callers open this file at the step that needs it, not at the start of the run.
2. With no open fact, either caller prints the "Nothing to look up" line and dispatches no research agent; ship dispatches no `quiver:code-navigator` either.
3. The transcript search uses the real session id. A search for a name that still reads `<session id>` or `${...}` means the caller did not pass it.
4. A report of the current branch at the current commit is found, and no second review of that commit starts.
5. The fix plan names the report in `review_source:`, and `/work` runs it as a review-fix plan.

**Verification checklist:**
- [ ] `bash tests/skills/test-flow-contract.sh` passes: ship and flow each name all four steps, and this file holds no variable that only a skill body gets filled in.
- [ ] `bash tests/skills/test-ship-plan-pointers.sh` passes for ship, and the flow contract test runs it for flow.
- [ ] The skill is not in the slash-command menu and not in the block the SessionStart hook prints.

**Known gotchas:**
- Claude Code fills in `${CLAUDE_SESSION_ID}` when it loads a skill body. A file opened with Read keeps the literal text, so the id stays in the two callers.
- What only one caller does stays in that caller: ship's constraint question, its session limits, and its stop questions before a fix; flow's 150,000-token rule.
