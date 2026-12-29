# Test Plan -- /quiver:flow

**Trigger:** `/quiver:flow "<what to build>"` (new work); `/quiver:flow <spec or plan path>`; bare `/quiver:flow` (go on with the open handoff file, or with the journal's next item)

**Setup:** A throwaway git repository with one commit on `main`, a small Python module, and one passing test. Run every scenario in a new session. The numbers match the expected behaviors. In a handoff file written by hand, every path in the frontmatter exists or reads `none`.

1. New request: no `.claude/flow/` and no journal. Run `/quiver:flow "add a function that ..."`, small enough for one pull request, and give one decision in an answer that the request does not contain.
2. Build: the state scenario 1 leaves. Run bare `/quiver:flow` and pick "Commit each task as it passes".
3. Without commits: a second copy of the state scenario 1 leaves, with a plan that adds at least one new file. Note `git log` first, run bare `/quiver:flow`, and pick "Do not commit". After the build stops, run bare `/quiver:flow` in another new session.
4. Review stage: a handoff file with `stage: review`, `branch:` naming the current branch, and `review_report:` naming a saved report of that branch with at least one `Verification: confirmed` finding under `## Findings`. No fix plan names that report in `review_source:`.
5. Journal under another name: `docs/local/features.md` with a section that names the next item, no `.claude/flow/`. Run bare `/quiver:flow`.
6. Merge made outside: a GitHub repository with `gh` signed in, and a handoff file with `stage: review` whose branch is checked out, fully committed, and already merged through a pull request on the website. Variant: the same, plus one more commit on the branch after the merge. Second variant: click "Update branch" on the website before merging there, and fetch nothing.
7. Older handoff: one file in `.claude/flow/prompts/` holding plain text and no frontmatter, naming no plan. Keep a copy. Variant: the text says "not ready to build".
8. Two open handoffs: two files with frontmatter in `.claude/flow/prompts/`.
9. Another default branch: the state scenario 1 leaves, in a clone whose default branch is `develop`. Run bare `/quiver:flow` and pick "Commit each task as it passes". After the build stops, run bare `/quiver:flow` in another new session.
10. Closing check: a handoff file with `stage: review` whose review left no confirmed finding, and a plan with three acceptance criteria: one a command shows to hold, one that is false, and one only a person with a device can check. Run bare `/quiver:flow`. Variants: pick each of the three answers to the question it asks; edit a source file after "Stop here" and run again; a pull request opened on the website before the check; a branch already merged.

**Expected behavior:**
1. It asks only decisions the request leaves open, shows the task list with every decision, and asks "Is anything missing before I save this?". After "Save it", a plan with `status: active`, a handoff file with `stage: build`, and `.claude/flow/journal.md` exist. No project file is changed. The last line is `claude --model <sonnet or opus> --effort <level> "/quiver:flow"`, with `sonnet` and `high` for a plan with no open decision; when the session already runs on that model, it first asks whether to build here or in a fresh session.
2. It finds the handoff without being given a path, asks how to commit before anything is built, and runs `/work` on the plan. Each finished task is a local commit. `/work` asks no closing question about a review or a pull request; the handoff then reads `stage: review`, names the branch, and lists every changed file. No review runs; the last line is the next command, with `--effort medium`.
3. `git log` is the same after the build, the review, and the fixes. The changed files, new ones included, are staged before the review starts, and the review covers the new file. A second session does not repeat the question about how to commit and does not build again. The first commit is offered only after the review.
4. It starts no build and no second review, and asks no branch question. It writes one fix plan that covers only the confirmed findings, has `/work` fix them, lists what stays open, and goes on to the commit and pull request questions.
5. It reads `docs/local/features.md`, starts on the item named there, and writes its progress into that file's own sections. No `.claude/flow/journal.md` appears.
6. It says the pull request was merged and offers three choices: write it to the journal and delete the handoff file, write it and keep the file, or leave both. The first adds one line with the date, the pull request, and the merge commit, and deletes that one file. It says the piece of work is finished before it names a new one. In the variant it does not treat the work as merged. In the second variant it still says the pull request was merged. After "keep the file", the next bare `/quiver:flow` does not run that file again.
7. It asks whether the file is ready to build. On yes, frontmatter with `stage: build` is added above the text, `plan:` names the file itself, and the text below matches the copy. On no, it goes to research with the file as its source and creates no second handoff file. In the variant it asks no such question, and after planning the not-ready note is gone.
8. It lists both files and asks which one. `/quiver:flow <path of one>` runs that one without asking.
9. The build creates a new branch and leaves `develop` where it was, and the review in the second session runs with `--base develop`.
10. It records a result with evidence or a reason for each of the three criteria and a fourth line for the request, and the plan file holds the list. Only the false item is asked about. After "Stop here" with no edit, the next run asks again without checking again; after an edit it checks again. "Fix it now" is offered once. The pull request text names the two open items and has no count of the others. In the merged variant the journal names them, and the next bare `/quiver:flow` does not start them.

**Verification checklist:**
- [ ] No item is recorded as met without a command and its output line, or a `file:line`.
- [ ] The decision given in scenario 1 is in the handoff file, and the scenario 2 session follows it without asking again.
- [ ] Every write into `.claude/flow/` stays out of `git status --short`, and `.git/info/exclude` holds one `.claude/flow/` line after several runs.
- [ ] Commit, push, pull request, merge, and deleting the handoff file each wait for a yes. Answering no to the push leaves `git ls-remote origin` unchanged.
- [ ] Picking "Not now" at the commit question builds nothing, and the next `/quiver:flow` asks again.
- [ ] After a no to merging, the last line is the next command with `--effort low`.
- [ ] No question or status line shows a stage name, a frontmatter field, or a verdict token (R12).
- [ ] In a directory that is not a git repository it prints one line and stops, and creates no file.
- [ ] `bash tests/skills/test-flow-contract.sh` and `bash tests/skills/test-local-files-contract.sh` pass.

**Known gotchas:**
- Going on in the same session, or after a compaction, proves nothing about the handoff file, because the conversation still holds the decisions. Start a new session.
- The Skill tool does not return. A turn that ends on the summary of `/work` or the review is a defect in the hand-off, but the next `/quiver:flow` should still pick up after the build or the review instead of repeating it.
- Stopping after the build is normal: the review always runs in a new session.
- A local bare `origin` cannot show the pull request and merge steps. Without a GitHub remote `gh` fails, flow says the pull request's state is unknown, and goes on; only scenario 6's repository tests them.
- A tracked journal shows as modified after the merge. Flow says so and leaves that edit uncommitted.
