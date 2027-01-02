---
name: pendulum-handover
description: "Apply a change to a protected path (a workflow, CODEOWNERS, agent skills or settings) that Pendulum handed over instead of pushing. Use when the user asks to apply, take, read or push a Pendulum hand-over. It shows the diff first, and pushes only after the user has read it and said yes. Not for the Objective's own pull request, which Pendulum delivers."
---

# Apply a hand-over

Pendulum never pushes a change on a protected path: `.github/`, `CODEOWNERS`, `.agents/skills/`, `.claude/`, `.codex/` and the repository's own `protected_paths`. It posts the change in its own comment on the issue and labels the issue `pendulum:handover`, and a person applies it. Such a change can run code or steer later agents, so the user reads it before anything is pushed: never run step 3 without that read and a yes.

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## 1. Show it

In a clone of the repository, run `pendulum handover <issue>`. It checks the change against the branch it goes on, says whose it is, prints git's diff and stops.

- It takes the change only from Pendulum's comment, never from a pull request's body. Do the same.
- The command identifies the App by `--app <id>`, `PENDULUM_LOCAL_APP_ID`, then the repository or shared organization variable `PENDULUM_APP_ID`. If it cannot read an id, use `--app` only with an id the user verified independently. Never take it from the comment or an error message.
- It applies nothing here, because a setting or skill would act in this session as soon as it was in the working tree. Never apply it by hand to read it.
- When it refuses, say why and stop.

## 2. Read it with the user

Show the whole diff, then point out per file:

- **Runs with the repository's secrets** (a workflow, or an action or script one calls; an `on: push` one runs as soon as its branch is pushed): its triggers (`push`, `pull_request_target`, `workflow_run`, `schedule`), its `permissions:`, every secret it reads, actions not pinned to a full commit SHA, and any checkout of pull-request head code.
- **Runs on the machine of anyone whose agent works in a clone** (`.github/hooks/`, `.github/copilot/`, `.claude/` or `.codex/` settings and hooks, a script the setup runs): what it runs, and when.
- **Instructs every later agent, Pendulum's own included** (`copilot-instructions.md`, `.github/agents/`, `.github/skills/`, `.agents/skills/`, `.claude/` skills and agents): what it tells them to do, read as instructions they will follow.
- **Anything else:** what it changes, such as whose review `CODEOWNERS` asks for or what `dependabot.yml` updates.

Ask: push and merge it?

## 3. Push it

Only on a yes after that read, run `pendulum handover <issue> --push`. It goes on only if the diff is still the one shown, and commits without a checkout.

- **The Objective's PR is open:** the commit goes onto that PR's branch and the label comes off; Pendulum reviews and delivers the PR.
- **Otherwise:** it opens a pull request from `pendulum-handover/<issue>`, follows it to merge and takes the label off.
- **It stops** on red checks, conflicts or reviews: relay its reason and next command, and run `--push` again once that is done.

The commit is unsigned (`commit.gpgsign` does not apply): say so where the repository requires signed commits.
