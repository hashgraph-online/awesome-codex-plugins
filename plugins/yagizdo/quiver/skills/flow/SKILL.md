---
name: flow
description: "Carry a piece of work across sessions with one command. Each /quiver:flow finds the open handoff file and the project's journal and does the next part -- normally two sessions: one researches and plans, the next builds through /work, reviews when it has room, and ends with one question about the pull request and the merge. Nothing is pushed, opened, or merged without a yes."
argument-hint: "[<what to build> | <spec or plan path>]"
when-to-use: "user wants to start work that will span several sessions, or go on with it -- '/flow', '/quiver:flow', 'continue this work in the next session', 'pick up the handoff', 'what is next on this project' (not: splitting a whole project into phases and running them -- use '/quiver:ship')"
---

# Gather Context

```
!`git rev-parse --is-inside-work-tree 2>/dev/null || echo "NO_GIT"`
```

```
!`git branch --show-current 2>/dev/null || echo "NO_GIT"`
```

```
!`git log --oneline -5 2>/dev/null || echo "NO_COMMITS"`
```

```
!`git status --short 2>/dev/null || echo "NO_GIT"`
```

```
!`git rev-parse --show-toplevel 2>/dev/null || echo "NO_GIT"`
```

```
!`git rev-parse --verify --abbrev-ref origin/HEAD 2>/dev/null || echo "NO_DEFAULT_BRANCH"`
```

---

# Instructions

You carry one piece of work from an idea to a merged pull request over several sessions. A session starts with nothing but the files the last one left, so a decision that is not written down is lost. You route and record: `/work` writes the code, `/quiver:review` reviews it, `/commit` and `/create-pr` publish it. Read each rule you need from the skill that owns it, at the path named here.

These hold in every step:

- **Continue in the same turn.** The Skill tool loads a skill into this conversation and nothing marks its end. Each hand-off below names the last thing the invoked skill prints; the moment it is printed, go on with the next instruction here. When a skill stops earlier, say why in one line, print the next command (`# Next Command`), and stop.
- **Leave the files true.** Before a session ends or changes what it is doing, every decision made in it is under the handoff's `## Decisions`, and the journal's current state says where the work stands now. This holds before the closing question too, because Claude Code can compact a session that waits for about an hour.
- **Ask before the build or at the end.** From the start of the build to the closing question the user may be away, and a question stops everything until they are back. In between, ask only what the work cannot go on without: what `/work` itself stops for, and files that do not match the handoff. Anything else waits: leave it undone, write it under `## Known Traps`, and name it before the closing question.
- **Name the work.** The first line a session prints and its last line before the command name this piece of work in plain words and say what the session does, such as `Upload retries: building, then reviewing.` When the journal lists phases for it, add which one of how many.
- **Plain words.** No question, option, or status line names a stage, a field, or a term from this file. Speak the user's language. Every question goes through `AskUserQuestion`, recommended option first, with one line per option saying what happens when it is picked. A question an invoked skill asks keeps that skill's own options, order, and wording, except the pull request question, whose options Step 6 names; never mark a push as recommended there.
- **Read back** every file you write.

If a gather-context block returned `NO_GIT`, print `> No git repository here. /quiver:flow needs one, because it works with branches and pull requests.` and stop.

`<default branch>` is the name the `origin/HEAD` block above printed, without `origin/`; when that block printed `NO_DEFAULT_BRANCH`, it is the first of `main`, `master`, `develop`, and `trunk` that `git rev-parse --verify` resolves. When no local branch has that name, commands take `origin/<name>` in its place, except a switch to it.

`<target branch>` is the branch finished work is merged into: the one the handoff's `## Decisions`, the instructions, or the journal's decisions name; else the one more than half of the last ten merged pull requests went into (`gh pr list --state merged --limit 10 --json baseRefName`); else, or when `gh` cannot list them, `<default branch>`. A name that `git rev-parse --verify` resolves neither locally nor under `origin/` does not count. When no local branch has that name, commands take `origin/<name>` in its place, except a switch to it and `--base` for a pull request.

## Step 1 -- Find the files

What the project's or the user's instructions say about the journal, the handoff directory, where plans go, the language of these files, the model, or the effort wins over everything below.

**Journal** -- the first that applies:

1. `.claude/flow/journal.md` exists: the file its `Journal: <path>` line names, or that file itself when it has no such line.
2. An existing journal, found with Glob: `docs/local/*.md`, and files within three levels whose name contains progress, journal, or roadmap. Keep the ones with a section, in any language, that says what is in progress or next, and leave out `.claude/ship/`, which belongs to `/quiver:ship`. One: use it. Several: ask which one, and write `Journal: <path>` to `.claude/flow/journal.md` so it is asked once.
3. None: `.claude/flow/journal.md` becomes the journal at the first write.

**Handoff files** are the `.md` files in the handoff directory, `.claude/flow/prompts/` by default. One with `stage: done` belongs to merged work the user kept the file of: it does not count in Step 2, and when it is the argument, say it is finished and stop. The plans directory is `.claude/plans/` by default.

## Step 2 -- Route

**With arguments:**

| Argument | Do |
|---|---|
| A path that does not exist | Say so and stop. |
| A file in the handoff directory | Run that handoff, from the checks below. |
| A plan: it lists tasks to build | Confirm that the files its tasks modify exist, and ask when one does not. Ask the question in Step 3, item 5, about the decisions the plan records, record its answers as Step 3, item 6 says, then set `status: active` in its frontmatter, adding frontmatter when it has none. Write the handoff and the journal, print the next command, and stop. |
| Any other file, or text | New work: Step 3, with the file as its spec. |

**Without arguments,** the first row that matches:

| On disk | Do |
|---|---|
| One handoff file | Run it, from the checks below. |
| Several | List them and ask which one. |
| None, and the journal names a next item | Check that its branch, pull request, or issue does not show it already done (`git branch`, `gh pr list --state all`, `gh issue list --state all`, or `gh issue view <number>` when the journal gives one), then Step 3. An item left open by finished work is not a next item. |
| None, and no next item | Say nothing is waiting, show `/quiver:flow "<what to build>"`, and stop. |

**Before running a handoff:**

1. **No frontmatter** (an older file). When its text says it is not ready to build, take that as a no without asking; otherwise ask whether it is ready. Yes: add the frontmatter from `# State Files` above its text, with `stage: build`, and leave the text as it is. When it names no plan, `plan:` is the handoff's own path and the frontmatter also carries `status: active`, which `/work` marks when it finishes. No: Step 3, with the file as its source; the last item of Step 3 then adds the frontmatter to this file instead of writing a second handoff, and brings its text up to date: the not-ready note goes, answered questions move under `## Decisions`, and facts that no longer hold are corrected.
2. **Compare it with what is really there.** The branch in `branch:`, the file in `plan:`, and the file in `review_report:` exist, for each that is not `none`. With `stage: build` and nothing under `## Changed Files`, a branch that does not exist is a name chosen in planning, not a mismatch. With a branch that exists or existed, run `gh pr view <branch> --json number,state,url,mergeCommit,headRefOid`. When `gh` is missing or fails for any reason other than finding no pull request, say its state is unknown and go on.
3. **The pull request covers this work** only when its `headRefOid` equals the branch tip or contains it (`git merge-base --is-ancestor <branch tip> <headRefOid>` exits 0) and no file under the handoff's `## Changed Files` is uncommitted; while that list is empty, no file but the journal may be. When `git cat-file -e <headRefOid>` fails, the pull request got commits this clone does not have: run `git fetch origin pull/<number>/head` before comparing. When that fails too, say the two could not be compared and ask how to go on. Without this test, an old pull request of a reused branch would close work that was never published.
4. **The plan's frontmatter says `status: completed` while the handoff says `stage: build`:** the turn ended before the build was recorded. `/work` sets that status without checking, so compare the plan's tasks with the code, then record the build as Step 4, item 4 says, unfinished tasks included. Take the changed files from `git status --short` and the branch's own commits, and ask about a file that may not belong.
5. **Any other disagreement,** such as a missing branch or plan: say what does not match and ask how to go on. When the branch is gone and its pull request is merged, offer to close the work as Step 7 does, and say that the two could not be compared.

Then print one line as "Name the work" says, and go by `stage:` -- `build` is Step 4, `review` is Step 5.

## Step 3 -- Research and plan

1. **Split a large request.** When it needs more than one pull request, propose a list of phases, get one approval, and save the list to the journal. Research only the first; each later phase is researched when its turn comes.
2. **Look things up, in one response.** Unless the project has no source yet, or this session has already read every file the work changes, dispatch the code-navigator block in `skills/plan/SKILL.md` Step 3 with the flag `skills/plan/SKILL.md` Step 2.5 resolves; dispatch it anyway when text or a name that other files may refer to is moved, renamed, or removed and those references are not yet found. For technical facts the work depends on and nothing states, follow the "Stage: research" section of `skills/ship/SKILL.md`, with this request in place of its phase; its code-navigator dispatch and its constraint question do not apply here, and write nothing under `.claude/ship/`.
3. **Ask the real decisions:** what changes the result, touches something public or destructive, or is a choice the user can weigh. At most four per call. Make the other calls yourself and record them.
4. **Write the plan.** Size it by the table in `skills/plan/SKILL.md` Step 1. Derive the constraints by `skills/plan/SKILL.md` Step 4.5 without its question: every one that passes its filter goes in. Draft by `skills/plan/SKILL.md` Step 5. Every acceptance criterion ends with how it will be checked: a command, a file to read, or what a person has to do. Then run `skills/plan/SKILL.md` Step 6 and `skills/plan/SKILL.md` Step 6.5. Ask none of that skill's own questions.
5. **Show the task list and every decision made in this conversation,** the constraints and the calls you made yourself included, then ask in one `AskUserQuestion` call. Always: "Is anything missing before I save this?" with "Save it" and "Something is missing". In the same call, only when it applies:
   - **Commits,** when neither the instructions nor the journal's decisions hold the answer. Say that the answer is kept for later work in this project. A line that tells Quiver to ask before a commit is not an answer to this question, so ask it anyway.
     - "Commit each task as it passes" -- Every finished task becomes a local commit. Nothing is pushed.
     - "Do not commit" -- Every change stays uncommitted in your files, and you decide about commits after the review.
   - **Branch,** when the current branch is not `<target branch>`, `<default branch>`, `main`, `master`, `develop`, or `trunk` and has commits no merged pull request covers: a new branch from `<target branch>`, or continue on this one. The answer goes to `branch:`.
   - **Checks,** when an acceptance criterion costs money, needs a device, or changes something outside the project: which of them may run, each with its cost or effect. One without a yes is recorded as not checked.

   - **Review model,** when the planned work is risky by `skills/review/SKILL.md` Step 1.95 and no answer is recorded: ask that step's question here, whatever model this session runs on, because the review later runs while the user may be away. Record the answer as that step says and in the handoff's `## Decisions`. A call holds at most four questions: when this would be the fifth, ask it in a second call right after.

   On "Something is missing", take the answer in, show what changed, and ask again; an answer given beside it stands and is not asked again. When the commit answer came from the journal, the list above the question shows it. When `<target branch>` is not `<default branch>`, the list also says which branch the work goes into.
6. **Save.** The plan as `skills/plan/SKILL.md` Step 8 Part A says, with `status: active` in its frontmatter; the handoff with `stage: build`; and the journal's current state. Write a new commit answer to the journal's decisions as one that outlives this work, and the answer that holds, whatever its source, to the handoff's `## Decisions`. When the next command names the model and the effort this session runs on and there is room (`# Room Left`), go to Step 4 without asking. Otherwise print the next command (`# Next Command`) and stop.

## Step 4 -- Build

1. **Pick the starting branch.** With a clean working tree, switch without asking and say so in one line: to the branch in `branch:`, created with `git checkout --no-track -b <name> <target branch>` when it does not exist; or, when a merged pull request covers the current branch by the test in Step 2, to `<target branch>`, updated with `git pull --ff-only`. Without `--no-track`, a branch started from `origin/<name>` would track the shared branch. A journal tracked in git does not make the tree unclean here.

   Then, also after a switch away from a merged branch, when `branch:` is `none` and the current branch is `<target branch>`, `<default branch>`, `main`, `master`, `develop`, or `trunk`, and no question below applies or the user has answered it:
   - When it is `<target branch>` and has an upstream, run `git pull --ff-only`, so new work does not start from an old copy.
   - When `<target branch>` is not `<default branch>`, switch to it, update it the same way, and create a branch named after the work with `git checkout --no-track -b <name> <target branch>`. Without this, `/work` would start from the wrong branch, or commit onto `<target branch>` itself because it does not protect that name.

   Ask instead when:
   - the tree is not clean: which files belong to this work, and that the user sets the others aside before the build, because an unrelated edit would later mislead the review and stop the pull request;
   - the pull fails;
   - `branch:` is `none` and the current branch, other than `<target branch>`, holds commits of other unmerged work, or `<target branch>` has commits its upstream does not (`git log --oneline origin/<target branch>..<target branch>`), which the review would not see and the pull request would still carry.
2. **Commits.** Read the answer from the handoff's `## Decisions`, else the instructions, else the journal. A line that tells Quiver to ask before a commit is not an answer. Only when none has it, ask, and keep the answer in the handoff and the journal. Say in the question what happens to the branch: on `<target branch>`, `<default branch>`, `main`, `master`, `develop`, or `trunk` a new one will be created, which waits until the first commit of this work when the repository has no commit yet and the user picks "Do not commit"; on any other, the work goes on there.
   - "Commit each task as it passes" -- Every finished task becomes a local commit. Nothing is pushed.
   - "Do not commit" -- Every change stays uncommitted in your files, and you decide about commits after the review.
   - "Not now" -- Nothing is built; the next /quiver:flow asks again.

   "Not now" is not recorded: print the next command and stop.
3. **Hand off.** Invoke the `work` skill with the path in `plan:` and `--auto`, plus `--no-commit` for "Do not commit".
4. **The moment this build's Phase 5d summary is printed,** set `branch:` to the current branch and add every file the build changed, new and deleted ones included, to `## Changed Files`. Then:
   - **Tasks left blocked, failed, or not run,** a task `/work` lists as accepted after three failed attempts included: name them, keep `stage: build`, set the plan back to `status: active` because `/work` marks it completed without checking, print the next command, and stop.
   - **Otherwise** set `stage: review`.
5. **Review here when there is room** (`# Room Left`): go on with Step 5 in the same turn. Otherwise print the next command and stop.

## Step 5 -- Review

When a merged pull request covers this work, switch nothing and go to Step 7; otherwise a run after "leave both" would send the user back to the merged branch. Otherwise, when the current branch is not the one in `branch:`, offer to switch to it; if the user declines, print the next command and stop. Then resume at the first row that applies. The fix plan is the file in the plans directory whose `review_source:` is the path in `review_report:`.

| State | Go to |
|---|---|
| A merged pull request covers this work | Step 7 |
| An open pull request covers this work | **Check**, then Step 6, item 1 |
| `review_report:` is set, and its fix plan is completed or no confirmed finding is left to fix | **Check** |
| Its fix plan is not completed | **Fix**, at the hand-off |
| `review_report:` is set | **Fix** |
| None of these | **Review** |

**Review.**

1. No `<target branch>` was found: say the work cannot be reviewed because there is no main branch to compare it with, print the next command, and stop.
2. Look for a finished review of this branch in `.claude/reports/` by the `Branch` and `HEAD at review` match in `skills/ship/SKILL.md` Step 1. A second review of the same commit covers an empty change and drops every finding, so record a match in `review_report:` and go to **Fix**. With uncommitted work the commit does not prove the match: ask whether that review covers these changes. On a no, offer to commit them first (through the `commit` skill), because a review of the same commit would find nothing, then go on with item 3. When the user declines, write under `## Known Traps` that these changes were not reviewed, and go to **Check**.
3. Check what the review will read. A journal tracked in git does not count as uncommitted work here.
   - **The recorded answer is to commit:** commit the uncommitted files under `## Changed Files` without a question, by the rules in the `# Commit Message Generation` section of `skills/commit/SKILL.md`. Leave any other changed file alone and name it as not reviewed; it waits for Step 6.
   - **"Do not commit" or no recorded answer, and no commit on the branch:** stage the files under `## Changed Files` by name, and a tracked journal with edits, and say so; the review never sees a new file that is not staged. When `## Changed Files` is empty, show `git status --short` and ask which files belong. When `git diff --name-only` still prints a file, stop and ask, because the review would read only that. Name any new file left unstaged as not reviewed.
   - **"Do not commit" or no recorded answer, with commits on the branch:** ask whether to commit the rest first (through the `commit` skill) or review without it, because the review reads only the commits.
4. Before the report is written, apply the keep-local rule in `skills/local-files/SKILL.md` to `.claude/reports/`. When this conversation also built the work, what it remembers of writing the code is not evidence: drop or lower a finding only for a line of code, a command's output, or a recorded decision you can quote. Invoke `quiver:review` with `--base <target branch> --run-checks --plan <plan path> --output .claude/reports`.
5. The moment its Step 4b summary is printed, record the report's path in `review_report:` and go to **Fix**.

**Fix.** Only findings under `## Findings` with a `Verification: confirmed` line are fixed. With none, go to the last paragraph.

- A fix that contradicts a recorded decision is not made; it goes to the open findings.
- Write the fix plan as the "Stage: fix" section of `skills/ship/SKILL.md` describes, at `<plans directory>/<date>-<phase>-fix-plan.md`, leaving out any command field the phase's plan does not have. The questions and the status changes of that section do not apply here.
- **Hand-off:** invoke the `work` skill with the fix plan's path and `--auto`, plus `--no-commit` unless the recorded answer is to commit. The fix goes on the branch in `branch:`.
- The moment this fix round's Phase 5d summary is printed, continue here, not in Step 4: add the files it changed to `## Changed Files`, and set `branch:` again when the round moved to a new branch.

List what was not fixed and the findings marked `Verification: unverified`, and write both under the handoff's `## Known Traps` so a later session can repeat them. There is no second review. Go to **Check**.

**Check.** Before a pull request, compare the finished work with what it was meant to do.

- **The list:** the plan's Acceptance Criteria, plus one item for the user's own request, read from the handoff's `## Why` and compared with the finished work, not only with the plan. A part the user later dropped (`## Decisions`, `## Out of Scope`) is not missing. With no Acceptance Criteria in the plan, use `## Done When`. An older handoff can have none of these headings: take the request and the expected results from its own text, and when it states none, record the request as `not checked` for that reason and say so.
- **First, an unfinished fix plan from this check:** when the `Fix plan:` line names a file whose status is not `completed`, hand it to `/work` as **Fix round** below does, then check every item. This comes before the comparison below, because a session that stopped before the first edit left the code unchanged. When the work is already merged, hand nothing over: check the items and record what fails.
- **Is there a check already?** `## Closing Check` in the file `plan:` names starts with the tree id it was made on. Take the id again as "Reusing a pass" in `skills/verification/SKILL.md` describes and compare. The journal, the handoff, the plans directory, and `.claude/reports/` do not count as changes. Same code: keep the results and go on to the fix round below. Changed code, no section, or a comparison that fails: check every item again, and keep an acceptance only while the item still fails in the same way.
- **Results,** one line per item:
  - `met` -- the command and its output line, or `file:line`. Never without one, and what the session that built it said is not evidence.
  - `not met` -- what was seen.
  - `not checked` -- the reason; for an item only a person can check, what the person has to do.
  - `accepted` -- what is missing, who accepted it, the date, and the reason given, or that none was given.
- **Commands** follow the "Evidence Rule" of `skills/verification/SKILL.md`; a full pass from this session may be quoted as "Reusing a pass" allows. A command that costs money, needs a device, or changes something outside the project runs only with the yes from planning; without one the item is not checked.
- **A person's word:** when the user says they checked an item and it works, it is `accepted`, marked as confirmed by the user, with their words. A confirmed item is not an open item, and after a code change it goes back to `not checked`.
- **Record** the whole list under `## Closing Check` in the file `plan:` names, replacing an earlier list and keeping its `Fix plan:` line. Read it back, then show the user the result in plain words.

  ```
  ## Closing Check
  Checked: <tree id>
  Fix plan: <path | none>
  - <item> -- met: <command and output line | file:line>
  - <item> -- not met: <what was seen>
  - <item> -- not checked: <reason>
  - <item> -- accepted: <what is missing> (<who>, <date>; <reason | no reason given>)
  ```

- **Fix round, without a question,** when the work is not merged and the `Fix plan:` line names no plan: one plan covers every `not met` item a change to the code can fix, at `<plans directory>/<date>-<phase>-closing-fix-plan.md`, with `status: active`, no `review_source:`, the original plan's Global Constraints, and one task per item. Write its path to the `Fix plan:` line before the hand-off. Invoke the `work` skill as the hand-off in **Fix** does, with `--auto`, and `--no-commit` unless the recorded answer is to commit. The moment its Phase 5d summary is printed, add the changed files to `## Changed Files` and check every item again. Say that no review read this fix.
- **Items that still fail** stay `not met` and are named before the closing question. The closing answer that opens the pull request turns them into `accepted`, with the date and "no reason given" or the reason the user typed.
- **Next:** back to Step 7 when it sent you here; otherwise Step 6, item 1.

## Step 6 -- Pull request

1. **Stray files.** When `git status --short` shows files that belong to no task, ask now: into this pull request (add them to `## Changed Files`), or set aside by the user before going on, because `/create-pr` stops on any uncommitted file. This is the one extra question, and only when such files exist.
2. **Commit what is left.** First bring the handoff and the journal up to date: nothing tracked is written between this commit and the pull request. With uncommitted work on `<target branch>`, `<default branch>`, `main`, `master`, `develop`, or `trunk`, create a branch for it (`git checkout -b <name>`, which carries the changes), say so, and set `branch:`. Stage the files under `## Changed Files` and a tracked journal by name. With the recorded answer to commit, commit them without a question, by the rules in the `# Commit Message Generation` section of `skills/commit/SKILL.md`. Otherwise invoke the `commit` skill, which asks. Continue the moment it prints that it committed; when it prints that the commit was cancelled, print the next command and stop.
3. **Same code?** Compare the tree id with the one under `## Closing Check`, because a commit hook can change files; changed code goes back to **Check**.
4. **Summarize.** Look up, without asking: whether the branch has an open pull request, whether or not it covers this work, the merge method (the project's instructions, else one the repository allows and its recent merges use), and the names of the checks the last merged pull request had. Then print what was built, the results of the check in a few words, every open item (`not met`, `not checked`, and `accepted` without the user confirming it works) and open finding, whether a fix was made that no review read, and whether no review was recorded. With an open pull request, go to item 6.
5. **Open it.** Invoke the `create-pr` skill with `--base <target branch>` and continue on its Step 5 output. Give it the open items in short form as something the user asked to have in the text: what a person still has to check as the reviewer's part, the rest as what the reviewer would miss. No plan task number, finding ID, or path to a private file goes with them. When nothing is open, hand over nothing, and never a count of met items. An open security finding goes into the text only when the user says so, because the pull request may be public. For its Step 4b, use this call:
   - "Create this pull request?"
     - "Create it and merge when the checks pass" -- Pushes the branch, opens the pull request, and merges it by the named method once every check passes. There is no second question before the merge; a failed check stops it.
     - "Create it only" -- Pushes and opens it; the next /quiver:flow asks about the merge.
     - "Edit" -- Change the title or the text first.
     - "Cancel" -- No pull request is opened and nothing more is pushed.
   - "Delete the handoff file once the merge is in the journal?" Name its path, and the path of each folder `/work` kept for this plan and its fix plans, which the same yes deletes. This answer counts only after a merge.

   When the last merged pull request had no checks, or there is none, the first option says that no checks may run and that it merges without them in that case. When the user's instructions want a separate yes for a merge, leave the first option out; the next /quiver:flow asks about the merge; instructions that accept this closing question as that yes do not want a separate one. When the commit step before this one already pushed the branch, the "Cancel" option also says that the branch stays on the remote. "Cancel" prints the next command and stops; "Create it only" does the same after the pull request is open; the first option goes on to item 7.
6. **A pull request is already open.** `/create-pr` would fail, so ask here in one call, with the question about the handoff file. With commits to push: push and merge when the checks pass, push only, or leave it. With nothing to push: merge when the checks pass, or leave it open. The question names the state of the checks, says that the pull request text will not change, lists the open items, and names every commit on the pull request that the local branch does not have, because the review did not read those. The merge option says that it merges without checks when the last merged pull request had no checks, or there is none, and also when `## Known Traps` records that no check appeared. It says that it merges without a named check when `## Known Traps` records that name as never having appeared. Push only when the answer says so. Without a yes to merging, print the next command and stop.
7. **Merge, on a yes.** The commit to match is the local branch tip after the push, or, when the question named commits only the pull request has, the head it named. Wait with `gh pr checks <url> --watch --fail-fast`, in calls of at most 10 minutes each (the shell tool's limit) and 30 minutes in all; a call that runs out of time, or exit code 8, means still running, not failed. When no check is listed yet, look again for a minute; none then: merge only when the option said it would merge without checks. Every check name the last merged pull request had must also be listed here and have passed or been skipped; wait for a missing one within the same 30 minutes, unless the option said it would merge without it. Then `gh pr merge <url> --<method> --match-head-commit <that commit>`, without deleting the branch. A failed check, a check still running after 30 minutes, checks that never appeared (name them), or an error from `gh`: do not merge, show what `gh` printed, print the next command, and stop. When checks never appeared, first write their names, or that none appeared, under the handoff's `## Known Traps`, because the next session starts from the files alone. Go to Step 7 once `gh pr view <url> --json state,mergeCommit` says `MERGED`.

## Step 7 -- Close

1. When the merge was found rather than made in this session, ask first: the pull request was merged; write it to the journal and delete the handoff file, write it and keep the file, or leave both as they are. Name the file's path, and the path of each folder `/work` kept for this plan and its fix plans, which are deleted with the file.
2. **Check the merged code** when the user chose to write the merge and there is no check of the current code: run **Check** before anything else here. It reads the checkout, so first run `git fetch`. When the checkout does not contain the merge commit (`git merge-base --is-ancestor <mergeCommit> HEAD` fails) and no tracked file has changes, run `git switch <name>` and `git pull --ff-only`, where `<name>` is the branch the pull request was merged into, and say which branch the user is on now. When it still does not contain it, run nothing and go on as for a branch that is gone. Merged code is checked, nothing is asked or fixed, and what fails is an open item. When the branch is gone, run nothing: keep an existing list and say it could not be compared with the merged code; only when there is no list, record every item as not checked for that reason.
3. **Leave the merged branch,** also when the user chose to leave both files as they are, and only when the current branch is the merged one. Read the branch the pull request was merged into (`gh pr view <url> --json baseRefName`) and run `git fetch`. Switch only when no tracked file has changes and the local branch of that name does not exist yet or can fast-forward to its upstream (`git merge-base --is-ancestor <name> origin/<name>`). Then run `git switch <name>` and `git pull --ff-only`, and say in one line which branch the user is on now and that the merged branch is still there. When a condition fails or git refuses the switch (another worktree has the branch), stay, say why in one line, and go on. When only the pull fails, say that the branch is not up to date, and leave a journal that git tracks unwritten, naming the lines it still needs, and then keep the handoff file with its `stage:` as it is, whatever was answered, so the next run writes them. Never stash, reset, force, or delete a branch.
4. In the journal, unless this pull request is already there: one line with the date, the pull request, the merge commit; the decisions that outlive this phase; and a current state that holds open work only. Then write the open items and open findings into the journal with their evidence and the pull request, apart from the current state and its next item, each one unless it is already listed for this pull request: "unless this pull request is already there" covers only the merge line. In an existing journal without a fitting section they go under this work's own line. When the user chose to leave both files as they are, write nothing. Read it back.
5. On a yes to deleting, delete that one handoff file and the folders `/work` kept for this plan and its fix plans, each folder only when the first line of its `progress.md` names that plan; list what was deleted and the handoff directory. When the merge is in the journal and the file stays, set `stage: done` in it, or the next `/quiver:flow` would run it again.
6. Say first that this piece of work is finished, by name and pull request; then, after an empty line, name what comes next as a new piece of work. Say that the journal edit is not committed when git tracks the journal. When another handoff file is still open (not `stage: done`), say that the printed command goes on with that one, and print the command. Otherwise, when the journal names a next item, say by its name that the printed command starts that new piece of work, and print the command; otherwise say nothing is left.

---

# Room Left

There is room when at least 150,000 tokens are left before Claude Code compacts this session. Read the context in use and the model's window as item 1 of the "Stage: split" section of `skills/ship/SKILL.md` describes, with this session's id from `# Next Command`; its percentage and task limits do not apply. Compaction runs about 33,000 tokens below the auto-compact window: 400,000 on a model with a 1M window, 200,000 on any other, or the size the user set (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, or `autoCompactWindow` in their settings, for the model or for all). Unknown counts as no room. Say in one line which way it went, without the names of these numbers.
<!-- shortcut: 150,000 sits above the largest review session measured on one machine (140,000, 2026-12-28); measure again when a review compacts. The 33,000 and the two window sizes: Claude Code docs read 2026-12-29. -->

---

# Next Command

Print it as the last line of every session that leaves work open:

```
claude --name "<work>: <part>" --model <model> --effort <level> "/quiver:flow"
```

`<work>` is this piece of work in the plain words of "Name the work", `<part>` one of `plan`, `build and review`, `review`, `pull request`; neither holds a double quote, a backtick, or `$`.

| The next session | Model | Effort |
|---|---|---|
| Researches and plans | `opus` | `medium`; `high` when the topic is unfamiliar or wide |
| Builds from the plan, then reviews when there is room | `sonnet` | `high` |
| Builds, with a decision still open or a task that starts with a measurement | `opus` | `medium`; `high` when the change is risky or touches security |
| Reviews and fixes | `sonnet` | `medium`; `high` when the change is risky or touches security |
| Only commits, opens or merges the pull request, or updates the journal | `sonnet` | `low` |

Use `xhigh` only for work that failed in a session already at `high`, and give the reason in one line above the command. Work that waits for an answer or a missing file did not fail. This session runs at `${CLAUDE_EFFORT}`. Never print `max`. Write the model to the handoff's `model:`.

This session's id is `${CLAUDE_SESSION_ID}`. When that reads as a variable name instead of an id, this is not Claude Code: print `/quiver:flow` alone.

---

# State Files

Before the first write into `.claude/flow/`, apply the keep-local rule in `skills/local-files/SKILL.md`; the same for `.claude/plans/` and `.claude/reports/`. Files are in English unless the instructions say otherwise.

## Handoff file

`<handoff directory>/<phase>.md`, one per piece of work, never written over another one: when the name is taken, add `-2`. `<phase>` is a short lowercase name with hyphens. `stage:` is `build`, `review`, or `done`. A field with no value reads `none`; `branch:` stays `none` until the build, unless the user decided which branch to use. Technical detail stays in the plan.

```
---
phase: <phase>
stage: build
plan: <path>
branch: none
review_report: none
model: <sonnet | opus>
---

## Goal
<what this delivers, one or two sentences>

## Why
<the reason, with the user's own request>

## Facts Checked
- <fact> (<source>, <date>, <commit>)

## Known Traps
- <what the next session would get wrong>

## Decisions
- <decision> -- <reason> (<user|agent>, <date>)

## Done When
- <the Acceptance Criteria in the plan; only when `plan:` names this file itself, the list goes here, each item with how it is checked>

## Out of Scope
- <what this does not build>

## Changed Files
- <path>
```

## Journal

An existing journal keeps its own layout and language: write into its matching sections, and shorten only what this skill wrote. A new one is:

```
# Journal: <project>

## Now
<open work only: what is in progress and the next item>

## Phases
- <phase> -- <planned | in progress>
- <phase> -- merged <date>, <pull request>, <merge commit>
## Left Open
- <item> -- <result and evidence> (<pull request>, <date>)

## Decisions
- <decision that outlives its phase> -- <reason> (<date>)
```
