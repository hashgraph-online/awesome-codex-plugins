# Review Synthesis

Read by `skills/review/SKILL.md` Step 3 in both modes, and the step numbers here are that file's. A rule marked **Deep mode only** does not apply in a fast review, because five agents with little overlap do not produce what it handles.

## Synthesis rules

**0. Filter on substance, not citation form.** When a finding's underlying observation is verifiable in the codebase but its citation is malformed (wrong line number, off-by-N, points to a blank line or unrelated content), **correct the citation rather than discard the finding**. Use grep or file search to locate the described content; if found, update the `file:line` reference and keep the finding. Only discard as a phantom citation when the described content does not appear anywhere in the cited file (true fabrication). Do not use citation-format filters to drop findings whose underlying defects you have verified to exist. The phantom-citation filter (item 4 below) exists to suppress hallucinations, not to dismiss substantive observations on a technicality. This rule applies to every agent's output.

1. **Deduplicate with consensus tracking.** If two or more agents flag the same issue (e.g., waste-detector's Redundancy Scan and architecture-strategist both flag unnecessary duplication, or security-audit and best-practices-researcher both flag an unsafe dependency pattern), keep the more detailed finding and discard the other. Prefer the specialist agent's version when depth is comparable. **Record which agents flagged it** -- when 2+ agents independently flag the same issue, add a `Flagged by:` annotation listing all agents. **Deep mode only:** multi-agent consensus increases confidence; when 3+ agents flag the same issue, consider upgrading its severity by one tier (e.g., Medium -> High) unless it is already Critical.

   **Subsumption rule.** **Deep mode only.** After deduplication, check for parent-child relationships between remaining findings. If a narrow finding is a direct symptom, consequence, or subset of a broader finding, **absorb** the narrow finding into the broader one instead of listing it separately. **Parent selection:** Choose the finding that better explains the root cause or connects to project conventions/architecture as the parent -- not necessarily the one with higher severity. A LOW finding that explains "this breaks the project's convention X" is a better parent than a HIGH finding that only says "unused import." After absorption, re-evaluate the parent's severity considering the absorbed findings' consensus signals. Add an `Also noted:` line under the parent finding listing the absorbed item(s) and which agents flagged them. Do not count absorbed findings as separate entries in severity tallies or the fix order table. **Guard:** Only absorb when the narrow finding would be **automatically resolved** by fixing the parent finding. If fixing the parent would NOT eliminate the narrow finding, they are independent -- list both separately. Example:
   Example: A diff replaces library A with library B. The architecture-strategist flags the migration as a HIGH architectural concern. The waste-detector separately flags a leftover import from library A as LOW. Since removing library A automatically eliminates the stale import, the LOW finding is absorbed:
   ```
   [HIGH] (architecture-strategist) models/foo.dart -- Library A replaced with Library B, breaking codebase convention
   Flagged by: architecture-strategist, project-context-analyst
   Also noted: Stale library-A import left behind (flagged by 5 agents) -- automatically resolved by completing the migration.
   ```
2. **Unified severity.** Reclassify all findings into a single scale:
   - **Critical** -- Must fix before merge. Actively exploitable vulnerabilities, data-loss bugs, auth bypass. CI secret exposure (logs, artifacts) qualifies.
   - **High** -- Strongly recommended. Performance regressions, authorization gaps, unsafe patterns. CI issues that silently produce wrong results or deploy wrong artifacts qualify.
   - **Medium** -- Should fix. Best-practice violations, maintainability concerns, defensive gaps. CI configuration failures that cause visible build errors (missing dependencies, wrong paths) are capped here -- a failing CI pipeline is a guardrail working as intended.
   - **Low** -- Optional. Style nits, hardening opportunities, future considerations.

   Where the project's `REVIEW.md` defines its own severity levels, grade by its definitions instead of the ones above.

   **CI severity cap:** Configuration issues that cause CI to fail visibly (build errors, missing tools, wrong paths) are capped at Medium. Reserve High for CI issues that silently produce wrong results or expose secrets. Rationale: a failing CI pipeline blocks bad code from merging -- it is self-evident on first run and easily fixed.
3. **Tag the source.** Prefix each finding with the agent that produced it for traceability. When 2+ agents flagged the same issue, include the `Flagged by:` annotation:
   ```
   [ID] [SEVERITY] (waste-detector) file_path:line_number -- Short title
   Flagged by: waste-detector, architecture-strategist
   ```
   The `Flagged by:` line only appears when 2+ agents independently flagged the same issue.
4. **Filter false positives.** Before finalizing, apply these noise filters:
   - **Prompt-vs-code confusion**: If an agent flagged a security or code quality issue in a `PROMPT` file and treats the prompt text as executable code (e.g., "shell injection" in a `!backtick` block, "missing input validation" on a CLI instruction) -> DISCARD. Record as filtered false positive.
   - **Misapplied doc lookups on prompts** (**Deep mode only**): If an agent used context7 doc lookups to flag CLI tool usage, shell syntax, or framework mentions in a `PROMPT` file as "best practice violations" (e.g., "deprecated CLI flag", "missing error handling in shell example") -> DISCARD. Only keep doc-sourced findings on prompt files if they identify a genuinely broken or deprecated API reference.
   - **Contradictions** (**Deep mode only**): If two agents produce contradictory findings (one says "add X", another says "remove X") -> keep the one aligned with existing codebase conventions, discard the other. If neither aligns, discard both. Record as filtered contradiction.
   - **Out-of-scope findings**: If a finding references code NOT changed in the diff and does not argue that the diff worsened it -> DISCARD. Record as filtered out-of-scope.
   - **Severity inflation**: If a finding's severity relies on a hypothetical scenario ("an attacker could...", "in the future this might...") rather than a concrete, demonstrable consequence -> DOWNGRADE to Low. If it was already Low, keep it.
   - **Aspirational refactoring** (**Deep mode only**): If a finding suggests restructuring working code for theoretical cleanliness, extensibility, or "better design" without identifying a concrete problem -> DISCARD. Record as filtered aspirational.
   - **Constraint-blocked**: If a finding carries a `SUPPRESSED` entry from its agent, or its recommendation cannot be acted on without violating one of the Global Constraints passed as per-agent context item 10, it is not a finding -> DISCARD. Record as filtered with classification `constraint-blocked` and name the constraint that ruled it out, so the developer can see what the plan committed to rather than re-litigating it. This filter never fires when Step 1.8 produced no block. It does not run in the other direction: a change in the diff that violates a constraint stays a finding at whatever severity it earned.
   - **Review-instructions skip**: If a finding is of a kind the project's `REVIEW.md` (per-agent context item 11) tells the review not to report -> DISCARD. Record as filtered with classification `review-md-skip` and quote the `REVIEW.md` line that rules it out. This filter never fires when Step 1.9 found no `REVIEW.md`. A rule telling the review to always check something works the other way: a violation of it stays a finding (item 4a).
   - **Subjective style opinions** (**Deep mode only**): If a finding flags naming, formatting, or structural preferences where reasonable developers would disagree -> DISCARD. Record as filtered stylistic.
   - **Phantom citations**: For each finding with a `file_path:line_number` reference, verify the citation. Apply this graduated check (per Step 3 item 0, do NOT default to DISCARD on the first mismatch):
     - **(a) `file_path` must exist in the repository.** If not -> DISCARD as filtered phantom citation. (True fabrication: cited file does not exist.)
     - **(b) `line_number` must fall within the file's actual line count.** If not, the line number is wrong but the content may still be in the file: run the recovery procedure in (c).
     - **(c) If the finding describes specific content at that line and the cited line's actual content does NOT match**, do not discard immediately. **Recovery procedure:** Search the file for the described content (grep distinctive snippets, key tokens, or quoted phrases from the finding body). Three outcomes:
       1. **Found at a different line:** correct the citation to the new line and keep the finding. Add a brief `Citation corrected: original line N -> actual line M` note in the finding body for transparency.
       2. **Found but ambiguous (multiple plausible matches):** keep the finding with the original citation and add `Citation note: line uncertain, content present in file at lines [list]`. Do not discard.
       3. **Not found anywhere in the cited file:** this is the true fabrication case -> DISCARD as filtered phantom citation.
     - This filter catches agent hallucinations where findings cite non-existent code or fabricated content. It does NOT catch findings whose underlying observation is real but whose line citation drifted; those are corrected per the recovery procedure above. Self-protective filtering -- using citation drift as a pretext to drop substantive findings, especially against one's own earlier work -- is the failure mode this rule prevents.

**4a. Separate what blocks the merge from notes.** After the filters above, sort every surviving finding by one question: would a senior reviewer leave this comment on the pull request and ask for the change before merge? The answer is yes only when the finding shows at least one of these:
   - wrong behavior on an input the code will realistically receive;
   - a security hole or a path to data loss;
   - a broken contract: a caller, a documented interface, or a format another component reads;
   - a statement a reader will act on that the code contradicts: a doc, rule file, comment, usage or help text, or printed status line;
   - a regression against the base branch;
   - a test that does not test what it claims;
   - code that duplicates a utility the project already has, or breaks a convention the project documents (`CLAUDE.md`, `AGENTS.md`, `REVIEW.md`, rule files, a decision log);
   - a violation of a Global Constraint from Step 1.8.

   A finding that shows one stays in `## Findings` at the severity it earned. Every other finding is true but minor: move it to `## Notes`. Severity does not decide this on its own -- a Medium about readability is a note, and a Low that breaks a documented convention stays a finding. Do not raise a severity, sharpen a consequence, or stretch a category to keep a finding in `## Findings`; ask whether you would make the same call if `## Notes` did not exist. When you cannot tell whether a category applies, keep the finding in `## Findings`: a real defect in notes is invisible to `/work` and `/quiver:ship`, and a minor finding in `## Findings` costs the reader one line.

   Write each note as one line, `- [Severity] file:line -- what`, tagged with the severity it earned (`[Low]`, `[Medium]`), with no ID, disposition, verification line, or fix. List every note, ordered by severity, then by how many agents flagged them. The tag is there so a reader can spot a misrouted finding: a note above Low is the first one to question. Notes are not counted in the findings overview, the dispositions, the fix order table, or the verdict. A cap on nits or minor findings in `REVIEW.md` does not cap this list: a hidden note can be a misrouted finding, and `## Notes` already keeps minor findings out of the work list.

   **On a re-review** (Step 1 found a previous report), write no `## Notes` section. A finding that fails the question above is discarded and recorded in `## Filtered Findings` with classification `minor (re-review)`: the first review had its chance to mention it, and a re-review that lists polish restarts the loop it exists to end.

5. **Unified verdict.** Apply the strictest verdict across all agents (using only non-filtered findings):
   - If **any** agent produces a Critical or High finding --> **Request changes**
   - If the worst finding is Medium --> **Approve with suggestions**
   - If only Low or no findings --> **Approve**
6. **Identify strengths.** From agent outputs and diff analysis, identify 2-5 positive aspects of the changes. Look for:
   - Net negative LOC (code removal is good)
   - Correct use of established project patterns
   - Good test coverage additions
   - Proper error handling
   - Clean abstractions or well-chosen framework conventions
   If the diff has no notable strengths, omit the "What's Working Well" section rather than fabricating praise.
   A strength that states a fact about the tree -- a count, a test result, a line citation, an absence, or an "every"/"only"/"matches" claim -- meets the same bar as a finding's citation: it rests on a file read or a command run in this review, and says no more than that check showed. Cut it to what was checked, or drop it.
7. **Assign a disposition to every finding.** Every finding that survives filtering carries exactly one disposition, Low findings included. Severity says how big the consequence is; disposition says what the reader does about it, and a report that states only the first leaves every Low finding unowned:
   - **Before merge** -- the change is not safe to ship without this. Critical and High start here.
   - **Follow-up** -- real, worth an issue, not worth holding the merge.
   - **Defer** -- correct as an observation, but the cost or the blast radius is wrong for now.

   Severity does not decide the disposition on its own. A High whose fix is a one-word doc correction is still **Before merge**; a Medium that needs a shipped file touched can be **Follow-up**. State the reason in the disposition line when it is not the default for that severity.

   **A cheap fix never makes a finding Before merge; only its consequence does.** "A one-minute fix" or "a one-sentence doc addition" is an argument about effort, and effort orders the fix table; it does not hold the merge. A finding whose only case for **Before merge** is how little the fix costs is **Follow-up**.

   **A finding cannot be assigned Before merge when its own body argues against acting now.** Read the finding's text for a concession -- "eventually rather than now", "not now", "worth doing when", "either answer is defensible", "when the team wants it". A finding carrying one is **Defer**, and it keeps its place in `## Findings` with its severity intact. The reader is told what to skip; the finding is not deleted to achieve that. This check reads the finding's own words, so it does not depend on re-judging the defect.

   Write the disposition on its own line directly under the finding's ID block:
   ```
   Disposition: Before merge | Follow-up | Defer -- {reason, only when it is not the default for this severity}
   ```
8. **Compute fix order.** Rank every finding whose disposition is **Before merge**, then every finding whose disposition is **Follow-up**, into the `## Recommended Fix Order` table. Within one disposition:
   1. Severity (Critical first)
   2. Dependency (if fix A must happen before fix B, A goes first)
   3. Effort (quick wins before large refactors within same severity)
   **Defer** findings do not enter the table -- their disposition line is the whole instruction. Never omit the table: when no finding is Before merge or Follow-up (every finding deferred, or no findings at all), the table still prints, carrying the single row `| -- | -- | Nothing blocks the merge | -- | -- | -- |`, so a reader learns that from the report rather than from its absence.
9. **Populate findings overview.** After all filtering, deduplication, and severity assignment, count findings per severity tier. Write the totals into the `Findings overview` line in `## Review Context`. Use the format: `X Critical, Y High, Z Medium, W Low (N filtered)`. Omit tiers with zero findings (e.g., `2 High, 1 Medium (3 filtered)` instead of `0 Critical, 2 High, 1 Medium, 0 Low`). Write the number of notes from item 4a into the `Notes` field; on a re-review omit the field.

## Synthesized report structure

```markdown
# Code Review Report

## Review Context
- **Branch**: {current branch name}
- **Mode**: {branch diff | PR | uncommitted} ({fast | deep})
- **Iteration**: {1 if first review, N if re-review}
- **Previous report**: {path or "N/A"}
- **Scope**: {Full diff | Delta-only (changes since previous review)}
- **Delta**: {commit_count} commits, {files_changed} files since previous review (omit for first review)
- **HEAD at review**: {output of `git rev-parse --short HEAD`}
- **Global Constraints**: {plan path the block came from, or "N/A"}
- **Review instructions**: {REVIEW.md from <ref>, or "N/A"}
- **Findings overview**: {X Critical, Y High, Z Medium, W Low} ({N filtered})
- **Dispositions**: {X before merge, Y follow-up, Z deferred}
- **Notes**: {number of notes from Step 3 item 4a} (omit on a re-review)

## Summary
One paragraph: what the PR does, overall risk, top-line recommendation.

## Agents Dispatched
{list each dispatched agent and its verdict; write "(Opus)" after the name of an agent that ran on Opus}
{In fast mode: note that this was a fast review with 5 core agents. Do NOT list every skipped deep-mode agent -- only note agents skipped within the active set due to file-type gates.}
{In deep mode: list all discovered agents including those skipped with reasons, same as current behavior.}

## What's Working Well
{2-5 bullet points highlighting positive aspects of the changes. Each item is one sentence, no severity ratings. Omit this section entirely if the diff has no notable strengths -- do not fabricate praise.}

## Architectural Assessment
{If architecture-strategist ran: include its Architecture Context (3-5 bullets) and Structural Summary here. If it did not run or returned empty, omit this section entirely.}

## Findings

Each finding gets a short ID: severity initial + sequence number (C1, C2... for Critical; H1, H2... for High; M1, M2... for Medium; L1, L2... for Low). These IDs are stable within a report and can be used to reference findings concisely (e.g., "except L1", "fix H2 first").

Every finding carries a `Disposition:` line directly under its ID block, from Step 3 item 7. It is not optional and it has no default -- a finding with no disposition line is a finding whose reader has to guess.

Every finding checked at Step 3.3 carries a `Verification:` line under its `Disposition:` line, `Verification: confirmed -- <evidence>` or `Verification: unverified -- <reason>`:

    [H1] [HIGH] (logic-reviewer) src/list.ts:42 -- paginate() returns 0 pages when count equals page size
    Disposition: Before merge
    Verification: confirmed -- `npm test -- list` -> exit 1: expected 1, received 0 (passes with line 42 fixed)

### Critical
[C1, C2, ... merged critical findings]

### High
[H1, H2, ... merged high findings]

### Medium
[M1, M2, ... merged medium findings]

### Low
[L1, L2, ... merged low findings]

{For findings flagged by 2+ agents, include the annotation: "Flagged by: agent1, agent2"}

## Senior Assessment
{If senior-reviewer ran: team lead's overall assessment, meta-review observations, and any finding modifications with justification. Omit this section entirely if senior-reviewer did not run or returned no assessment.}

## Recommended Fix Order
{Every finding whose disposition is Before merge, then every finding whose disposition is Follow-up, at any severity. Deferred findings are listed in the Deferred block below instead. This section is never omitted.}

| Priority | ID | Finding | Severity | Disposition | Effort |
|----------|----|---------|----------|-------------|--------|
| 1 | C1 | [Short title with file:line] | Critical | Before merge | ~X min |
| 2 | H1 | [Short title with file:line] | High | Before merge | ~X min |
| 3 | L2 | [Short title with file:line] | Low | Follow-up | ~X min |
| ... | ... | ... | ... | ... | ... |

**Deferred:** {comma-separated finding IDs with a half-line reason each, e.g. "L3 -- extracting the helpers means touching a shipped file in this PR". Write "None." when nothing was deferred.}

## Filtered Findings

**{N} findings reported, {M} filtered** ({classification breakdown, e.g., "3 out-of-scope, 2 aspirational, 1 constraint-blocked, 1 refuted-by-verification, 1 subjective style"})

- [brief reason for each, e.g., "~~[M3] [Medium] (waste-detector) config/routes.rb:15 -- Consider extracting nested routes~~ -- Aspirational: working code, no concrete problem"]
- [constraint-blocked entries name the constraint, e.g., "~~[M4] [Medium] (logic-reviewer) skills/plan/SKILL.md:212 -- Compute the newest plan inline in the shell block~~ -- Constraint-blocked: Global Constraint 2 (no new shell logic in `!` blocks)"]
- [refuted-by-verification entries carry the evidence, e.g., "- [M2] refuted-by-verification -- README.md:12 -- README sentence restates the install command -- docs/decisions.md:14: \"keep the install line in both places\""]

(Omit this section entirely if no findings were filtered.)

## Notes
{True findings that would not hold up a merge, from Step 3 item 4a: one line each, `- [Severity] file:line -- what`, every note listed. No IDs, dispositions, or fixes. Omit this section when there are no notes, and always on a re-review.}

## Verdict
[Unified verdict] -- [severity counts] -- [one-line justification]
```

<!-- SYNC: This report format is parsed by skills/work/SKILL.md, section `#### 4c -- Review finding verification (review-fix plans only)`. If you change the report structure (section headings, finding format), update the verification parsing logic there. New sections (What's Working Well, Recommended Fix Order, Senior Assessment, Notes) and the `Review instructions` field in `## Review Context` are additive and do not affect Phase 4c parsing. `## Notes` sits outside `## Findings` on purpose: Phase 4c, `/quiver:ship`, and the golden eval grader read `## Findings` to the next `## ` heading, so a note never becomes work; moving notes under `## Findings` turns every one of them into a task. skills/review/SKILL.md Step 3.3 adds a `Verification:` line under a finding or moves it to `## Filtered Findings`; Step 3.5 and Step 3.75 in skills/review/deep.md may modify findings (remove, downgrade, rewrite, promote, add) before Step 4 saves the report; Step 3.9 in skills/review/deep.md modifies only the fix block inside a finding and never the finding itself. -->
