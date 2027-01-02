## Resume Protocol

Applies ONLY when the user explicitly asks to resume, OR after
auto-compaction or a session crash mid-task. Do NOT apply this protocol
on fresh invocations. Always resume from the last completed gate — do
not restart from Phase 0.

1. Re-read `SKILL.md` in full, `references/philosophy.md`, and
   `references/context-hygiene.md`.
2. Check whether an extension directory exists in the current working
   directory. If no extension directory and no `.claude/tracking/` files
   can be found, there is nothing to resume — fall back to the Fresh
   Start Rule and begin at Phase 0. Do not attempt to reconstruct state
   from conversation alone.
3. List `.claude/tracking/` and read every file present.
4. Determine the last completed phase using the file inventory:
   - `acceptance_criteria.md` → Phase 0 drafted; written by Phase 2
   - `architecture.md` (with feasibility + binary layout if applicable)
     → Phases 1–2 complete
   - `limitations.md` (with Phase 3 reconciliation done) → Phase 3
     complete
   - `simplification.md` → Phase 3 step 6 complete
   - `cto_review.md` → Phase 4 complete
5. **Validate state against artifacts.** Run `mysql-test-run.pl`
   against the suite and check whether the extension is installed.
   Cross-check results against the artifact-determined phase:
   - If artifacts say Phase 3+ complete but tests fail: assume
     mid-Phase-3, regardless of what files exist. Ask the user to
     confirm before re-entering Phase 3.
   - If artifacts say Phase 4+ complete but the extension is not
     installed: re-enter Phase 3 step 3 (build/install) before
     continuing.
   - If interrupted mid-phase (e.g. `architecture.md` exists but no
     `limitations.md`, and scaffold exists but tests have never run):
     treat as start of Phase 3 and confirm with the user.
   - If artifacts and working tree agree, proceed.
6. Announce the determined phase and working tree state to the user.
   If there is any ambiguity or mismatch, ask for explicit confirmation
   before proceeding — do not assume.
