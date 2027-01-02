---
name: pendulum-kick
description: "Start the Pendulum Action's dispatcher on GitHub now, on the user's yes, instead of waiting for its next tick. Use when the user asks to kick, trigger or run the Action or its queue now, or what running off this machine takes. Not for starting a draft Objective (pendulum-file) or working on this machine (pendulum-serve, pendulum-run)."
---

# Kick the Action's dispatcher

Kick the dispatcher: the Action's job that starts ready Objectives, which otherwise runs on events and a ten-minute schedule. It works no Objective in this session, and does nothing for a draft: pendulum-file starts one.

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## When the workflow exists

The Action is installed. If the pendulum-doctor skill has not run here this session, run it first: a misconfigured repository Blocks every Objective with one reason, a runner minute each.

### Ask

A dispatch starts paid work, so show what it will do and wait for a yes:

- The caps: the dispatcher starts up to `max_concurrent` at once and nothing once the day's spend (UTC) passes `daily_usd`; each stage stops at `max_usd`. Read them from the committed workflow's env block (`PENDULUM_MAX_CONCURRENT`, `PENDULUM_DAILY_USD`, `PENDULUM_MAX_USD`; the default branch's `.github/workflows/pendulum.yml` in the clone, or `gh api repos/OWNER/NAME/contents/.github/workflows/pendulum.yml --jq .content | base64 -d`), with any repository variable of the same name (`gh variable list`) over it, though a variable only lowers a money cap. One set nowhere is its default: say so (3 at once, $100 a day, $25 a stage).
- What it would start: [reference.md](reference.md#preview-the-picks). The dispatcher picks ready Objectives (labelled, not blocked by an open issue unless its one blocker's PR is ready with passing checks, not Running, Blocked, Question or In review), orders them `P0` first, then those with an open PR or a paused stage, then new ones, each by priority, then the older PR, then issue number.
- With an issue number, it dispatches that one Objective alone; its state and blocking rules still apply.

### Dispatch

On a yes, run one of:

```sh
gh workflow run pendulum.yml            # the dispatcher picks what is ready
gh workflow run pendulum.yml -f issue=N # one Objective
```

Show the run link from `gh run list --workflow pendulum.yml --limit 3`. A run that starts nothing says why in its log; show that line. Supervise with `pendulum wait` (the pendulum-serve skill).

Asked what running off this machine takes, or how an Objective moves between local mode and the Action: [reference.md](reference.md).

## When the workflow is absent

There is no dispatcher to kick. The pendulum-setup skill installs the Action, and local mode (pendulum-serve) needs none. Asked to run in the harness vendor's own cloud instead: [reference.md](reference.md#the-harness-cloud); such a run opens no pull request.
