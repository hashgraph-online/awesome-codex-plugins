---
name: amq-board
version: 0.285.0 # x-release-please-version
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
amq-board --view <view> [--json]   # inbox|home|team|decisions|flow|floor|cost|requests|orders|history|sources|next|newteam
amq-board --task TASK_ID --json    # exact card ID, alias, bead ID, or forge number
amq-board --html --out board.html  # static page
```

Ask for one view with `--view inbox|home|team|decisions|flow|floor|coders|cost|status|requests|orders|history|sources|next`.
Coders is read-only and keeps declared aliases and harness-reported model IDs distinct. In an authenticated browser, `Change model` on a non-lead coder row in Team → Agents updates the exact declared team seat and asks its lead; it does not restart the seat. A saved request is not proof that the provider model changed.
Team shows declared seat facts, the bounded direct conversation, and owner messages to the declared team lead. Teams is a main navigation entry; choose a particular session from its list under More. With live owner authority and one declared lead, an always-open message card below the conversation has its To: lead pill inside the card and no message-kind selector; the lead classifies messages. It uses the existing `send.handle` flow; static pages and seat-pinned boards do not show that form. Decisions is read-only history under More.
Add `--json` to read its fields. With `--task`, use an exact task ID or alias. Plain `amq-board` gives the first look at the Inbox, Floor, Flow and cost. Full `amq-board --json` is for tools that need every record, including request bodies.

- On first use, run `amq-board sync --init`.
- Sync (`amq-board sync`) before acting whenever the board prints `STALE`, a fresh view is requested, or the last read is over 10 minutes old.
- Bind a PR to its bead with one `Bead: <id>` line at column 0 of the PR body (no leading spaces; two `Bead:` lines join nothing).

## Create a team

From a configured Git worktree, run `amq team new` for the owner-terminal
schema-2 flow. It prints one preview and asks for Enter once. Save reusable
lead, coder, and launcher choices with `amq team defaults`; scripted creation
requires `--yes --trust` with the exact preview trust token. The browser's New
team view remains schema 1.

New team is the owner-only, one-Start team/session creation view. It requires
user-owned `team.roots` and an unpinned owner terminal. Entry calls
`internal/ownerproof.GuardWrite` on the base and new session root before any
lookup, reservation, or write. Marked agent sessions get HTTP 403 before
mutation. After committed launch and a fresh real child-roster
check, it sends Mission as `user` through the shared inner owner-delivery helper
in the authenticated child. `team.create` owns replay; a saved Mission ID never
sends again. A proven missing lead after launch closes that exact generation,
removes only action-created files, and ends as `launch undone`. The session
name stays used; choose a new name. Refused Apply results use the same cleanup
without a close. Failed compensation resumes under the same action, while
roster read errors and Mission-sent retries never compensate. Ambiguous coordinators and unnamed
coordinator sessions fail without guessing a route. The shared record lives at
`extensions/amq-team/teams/<name>.json` and excludes Mission. Second confirmation
appears only for a real native launch choice. An in-flight or uncertain mutation
is indeterminate and must not be blindly retried. See
`cmd/amq-board/README.md#new-team` for configuration, trusted launch boundaries,
relay/quality rules, and recovery.

To feed Claude plan quotas in a status-line script, pipe the hook JSON with `amq-board statusline` (silent exit 0, no transcripts or credentials read).

The Requests headline equals Needs you. The Requests section also reports requests to agents with no direct reply as the agents' bookkeeping: agents often answer with a new message instead of a reply.

## Check the floor

- Run `amq-board check [--json]` after `sync`. Exit codes: `0` clean, `6` floor problems, `1` stale or unusable snapshot.
- For scheduled notices (`amq-board check --notify lead,alt --as floor`, or `amq-board service install`), use a dedicated `floor` observer mailbox. Never send notices from a working seat — its own unread/sent mail skews stall analysis.
- A floor problem is an attention signal, not proof a process stopped.

## Retro

- Sync before running `amq-board retro`; stale history is refused. `--assign` refreshes before sending one typed `retro-fix` todo; default retro is read-only. Only a complete `[started, started+window)` can verify a target, using the board's own measurement. An ordinary close by the assigned handle needs no result message; incomplete history is unknown. See [Retro](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-board/README.md#retro).

## Completion check

- Lead reports with owner requests (`Needs you`). Report agent-to-agent request counts separately as bookkeeping with coverage notes; never present either count as unfinished work.
