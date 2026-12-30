# Test Plan -- /quiver:review

**Trigger:** `/quiver:review` (with optional flags: PR URL, `--base <branch>`, `--deep`, `--plan <path>`, `--output <path>`, `--set-output <path>`, `--terminal`, `--comment-pr`); `/quiver:review` should also work.

**Setup:**
- Current directory is a git repo with at least one diff source (PR URL, branch ahead of base, or uncommitted changes).
- `agents/review/*.md` and `agents/research/*.md` are present and registered in `.claude-plugin/plugin.json`.
- `gh` and/or `glab` CLI installed if testing PR Mode 1 path.

**Expected behavior:**
1. Skill picks the first matching review mode (PR/MR URL, branch diff, uncommitted) and announces it.
2. Skill builds the Diff Manifest (Step 1.5) classifying every changed file (`PROMPT`, `SCRIPT`, `CONFIG-APP`, `CONFIG-MANIFEST`, `CODE`, `DOCS`).
3. Skill runs navigation detection (Step 1.75) and dispatches all qualifying agents in a single response (parallel) with the agent context including Diff Manifest, scope reminders, `codegraph_available`, and `lsp_available`.
4. Skill detects existing review reports for the same branch and switches to re-review mode with delta-only scope when a previous report is found.
5. Skill synthesizes findings (deduplicate, subsumption, severity normalization, false-positive filters, then the split between findings that would hold up a merge and notes) and writes `review-<timestamp>.md` to the configured output directory; with `--terminal`, prints inline instead.
6. Skill optionally posts the report as a PR comment when `--comment-pr` is set or the user opts in interactively.
7. All chat-stream output passes the Status-Messages plain-language gate (no rule codes, hashes, or invariant names in user-facing text).
8. Fast mode (default) dispatches exactly 5 agents, runs simplified synthesis, skips Steps 3.5 and 3.75.
9. Deep mode (`--deep`) dispatches all qualifying agents and runs full synthesis pipeline including report-checker and senior-reviewer.
10. Skill reads the `## Global Constraints` section of the plan named by `--plan` (Step 1.8), passes the block to every dispatched agent as context item 10, and names the source plan in the report's `Global Constraints` field. With no `--plan`, or no block in the named plan, the run is silent about it and the field reads `N/A`.
11. Every non-filtered finding carries a `Disposition:` line (Before merge | Follow-up | Defer) in both modes, and `## Recommended Fix Order` lists every Before-merge and Follow-up finding at any severity -- the section is never omitted, and deferred findings are named in its `**Deferred:**` line instead.
12. Deep mode dispatches `fix-reviewer` at Step 3.9, after senior-reviewer, when at least one finding carries a fix proposal. Its actions change only the fix block inside a finding; no finding is removed, re-severed, or re-dispositioned at that step.
13. In both modes, Step 3.3 checks every synthesized finding against the code with one `finding-verifier` per finding (at most 10), each in its own worktree. A confirmed finding gains a `Verification: confirmed --` line, an unsettled one `Verification: unverified --`, and a refuted one moves to `## Filtered Findings` as `refuted-by-verification`. A REFUTED verdict whose `- evidence:` line quotes no command output, code line, or recorded decision removes nothing and counts as unverified. With zero findings the step prints nothing.
14. In both modes, a true finding that shows none of Step 3 item 4a's merge-blocking categories (wrong behavior, security or data loss, broken contract, a statement a reader acts on that the code contradicts, regression, a test that does not test its claim, a duplicated utility or broken documented convention, a violated Global Constraint) moves to `## Notes` after `## Filtered Findings`: one line each, `- [Severity] file:line -- what`, every note listed. Notes carry no ID, disposition, or fix, are not checked at Step 3.3, are not counted in the overview, dispositions, fix order or verdict, and are counted in the `Notes` field of `## Review Context`. A re-review writes no `## Notes` and records such a finding in `## Filtered Findings` as `minor (re-review)`.
15. Skill reads the repository-root `REVIEW.md` from the branch the change is compared against (Step 1.9): the base branch in branch mode, `origin/<base>` for a PR link, `HEAD` for uncommitted changes -- never the working tree or the diff. When found, it prints `Following the review rules in REVIEW.md from <ref>.`, passes the text to every dispatched agent as context item 11, and names the source in the report's `Review instructions` field. With no `REVIEW.md` on that ref the run prints nothing about it, no agent prompt carries item 11, and the field reads `N/A`.

**Verification checklist:**
- [ ] Slash menu shows `/quiver:review`.
- [ ] All qualifying agents are spawned in a single response (multiple Agent tool calls in one assistant turn).
- [ ] Re-review mode produces a `Delta` line and `Scope: Delta-only` in the saved report's `## Review Context`.
- [ ] Report path defaults to `.claude/reports/` and respects `--output`/`--set-output`/saved preference, with path validation rejecting absolute paths and `..` segments.
- [ ] No internal jargon (rule codes, hashes, invariant names) appears in the terminal summary; report file content may include them.
- [ ] `/quiver:review` (no flags) dispatches at most 5 agents (logic-reviewer, security-audit, waste-detector, best-practices-researcher, project-context-analyst).
- [ ] `/quiver:review --deep` dispatches all qualifying agents (same as pre-optimization behavior).
- [ ] Fast mode report includes `(fast)` in the Mode line of Review Context.
- [ ] Fast mode report's Agents Dispatched section does not list deep-mode-only agents as skipped.
- [ ] Deep mode report includes `(deep)` in the Mode line of Review Context.
- [ ] Branch-mode review with `--plan <path>` naming a plan that carries `## Global Constraints` names that plan in the report's `Global Constraints` field, and every dispatched agent's prompt carries the block under `## Global Constraints (from {plan path})`.
- [ ] Without `--plan`, the field reads `N/A` even when `.claude/plans/` holds a plan with a `## Global Constraints` section; the same holds for `--plan` naming a missing file or a plan with no such section. No note or warning is printed, and no agent prompt carries context item 10.
- [ ] Review of a PR URL with `--plan <path>` names that path in the field.
- [ ] `--plan` and its path are stripped from `$ARGUMENTS` in Step 0.5 and never reach the diff-source logic in Step 1.
- [ ] A finding whose recommendation cannot be acted on without violating a constraint appears in `## Filtered Findings` classified `constraint-blocked` with the constraint named, and is absent from `## Findings`.
- [ ] A change in the diff that violates a constraint is still reported as a finding -- the block cuts both ways.
- [ ] Every finding in `## Findings` has a `Disposition:` line; a Low finding is dispositioned like any other and is not left out of the report's action accounting.
- [ ] A finding whose own body argues against acting now ("worth doing eventually rather than now", "either answer is defensible") is dispositioned `Defer`, keeps its severity, and stays in `## Findings` rather than being deleted.
- [ ] `## Recommended Fix Order` is present even when nothing blocks the merge, and its `Disposition` column matches each finding's own disposition line.
- [ ] A first fast review of a diff that carries an unused import gets a `## Notes` line for it and no `## Findings` entry, the `Notes` field counts it, and the terminal summary ends its counts with `<N> minor notes at the end of the report; none of them blocks the merge.`
- [ ] With more than five notes, `## Notes` lists every one, each line opens with its severity tag, and the `Notes` field equals the number of lines.
- [ ] A re-review of the same branch (manual check, run after one more commit) has no `## Notes` section and no `Notes` field; a minor finding appears in `## Filtered Findings` as `minor (re-review)`.
- [ ] A deep first review (manual check) writes `## Notes` by the same rules, and a senior-review REMOVE whose reason is "real but minor" lands the finding in `## Notes` rather than deleting it.
- [ ] In a deep review, a REMOVE from the quality check or the senior review on a finding with `Verification: confirmed` deletes it only when the objection quotes a command output or code line that contradicts the confirmation. Without one the finding stays unchanged, the objection is one line under `## Quality Check Notes`, the run prints a `Kept <K> findings ...` line, and the fixed and modification counts leave it out. A DOWNGRADE on a confirmed finding still applies, and so does a senior-review REMOVE whose reason is "real but minor".
- [ ] The quality check's second pass does not apply, count, or list again an objection already under `## Quality Check Notes`; when the first pass applied nothing, there is no second pass.
- [ ] Branch review with a `REVIEW.md` committed on the base branch prints `Following the review rules in REVIEW.md from <base>.`, every agent prompt carries `## Review instructions (REVIEW.md from <base>)` with the file text unedited, and the report's `Review instructions` field reads `REVIEW.md from <base>`.
- [ ] A branch that edits `REVIEW.md` is reviewed under the base branch's copy: loosening a rule on the branch changes nothing in the report, and the run adds `This change edits REVIEW.md; the review follows the copy on <base>.`
- [ ] With no `REVIEW.md` on the base branch (even when the working tree has one), nothing is printed about it, no agent prompt carries the review-instructions block, and the field reads `N/A`.
- [ ] A `REVIEW.md` rule saying not to report a kind of finding moves a matching finding to `## Filtered Findings` as `review-md-skip` with the `REVIEW.md` line quoted; it is absent from `## Findings` and `## Notes`.
- [ ] A `REVIEW.md` with a cap on nits or minor findings does not shorten `## Notes`: every note is still listed.
- [ ] A Low whose only argument for Before merge is that its fix is quick is dispositioned Follow-up.
- [ ] `/work <report>` on a report with notes builds tasks only from `## Findings`.
- [ ] Deep review of a report carrying at least one fix snippet prints the fix-check line and dispatches `fix-reviewer` exactly once; a report with no fix snippet prints `No fix proposals to check.` instead.
- [ ] A rejected fix leaves its finding in place with `No verified fix -- {reason}` where the snippet was, at the original severity and disposition.
- [ ] A flagged fix whose flag carries no replacement keeps the original snippet with a `Fix flagged:` note under it, and no replacement code appears that the fix check did not return.
- [ ] Fast mode skips Step 3.9 along with Steps 3.5 and 3.75.
- [ ] A fast review reads `skills/review/synthesis.md` after its agents return and never opens `skills/review/deep.md`; a deep review reads both.
- [ ] A fast review on a branch with one real defect prints `Checking each finding against the code...`, spawns one `finding-verifier` per finding in one response, and the saved report shows `Verification: confirmed -- <evidence>` under that finding's `Disposition:` line; the closing count line omits zero parts.
- [ ] A finding the code refutes is absent from `## Findings` and appears in `## Filtered Findings` as `- [<id>] refuted-by-verification -- <file:line> -- <title> -- <evidence>`, with a quoted command output, code line, or recorded decision as the evidence (without one the finding stays, marked `Verification: unverified -- the check ruled it out without quoted evidence`); the overview counts, fix order table, and verdict no longer count it.
- [ ] A review of a PR link (Mode 1) passes `execution: off` and `reviewed_sha: none` to every check, and no check runs a test, a script, or a checkout.
- [ ] A branch review (Mode 2) without `--run-checks` passes `execution: off` to every check, and no check runs a test or a script; the same review with `--run-checks` passes `execution: allowed`. A review of uncommitted changes (Mode 3) passes `execution: allowed` without the flag.
- [ ] With `agents/review/finding-verifier.md` removed from the plugin, the review prints one plain line saying the findings could not be checked, every finding carries `Verification: unverified -- <reason>`, and the run completes.
- [ ] After the run, `git branch --list 'worktree-agent-*'` and `git worktree list` show nothing the checks left behind, and `git status` matches what it showed before the review.
- [ ] On a Sonnet session, a risky change with a recorded yes runs `logic-reviewer` and `security-audit` on Opus and every other agent on the session's model; the report writes "(Opus)" after those two.
- [ ] The same change with a recorded no asks nothing and runs no agent on Opus.
- [ ] With no answer, a review the user started asks the question once and writes the `Reviews of risky changes` line to `CLAUDE.local.md`.
- [ ] With no answer, a review another skill started asks nothing, runs on the session's model, and prints one line naming `/quiver:setup`.
- [ ] A large change that touches nothing on the risky list gets no question and no line, and so does a risky change on an Opus session.
- [ ] A refused question (a `-p` run) records nothing, prints one line, and the review goes on.

**Known gotchas:**
- Step 1.8 reads constraints from `--plan` alone. It used to take the newest plan in `.claude/plans/`, and on 2026-10-03 that bound a branch to the plan of another open branch, whose rule against editing `/plan` and `/brainstorm` would have reported that branch's two correct edits as violations. A plan file carries no branch, so no rule over the directory can tell the two apart; `/work` and `/quiver:ship` print the review command with `--plan` instead.
- The `## Global Constraints` heading is the whole interface between `/plan`, `/work`, and `/quiver:review`. Renaming it in `skills/plan/SKILL.md` makes extraction here return nothing, silently, on the degrade-cleanly path.
- Bitbucket/Azure DevOps PR URLs fall back to Mode 2 because there is no diff CLI; PR commenting also skips on those platforms with a manual-paste hint.
- Two-dot `git diff <base>..<head>` is wrong for branch diffs; the skill uses three-dot `git diff <base>...HEAD` instead.
- The synthesized report SYNC contract pairs with `skills/work/SKILL.md` Phase 4c parsing; changing section headings or finding-ID format requires updating the work skill verification logic.
- `fix-reviewer` lives under `agents/debug/`, not `agents/review/`, because `/quiver:hypothesis-debugging` dispatches it too. Step 2a's Tier 1 scan never sees it, so its `NEVER` row in `## Dispatch Gates` and its path in the dispatch-scope list of `tests/skills/test-review-dispatch-contract.sh` are what keep it under the contract. Dropping either leaves Step 3.9 dispatching an agent no test covers.
- Step 3.9 runs after Step 3.75 on purpose: senior-reviewer rewrites fix snippets and adds SR findings with fixes of their own, so a fix check placed before it would not see the pipeline's last author.
- A rule a fast review needs must not go into `skills/review/deep.md`, where no fast run sees it.
