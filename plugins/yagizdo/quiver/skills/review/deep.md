# Deep Mode Checks

Read by `skills/review/SKILL.md` after Step 3.3, only when `review_mode = deep`.

## Step 3.5 -- Report Quality Check

After synthesis, dispatch the `report-checker` agent for an independent quality audit. This step catches noise, false positives, and proportionality issues that survive the Step 3 filters.

1. **Dispatch.** Spawn `quiver:report-checker` with:
   - The full synthesized report (the markdown string from Step 3)
   - The original diff (same diff passed to agents in Step 2)
   - Do NOT pass individual agent outputs -- the checker evaluates the report as a reader would.

2. **Handle results:**
   - **Zero issues:** Print `Quality check passed -- report is ready.` Proceed to Step 3.75.
   <!-- SYNC: The apply-fixes procedure below (REMOVE/DOWNGRADE/REWRITE actions) is duplicated in skills/report-check/SKILL.md Step 4 "Apply fixes" block, and so is the recalculation list in skills/review/SKILL.md Step 3.3 item 3. Keep them in sync. -->
   - **Issues found:** Apply the recommended actions:
     - REMOVE: Delete the finding from the report. A REMOVE on a finding that carries `Verification: confirmed` is applied only when its `Evidence:` quotes a command output or a code line that contradicts the evidence on that line; otherwise the finding stays unchanged and the objection goes in one line under `## Quality Check Notes`, created just before `## Verdict` when absent.
     - DOWNGRADE: Change the finding's severity and move it to the correct section.
     - REWRITE: Replace the finding's recommendation text with the corrected version. It changes only the recommendation text, so the finding keeps its `Verification:` line.
   - After applying fixes, recalculate by the list in `skills/review/SKILL.md` Step 3.3 item 3.
   - Print: `Quality check: {N} issues found and fixed.` N counts only the actions applied; leave the line out when it is zero.
   - When an objection was not applied, print: `Kept {K} findings the quality check wanted to remove. They had been confirmed against the code, and it gave no evidence that they are wrong. Its objections are listed near the end of the report.`

3. **Retry (max 1).** When item 2 applied nothing, the report is unchanged: skip the retry and proceed to Step 3.75. Otherwise re-dispatch `report-checker` with the corrected report, and skip every objection already listed under `## Quality Check Notes`: it is not applied, counted, or listed a second time.
   - **Zero issues on retry:** Proceed to Step 3.75.
   - **Issues remain on retry:** Proceed to Step 3.75 anyway. Do NOT retry again. List the unresolved items with their QA IDs and descriptions under `## Quality Check Notes`, after any objection already there; create the section just before `## Verdict` when it is absent.
   - Print: `Quality check: {N} items remain after correction. Proceeding with the report.`

4. The max iteration count (1 retry after initial check) is a hard limit. This prevents infinite correction loops. The same discipline that applies to the report-checker agent applies here: if the report is good enough after one correction pass, stop.

**Status messages (plain language, no rule codes):**
- Before dispatch: `Running quality check on the review report...`
- These messages are user-facing and are fully covered by the plain-language scan in Step 4b.

## Step 3.75 -- Senior Review

After the quality check, dispatch the `senior-reviewer` agent for a pragmatic senior developer assessment. This step provides the "team lead final verdict" -- evaluating both the code and the other agents' findings through a senior developer lens.

1. **Dispatch.** Spawn `quiver:senior-reviewer` with:
   - The full synthesized report (post-quality-check -- with report-checker fixes applied)
   - The original diff (same diff passed to agents in Step 2)
   - The Diff Manifest from Step 1.5
   - Pipeline mode context: "You are running inside the /quiver:review pipeline. Run Phase 0-4 (your own independent code review) on the diff first, then run Phase 5 (Meta-Review) on the synthesized report. The report has already been quality-checked by report-checker -- findings that were removed are out of scope. Do not attempt to recover or reference them."
   - Language context: detected languages from the Diff Manifest file extensions
   - Do NOT pass --quick flag in pipeline mode. Always run full analysis (Phase 0-4 + Phase 5).

2. **Handle results:**
   - **Zero modifications, zero new findings:** Print `Senior review passed -- no changes to report.` Proceed to Step 3.9.
   <!-- SYNC: The apply-fixes procedure below (REMOVE/DOWNGRADE/REWRITE/PROMOTE/ADD actions + recalculation steps) is a superset of the procedure in Step 3.5 and skills/report-check/SKILL.md Step 4. PROMOTE, ADD, and the move to `## Notes` are unique to Step 3.75. Keep the shared actions (REMOVE/DOWNGRADE/REWRITE) and recalculation steps in sync across this file, skills/review/SKILL.md Step 3.3 item 3, and skills/report-check/SKILL.md. -->
   - **Modifications or new findings:** Apply the recommended actions:
     - REMOVE: Delete the finding from the report. A REMOVE on a finding that carries `Verification: confirmed` is applied only when its `Evidence:` quotes a command output or a code line that contradicts the evidence on that line; otherwise the finding stays unchanged and the objection goes in one line under `## Quality Check Notes`, created just before `## Verdict` when absent.
     - DOWNGRADE: Change the finding's severity and move it to the correct section.
     - REWRITE: Replace the finding's recommendation text with the corrected version. It changes only the recommendation text, so the finding keeps its `Verification:` line.
     - PROMOTE: Upgrade the finding's severity and move it to the correct section. The senior-reviewer must provide justification for promotion.
     - ADD: Insert a new finding into the appropriate severity section, with a `Disposition:` line assigned by the Step 3 item 7 rules and no `Verification:` line. New findings from senior-reviewer use the prefix SR (SR1, SR2, etc.) to distinguish them from original agent findings. The senior-reviewer must cite the file and line for each added finding. Treat an entry under its `### Incidental Findings` heading as an ADD, renumbered from its `SRI` id to the next free `SR` id.
   - After applying fixes, recalculate:
     - Findings overview counts in `## Review Context`
     - Disposition counts in `## Review Context`, and the `**Deferred:**` line under the fix order table
     - Severity section contents (move promoted/downgraded findings, remove deleted ones, insert added ones)
     - Recommended Fix Order table (update entries for promoted/downgraded findings, add entries for new findings, remove deleted ones)
     - Verdict line (recompute based on remaining finding severities)
   - Rules unique to this step, applied with the actions above: an ADD lands in `## Findings` only when it passes the Step 3 item 4a question, and otherwise becomes a note; a PROMOTE moves a note into `## Findings` only when its justification names one of the item 4a categories; a REMOVE whose justification says the finding is real but minor moves it to `## Notes` instead of deleting it, a confirmed finding included and with no counter-evidence, because calling a defect minor does not dispute it. A finding that leaves `## Findings` here also loses its line under `## Quality Check Notes`. On a re-review, where there is no `## Notes`, a finding that would become a note goes to `## Filtered Findings` as `minor (re-review)`. After any of these, update the `Notes` field in `## Review Context`.
   - Print: `Senior review: {N} modifications, {M} new findings.` N counts only the actions applied.
   - When an objection was not applied, print: `Kept {K} findings the senior review wanted to remove. They had been confirmed against the code, and it gave no evidence that they are wrong. Its objections are listed near the end of the report.`

3. **Senior Assessment section.** If the senior-reviewer produced an overall assessment, insert a `## Senior Assessment` section in the report after `## Findings` and before `## Recommended Fix Order`. This section contains the team lead's summary and any meta-review observations. Omit this section if the senior-reviewer returned no assessment text.

4. **No retry.** Unlike report-checker, the senior-reviewer does NOT get a retry. One pass only. Proceed to Step 3.9.

**Status messages (plain language, no rule codes):**
- Before dispatch: `Running senior developer review (independent code review + meta-review of findings)...`
- After completion: `Senior review complete.` or `Senior review: {N} modifications, {M} new findings.`

## Step 3.9 -- Fix Proposal Check

Every step up to here verifies that a finding describes a real defect. Nothing has yet verified the fix printed under it. A wrong snippet in a High finding is worse than no snippet -- it is the version the reader pastes, and it arrives carrying the authority of a report that was right about the defect.

Run this step only when at least one finding carries a fix: a fenced code block, a patch, or a concrete "replace X with Y" instruction. When no finding carries one, print `No fix proposals to check.` and proceed to Step 4.

1. **Dispatch.** Spawn `quiver:fix-reviewer` with:
   - Every finding that carries a fix, as a numbered proposal list. Give each one the finding ID, its severity, its `file:line`, the defect description as the root cause, and the fix verbatim.
   - The original diff from Step 1 and the Diff Manifest from Step 1.5.
   - This scope context, verbatim:

     ```
     These are fix proposals from a code review report, not applied changes. Review the
     fixes only. Do not re-litigate whether the defect is real, do not propose fixes for
     defects no proposal targets, and do not change any finding's severity.

     Read the file each proposal edits before flagging a convention violation or a side
     effect. Add one check to your Phase 3: a proposal whose comment, doc comment, or
     surrounding prose states a behaviour its own code does not produce is a FLAG under
     CONVENTION_VIOLATION -- quote both halves and say which one is wrong.

     A proposal that cannot be implemented on this project's platform or language as
     written -- a subclass of a type the platform forbids subclassing, an override on a
     method the class does not expose, an API unavailable at the declared minimum version
     -- is a REJECT, naming the specific restriction.
     ```

2. **Handle results.** Every action lands on the fix, never on the finding:
   - **APPROVE:** leave the finding untouched.
   - **FLAG with a corrected fix** (its `Suggestion:` gives replacement code or a concrete edit): replace the fix block with the corrected version, and add a one-line `Fix corrected:` note under it naming what was wrong with the original.
   - **FLAG with no corrected fix:** keep the original fix block, and add a one-line `Fix flagged:` note under it carrying the flag's problem. Never write a replacement the fix-reviewer did not give -- an invented snippet carries the same authority as a checked one.
   - **REJECT:** delete the fix block and put `No verified fix -- {one line naming why the proposed one does not work}` in its place.

   Do not remove a finding, change a severity, or change a disposition at this step. A fix that does not work is not evidence that the defect is not there, and Steps 3.5 and 3.75 have already had their pass at the findings themselves.

3. **Recalculate.** Only the `Effort` column of the Recommended Fix Order table changes, and only for a finding whose fix was corrected or rejected; a rejected fix's effort reads `unknown`. Findings overview counts, dispositions and the verdict are unchanged by this step.

4. **No retry.** One pass only. Proceed to Step 4.

**Status messages (plain language, no rule codes):**
- Before dispatch: `Checking the fixes the report recommends...`
- After completion: `Fix check: {N} proposals reviewed, {M} corrected, {F} kept with a warning, {K} left without a verified fix.`
