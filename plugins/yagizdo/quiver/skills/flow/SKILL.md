---
name: flow
description: "Carry a piece of work across sessions with one command. Each /quiver:flow finds the open handoff file and the project's journal, does the next part -- research and a plan, the build through /work, or the review, pull request, and merge -- writes down what the next session needs, and prints the command that starts it. Commit, push, pull request, merge, and deleting the handoff file are each asked first."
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
- **Leave the files true.** Before a session ends or changes what it is doing, every decision made in it is under the handoff's `## Decisions`, and the journal's current state says where the work stands now.
- **Plain words.** No question, option, or status line names a stage, a field, or a term from this file. Speak the user's language. Every question goes through `AskUserQuestion`, recommended option first, with one line per option saying what happens when it is picked. A question an invoked skill asks keeps that skill's own options, order, and wording: never recommend a push there.
- **Read back** every file you write.

If a gather-context block returned `NO_GIT`, print `> No git repository here. /quiver:flow needs one, because it works with branches and pull requests.` and stop.

`<default branch>` is the name the `origin/HEAD` block above printed, without `origin/`; when that block printed `NO_DEFAULT_BRANCH`, it is the first of `main`, `master`, `develop`, and `trunk` that `git rev-parse --verify` resolves. When no local branch has that name, commands take `origin/<name>` in its place, except a switch to it.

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
| A plan: it lists tasks to build | Confirm that the files its tasks modify exist, and ask when one does not. Ask the question in Step 3, item 5, about the decisions the plan records, then set `status: active` in its frontmatter, adding frontmatter when it has none. Write the handoff and the journal, print the next command, and stop. |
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

Then print one line saying what this session will do, and go by `stage:` -- `build` is Step 4, `review` is Step 5.

## Step 3 -- Research and plan

1. **Split a large request.** When it needs more than one pull request, propose a list of phases, get one approval, and save the list to the journal. Research only the first; each later phase is researched when its turn comes.
2. **Look things up, in one response.** Unless the project has no source yet, or this session has already read every file the work changes, dispatch the code-navigator block in `skills/plan/SKILL.md` Step 3 with the two flags `skills/plan/SKILL.md` Step 2.5 resolves; dispatch it anyway when text or a name that other files may refer to is moved, renamed, or removed and those references are not yet found. For technical facts the work depends on and nothing states, follow the "Stage: research" section of `skills/ship/SKILL.md`, with this request in place of its phase; write nothing under `.claude/ship/`.
3. **Ask the real decisions:** what changes the result, touches something public or destructive, or is a choice the user can weigh. At most four per call. Make the other calls yourself and record them.
4. **Write the plan.** Size it by the table in `skills/plan/SKILL.md` Step 1. Derive the constraints by `skills/plan/SKILL.md` Step 4.5 without its question: every one that passes its filter goes in. Draft by `skills/plan/SKILL.md` Step 5. Every acceptance criterion ends with how it will be checked: a command, a file to read, or what a person has to do. Then run `skills/plan/SKILL.md` Step 6 and `skills/plan/SKILL.md` Step 6.5. Ask none of that skill's own questions.
5. **Show the task list and every decision made in this conversation,** the constraints and the calls you made yourself included, and ask one question: "Is anything missing before I save this?" with "Save it" and "Something is missing". On the second, take the answer in, show what changed, and ask again.
6. **Save.** The plan as `skills/plan/SKILL.md` Step 8 Part A says, with `status: active` in its frontmatter; the handoff with `stage: build`; and the journal's current state. When the next command names the model this session already runs on, ask whether to build here or in a fresh session; the option to build here says which effort this session is at and that `/effort <level>` changes it. Recommend the fresh session when this conversation read much that the plan does not need, else building here. On "build here", go to Step 4. Otherwise print the next command (`# Next Command`) and stop.

## Step 4 -- Build

1. **Pick the starting branch.** `branch:` names another branch: offer to switch to it, or to create it with `git checkout --no-track -b <name> <default branch>` when it does not exist; without `--no-track`, a branch started from `origin/<name>` would track the shared branch. Otherwise, when a merged pull request covers the current branch by the test in Step 2, offer to switch to `<default branch>` and update it (`git pull --ff-only`) first.
2. **Ask about commits,** unless the handoff's `## Decisions` already holds the answer. Say in the question what happens to the branch: on `<default branch>`, `main`, `master`, `develop`, or `trunk` a new one will be created, which waits until the first commit of this work when the repository has no commit yet and the user picks "Do not commit"; on any other, the next question picks it.
   - "Commit each task as it passes" -- Every finished task becomes a local commit. Nothing is pushed.
   - "Do not commit" -- Every change stays uncommitted in your files, and you decide about commits after the review.
   - "Not now" -- Nothing is built; the next /quiver:flow asks again.

   Record the answer under `## Decisions`, except "Not now", which prints the next command and stops.
3. **Hand off.** Invoke the `work` skill with the path in `plan:`, plus `--no-commit` for "Do not commit".
4. **The moment this build's Phase 5d summary is printed,** set `branch:` to the current branch and add every file the build changed, new and deleted ones included, to `## Changed Files`. Then:
   - **Tasks left blocked, failed, or not run:** name them, keep `stage: build`, set the plan back to `status: active` because `/work` marks it completed without checking, print the next command, and stop.
   - **Otherwise** set `stage: review`.
5. **Stop here.** The review runs in a fresh session, because the conversation that wrote the code is a poor judge of it. Print the next command and stop.

## Step 5 -- Review

When the current branch is not the one in `branch:`, offer to switch to it; if the user declines, print the next command and stop. Then resume at the first row that applies. The fix plan is the file in the plans directory whose `review_source:` is the path in `review_report:`.

| State | Go to |
|---|---|
| A merged pull request covers this work | Step 7 |
| An open pull request covers this work | **Check**, then Step 6, item 4 |
| `review_report:` is set, and its fix plan is completed or no confirmed finding is left to fix | **Check** |
| Its fix plan is not completed | **Fix**, at the hand-off |
| `review_report:` is set | **Fix** |
| None of these | **Review** |

**Review.**

1. This conversation built the work: print the next command and stop.
2. No `<default branch>` was found: say the work cannot be reviewed because there is no main branch to compare it with, print the next command, and stop.
3. Look for a finished review of this branch in `.claude/reports/` by the `Branch` and `HEAD at review` match in `skills/ship/SKILL.md` Step 1. A second review of the same commit covers an empty change and drops every finding, so record a match in `review_report:` and go to **Fix**. With uncommitted work the commit does not prove the match: ask whether that review covers these changes. On a no, offer to commit them first (through the `commit` skill), because a review of the same commit would find nothing, then go on with item 4. When the user declines, write under `## Known Traps` that these changes were not reviewed, and go to **Check**.
4. Check what the review will read. A journal tracked in git does not count as uncommitted work here.
   - **Uncommitted work, no commit on the branch:** stage the files under `## Changed Files` by name, and a tracked journal with edits, and say so; the review never sees a new file that is not staged. When `## Changed Files` is empty, show `git status --short` and ask which files belong. When `git diff --name-only` still prints a file, stop and ask, because the review would read only that. Name any new file left unstaged as not reviewed.
   - **Commits and uncommitted work:** ask whether to commit the rest first (through the `commit` skill) or review without it, because the review reads only the commits.
5. Before the report is written, apply the keep-local rule in `skills/local-files/SKILL.md` to `.claude/reports/`. Invoke `quiver:review` with `--base <default branch> --run-checks --plan <plan path> --output .claude/reports`.
6. The moment its Step 4b summary is printed, record the report's path in `review_report:` and go to **Fix**.

**Fix.** Only findings under `## Findings` with a `Verification: confirmed` line are fixed. With none, go to the last paragraph.

- Ask only when a fix contradicts a recorded decision, and record the answer. A finding the user chooses to leave is no longer one to fix.
- Write the fix plan as the "Stage: fix" section of `skills/ship/SKILL.md` describes, at `<plans directory>/<date>-<phase>-fix-plan.md`, leaving out any command field the phase's plan does not have. The questions, the status changes, and the `--auto` hand-off of that section do not apply here.
- **Hand-off:** invoke the `work` skill with the fix plan's path, plus `--no-commit` when that is the recorded choice. The fix goes on the branch in `branch:`; that answers `/work`'s question about continuing on it, so do not ask.
- The moment this fix round's Phase 5d summary is printed, continue here, not in Step 4: add the files it changed to `## Changed Files`, and set `branch:` again when the round moved to a new branch.

List what was not fixed and the findings marked `Verification: unverified`, and write both under the handoff's `## Known Traps` so a later session can repeat them. There is no second review. Go to **Check**.

**Check.** Before a pull request, compare the finished work with what it was meant to do.

- **The list:** the plan's Acceptance Criteria, plus one item for the user's own request, read from the handoff's `## Why` and compared with the finished work, not only with the plan. A part the user later dropped (`## Decisions`, `## Out of Scope`) is not missing. With no Acceptance Criteria in the plan, use `## Done When`. An older handoff can have none of these headings: take the request and the expected results from its own text, and when it states none, record the request as `not checked` for that reason and say so.
- **First, an unfinished fix plan from this check:** when the `Fix plan:` line names a file whose status is not `completed`, hand it to `/work` as **Fix round** below does, then check every item. This comes before the comparison below, because a session that stopped before the first edit left the code unchanged. When the work is already merged, hand nothing over: check the items and record what fails.
- **Is there a check already?** `## Closing Check` in the file `plan:` names starts with the tree id it was made on. Take the id again as "Reusing a pass" in `skills/verification/SKILL.md` describes and compare. The journal, the handoff, the plans directory, and `.claude/reports/` do not count as changes. Same code: keep the results and go on to the questions below. Changed code, no section, or a comparison that fails: check every item again, and keep an acceptance only while the item still fails in the same way.
- **Results,** one line per item:
  - `met` -- the command and its output line, or `file:line`. Never without one, and what the session that built it said is not evidence.
  - `not met` -- what was seen.
  - `not checked` -- the reason; for an item only a person can check, what the person has to do.
  - `accepted` -- what is missing, who accepted it, the date, and the reason given, or that none was given.
- **Commands** follow the "Evidence Rule" of `skills/verification/SKILL.md`; a full pass from this session may be quoted as "Reusing a pass" allows. A command that costs money, needs a device, or changes something outside the project runs only after a yes; on a no the item is not checked.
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

- **For each `not met` item, ask,** at most four per call:
  - "Fix it now" -- One fix round here, which no review reads afterwards.
  - "Accept it as it is" -- The pull request and the journal will name it, with your reason.
  - "Stop here" -- Nothing is pushed, and the next /quiver:flow asks again.

  "Fix it now" is not offered when the `Fix plan:` line already names a plan, or when the work is merged. Write each acceptance to the list as soon as it is given. One "Stop here" stops the run and prints the next command; an item answered "Fix it now" in the same call gets no fix plan and is asked again next time.
- **Fix round:** one plan for all items picked, at `<plans directory>/<date>-<phase>-closing-fix-plan.md`, with `status: active`, no `review_source:`, the original plan's Global Constraints, and one task per item. Write its path to the `Fix plan:` line before the hand-off. Invoke the `work` skill as the hand-off in **Fix** does, with `--no-commit` when that is the recorded choice. The moment its Phase 5d summary is printed, add the changed files to `## Changed Files` and check every item again. Say that no review read this fix.
- **Next:** back to Step 7 when it sent you here; Step 6, item 4 when an open pull request still covers this work; else Step 6, item 1.

## Step 6 -- Pull request

1. **Commit what is left.** With uncommitted work on `<default branch>`, `main`, `master`, `develop`, or `trunk`, first create a branch for it (`git checkout -b <name>`, which carries the changes), say so, and set `branch:`. Then stage the files under `## Changed Files` and a tracked journal by name. Any other change makes `/create-pr` stop, so name it and ask whether it belongs in the commit or the user will set it aside. Invoke the `commit` skill, which asks. Continue the moment it prints that it committed; when it prints that the commit was cancelled, print the next command and stop.
2. **Ask before pushing,** unless the user just picked "Commit & Push": `/create-pr` pushes before its own question. First compare the tree id with the one under `## Closing Check`, because a commit hook can change files; changed code goes back to **Check**. The question names the open items the pull request text will carry: the `not met` and `not checked` items, the `accepted` items the user did not confirm as working, and the findings left open. When a pull request is already open, the question lists them and says its text will not change. When the commit already pushed, print them instead.
3. **Open it.** Invoke the `create-pr` skill and continue on its Step 5 output. When the branch already has an open pull request, that skill would fail: push after the yes and go on. Give `/create-pr` the open items in short form as something the user asked to have in the text: what a person still has to check as the reviewer's part, the rest as what the reviewer would miss. No plan task number, finding ID, or path to a private file goes with them. When nothing is open, hand over nothing, and never a count of met items. An open security finding goes into the text only when the user says so, because the pull request may be public.
4. **Show the checks** (`gh pr checks <url>`), and say which are failing or still running, what the review left open, whether no review was recorded, and which commits on the pull request are not on the local branch, because the review did not read them. Name the open items too, and say when the pull request text does not mention them. Then ask two questions in one call:
   - Merge it now? Name the method: the project's instructions, else one the repository allows and its recent merges use. The other option leaves it open; the next /quiver:flow asks again.
   - Delete the handoff file, by its path, once the merge is written to the journal? This answer counts only after a merge.
5. **On a no to merging,** print the next command and stop. On a yes, merge without deleting the branch. Go to Step 7 once `gh pr view <url> --json state,mergeCommit` says `MERGED`; until then, or on an error, show what `gh` printed, print the next command, and stop.

## Step 7 -- Close

1. When the merge was found rather than made in this session, ask first: the pull request was merged; write it to the journal and delete the handoff file, write it and keep the file, or leave both as they are.
2. In the journal, unless this pull request is already there: one line with the date, the pull request, the merge commit; the decisions that outlive this phase; and a current state that holds open work only. When the user chose to write the merge and there is no check of the current code, run **Check** first without "Fix it now", and with "Leave it open" in place of "Stop here". When the branch is gone, run nothing: keep an existing list and say it could not be compared with the merged code; only when there is no list, record every item as not checked for that reason. Then write the open items and open findings into the journal with their evidence and the pull request, apart from the current state and its next item, each one unless it is already listed for this pull request: "unless this pull request is already there" covers only the merge line. In an existing journal without a fitting section they go under this work's own line. When the user chose to leave both files as they are, check and write nothing. Read it back.
3. On a yes to deleting, delete that one handoff file and list its directory. When the merge is in the journal and the file stays, set `stage: done` in it, or the next `/quiver:flow` would run it again.
4. Say that this piece of work is finished. Say that the journal edit is not committed when git tracks the journal. When another handoff file is still open (not `stage: done`), say that the printed command goes on with that one, and print the command. Otherwise, when the journal names a next item, say by its name that the printed command starts that new piece of work, and print the command; otherwise say nothing is left.

---

# Next Command

Print it as the last line of every session that leaves work open:

```
claude --model <model> --effort <level> "/quiver:flow"
```

| The next session | Model | Effort |
|---|---|---|
| Researches and plans | `opus` | `medium`; `high` when the topic is unfamiliar or wide |
| Builds from the plan | `sonnet` | `high` |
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
