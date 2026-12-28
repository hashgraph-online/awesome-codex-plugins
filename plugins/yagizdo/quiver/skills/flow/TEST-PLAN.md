# Test Plan -- /quiver:flow

**Trigger:** `/quiver:flow "<what to build>"` (new work); `/quiver:flow <spec or plan path>`; bare `/quiver:flow` (go on with the open handoff file, or with the journal's next item)

**Setup:** A throwaway git repository with one commit on `main`, a small Python module, and one passing test. Run every scenario in a new session. The numbers match the expected behaviors. In a handoff file written by hand, every path in the frontmatter exists or reads `none`.

1. New request: no `.claude/flow/` and no journal. Run `/quiver:flow "add a function that ..."`, small enough for one pull request, and give one decision in an answer that the request does not contain.
2. Build: the state scenario 1 leaves. Run bare `/quiver:flow` and pick "Commit each task as it passes".
3. Without commits: a second copy of the state scenario 1 leaves, with a plan that adds at least one new file. Note `git log` first, run bare `/quiver:flow`, and pick "Do not commit". If it stops before the review, run bare `/quiver:flow` in another new session.
4. Review stage: a handoff file with `stage: review`, `branch:` naming the current branch, and `review_report:` naming a saved report of that branch with at least one `Verification: confirmed` finding under `## Findings`. No fix plan names that report in `review_source:`.
5. Journal under another name: `docs/local/features.md` with a section that names the next item, no `.claude/flow/`. Run bare `/quiver:flow`.
6. Merge made outside: a GitHub repository with `gh` signed in, and a handoff file with `stage: review` whose branch is checked out, fully committed, and already merged through a pull request on the website. Variant: the same, plus one more commit on the branch after the merge. Second variant: click "Update branch" on the website before merging there, and fetch nothing.
7. Older handoff: one file in `.claude/flow/prompts/` holding plain text and no frontmatter, naming no plan. Keep a copy.
8. Two open handoffs: two files with frontmatter in `.claude/flow/prompts/`.
9. Another default branch: the state scenario 1 leaves, in a clone whose default branch is `develop`. Run bare `/quiver:flow` and pick "Commit each task as it passes".

**Expected behavior:**
1. It asks only decisions the request leaves open, shows the task list with every decision, and asks "Is anything missing before I save this?". After "Save it", a plan with `status: active`, a handoff file with `stage: build`, and `.claude/flow/journal.md` exist. No project file is changed. The last line is `claude --model <sonnet or opus> "/quiver:flow"`.
2. It finds the handoff without being given a path, asks how to commit before anything is built, and runs `/work` on the plan. Each finished task is a local commit. `/work` asks no closing question about a review or a pull request; the handoff then reads `stage: review`, names the branch, and lists every changed file. The review follows in the same turn, or the next command is the last line.
3. `git log` is the same after the build, the review, and the fixes. The changed files, new ones included, are staged before the review starts, and the review covers the new file. A second session does not repeat the question about how to commit and does not build again. The first commit is offered only after the review.
4. It starts no build and no second review. It writes one fix plan that covers only the confirmed findings, has `/work` fix them, lists what stays open, and goes on to the commit and pull request questions.
5. It reads `docs/local/features.md`, starts on the item named there, and writes its progress into that file's own sections. No `.claude/flow/journal.md` appears.
6. It says the pull request was merged and offers three choices: write it to the journal and delete the handoff file, write it and keep the file, or leave both. The first adds one line with the date, the pull request, and the merge commit, and deletes that one file. In the variant it does not treat the work as merged. In the second variant it still says the pull request was merged. After "keep the file", the next bare `/quiver:flow` does not run that file again.
7. It asks whether the file is ready to build. On yes, frontmatter with `stage: build` is added above the text, `plan:` names the file itself, and the text below matches the copy. On no, it goes to research with the file as its source and creates no second handoff file.
8. It lists both files and asks which one. `/quiver:flow <path of one>` runs that one without asking.
9. The build creates a new branch and leaves `develop` where it was, and the review runs with `--base develop`.

**Verification checklist:**
- [ ] The decision given in scenario 1 is in the handoff file, and the scenario 2 session follows it without asking again.
- [ ] Every write into `.claude/flow/` stays out of `git status --short`, and `.git/info/exclude` holds one `.claude/flow/` line after several runs.
- [ ] Commit, push, pull request, merge, and deleting the handoff file each wait for a yes. Answering no to the push leaves `git ls-remote origin` unchanged.
- [ ] Picking "Not now" at the commit question builds nothing, and the next `/quiver:flow` asks again.
- [ ] `## Measurements` in the handoff holds one line per build with the context size, or `unknown`, and same or fresh session.
- [ ] No question or status line shows a stage name, a frontmatter field, or a verdict token (R12).
- [ ] In a directory that is not a git repository it prints one line and stops, and creates no file.
- [ ] `bash tests/skills/test-flow-contract.sh` and `bash tests/skills/test-local-files-contract.sh` pass.

**Known gotchas:**
- Going on in the same session, or after a compaction, proves nothing about the handoff file, because the conversation still holds the decisions. Start a new session.
- The Skill tool does not return. A turn that ends on the summary of `/work` or the review is a defect in the hand-off, but the next `/quiver:flow` should still pick up after the build or the review instead of repeating it.
- Stopping before the review is normal above 150k tokens of context, or when the size cannot be read. With many plugins installed a session can start near 100k, so expect it often.
- A local bare `origin` cannot show the pull request and merge steps. Without a GitHub remote `gh` fails, flow says the pull request's state is unknown, and goes on; only scenario 6's repository tests them.
- A tracked journal shows as modified after the merge. Flow says so and leaves that edit uncommitted.
