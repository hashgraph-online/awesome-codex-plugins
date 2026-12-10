---
name: amq-board
version: 0.246.0 # x-release-please-version
description: "Read the AMQ fleet board when asked for current work, check the floor for stalled seats, or measure request history in a retrospective."
metadata:
  short-description: Fleet board
  compatibility: claude-code, codex-cli
---

# AMQ board

Full reference: [cmd/amq-board/README.md](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-board/README.md) and `amq-board --help`.

## Read the board

```sh
amq-board                          # overview (Inbox, Floor, Flow, cost)
amq-board --view <view> [--json]   # inbox|home|decisions|flow|floor|cost|requests|orders|history|sources|next
amq-board --task TASK_ID --json    # exact card ID, alias, bead ID, or forge number
amq-board --html --out board.html  # static page
```

- On first use, run `amq-board sync --init`.
- Sync (`amq-board sync`) before acting whenever the board prints `STALE`, a fresh view is requested, or the last read is over 10 minutes old.
- Bind a PR to its bead with one `Bead: <id>` line at column 0 of the PR body (no leading spaces; two `Bead:` lines join nothing).

## Check the floor

- Run `amq-board check [--json]` after `sync`. Exit codes: `0` clean, `6` floor problems, `1` stale or unusable snapshot.
- For scheduled notices (`amq-board check --notify lead,alt --as floor`, or `amq-board service install`), use a dedicated `floor` observer mailbox. Never send notices from a working seat — its own unread/sent mail skews stall analysis.
- A floor problem is an attention signal, not proof a process stopped.

## Retro

- Sync before running `amq-board retro`; stale history is refused. `--assign` refreshes before sending one typed `retro-fix` todo; default retro is read-only. Only a complete `[started, started+window)` can verify a target, using the board's own measurement. An ordinary close by the assigned handle needs no result message; incomplete history is unknown. See [Retro](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-board/README.md#retro).

## Completion check

- Lead reports with owner requests (`Needs you`). Report agent-to-agent request counts separately as bookkeeping with coverage notes; never present either count as unfinished work.
