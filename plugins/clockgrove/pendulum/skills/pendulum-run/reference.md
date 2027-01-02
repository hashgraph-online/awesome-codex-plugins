# pendulum-run: reference

## In-session readiness

Check that the issue is open, carries `pendulum:objective`, and has neither `pendulum:draft` nor an open dependency (`pendulum status --json`: its row's `state` is not Draft or Waiting). `pendulum issue` and `pendulum deliver` refuse one started by someone who cannot push. For a draft or an issue that is no Objective, say so; pendulum-file starts it if the user wants that.

Working it here does not reserve it: a running `pendulum serve`, or an active Action, can pick up the same issue at its next tick, and two workers would then push one branch. Look with `pendulum status --json`: when a stage works it or is paused on it, follow that one. When a loop or the Action can take it during this session, leave it to them.

## The repository's settings

When `.github/workflows/pendulum.yml` exists, read its `env:` block: `PENDULUM_VALIDATION`, `PENDULUM_BUDGET_COMMAND`, `PENDULUM_PROTECTED_PATHS`, `PENDULUM_MAX_USD`, `PENDULUM_TIMEOUT_MINUTES`, `PENDULUM_CI_CHECKS`. Otherwise ask once for whatever is missing, before the run starts, because nothing in the stage skills asks the user anything.

## Render the task card and the hand-off directories

Read `<plugin root>/templates/task-card.md` and fill each `{{name}}` with the value `taskCardValues` in `<plugin root>/scripts/lib/logic.mjs` gives it, from the workflow's settings (else what the user said) and the issue's body in `$PENDULUM_IN/issue.md` (written by `pendulum issue <issue>`, below). Keep `named:` runners in the single-test list only. Leave both `serial:` and `named:` off the command names. Leave no `{{` in the card.

Then fetch and check out the default branch, create `pendulum/<issue>` from it, and set up the hand-off directories in the clone's git directory, so nothing in them is ever committed: `PENDULUM_IN=$(git rev-parse --absolute-git-dir)/pendulum-in` and `PENDULUM_OUT=$(git rev-parse --absolute-git-dir)/pendulum-out`, both empty, and `PENDULUM_HANDOVER=$(pendulum handover-dir <issue>)` on that branch (pendulum-deliver-pr's hand-over directory). Write `$PENDULUM_IN/issue.md`, `acceptance.json` and `plan.md` only with `pendulum issue <issue>` (where `pendulum` is not on PATH, `node <plugin root>/scripts/local.mjs issue <issue>`), never `gh`: it refuses, as every stage does, an issue whose author, last editor or latest title renamer cannot push: then stop and relay it. No `plan.md` (none yet, or the issue changed): plan anew. Then, with read-only `gh` calls, `decisions.md` (the comments of people with write access) and `base.txt` (`git rev-parse origin/<default branch>`). Write the agent definitions from `<plugin root>/agents/` into the checkout for your harness (`.claude/agents/`, `.codex/agents/` or `.github/agents/`) unless the repository has its own, and add every path you wrote to `.git/info/exclude`: they are protected paths. A Git LFS file the repository's `.lfsconfig` leaves out stays a pointer: `git lfs pull -I '<pattern>' -X ''` brings it in. On Claude Code, also copy the repository's `.agents/skills/*` into `.claude/skills/` (the only one it reads) the same way.

