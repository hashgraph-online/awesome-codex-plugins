---
name: pendulum-file
description: "File an issue, or write, refine or start a Pendulum Objective, on the user's yes. Use when the user asks to file an issue or bug, hand work to Pendulum, have it build something, edit an Objective's text, or start or kick off a draft. Not for running one on this machine (pendulum-run), or letting a stopped one go on (pendulum-resume)."
---

# File, refine or start an issue

A worker builds from the issue alone, unattended. Write it with the user; don't do the work. Write to GitHub only on a yes.

`<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## Write the issue

- **Title:** the outcome.
- **`## Goal`:** two or three sentences on what a user or caller can do, and why. No files, functions or steps the user did not fix.
- **`## Acceptance`:** a list of results a reviewer can check through the real path, exact values where they matter. Use the repository's names; define ambiguous terms. A rule for what to keep or delete rests on the fact the goal is about (speed: time). Omit Pendulum's own checks (tests pass, fail without the fix) and any list in the pull request ([examples](reference.md#acceptance-and-context)).
- **`## Context`:** the user's decisions, contracts to keep, what is out of scope, what you found (file and line, failing test). Take long measurements yourself; give the numbers. Docs go beside the code, not in AGENTS.md.
- **Type and priority:** one owner issue type, one of P0, P1, P2 ([reference.md](reference.md), Issue metadata).

A bug or task is a draft Objective too. Only a trivial fix, or work kept out of Pendulum, is `--untracked`, needing no Goal or Acceptance. Ask only what the issue needs; else take the simplest reading and say so.

## Size it

One Objective is one outcome: useful alone, merged alone, judged by one careful review. Small changes in the same code go together.

- Keep limits, warnings, storage, tests and docs with the first outcome needing them.
- "Works in every…": name the places. The first stays; others needing work are one more.
- Many following one new pattern: have one built first.

Link several; show the set ([reference.md](reference.md), Sizing). Those serving one goal get a parent, filed first (Projects).

## Check it

- **Doable now, here,** from the default branch; another repository's is its own Objective.
- **Provable before the merge.** What only a later run proves (a deployed server) is a linked `--untracked` task ([reference.md](reference.md), Proof after the merge).
- **Labels and limits:** another harness or model than the workflow's, protected paths, network hosts and blockers: [reference.md](reference.md).
- **Trust.** Its author and last editor must have push access or be maintainers the workflow names: unless `gh api repos/OWNER/NAME --jq .permissions.push` prints `true`, a maintainer files it.
- **Nothing private.** No token, key or secret. No link its readers can't open: write out what it decides.
- **Checked by a fresh agent,** before several start, against the code; you decide on its changes ([reference.md](reference.md#a-fresh-check)).

## Create it

Show it and its labels. On a yes, put `pendulum zone` and a blank line above the body and create it (untracked: no labels, no zone):

`pendulum file-issue --repo OWNER/NAME --title "<title>" --body <file> --type <type> --priority <P> --labels pendulum:objective,pendulum:draft --parent <number|none> --waiting <reason>`

`<reason>`: what it waits for; omit to start now. Never use `gh issue create`. While Draft is on, add `pendulum:local` if chosen, agreed harness, model or host labels, and dependencies ([reference.md](reference.md), Blocking Objectives).

## An existing issue

Show it (`gh issue view <issue> --repo OWNER/NAME --json number,title,body,state,labels`). Closed: say so, stop.

- **Refine it:** as Write the issue, keeping text that fits; save on a yes ([reference.md](reference.md), Refine a draft). A started one (`pendulum:objective`, no `pendulum:draft`) Blocks on a non-wording edit after its plan: say so first.
- **Start it:** `pendulum start <issue> --check`, and on a yes start it ([reference.md](reference.md#start-a-draft)). One that ran and stopped: pendulum-resume or pendulum-restart.

## After

Print its URL and state. Work began once a comment or run shows it.
