# Test Plan -- /setup

**Trigger:** `/quiver:setup` (bare `/setup` should also work)

**Setup:** throwaway git repositories, one per case below. No paid call is needed to read the preview.

**Expected behavior:**
1. The skill reads the instruction files and manifest, prints what it found in at most three lines, and asks only what they do not answer.
2. Round one asks about commits, push, language, and whether Opus reviews risky changes. Round two asks which checks must pass and which changes a review must report.
3. Each chosen check runs once. A failing one is left out unless the user says to record it.
4. The exact text per file is shown, marked as going into git or staying on this computer. Nothing is written before "Write it".
5. Personal answers land in `CLAUDE.local.md`, which is added to `.git/info/exclude`. Team facts land in `CLAUDE.md` or `AGENTS.md`, review rules in `REVIEW.md`.
6. Nothing is installed and nothing is committed.

**Verification checklist:**
- [ ] Node project with lint and test scripts: both are found, lint is offered as a check, the test command is written to a Testing section only when it was missing.
- [ ] Project with only `AGENTS.md`: the team text goes there, and the new `CLAUDE.local.md` starts with `@AGENTS.md`.
- [ ] Project with neither instruction file: a new `AGENTS.md` is created only when there is team text for it.
- [ ] Second run: the recorded answers are asked again and named as current; changing one replaces its line and leaves the rest.
- [ ] Second run with a review rule unselected: its line is shown as a removal, "Write it" removes it, and a hand-written line in `REVIEW.md` stays.
- [ ] A check that fails today: the question offers to leave it out first.
- [ ] A tracked `CLAUDE.local.md`: no personal answer is written and the reason is said.
- [ ] "I commit myself": the file says so, and a push without asking is not recorded.
- [ ] "Cancel": `git status --short` shows no change.
- [ ] Outside git: no review rules question, no exclude entry.
- [ ] "Ask each time" for commits: the question and the recorded line both say that `/work` commits finished tasks without asking.
- [ ] A second run after `/quiver:review` recorded a model answer asks it again, names it as current, and changing it replaces that line.

**Known gotchas:**
- A general instruction to ask before a commit can still win over the recorded line; the line names itself as the replacement.
- `/quiver:review` reads `REVIEW.md` from the base branch, so new rules apply only after they are merged.
