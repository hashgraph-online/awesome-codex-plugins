---
name: pendulum-stop
description: "Pause one Pendulum Objective on the user's yes, keeping its branch and pull request so it can go on later. Use when the user asks to stop, pause, hold, halt or cancel an Objective. Not for starting it over (pendulum-restart) or letting it go on (pendulum-resume)."
---

# Stop an Objective

`pendulum stop <issue>` applies `pendulum:draft` to stop the Objective on its current route, keeping `pendulum:objective`, its branch and its pull request. Confirm first because a running stage ends without finishing its work.

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## Check the issue

Run `gh issue view <issue> --repo OWNER/NAME --json number,title,state,labels`. A closed issue or an issue without `pendulum:objective` cannot run. If Draft is already on, check whether its old stage is still stopping and report what you find. Otherwise note its state using pendulum-status.

## Ask

Show the issue's number, title and state, and say what the stop does:

- A running stage reads its issue once a minute: it ends its harness run, records the spend so far and exits, normally within two minutes.
- Its pull request, if it has one, leaves the merge queue and becomes a draft without the `pendulum:review-trigger` label, so nothing merges it and no review starts. A Running or In-review Objective goes back to Queued on the board; a Blocked one or a Question stays as it is.
- While Draft is on, nothing picks it up. After the stop settles, `pendulum resume <issue> --repo OWNER/NAME` queues it with its branch and pull request. Use pendulum-restart to start over from the issue's current text.
- Closing the issue stops it too, and is the way to drop it for good.

Ask for a yes.

## Stop it

On a yes, run `pendulum stop <issue> --repo OWNER/NAME --waiting <reason> --json` and relay its result. `<reason>` is what it waits for, in a word or two (who decides, or what must come first): the issue list shows it as the label `waiting:<reason>` until a resume.

- `stopped` or `already` (exit 0): Draft is on. Say `from` and `to`, whether `pr` was in the merge queue (`queued`), and the way back `next` names (`pendulum resume`).
- `refused` (exit 1): nothing was written; say `refused.reason`. It refuses when this person cannot push, a restart is pending, or the issue is closed or no Objective. With code `app`, `next` names the App id fix.
- `unconfirmed` or `failed` (exit 2): the label may be on but is not read back yet; run the same command again, as `next` says.

When `stage` names a running stage, follow the stop until that stage exits. Once it has stopped and the user wants it to go on, use pendulum-resume.

To stop every Objective at once instead, the user disables the workflow (`gh workflow disable pendulum.yml`) and cancels its runs in the Actions tab; with the cloud sandbox, also the Objectives' sandboxes in the Vercel project, since a stage running there is no Actions run; in local mode, `pendulum serve` stops with Ctrl-C.
