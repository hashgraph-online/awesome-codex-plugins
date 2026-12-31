---
name: amq-board
version: 0.335.0 # x-release-please-version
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
Coders is read-only and keeps declared aliases and harness-reported model IDs distinct. In an authenticated browser, `Change model` on a non-lead coder row in Team → Agents updates the exact declared team seat, restarts an idle supported Pi seat, and resumes its saved conversation. Busy and unsupported seats refuse. A saved request is not proof that the provider model changed.
The HTML destinations are Inbox, Work, Teams, Rules, Health, and Usage. Inbox contains Waiting, Answered, and Between agents. Work shows each current card in the column of its stage, and `--view flow` prints the same cards; a card has a time in its stage only when a source records when it entered the stage. Team shows declared seat facts, the bounded direct conversation, and owner messages to the declared team lead. Teams is a main navigation entry; choose a particular session from its index. With live owner authority and one declared lead, an always-open message card below the conversation has its To: lead pill inside the card and no message-kind selector; the lead classifies messages. It uses the existing `send.handle` flow; static pages and seat-pinned boards do not show that form. Decisions is a read-only machine view through `amq-board --view decisions`.
Add `--json` to read its fields. With `--task`, use an exact task ID or alias. Plain `amq-board` gives the first look at the Inbox, Floor, Flow and cost. Full `amq-board --json` is for tools that need every record, including request bodies.

- On first use, run `amq-board sync --init`.
- Sync (`amq-board sync`) before acting whenever the board prints `STALE`, a fresh view is requested, or the last read is over 10 minutes old.
- Bind a PR to its bead with one `Bead: <id>` line at column 0 of the PR body (no leading spaces; two `Bead:` lines join nothing).

## Create a team

In the hub folder, run `amq team new <path>` for the owner-terminal schema-2
flow; in a Git worktree, the path is optional. It prints one preview and asks
for Enter once. A path with no `team.roots` entry needs no setup step, and the
owner's run brings the board up to date first. When the queue has no board,
the owner's run asks once on a terminal before it makes one: Enter makes the
board, and any other answer makes nothing. Save reusable lead, coder, and
launcher choices with `amq team defaults`; scripted creation
requires `--yes --trust` with the exact preview trust token.

New team is an owner-only confirmed team/session creation flow requiring an
unpinned owner terminal (marked agent sessions are refused before any
mutation). An agent session may run a plain preview
with `--dry-run` or `--plan`. It has no trust token and names the folder and
the command the owner runs there. A coordinator can instead use `--request`:
it saves the exact public plan and requester, creates nothing, and reuses an
unexpired identical request without extending its lifetime. The owner sees a
decision card in Inbox, expands the exact JSON, and chooses Approve or Decline;
the existing passkey flow then re-previews the saved plan before any creation.
A request can contain only trust-confirmation launch actions. Its card states
"This also trusts exactly this launch" with the folder and seat count, and its
details show every seat command line, including bypass arguments. A changed
trust subject or any other launch action closes an unstarted request as
`changed`; remove the cause and request again. If that drift appears during
Check again, the prepared launch stays indeterminate and recoverable instead
of recording a false terminal outcome. If an approved start is not confirmed,
the card says "Approved, start not confirmed" and its Check again choice
repeats that same signed request; it does not create a second team.
The requester can withdraw its own open request with `--withdraw A-...`.
A value or folder name with a control
character other than newline and tab is refused. After launch and a fresh
child-roster check, it sends Mission as `user` once (never re-sent on replay)
and records the shared team metadata without Mission. If Apply refuses before
mutation, or the child roster proves the lead absent, the action closes its
exact launch generation if one exists, removes only the files it created, and
ends as `launch undone`; the session name stays used (choose a new name). If
that cleanup itself fails, retry the same action: it resumes only the cleanup.
An uncertain Apply or a roster read error never cleans up. Any other uncertain
or in-flight mutation is indeterminate and must not be blindly retried. See
[cmd/amq-board/README.md#new-team](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-board/README.md#new-team)
for configuration, trusted launch boundaries, relay/quality rules, and recovery.

To feed Claude plan quotas in a status-line script, pipe the hook JSON with `amq-board statusline` (silent exit 0, no transcripts or credentials read).

The Requests headline equals Needs you. The Requests section also reports requests to agents with no direct reply as request coverage: agents often answer with a new message instead of a reply. Open agent todos and review requests are work in Flow and Floor, not additional owner-waiting requests.

## Check the floor

- Run `amq-board check [--json]` after `sync`. Exit codes: `0` clean, `6` floor problems, `1` stale or unusable snapshot.
- For scheduled notices (`amq-board check --notify lead,alt --as floor`, or `amq-board service install`), use a dedicated `floor` observer mailbox. Never send notices from a working seat — its own unread/sent mail skews stall analysis.
- A floor problem is an attention signal, not proof a process stopped.

## Retro

- Sync before running `amq-board retro`; stale history is refused. `--assign` refreshes before sending one typed `retro-fix` todo; default retro is read-only. Only a complete `[started, started+window)` can verify a target, using the board's own measurement. An ordinary close by the assigned handle needs no result message; incomplete history is unknown. See [Retro](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-board/README.md#retro).

## Completion check

- Lead reports owner requests (`Needs you`) separately from open agent todos and review requests in Flow. Include request-coverage notes; never add the Requests headline and Flow work together.
