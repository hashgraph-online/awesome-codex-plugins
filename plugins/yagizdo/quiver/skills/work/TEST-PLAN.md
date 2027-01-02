# Test Plan -- /work

**Trigger:** `/work [plan-path | plan-name | task description] [--auto] [--no-commit]` (and `/quiver:work` should also work)

**Setup:** Git repo with at least one plan in `.claude/plans/` or a `plans/` directory. For the review-fix path: a plan with `review_source` frontmatter pointing at an existing `.claude/reports/review-*.md` file.

**Expected behavior:**
1. Skill runs five git shell blocks plus the silent Glob over `.claude/plans/` and `**/plans/*.md`.
2. Phase 1 loads the plan via Case A/B/C, printing the executing-plan banner before proceeding.
3. Phase 0 NO_GIT handling skips branch creation, commits, and PR steps cleanly.
4. The 5d summary carries the Phase 2.5 `Strategy:` and `Reason:` lines verbatim, naming the strategy (sequential or parallel) and the task count.
5. For review-fix plans, Phase 4c parses findings, applies BLOCKING/WARNING gates, and prints the convergence verdict.
6. Phase 5 invokes the `commit` and `create-pr` skills, gating each action with `AskUserQuestion`. 5b prints the `/quiver:review --base <default branch> --run-checks` command as text before its question and never invokes it, and the question offers only the PR button and Done.
7. A plan with 3 or more tasks left after joining creates `.claude/work/<plan-basename>/progress.md` with the identity line before the first group dispatches; a successful run through Phase 5 offers to delete it.
8. The 5d summary carries the Phase 2.5 `Verification:` line verbatim, naming the resolved test and build commands or `none` with a reason, and the source.
9. Phase 3 prints a `red:` line naming the new test before each task's implementation edit, then a pass line; a `none` resolution prints one `skipped:` line for the run and no `red:` line.
10. A task whose tests still fail after three runs past the implementation stops as a blocker; in auto mode it prints the accepted notice and the run continues.
11. `/work <plan> --auto` on the repository's default branch, `main`, `master`, `develop`, or `trunk` reaches no `AskUserQuestion` from load to summary when no task blocks: the branch is created, every commit lands, 5b prints the `/quiver:review` and `/create-pr` commands as text, the 5d summary ends on them, and the workspace is kept.
12. `--auto` is stripped before the path is read, so `/work .claude/plans/x.md --auto` loads `x.md` through Case A.
13. A PR requested later in the same session, after either an interactive or an auto run, goes through the `create-pr` skill even when a description was drafted during the run; no bare `gh pr create`.
14. In a repository made with `git init` and no commit yet, Phase 0 does not report a missing git repository. Started on `develop` or `trunk`, Phase 2 makes the empty first commit and a new branch without a question, as on `main`. Started on any other branch (`git checkout -b dev` before any commit), Phase 2 asks which main branch to create, in auto mode too, with "Create main" first unless `git config init.defaultBranch` is `master`. "Create master" leaves `master` and `dev` on one empty commit and the work on `dev`. No second branch question follows the answer. "Create neither" commits nothing, and a plan with 3 or more tasks left after joining then takes the sequential path with a Reason line saying the repository has no commit yet; no worktree subagent is dispatched.
15. In a repository made with `git init` and no commit yet, with one file staged, `/work <plan> --auto` on the default branch prints the empty-first-commit line, and afterwards `git ls-tree -r <default branch>` prints nothing, the staged file is still staged on the new branch, and `git rev-parse --verify <default branch>` succeeds, so `/quiver:review --base <default branch>` reviews the branch instead of stopping on a missing base. A plan with 3 or more tasks left after joining, in the same setup, takes the parallel path, and its worktree subagents sync to the new branch.
16. After an orchestrated build with no edit after the merge, 4a item 1 prints the Post-Merge Validation pass with its `(quoted from ...)` ending and the full test command is not run again before the 5d summary. On the sequential path it quotes the last task's pass the same way.
17. An edit after that pass -- a lint command that fixes files, a change made in 4b or 4c, or a fix for a failing post-merge run -- is followed by one new full run before Phase 5, and the 5d summary carries the new line. A commit hook that rewrites files in 5a is followed by a new run too.
18. A run dispatches no review agent at any step, whatever started it; the only review is the `/quiver:review` command 5b prints.
19. `/work <plan> --no-commit` on a plan with 3 or more tasks left after joining takes the sequential path with a Reason line saying the run makes no commits, prints the `Not committing` line once, leaves `git log` unchanged, lists the changed files in 4a, and asks no commit or pull request question. `--auto` beside it changes none of that.
20. In an orchestrated run, an agent's folder that still holds an uncommitted, not git-ignored file after its branch merged is kept: the run prints its path and files, goes on without a question, with `--auto` too, and 5d lists it again. A folder with nothing left is removed without `--force`, and its branch with `git branch -d`. Every `task-<N>-report.md` is in the workspace, also for a task that stopped before changing a file. An agent that says it is done with no commit while its folder has changes is reported as blocked, with the folder and the files named.
21. In a clone whose default branch is `production` (`git init --bare -b production` as the remote, one commit on it, then a fresh clone), `/work <plan> --auto` puts the commit on a new branch, `git log --oneline origin/production..production` prints nothing, and the printed review line reads `--base production`.
22. A plan of four small tasks on one file runs in the session with no agent, each task with its own test run and commit, and the `Reason:` line names the joined tasks and the file.
23. A plan of three small tasks on one file plus two tasks on other files runs as three agents, and the ledger ends with one `complete` and one `Task <N>: merged` line for each of the five.
24. A joined set that comes back failed gets no ledger line and no merge, and its tasks are dispatched again one at a time, with `--auto` too.
25. A plan with a ledger from an interrupted run resumes through agents even when joining leaves one or two tasks.
26. `/work <review report>` with four findings that cite one file runs with no agent.

**Verification checklist:**
- [ ] Slash menu shows `/work`; plan banner printed before code changes.
- [ ] Orchestration decision line appears for every plan, sequential ones included.
- [ ] Non-git directory: plan loads and Phases 3-4 run; Phase 5 exits without commit/PR.
- [ ] Review-fix plans: verification table and convergence verdict shown; non-review-fix plans skip Phase 4c.
- [ ] A review-fix run whose report carries `Verification:` lines and has one finding marked `Verification: unverified --` in a file the plan touches, with no plan task naming that finding, lists it as Not in scope in the 4c table, not Addressed; the same run with an unverified Critical that a plan task names, left unfixed, stops at the item 5 question; a report with no `Verification:` line maps findings exactly as before.
- [ ] Commit and PR steps both go through `AskUserQuestion`; skill never auto-pushes.
- [ ] In an orchestrated run, every task brief ends with a `## Commit Messages` section copied from `skills/commit/SKILL.md`, and every commit the run makes, on a worktree branch or the working branch, has a subject line only, with its type and scope picked from that file's table.
- [ ] In an orchestrated run with a plan file, the transcript shows each brief built by a command that copies line ranges out of the plan; the only plan text typed is the `## Interfaces` block in `shared.md`, once. `diff` of a brief's task part against the plan's lines prints nothing.
- [ ] Interrupting a run after Group 0 and re-invoking /work on the same plan re-dispatches no task carrying a complete line, and prints which tasks it skipped.
- [ ] A ledger whose identity line names a different plan file is left untouched and a suffixed workspace is used instead.
- [ ] Every `complete` line in the ledger names a branch that `git rev-parse --verify` resolves and a head commit that is on that branch; a DONE return naming a missing branch or commit writes no `complete` line -- before the agent's completion notification it prints the waiting notice, after it the task is reported as blocked with that branch and commit named.
- [ ] Workspace deletion goes through AskUserQuestion and is verified by a re-list.
- [ ] Phase 4a item 1 output quotes an exit code and a summary line, never a bare "tests pass"; a pass that was not run at that point says where it is quoted from
- [ ] A post-merge run that fails is reported with the failing test's name, and the fix is followed by a new full run; no pass line is quoted from before the fix.
- [ ] A subagent's report names, for each acceptance criterion in its brief, the change or test that meets it.
- [ ] A project with no resolvable test command reaches Phase 5 with `Tests: skipped -- <reason>` in the summary and no pass claim
- [ ] The 5d summary carries one `TDD:` line with a red-verified count and a skipped count.
- [ ] The 5d summary repeats the `Strategy:`, `Reason:`, and `Verification:` lines verbatim; a prose restatement such as "no test script" fails this item. Measured 2026-10-04: the mid-run Phase 2.5 print was skipped in every run, sequential and orchestrated (7 of 7), while the summary's fixed-form lines were printed every time.
- [ ] Every `AskUserQuestion` site has an auto-mode branch ahead of it, and no auto-mode branch answers a blocker, a contradiction, a Critical finding, or a merge conflict.
- [ ] In an orchestrated run, a task that comes back BLOCKED on a question its brief or the plan already settles is dispatched once more, with an `Answer to an earlier blocker:` line in the rewritten brief, no `blocked` ledger line, and no question. A second BLOCKED on that task, a blocker nothing settles, and one that needs a fixed `## Interfaces` signature or a Global Constraint broken all go to the user, in auto mode too.
- [ ] With `--no-commit`, `git log` is the same before and after the run, in a repository with no commit yet too, and the changes are in the working tree.
- [ ] Auto mode never pushes and never opens a PR.
- [ ] A check listed in the project instructions gets its own evidence line in Phase 4a, and a user who commits by hand gets no commit from the run.
- [ ] No `gh pr create` is run by /work or by the session it leaves behind; the `create-pr` skill is invoked instead, with any description drafted during the run as its input.

**Known gotchas:**
- Phase 4c parses the synthesized report format from the review skill; the SYNC comment must stay paired with the matching marker in `skills/review/synthesis.md`, section `## Synthesized report structure`.
- When 3 or more tasks are left after joining, or a ledger for the plan exists, the orchestrator (`skills/work/orchestrator.md`) replaces Phase 3; do not run Phase 3's task loop alongside it.
- `git add .` is banned; always stage explicit file paths.
- The orchestration workspace survives a blocked, failed, or cancelled run on purpose -- that is what makes the next invocation resumable.
- The ledger, not the printed progress table, is the authority after a compaction.
- The resolution table lives in `skills/verification/SKILL.md`; this file names it and never restates it.
- The cycle and the `red:` evidence form live in `skills/tdd/SKILL.md`; this file names it and never restates it.
