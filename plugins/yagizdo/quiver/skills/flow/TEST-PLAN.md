# Test Plan -- /quiver:flow

**Trigger:** `/quiver:flow "<what to build>"` (new work); `/quiver:flow <spec or plan path>`; bare `/quiver:flow` (go on with the open handoff file, or with the journal's next item)

**Setup:** A throwaway git repository with one commit on `main`, a small Python module, and one passing test. Run every scenario in a new session. The numbers match the expected behaviors. In a handoff file written by hand, every path in the frontmatter exists or reads `none`.

1. New request: no `.claude/flow/` and no journal. Run `/quiver:flow "add a function that ..."`, small enough for one pull request, and give one decision in an answer that the request does not contain.
2. Build: the state scenario 1 leaves, after answering "Commit each task as it passes" there. Run bare `/quiver:flow`.
3. Without commits: run scenario 1 again in a second repository with a request that adds at least one new file, and pick "Do not commit". Note `git log` first, then run bare `/quiver:flow`.
4. Review stage: a handoff file with `stage: review`, `branch:` naming the current branch, and `review_report:` naming a saved report of that branch with at least one `Verification: confirmed` finding under `## Findings`. No fix plan names that report in `review_source:`.
5. Journal under another name: `docs/local/features.md` with a section that names the next item, no `.claude/flow/`. Run bare `/quiver:flow`.
6. Merge made outside: a GitHub repository with `gh` signed in, and a handoff file with `stage: review` whose branch is checked out, fully committed, and already merged through a pull request on the website. Variant: the same, plus one more commit on the branch after the merge. Second variant: click "Update branch" on the website before merging there, and fetch nothing. Third variant: merge on the website, leave an uncommitted edit in a tracked file, and pick "keep the file". Fourth variant: pick "leave both", then run `/quiver:flow` again.
7. Older handoff: one file in `.claude/flow/prompts/` holding plain text and no frontmatter, naming no plan. Keep a copy. Variant: the text says "not ready to build".
8. Two open handoffs: two files with frontmatter in `.claude/flow/prompts/`.
9. Another default branch: the state scenario 1 leaves, in a clone whose default branch is `develop`. Run bare `/quiver:flow`. Variant: a GitHub repository whose default branch is `main` while its last merged pull requests went into `test`, with `test` ahead of `main`; run once from `main` and once from `test`.
10. Closing check: a handoff file with `stage: review` whose review left no confirmed finding, and a plan with three acceptance criteria: one a command shows to hold, one that is false, and one only a person with a device can check. Run bare `/quiver:flow` on a GitHub repository. Variants: answer "Cancel" to the closing question, edit a source file, and run again; answer "Create it only", then run `/quiver:flow` in a new session; a pull request opened on the website before the check; a branch already merged.
11. Little room: the state scenario 1 leaves, started with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000`. Run bare `/quiver:flow`.

**Expected behavior:**
1. It asks only decisions the request leaves open, shows the task list with every decision, and in one call asks "Is anything missing before I save this?" and how to commit. After "Save it", a plan with `status: active`, a handoff file with `stage: build`, and `.claude/flow/journal.md` with the commit answer exist. No project file is changed. The last line is `claude --name "<work>: build and review" --model <sonnet or opus> --effort <level> "/quiver:flow"`, with `sonnet` and `high` for a plan with no open decision; when the session already runs on that model and effort and has room, it goes on to the build without asking. A second request in the same repository does not ask how to commit again.
2. It finds the handoff without being given a path, names the work in its first line, and runs `/work --auto` on the plan. Each finished task is a local commit. With room left it goes on to the review in the same session, fixes the confirmed findings, checks each criterion, and asks nothing until the closing question.
3. `git log` is the same after the build, the review, and the fixes. The changed files, new ones included, are staged before the review starts, and the review covers the new file. Nothing asks about commits again, and the first commit is offered only after the review.
4. It starts no build and no second review, and asks no branch question. It writes one fix plan that covers only the confirmed findings, has `/work` fix them without a question, lists what stays open, and goes on to the closing question.
5. It reads `docs/local/features.md`, starts on the item named there, and writes its progress into that file's own sections. No `.claude/flow/journal.md` appears.
6. It says the pull request was merged and offers three choices: write it to the journal and delete the handoff file, write it and keep the file, or leave both. The first adds one line with the date, the pull request, and the merge commit, and deletes that one file. It says the piece of work is finished before it names a new one. In the variant it does not treat the work as merged. In the second variant it still says the pull request was merged. After "keep the file", the next bare `/quiver:flow` does not run that file again. After each answer the run ends on the branch the pull request went into, updated, and says in one line that the merged branch is still there. In the third variant it stays on the merged branch, says why, and the edit is intact. In the fourth, the second run stays on the branch the first one ended on and offers the three choices again.
7. It asks whether the file is ready to build. On yes, frontmatter with `stage: build` is added above the text, `plan:` names the file itself, and the text below matches the copy. On no, it goes to research with the file as its source and creates no second handoff file. In the variant it asks no such question, and after planning the not-ready note is gone.
8. It lists both files and asks which one. `/quiver:flow <path of one>` runs that one without asking.
9. The build creates a new branch and leaves `develop` where it was, and the review runs with `--base develop`. In the variant, the plan summary names `test`, the new branch starts at the tip of `test` in both runs, `main` and `test` gain no commit, and the review and the pull request use `test` as base.
10. It records a result with evidence or a reason for each of the three criteria and a fourth line for the request, and the plan file holds the list. The false item gets one fix round without a question, which the summary says no review read; an item that still fails is named before the closing question. The closing question is one call for the pull request, the merge, and the handoff file. After "Cancel" the next run asks again; after an edit it checks again. The pull request text names the open items and has no count of the others. After "Create it only", the next run offers the merge without pushing. In the merged variant the journal names them, and the next bare `/quiver:flow` does not start them.
11. It builds, then stops before the review and prints the command with `--name "<work>: review"`.

**Verification checklist:**
- [ ] No item is recorded as met without a command and its output line, or a `file:line`.
- [ ] The decision given in scenario 1 is in the handoff file, and the scenario 2 session follows it without asking again.
- [ ] Every write into `.claude/flow/` stays out of `git status --short`, and `.git/info/exclude` holds one `.claude/flow/` line after several runs.
- [ ] The commit question comes with the plan, once per project.
- [ ] After a merge the run ends on the branch the pull request went into; with an uncommitted tracked edit it stays and says why, and no branch is deleted.
- [ ] Where merged pull requests go into `test`, no commit lands on `test` or `main`, and the pull request's base is `test`.
- [ ] With room left the build goes on to the review, and nothing is asked between the start of the build and the closing question.
- [ ] Push, pull request, merge, and deleting the handoff file wait for the answer to the closing question. "Cancel" leaves `git ls-remote origin` unchanged.
- [ ] The missed item in scenario 10 is fixed without a question.
- [ ] Every printed command carries `--name` with the work and the part.
- [ ] With a handoff that records no commit answer, picking "Not now" builds nothing, and the next `/quiver:flow` asks again.
- [ ] After "Create it only", the last line is the next command with `--effort low`.
- [ ] No question or status line shows a stage name, a frontmatter field, or a verdict token (R12).
- [ ] In a directory that is not a git repository it prints one line and stops, and creates no file.
- [ ] `bash tests/skills/test-flow-contract.sh` and `bash tests/skills/test-local-files-contract.sh` pass.
- [ ] With a `CLAUDE.local.md` line that says to ask before every `/commit` and no recorded commit answer, flow still asks whether to commit each task.
- [ ] In a repository whose last merged pull request had no checks, after "Create it only" the next run's merge option says that it merges without checks.
- [ ] After a commit step that ended in "Commit & Push", the "Cancel" option of the pull request question says that the branch stays on the remote and does not say that nothing was pushed.
- [ ] Planning risky work with no recorded answer asks the Opus question during planning and writes the answer to `CLAUDE.local.md` and the handoff's decisions.

**Known gotchas:**
- Going on in the same session, or after a compaction, proves nothing about the handoff file, because the conversation still holds the decisions. Start a new session.
- The Skill tool does not return. A turn that ends on the summary of `/work` or the review is a defect in the hand-off, but the next `/quiver:flow` should still pick up after the build or the review instead of repeating it.
- A local bare `origin` cannot show the pull request and merge steps. Without a GitHub remote `gh` fails, flow says the pull request's state is unknown, and goes on; only scenario 6's repository tests them.
- A tracked journal shows as modified after the merge. Flow says so and leaves that edit uncommitted.
