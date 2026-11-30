---
name: amq-board
version: 0.183.0 # x-release-please-version
description: "Read the AMQ fleet board when asked for current work, check the floor for stalled seats, measure request history in a retrospective, or classify recent requests on demand."
metadata:
  short-description: Fleet board and on-demand request labels
  compatibility: claude-code, codex-cli
---

# AMQ board

The one home for how the board works is [the board README](../../cmd/amq-board/README.md).
This skill is what an agent needs to act.

## Read the board

```sh
amq-board                          # first look at the published board
amq-board --view inbox             # one section as text
amq-board --view next --json       # ranked actions and the cards they name
amq-board --task TASK_ID --json    # card ID, alias, bead ID or forge number
amq-board --html --out board.html  # one static page
```

Ask for one view with `--view inbox|flow|floor|cost|requests|sources|next`.
Add `--json` to read its fields. With `--task`, use an exact task ID or
alias. Plain `amq-board` gives the first look at the Inbox, Floor, Flow
and cost. Full `amq-board --json` is for tools that need every record,
including request bodies.

Read the source ages and coverage for this project. On first
initialization run `amq-board sync --init`. When a fresh view is
requested, or the last source read is over ten minutes old, run
`amq-board sync` in this project and read the published view again.
A STALE first line means sync before acting.

A pull request joins its bead with one body line that is exactly
`Bead: <id>` at column 0 (no leading spaces; two `Bead:` lines join
nothing). Put one `Bead: <id>` line at the end of a PR body to bind the
PR to its bead.

The Requests headline equals Needs you. The Requests section also
reports requests to agents with no direct reply as the agents'
bookkeeping: agents often answer with a new message instead of a reply.

## Check the floor

After `amq-board sync`, run `amq-board check` (`--json` for the same
rows). For scheduled notices, create a dedicated `floor` observer and
run `amq-board check --notify lead,alt --as floor`. Never use a working
seat as the sender: its unread notice affects later stall analysis.

For a continuously published board, run
`amq-board service install --notify lead,alt --as floor` once. This
installs one service per board store that runs `amq-board sync --watch`
and the notices at every login and starts it now. See "Login service"
in the board README. The watch retries each minute and ends on Ctrl-C
or TERM, or when the project is replaced.

Each line is one problem for the lead to act on: dispatch what is
ready, ask the seat once, then replace it. It is not proof that a
process stopped.

The floor kinds are `seat_stalled`, `seat_at_limit`, `account_near_cap`,
`ready_not_started`, `in_progress_not_worked`, `seat_waits_on_dialog`,
`reply_overdue`, `news_overdue`, `decision_without_options`,
`door_without_go` and `source_failed`. `source_failed` means the
applicable source's `read_failed` fact is true for this pass; a
retained card does not change a failed read to a successful one, and
the incident identity ignores error prose.

Exit codes: 0 clean, 6 floor problems, 1 stale or unusable snapshot.

`amq presence list` shows all stored notes with their `note_at` age.
The Floor hides notes older than `liveness_window`, and `note_at`
tracks text changes, not activity.

An unclosed request older than `obligation_max_age` expires, as in
`amq thread open`, and leaves both Needs you and the overdue check.

## Retro

Old history is refused: sync before acting on the report. Cadence,
owner-wait semantics and the one-fix follow-up rule live in [the board
README's Retro section](../../cmd/amq-board/README.md#retro).

## Classify recent requests

When the caller asks for request labels, follow
[classify recent requests](references/classify.md). Report the
classifier and supporting quote for each judgment.

## Report

Describe labels as one model's opinions, with the classifier name and
its quote. Keep observations and opinions apart. Lead with the
requests to the owner; report the agents' count as their bookkeeping,
with its coverage notes. Never present either count as unfinished work.
