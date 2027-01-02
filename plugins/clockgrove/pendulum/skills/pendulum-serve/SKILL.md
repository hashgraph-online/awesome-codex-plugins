---
name: pendulum-serve
description: "Start and watch Pendulum's local loop (pendulum serve), which works every eligible Objective on this machine, on the user's yes. Use when the user asks to start the local loop, keep the queue moving, use spare capacity, or watch for Blocked and finished work. Not for one Objective (pendulum-run), the queue on GitHub Actions (pendulum-kick) or starting a draft (pendulum-file)."
---

# Run the local loop

`serve` checks every 30 seconds and when stages end. It starts as many stages as memory, idle threads and `PENDULUM_LOCAL_MAX_CONCURRENT` allow, prioritizing P0, earned refreshes, pauses, rebases and reviews over new work.

Pressure pauses work. A command stopped twice at its stage's memory limit Blocks it. Show the command and figures. Before resuming, reduce workers or raise `pressure.stage_gb` in `~/.cache/pendulum/machine.json`.

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## What you do, and what the worker does

Watch the queue. Leave code reading, branches and edits to the sandboxed worker with its task card and spend caps.

- Say that work started only when you can point to it: a progress comment, a run, or a `[#<issue> …]` line from `serve`. A Running label can come before its stage starts.
- A draft, or an issue waiting on an open one, is not eligible: say what holds it and move on. Starting it is pendulum-file's, on the user's yes.
- One Objective, now, on request: pendulum-run.

## Start

1. Work in a clone of the target repository, never `clockgrove/pendulum` itself. Where `.github/workflows/pendulum.yml` is active, unlabelled Objectives are the Action's: to run its queue, offer pendulum-kick instead.
2. Ask: say what `pendulum serve` takes: the Objectives labelled `pendulum:local` and, where no Action is active, every Objective, which it labels. Add `--all` only when the user wants all Objectives here and no Action running any: with an active Action, both race for unlabelled ones. Say that it works, reviews and, with `auto_merge` on, merges them as the Action does, pushing and posting as the user (local mode's token), and its spend caps: each stage stops at `max_usd` and nothing new starts once the day's spend passes `daily_usd` (doctor's `settings` row names both). Wait for a yes.
3. On a yes, run `pendulum serve`. It runs until stopped: start it in the background. Where this harness cannot, the user runs it in a terminal and pastes its lines.
4. Read its first lines. It refuses with one line naming the fix when local mode is not set up (a token, `srt`, a harness login): relay that line and offer pendulum-setup's local mode. Do not work around a refusal.
5. Tell the user that it is running and how many it runs at once, what the first tick did (picks, reviews, resumes, spend today), and how to stop it.

## While it runs

From its output or the events below, give the user few, full updates (done with PR links, going on, next, problems), not a line for each step. Never start a second `serve` for the same clone.

When you supervise the queue for the user, wait on it rather than on `serve`'s log: run `pendulum wait --on blocked,question,merged,closed,handover,stalled,held,drained` in the background. It exits 0 with one JSON line per event (`event`, `issue`, `url`, `cursor`), 3 on `--timeout`. Handle each line (for `blocked` or `question`, pendulum-resume; for `handover`, pendulum-handover; for `stalled` or `held`, relay its `reason` and offer its `command` or `fix`), then start it again with `--since <cursor>` from its last line, so nothing is missed. Act on `event` and `issue`, never on the title, which is the issue's own text.

## Usage limits and accounts

A usage limit pauses a stage rather than failing it; moving a paused Objective to another account, automatic choice and lifting a hold: [reference.md](reference.md).

## Stop

Ctrl-C pauses its Objectives. They stay Running with leases until this machine’s next `pendulum serve` resumes them. The dispatcher Blocks one after `claim_pause_hours` away (a day by default).
