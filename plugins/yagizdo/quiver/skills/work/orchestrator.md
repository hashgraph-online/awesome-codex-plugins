# Orchestrator Reference

This document defines the subagent orchestration logic used by the work skill when 3 or more tasks are left after small tasks that share files are joined, or when a ledger for the plan already exists. It is NOT a standalone skill -- it is referenced by `skills/work/SKILL.md` Phase 2.5.

> **Scope:** This document is the reference for subagent orchestration in Quiver -- dependency resolution, worktree isolation, task briefs, and the merge procedure. Any skill that dispatches implementation subagents reads it here.

---

## 0. Workspace and Ledger

Orchestration keeps its state on disk, not in the session. A run that is compacted, interrupted, or resumed reads that state back rather than remembering it.

### Workspace layout

```
.claude/work/<plan-basename>/
  progress.md          -- the ledger
  shared.md            -- what every brief of the run repeats, written once per run
  task-<N>-brief.md    -- one task's requirements, copied from the plan
  task-<N>-report.md   -- that task's full report, written by the subagent
```

`<plan-basename>` is the loaded plan file's name without `.md`. `skills/work/SKILL.md` Phase 2.5 resolves the workspace before handing off. A run with no plan file takes `adhoc-<slug>` as its basename, slugified from the task description -- every run has a workspace and a ledger, because every dispatch step below requires one.

### Identity header

The first two lines of `progress.md`, in this order:

```
# work ledger -- plan: <full plan file path>
# run: <ISO-8601 start timestamp>
```

When the run has no plan file, the task description takes the place of the path on the first line. The timestamp is taken once, when orchestration begins: `date -u '+%Y-%m-%dT%H:%M:%SZ'`.

The `run:` line names the run that currently owns the workspace. Two sessions working the same plan in the same repo both resolve the same directory and both read an identity line naming their own plan, so the plan path alone cannot tell them apart. The `run:` line can, and `skills/work/SKILL.md` Phase 5c-bis checks it before deleting anything.

### Ledger grammar

Every line after the identity header is one of exactly these seven forms:

```
Group <G>: dispatched (<task numbers>)
Task <N> [<task title>]: complete (branch <branch>, commits <base7>..<head7>)
Task <N> [<task title>]: blocked -- <one-line reason>
Task <N> [<task title>]: failed -- <one-line reason>
Task <N>: merged
Group <G>: merged (<task numbers>, no conflicts)
Group <G>: merge stopped -- conflict in <file list>
```

`Task <N>: merged` records one branch landing. `Group <G>: merged (...)` summarizes the whole group and is written only after every branch in it has landed, so it cannot stand in for the per-task line.

This section is the single source of truth for the grammar. Section 2 and Section 3 append these lines; they do not redefine them.

### Resume rules

At the start of orchestration, read `.claude/work/<plan-basename>/progress.md`:

| State | Action |
|-------|--------|
| No file, or a file whose first two lines are not a `# work ledger -- plan:` line followed by a `# run:` line | Fresh run. Before the first write, apply the keep-local rule in `skills/local-files/SKILL.md` for `.claude/work/` and for `.claude/worktrees/`, where Claude Code puts the agents' folders: a kept one would otherwise count as an uncommitted change and stop `/create-pr`. Create the directory if needed, overwrite the file with the identity header. Do not suffix -- a directory with no identity claims no plan. |
| First line names this plan file, and every completion line's task number and title match the plan | Resumable. Do not re-dispatch any task carrying a `complete` line. Merge a completed task's branch unless a `Task <N>: merged` line also exists for it -- a `complete` line records that the work was done, not that it landed. A complete line reading `commits none` has no branch to merge. Before skipping a task that has a `merged` line, run `git merge-base --is-ancestor <head7> HEAD`: when it fails, that task's commits are on another branch and the tasks after it would be built without them, so print `> Task <N> was merged on <branch from git branch --contains <head7>>, not on this branch. Switch to it and run /work again.` and stop, in auto mode too. Resume dispatch at the first task with no matching `complete` line. Overwrite the `# run:` line with this run's start timestamp and read it back -- the workspace now belongs to this run. If it named a different run, say so in one line before continuing. |
| First line names a different plan file | Leave that directory untouched. Retry at `.claude/work/<plan-basename>-2/`, then `-3`, and so on, until a directory is found that either does not exist or whose identity line names this plan file. Use that one for the whole run. Print one line naming the directory actually used and why. |
| First line matches this plan file, but a completion line's task title does not match the plan's task at that number, or names a task number the plan does not have | The plan changed mid-run. Warn the user, treat the ledger as stale, and start fresh in the same directory. |

### Cleanup

The workspace is deleted by `skills/work/SKILL.md` Phase 5 after a successful run, never by the orchestrator. A run that ends blocked, failed, or cancelled leaves the directory in place -- that is what makes the next invocation resumable.

### Write discipline

Every ledger append is followed by reading the file back to confirm the line landed (skill rule L3). A ledger write that cannot be verified is reported to the user and orchestration stops -- an unverifiable ledger makes resume unsound.

---

## 1. Dependency Resolution

Dependency resolution determines the order in which tasks execute. It runs three steps, then builds execution groups.

### Step 1 — Explicit Dependencies

Read each task's `blockedBy` field from the plan. This field lists task numbers that must complete before this task can start.

Example plan fragment:

```yaml
- id: 1
  title: Create database schema
  blockedBy: []

- id: 2
  title: Build API endpoints
  blockedBy: [1]

- id: 3
  title: Add input validation
  blockedBy: [1]

- id: 4
  title: Write integration tests
  blockedBy: [2, 3]
```

Here, Tasks 2 and 3 both wait for Task 1. Task 4 waits for both 2 and 3.

### Step 2 — File Overlap Detection

Compare each pair of tasks' file lists to detect implicit dependencies. If two tasks modify the same file, the later task (by plan order) implicitly depends on the earlier one.

**Algorithm:**

1. Extract file paths from each task's `Files:` section — include every path it lists: `Create:`, `Modify:`, `Test:`, `Delete:`, and both sides of a `Move:`.
2. For each pair `(i, j)` where `i < j`:
   - Compute the intersection: `intersection(files[i], files[j])`
   - If the intersection is non-empty AND task `j` does not already depend on task `i` (directly or transitively), add `i` to task `j`'s `blockedBy`.
3. Transitive check: task `j` already depends on task `i` transitively if there is any chain `j → ... → i` in the existing dependency graph. Do not add redundant edges.

**Example:**

```
Task 1 — Files: src/models/user.ts, src/db/schema.ts
Task 2 — Files: src/api/users.ts, src/middleware/auth.ts
Task 3 — Files: src/api/users.ts, src/api/admin.ts
```

Tasks 2 and 3 both touch `src/api/users.ts`. Since 2 < 3, Task 3 gets an implicit `blockedBy: [2]`. Tasks 1 and 2 share no files, so no implicit dependency is added between them.

The graph is built from the plan's file lists only. An edit a subagent reports on a `DISCOVERED` line (Section 2) is outside it by construction -- the file was not known when the groups were formed -- so two parallel tasks can discover the same file. That case is caught at the merge, not here.

### Step 3 -- Joined Tasks

`skills/work/SKILL.md` Phase 2.5 decides which tasks are joined. A set is one node in the graph: one agent, one worktree, one branch, one brief, one report. It waits for everything its tasks wait for outside the set, and whatever waits for one of its tasks waits for the set. For file names and the prompt, `<N>` is its lowest task number.

- **Brief:** each task's own text in plan order, one copied line range per task, each under its own title with its own file list and acceptance criteria. The other brief items appear once.
- **Reporting:** the group announcement and the end tables list each task of the set.
- **Ledger:** the `dispatched` line lists every task number. On DONE, append one `complete` line per task, all with the same branch and commits. The branch merges once; then append one `Task <N>: merged` line per task, and read them all back before Worktree Cleanup.
- **Blocked or failed:** on a returned `STATUS | BLOCKED` or `STATUS | FAILED`, append no line and do not merge. Print `Tasks <numbers> did not finish together. Running them one at a time.`, add `The unfinished attempt is in <path>.` only when the completion notification names a path, and dispatch the tasks separately, in plan order, each with its own brief and as its own group, before the next group. Before the first of those dispatches, append one `dispatched` line for each task of the set, each listing that task alone, and read them back, so an interrupted run does not join them again. From then on each is an ordinary task and is not joined again in this run. Without this, one failing task takes the finished ones with it.
- **Done but not found:** the two DONE returns that Result Collection turns into BLOCKED (git cannot find the commit; changes left uncommitted) are not split. The user is asked, with one `blocked` line per task.
- **Resume:** join only tasks that have no `complete`, `blocked`, or `failed` line and that no `dispatched` line lists alone, so a set that was split stays split.

### Step 4 -- Build Execution Groups

After resolving all dependencies (explicit + implicit), partition tasks into execution groups:

- **Group 0:** Tasks with no `blockedBy` — these start immediately, in parallel.
- **Group 1:** Tasks whose `blockedBy` entries are all in Group 0.
- **Group N:** Tasks whose `blockedBy` entries are all in Groups 0 through N-1.

Tasks within the same group run in parallel. Groups execute sequentially (Group 0 completes before Group 1 starts).

### Reporting the Graph

Before dispatching, print the execution plan so the user can see what will happen:

```
Dependency Graph:
  Group 0 (parallel): Task 1 [Create database schema]
  Group 1 (parallel): Task 2 [Build API endpoints], Task 3 [Add input validation]
  Group 2 (parallel): Task 4 [Write integration tests]

Dependencies:
  Task 2 → blocked by Task 1 (explicit)
  Task 3 → blocked by Task 1 (explicit)
  Task 4 → blocked by Task 2, Task 3 (explicit)

Dispatching Group 0...
```

A joined set is one entry in its group, such as `Tasks 2, 3 [one agent, same file]`.

---

## 2. Subagent Dispatch

### Prompt Template

The dispatch is a file handoff, not a paste. The task's requirements go to disk as a brief; the prompt carries the path.

**Part 1 -- the brief.** Plan text gets into a brief through a shell command that copies its lines, never by typing it again. `<plan>` and `<workspace>` are absolute paths, and `<plugin root>` is two folders above the "Base directory for this skill" line that came with `/work`.

1. **Once per run, before the first brief, also on a resumed run,** write `<workspace>/shared.md`: what every brief repeats. List the plan's headings with `grep -nE '^#{1,6} ' "<plan>"` to get the line ranges. A section ends on the line before the next heading of the same or a higher level; a heading inside a code block ends nothing. List them again after an edit that adds or removes lines in the plan.

   ```
   {
   sed -n '<from>,<to>p' "<plan>"
   cat <<'EOF'

   ## Interfaces

   <task number>: <entry>

   EOF
   sed -n '<from>,<to>p' "<plan>"
   printf '\n## Commit Messages\n'
   sed -n '/^# Commit Message Generation$/,/^---$/p' "<plugin root>/skills/commit/SKILL.md" | sed '1d;$d'
   } > "<workspace>/shared.md"
   ```

   Its parts, in this order:
   - **The plan header's architecture context:** the header sections a task needs to understand the system, not the whole header.
   - **A `## Interfaces` heading, when any task in the loaded plan carries a `**Provides:**` line.** This is the one part you type: the union of every such line from every task in the plan, each entry prefixed with its owning task number. The copy is unfiltered and does not consult the dependency graph: two tasks that agree on a signature in advance can be built simultaneously in separate worktrees and merge cleanly, so filtering the block by dependency would withhold the signature from exactly the pair that needs it while still parallel. With no such line anywhere in the plan, or in an ad-hoc run with no plan file, the brief omits the `## Interfaces` heading entirely -- an empty heading reads as "this task has no collaborators" rather than "this plan declared none".
   - **The `## Global Constraints` section, when the loaded plan carries it,** copied with its heading. With no such section, or in an ad-hoc run with no plan file, the brief omits the heading entirely -- an empty heading is worse than no heading because it reads as "no constraints were derived" rather than "this run has none".
   - **A `## Commit Messages` heading, always, last:** the body of the `# Commit Message Generation` section of `skills/commit/SKILL.md`, up to the next `---` rule. It is copied because a worktree subagent has only its brief and cannot read the plugin's skill files. When the command copies nothing, read that file and type the section.
2. **Per task,** build `<workspace>/task-<N>-brief.md`:

   ```
   {
   sed -n '<from>,<to>p' "<plan>"
   cat <<'EOF'

   Test command: <command | none (<reason>)>

   EOF
   cat "<workspace>/shared.md"
   } > "<workspace>/task-<N>-brief.md"
   ```

   - **The task's own text** is its whole section: title, description, acceptance criteria, and file list (Create / Modify / Test, exact paths). When a criterion or a format the task needs stands in another section of the plan, copy those lines too. When the run has no plan file there is nothing to copy: type that task's slice of the task description and the file list resolved for it in place of the first `sed`. Either way the brief is the subagent's only source of requirements.
   - **The `Test command:` line** carries the test value `skills/work/SKILL.md` Phase 2.5 resolved under `#### Resolve the verification command`. The line is always present -- `none` with its reason is a value, and a brief with no such line tells the subagent nothing. The resolution and evidence rules are in `skills/verification/SKILL.md`; this file copies only the restatement. The test-first cycle and the red-step evidence form the `TDD` line carries are in `skills/tdd/SKILL.md`, read the same way.
3. **Check each brief** instead of reading it back whole. `grep -nE '^#{1,6} |^Test command:' "<brief>"` must show this task's title first (for a joined set, the title of each of its tasks, in plan order), one `Test command:` line, then the headings of `shared.md`, and no other task's title. `grep -B 4 '^Test command:' "<brief>"` must show the last lines of the task's section. A wrong range shows up in one of the two: correct it and build the brief again.
4. Delete any existing `task-<N>-report.md` for this task number, then confirm it is gone (L3). The report path is fixed per task, so on a resumed or retried run a report from the previous attempt is already there; leaving it would let the orchestrator read a stale report as if the new subagent had written it. The delete is the entire mitigation for that hazard, so an unverified delete reintroduces the defect it exists to close.

**Part 2 -- the dispatch prompt.** The prompt carries no plan prose. Its context section is exactly three items -- the plan preamble, other tasks' text, and summaries of completed tasks are all excluded:

```
Task {N} of {total}, execution group {G}. {For a joined set only: Your brief holds tasks <numbers>.}

Your requirements are in {workspace}/task-{N}-brief.md. Read it first.
It lists the files you may create, modify, and test.

Write your full account to {workspace}/task-{N}-report.md with a shell command (cat > <path> <<'EOF'): the path is outside your worktree, and the Write tool refuses it. If the shell command is refused too, write it to .claude/work/<plan-basename>/task-{N}-report.md in your own worktree. Put the path you used on the REPORT line.

## Instructions
1. Sync your worktree before reading anything else: run `git branch --show-current` to get your worktree branch name, then run `git switch -C <that name> {working branch}` as its own command, and confirm with `git log --oneline -3` that the commits from earlier execution groups are present. Your worktree can be cut from the default branch, and until you do this every file you are about to read can be missing the changes this run has already merged. Do not use `git reset --hard` for this. If `{working branch}` does not resolve or the switch fails, report BLOCKED rather than working from the default branch.
2. Read all files listed in the brief to understand current state and existing patterns.
3. Follow the test-first cycle: write the test for the behavior the brief describes, run the test command named on the brief's Test command line exactly as written, and record the red line -- this run's exit code, the new test's name, and its first error line. When that line reads none, skip the red step and report TDD | skipped: test command none (<the reason on that line>); when the brief describes no behavior a test can assert, report TDD | skipped: no testable behavior (<what the change is>).
4. Implement the changes described, following the codebase's existing conventions, then run the test command again exactly as written. When the Test command line reads none, run nothing and report TESTS | skipped: <the reason on that line>. On a failure, fix and run again, at most three runs after the implementation exists -- the red run in instruction 3 is not one of the three attempts. When the third run still fails, stop, report STATUS | FAILED, and put the first failing test and its first error line on REASON. Never grant yourself more attempts.
5. Check the result against the brief: for each acceptance criterion, name the change or the test that meets it. When nothing meets one, finish that work and run the test command again, within the same three runs.
6. Commit each logical unit on your worktree branch, writing each commit message by the brief's ## Commit Messages section, then report every commit on a COMMITS line. If the tree already matched the spec and there was nothing to commit, return no COMMITS line.
7. When the brief holds several tasks, do instructions 3 to 6 for each task in turn and commit it before starting the next, with three runs per task. Return DONE only when all are finished, with one TDD line per task in that order and the last run on the TESTS line. On BLOCKED or FAILED, name the task on REASON.

## Constraints
- Modify the files listed in the brief. When the task cannot work without a change in a file the brief does not list -- an import, a registration, a route entry, a config key, an export the brief's file needs -- make that change, keep it as small and additive as you can, and report it on a DISCOVERED line. A change that is a deliverable of its own -- a new module, a feature the brief does not describe, a rewrite of a file another task owns -- is not discovered work: report BLOCKED naming it.
- Follow existing code patterns (naming, structure, error handling).
- Do not add AI attribution comments or generated-by markers.
- The brief's Global Constraints bind every change you make. A change you cannot make without violating one is a BLOCKER, not a judgment call.
- A signature listed under `## Interfaces` in the brief is fixed. If your implementation needs it to differ, report BLOCKED naming the signature -- do not change it and do not work around it.
- If you encounter an ambiguity or need a decision from the user, report BLOCKED status with a clear description of what you need.
- Run the test command you were given exactly as written, and report a pass only by quoting this run's exit code and the runner's summary line -- a run that executed zero tests, a command that has not returned, or a result remembered from an earlier run is not a pass. On failure, quote the first failing test name and the first error line.
- Write the test for the behavior before the implementation and run the test command you were given exactly as written, then report the red step by quoting that run's exit code, the new test's name, and its first error line -- a test that was never seen failing, or a red line naming a test you did not write in this task, is not red evidence; when no test can be written, report skipped with the reason.
```

**Return contract.** The agent's final text is data, not prose. It writes its full account -- what it implemented, what it tested, files changed, what meets each acceptance criterion, concerns -- to the report path, and returns only these lines, in this order:

```
STATUS | DONE | BLOCKED | FAILED
BRANCH | <branch name>
BASE | <short sha of the branch point, after the instruction 1 sync>
COMMITS | <short sha> <subject>                 (zero or more lines, one per commit)
TESTS | <command> -> exit <code>: <summary line>
TESTS | skipped: <reason>                       (the alternate form; exactly one TESTS line is returned)
TDD | red: <command> -> exit <code>: <failing test> -- <first error line>
TDD | skipped: <reason>                         (the alternate form; exactly one TDD line per task in the brief)
DISCOVERED | <repo-relative path> | <one line: what changed and why the task needed it>   (zero or more lines)
REASON | <one line, only when STATUS is not DONE>
REPORT | <absolute path of the report you wrote>
```

`COMMITS` is one line per commit rather than a pipe-delimited list, because a commit subject can contain `|` and the field separator would then be ambiguous. `<base7>` in Section 0's `complete` line is the `BASE` value; `<head7>` is the short sha on the last `COMMITS` line. When there is no `COMMITS` line and Result Collection finds no uncommitted files, the task changed nothing to commit -- write `commits none` in place of `commits <base7>..<head7>` and merge no branch for that task. The summary line on `TESTS` is the runner's own (`47 passed, 0 failed`, `Tests: 12 passed, 12 total`); a `TESTS` line that is not in the `skipped:` form and carries no exit code or no summary is treated as `skipped: no evidence returned`. The `TDD` line carries the red step: `red:` quotes the run made after the test was written and before the implementation and names the test the task wrote; `skipped:` carries the reason. A return with no `TDD` line is read as `TDD | skipped: no red evidence`. It never changes the task's status and never blocks the merge -- it is a fact about how the task was built, not about whether it landed -- and the ledger grammar in Section 0 does not carry it; the report file and the group-completion announcement do.

A `DISCOVERED` line records an edit outside the brief's file list, one line per file. It never changes the task's status and the ledger grammar in Section 0 does not carry it; the group-completion announcement prints it and the report file holds the detail. The bound on discovered edits is the merge, not a prompt: a file two tasks both discovered conflicts at Section 3's Per-Branch Merge and stops the run there, which is the one case that earns a question. Keeping the edit small and additive is what makes that case rare.

Both workspace paths in the prompt are absolute because the workspace is git-ignored and exists only in the main checkout. The report is written there directly because one left in the worktree can be gone before it is read: when an agent ends with a clean `git status` and no new commit, Claude Code removes its worktree, and git-ignored files do not count. Measured on 2.1.355, a worktree holding only a report was removed with it. That is the case of a task that stops BLOCKED before it changes a file, the one whose report the orchestrator needs. The Write tool refused the main checkout in 5 of 5 tries on 2.1.348 and 2.1.355; a shell redirect reached it in 3 of 3 on 2.1.355.

Anything beyond these lines is ignored. The detail belongs in the report file, which the orchestrator reads only when it needs it -- that is what keeps a run's controller context a function of the number of tasks rather than the size of the work each task did.

### Dispatch Mechanics

For each execution group, in order:

1. **Build the briefs:** For each task in the group, build and check its `task-<N>-brief.md` and delete any stale `task-<N>-report.md`, per Prompt Template Part 1, before the group dispatches.
2. **Spawn agents:** For each task, spawn one Agent with:
   - `subagent_type="general-purpose"`
   - `isolation="worktree"` (each agent works in its own git worktree)
   - `run_in_background=true`
   - The filled-in prompt template as the agent's instructions, with `{working branch}` set to the branch `skills/work/SKILL.md` Phase 2 put this run on. `{workspace}` is the absolute path of the workspace directory this run uses, suffix included.

   `isolation="worktree"` does not reliably cut the worktree from the branch this run is working on. Measured on Claude Code 2.1.233: with the working branch four commits ahead of `master`, a freshly spawned agent's worktree `HEAD` was `master`. Every ref is still readable from inside the worktree because the object store is shared, so the sync in the prompt template's instruction 1 is what puts the agent on the right base. Without it a Group 1 agent reads the pre-run state of every file Group 0 wrote -- it will not fail, it will silently build against stale content and report commits on a base the orchestrator never merges from. Measured again on Claude Code 2.1.289, a Group 1 worktree's `HEAD` was already the working branch's tip before any sync, so the base depends on the Claude Code version and the sync stays.

   The sync is `git switch -C`, not `git reset --hard`. Quiver's own PreToolUse guard answers `ask` for `reset --hard` because it reads only the command string and cannot see that a fresh worktree has nothing to discard: an interactive run then stops every agent on a prompt, and a headless run under `claude -p` denies the call and the agent improvises. Measured on 2.1.289, both ways. `switch -C` resets the worktree branch to the working branch without discarding local changes, works when the default branch has moved since the working branch was cut (where `git merge --ff-only` aborts), fails on a working branch that does not resolve, and the guard stays silent on it.
3. **Record the dispatch:** Append `Group <G>: dispatched (<task numbers>)` to the ledger and read the file back to confirm the line landed.
4. **Wait for group completion:** Wait for all agents in the current group to finish. Never call `ScheduleWakeup` as a fallback in case a notification is missed -- the harness always notifies on completion, and a fallback wakeup past the 5-minute prompt-cache TTL forces a full-context reprocess for no benefit.
5. **Process results:** Collect each agent's output and determine status (see Result Collection below).
6. **Merge, then proceed to next group:** Run Section 3's Per-Branch Merge for this group's branches now, not at the end of the run -- the next group's agents sync onto the working branch and can only see what has landed on it. Then, if all tasks in the current group are DONE or if independent tasks in the next group are unblocked, move to the next group.

### Result Collection

Status is read from the return contract's `STATUS` line, not from the prose of a summary. Every ledger append below is verified by reading the file back.

**Save the report first.** Once a task's completion notification has arrived, whatever its status, run `test -s {workspace}/task-<N>-report.md`. When that exits nonzero and the file on the `REPORT` line exists, copy it there with `cp` and confirm with `cmp <from> <to>`, which exits 0 without printing the text. When the copy or the `cmp` fails, print `Could not copy Task <N>'s report; it is still at <path>.` and skip Worktree Cleanup for that task. When there is no report in either place, print `Task <N> left no report.` and go on; its `REASON` line is then the only detail.

| Status | Detection | Action |
|--------|-----------|--------|
| **DONE** | `STATUS \| DONE` | When there is a `COMMITS` line, check the return against git first, as two separate commands from the main checkout: `git rev-parse --verify --quiet refs/heads/<branch>` and `git merge-base --is-ancestor <head7> <branch>`. If either exits nonzero and the harness has not yet notified you that this task's agent finished, append nothing, print `Task <N> reported finishing on <branch> at <head7>, but git has no such branch or commit -- waiting for its real result.`, and keep waiting for that notification. If the notification has arrived, handle the task as BLOCKED with the reason `returned branch <branch> and commit <head7>, which git cannot find`; a `blocked` line does not stop the next invocation from re-dispatching it. Otherwise append `Task <N> [<task title>]: complete (branch <branch>, commits <base7>..<head7>)`, taking `<branch>` from `BRANCH`, `<base7>` from `BASE`, and `<head7>` from the short sha on the last `COMMITS` line, and queue the branch for merge. With no `COMMITS` line, check for work it forgot to commit before appending anything. The agent's completion notification names its worktree path when Claude Code kept the worktree, and names none when it removed one that held no change and no commit. With a path, run `git -C <path> status --porcelain --untracked-files=normal`. When there is no path, or the status prints nothing, write `commits none` and queue no branch. When it prints files, the task is not finished: handle it as BLOCKED with the reason `said it was done but committed nothing; its changes are in <path>`, and name the files when you report it. Do not read the report file. |
| **BLOCKED** | `STATUS \| BLOCKED` | For a joined set, do what Section 1 Step 3 says instead. Otherwise read `{workspace}/task-<N>-report.md`, then the task's brief and the plan. When they already settle the question, dispatch the task once more as described under Handling BLOCKED/FAILED tasks. Otherwise append `Task <N> [<task title>]: blocked -- <one-line reason>`, taking the reason from `REASON`, pause dependents, and report to the user. |
| **FAILED** | `STATUS \| FAILED` | For a joined set, do what Section 1 Step 3 says instead. Otherwise append `Task <N> [<task title>]: failed -- <one-line reason>`, taking the reason from `REASON`. Read `{workspace}/task-<N>-report.md` for the detail. Pause dependents, report to the user. |

An agent that returns nothing -- killed on a terminal error, or skipped -- is neither blocked nor complete. Append no ledger line for it. The absent `complete` line is what makes the next invocation re-dispatch it cleanly.

The git check on a DONE return exists because the orchestrator has written a `complete` line for a return that never arrived. In a headless run on Claude Code 2.1.289 it logged Task 1 as complete on a branch and commit that did not exist, before any completion notification for Task 1 had come in; the real return arrived later with a different branch and commit. A `complete` line is what resume trusts and what queues a merge, so one that names a branch git cannot find must never be written. The check does not need to know why the return is wrong.

**When a report file is read.** The orchestrator reads a `task-<N>-report.md` only on a BLOCKED or FAILED status, or when post-merge validation points at that task. A DONE task's report is written and never opened.

**Handling BLOCKED/FAILED tasks:**

- A joined set that returns BLOCKED or FAILED is split first, as Section 1 Step 3 says, before any rule below, the auto-mode acceptance included.
- All tasks that have a direct or transitive dependency on a BLOCKED/FAILED task are paused — they do not dispatch.
- Tasks in the same or later groups that are independent of the failed task continue normally.
- **A blocker the brief or the plan already settles gets one more dispatch, not a question.** Build the brief again with the same command and the line `Answer to an earlier blocker: "<quoted line>" (<brief or plan>)` directly under the task's own text, delete the old report as Prompt Template Part 1 item 4 describes, print `Task <N> stopped on a question the plan already answers. Running it again.`, and dispatch the task again. Append no `blocked` line; the ledger gets one only when the user is asked. A line settles the question only when the task can go on without breaking anything the brief fixes. A line that repeats the `## Interfaces` signature or the Global Constraint the task says it has to break settles nothing, and neither does one that can be read two ways. A failed worktree sync, a DONE return git cannot find, and a DONE return with uncommitted files are not questions and never take this path. A brief that already carries an `Answer to an earlier blocker:` line has had its second run.
- Every other BLOCKED task, a second BLOCKED on the same task, and a FAILED task are the user's: the orchestrator reports the situation and waits for guidance before retrying paused tasks.
- In auto mode (`skills/work/SKILL.md` Arguments), a FAILED task is not waited on: print `Task <N>: still failing after 3 attempts -- accepted`, keep its dependents paused, let independent tasks continue, and carry on to Post-Merge Validation and Phase 4 with the failed task and every paused dependent listed for the 5d summary. The ledger line stays the `failed` form -- accepted is a routing decision, not a status. A BLOCKED task that the rule above does not dispatch again waits in auto mode too: its answer changes what gets built, and auto mode answers no such question.

---

## 3. Merge Procedure

### Merge Order

A group's branches merge as soon as that group completes, before the next group dispatches. This is what makes the branch-point sync in Section 2 worth anything: the sync can only deliver what the working branch already carries, so deferring every merge to the end leaves each later group syncing onto a branch that is missing its own dependencies.

Within that, merge in topological order -- a task's branch merges only after all of its dependencies have merged -- and within the same execution group, merge in plan order (lower task ID first).

Merging per group also keeps conflicts small and attributable. Two tasks in consecutive groups that touch the same file conflict against one already-merged commit at a known point in the run, rather than against a pile of parallel branches all resolved at the end, where the conflict names no group and the run has nothing left to roll back to.

### Per-Branch Merge

For each completed task branch, in topological order:

1. Run `git merge <worktree-branch> --no-edit` into the working branch.
2. **Auto-merge succeeds:** Append `Task <N>: merged` to the ledger and read it back, before moving on -- a branch that landed must be recorded at the moment it lands, not once its group finishes. Clean up its worktree as Worktree Cleanup below describes, then continue to the next branch. Once the whole group's branches have merged, append `Group <G>: merged (<task numbers>, no conflicts)` to the ledger and read it back.
3. **Conflict detected:** Stop the merge sequence immediately. Append `Group <G>: merge stopped -- conflict in <file list>` to the ledger, then report to the user with:
   - The conflicting file list (from `git diff --name-only --diff-filter=U`)
   - Which task branches have merged so far
   - Which task branches remain unmerged

Each branch that landed carries its own `Task <N>: merged` line, so the "which task branches have merged so far" item is read from the ledger rather than from memory -- including after a compaction, when memory is gone and the group line has not been written.

Do not attempt automatic conflict resolution. The user must resolve conflicts before the merge sequence continues.

### Worktree Cleanup

Runs for one branch, right after its `Task <N>: merged` line is read back. The merge carried the commits; anything else in the worktree exists nowhere else. The commands and bans are those of `skills/review/SKILL.md` Step 3.3 item 4, with a status check in front because these worktrees hold work.

1. Take the path from the agent's completion notification. After a resume or a compaction, take the `worktree` line above `branch refs/heads/<branch>` in `git worktree list --porcelain`; no such entry means the worktree is already gone, so go to item 4.
2. Run `git -C <path> status --porcelain --ignored --untracked-files=normal -- . ':!.claude/work'`. The last part leaves out the task's own report, which Result Collection has already saved.
   - Any line that does not start with `!! ` is a file the agent never committed. Keep the worktree and its branch, print `Task <N> is merged, but its folder still has files that were never committed, so I kept it: <path> (<files>)`, and go on to the next branch without asking, in auto mode too.
   - Lines that start with `!! ` are git-ignored files. They do not keep the worktree, but the removal deletes them, so first print `Removing Task <N>'s folder also deletes these git-ignored files: <names>`.
3. Run `git worktree remove <path>`. Never pass `--force`, and never make it pass another way: no `rm`, `git clean`, `git stash`, `git checkout`, or `git worktree unlock` in that worktree. When git refuses, print `Could not remove Task <N>'s folder, so I kept it: <path> (<git's message>)` and go on to the next branch.
4. When `git rev-parse --verify --quiet refs/heads/<branch>` resolves, run `git branch -d <branch>`, never `-D`. On a failure, print `Could not delete the temporary branch <branch>; it is safe to delete by hand.` and go on.

### Post-Merge Validation

After the final group's branches have merged successfully -- once per run, not once per group:

1. Run the test command Phase 2.5 resolved, on the merged result, and record the evidence line; when it resolved to none, record skipped with the reason and report that the merged result is unverified.
2. If tests pass, record the tree id as `### Reusing a pass` in `skills/verification/SKILL.md` describes, before anything else changes, and report success. Phase 4a quotes this pass instead of running the command again.
3. If tests fail, report the failures with:
   - Which tests failed
   - Likely responsible task (based on which files the failing tests cover)

   Then fix it in this session: every task is merged by now, so no agent is re-dispatched. The three-run cap of `/work` Phase 3 applies, with a full run of the command after each fix. Still failing after the third run, it is a blocker: ask the user, or in auto mode accept it and list it in the 5d summary.

   Read that task's `task-<N>-report.md` for the detail before reporting. This is the third and last case where a report file is read.

---

## 4. Progress Reporting

The printed tables are a view, not the state. After a context compaction the ledger at `.claude/work/<plan-basename>/progress.md` is the authority for what has been dispatched, completed, and merged; rebuild the table from it rather than from anything remembered.

### At Start

When orchestration begins, report:

```
Orchestrating {N} tasks across {M} execution groups.
```

Print the dependency graph using the format shown in "Reporting the Graph" above, then announce dispatching the first group.

### During Execution

When a group completes, announce it before dispatching the next:

```
Group 0 complete. All tasks DONE.
  Task 1: npm test -> exit 0: Tests: 47 passed, 47 total
          red: npm test -> exit 1: parses a manifest -- ReferenceError: parseManifest is not defined
  Task 2: go test ./... -> exit 0: ok  example.com/m/pkg  0.41s
          skipped: no testable behavior (README section)
          discovered: src/router.ts -- registered the /users route the handler needs
Dispatching Group 1 (2 tasks in parallel)...
```

Print each task's `TESTS` line, its `TDD` line, and every `DISCOVERED` line from the return contract in the group-completion announcement. That announcement is the one place these lines are consumed, which is why the fields are in the contract; `skills/work/SKILL.md` 5d counts the `TDD` lines and lists the discovered edits from these announcements.

### At End — Success

When all tasks complete successfully and merge cleanly:

```
All tasks complete.

| Task | Title                    | Status | Branch                    |
|------|--------------------------|--------|---------------------------|
| 1    | Create database schema   | DONE   | work/1-database-schema    |
| 2    | Build API endpoints      | DONE   | work/2-api-endpoints      |
| 3    | Add input validation     | DONE   | work/3-input-validation   |
| 4    | Write integration tests  | DONE   | work/4-integration-tests  |

Merge: All 4 branches merged successfully.
Tests: 47 passed, 0 failed.
```

### At End — Partial Failure

When some tasks fail or are blocked:

```
Orchestration paused — 1 task blocked, 1 task not started.

| Task | Title                    | Status      | Branch                    |
|------|--------------------------|-------------|---------------------------|
| 1    | Create database schema   | DONE        | work/1-database-schema    |
| 2    | Build API endpoints      | DONE        | work/2-api-endpoints      |
| 3    | Add input validation     | BLOCKED     | work/3-input-validation   |
| 4    | Write integration tests  | NOT STARTED | —                         |

Blocker (Task 3): "Validation rules not specified in plan — need user input on email format requirements."

Merged so far: Task 1, Task 2.
Awaiting: Resolve Task 3 blocker, then Task 3 and Task 4 can proceed.
```

In auto mode a FAILED task prints the same table with `FAILED (accepted)` in its Status cell and `Awaiting:` replaced by the list of paused dependents; the run then continues to Post-Merge Validation instead of pausing. A BLOCKED task the user has to answer pauses the run in auto mode as well.
