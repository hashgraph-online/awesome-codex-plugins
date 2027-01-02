---
name: pendulum-run
description: "Run one Pendulum Objective on this machine by issue number, on the user's yes, in local mode's sandbox. Use when the user asks to run or work one Objective here, now or locally, or in this session with --here. Not for starting a draft (pendulum-file), the whole queue on this machine (pendulum-serve) or GitHub Actions (pendulum-kick)."
---

# Run one Objective on this machine

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

"Here", "now" or "locally" in a request means this machine: use the sandboxed default, whose spend is capped. Use `--here`, which is unsandboxed and outside Pendulum's caps, only when the user types it or asks for the work to be done in this session. It is this skill's argument, not `pendulum run`'s.

Look at the issue's state first. When a stage already works it, follow that run instead of starting a second. Blocked or a Question: pendulum-resume. A draft or no Objective: pendulum-file.

## Local mode (the default)

### Ask

Show the issue's number, title and state (`gh issue view <issue> --json number,title,state,labels`) and what `pendulum run <issue> --wait` does; wait for a yes:

- It works the Objective on this machine's harness login, every command in a sandbox: builds it, reviews the PR, answers the review, and with `auto_merge` on merges once green.
- It pushes `pendulum/<issue>`, opens the PR and posts on the issue as the user (local mode's token).
- Each stage stops at `max_usd` (doctor's `settings` row) and books its spend on the issue toward `daily_usd`.

### Run

On a yes, run `pendulum run <issue> --wait` in the clone. If it refuses, local mode is not set up: relay its message and offer pendulum-setup. Run it in the background. From its `[#<issue> …]` lines, give the user few, full updates (done, going on, next, problems), not a line for each step; at the end, the exit and the PR link. Exit 0 is merged; 75 is paused, and the last line names the command that resumes it; any other exit stopped: relay its last lines. Without background commands, the user runs it and pastes the output. Stopping it pauses the Objective; the same command or `pendulum serve` resumes it.

## In this session (--here)

You do the worker's job yourself, in this session.

### Preconditions

- The Objective is started and nothing else is working it: [In-session readiness](reference.md#in-session-readiness).
- The current directory is a clone of the target repository with its toolchain installed, and either local mode's token or a `gh` login for `pendulum deliver`.
- The validation, protected paths and budget are known: [The repository's settings](reference.md#the-repositorys-settings). Say the budget, since this session keeps to it itself.
- Never on Pendulum's own repository (`clockgrove/pendulum`); stop and say so.

### Set up

Render the task card and set up the branch and the hand-off directories: [reference.md](reference.md).

### Run

The rendered task card is your instructions, `$PENDULUM_IN/issue.md` verbatim the specification. Read and follow, in order, the worker's stage skills, each `<plugin root>/skills/<name>/SKILL.md` here, not the card's checkout paths: `pendulum-objective-plan`, `pendulum-implement-split`, `pendulum-prove-acceptance`, `pendulum-deliver-pr`. Nothing in them asks the user anything; the Question rule and the blocked exit are the only ways out other than delivered. Stop when pendulum-deliver-pr says to. Write nothing to GitHub.

### Hand off to Pendulum

Show the commits (`git log --oneline origin/<default branch>..HEAD`), PR title (first line of `$PENDULUM_OUT/pr.md`) and exit record. Say that `pendulum deliver <issue>` checks trust and protected paths again, pushes `pendulum/<issue>`, posts the PR and marks it for the Action's review, which merges it once green if `auto_merge` is on. Ask for a yes.

On a yes, check again that nothing else took it, then run `pendulum deliver <issue>` from the clone. When it answers `nothing was delivered`, fix what it names and run it again. Without the workflow, say that the PR waits for the pendulum-review-here skill and a human merge.

### After

Tell the user the PR link and draft state, the validation results, and the usage the harness reported (Claude: `total_cost_usd`; Codex: token totals; Copilot: the usage file).
