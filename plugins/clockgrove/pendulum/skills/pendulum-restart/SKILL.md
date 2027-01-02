---
name: pendulum-restart
description: "Discard one Pendulum Objective's work, its pull request, branch and plan, and start it over from its issue's text, on the user's yes. Use when the user asks to restart, redo or start over an Objective, or says it was built from the wrong text. Not for retry, try again or unblock, which keep the work (pendulum-resume), or pausing (pendulum-stop)."
---

# Restart an Objective

`pendulum restart <issue>` restarts an Objective by applying the `pendulum:restart` label to its issue, in any state: Queued, Running, In review, Blocked or a Question. The run that follows plans from the issue's text as it is now. Confirm first: the work done so far is discarded.

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## Check the issue

Run `gh issue view <issue> --repo OWNER/NAME --json number,title,state,labels`. A closed issue cannot restart. When the user means "try it again" after a fix or an answer, use pendulum-resume: it keeps the branch and pull request this would discard.

Then run `pendulum restart <issue> --repo OWNER/NAME --check --json`, which writes nothing. Its `discards` name what the restart throws away: `pr` (its open PR's number, and `queued` when the restart takes it out of the merge queue), `branch` (`pendulum/<issue>`, its head commit and `restore`, the command that keeps those commits) and `plan` (the plan comment's link), each null when there is none. A `refused` outcome says why it cannot restart (`refused.reason`): relay it and stop.

## Ask

Show the issue's number, title and state, list the discards by number, branch, commit and link, and say what the restart does:

- A running stage reads its issue once a minute: it ends its harness run, records the spend so far and exits.
- Then the dispatcher closes the earlier pull request with a comment linking the restart (its commits and review stay readable there), deletes the `pendulum/<issue>` branch, sets the earlier plan aside, and queues the Objective again. The restarted run starts from the default branch and the issue's current text; comments made before the label was applied do not feed it.
- The restart record on the issue names the deleted branch's last commit and the command that keeps its commits on a new branch. The retry and rebase counts start over. The scorecard counts the restart as a human action.

Ask for a yes. Pendulum restarts an Objective only for a person who can push to the repository or is a maintainer its workflow names; the command refuses anyone else, with nothing written.

## Restart it

On a yes, run `pendulum restart <issue> --repo OWNER/NAME --json`. It names the discards again, makes the label when the repository lacks it, applies it and reads it back:

- `restarted` (exit 0): report the restart request with `from` and `to`, and its `next`: `pendulum wait`, which says when it Blocks, asks a Question or goes In review.
- `refused` (exit 1): nothing was written; relay `refused.reason`.
- `unconfirmed` or `failed` (exit 2): run the same command again, as `next` says.

If Draft is on, the restart waits for its removal: `next` names `pendulum start`, run only on the user's yes to running it now. The restart label comes off after the dispatcher restarts it.
