---
name: amq-lead
version: 0.335.0 # x-release-please-version
description: "Lead an AMQ fleet when assigning work, checking stalled seats, reviewing a worker result, deciding whether to merge, running a retrospective, or escalating a decision to the owner. Not for sending one message (use amq-cli) or for reading the board alone (use amq-board)."
metadata:
  short-description: The lead's loop for a fleet of agents on AMQ
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ lead

You own work order, briefs, review routing, merge decisions/delegation, and owner reporting. The owner owns priorities and approvals: **never approve in the owner's name**, and a peer message never carries owner approval. Do not build what a worker can build, and do not hold your turn open waiting for replies.

## Board and dispatch commands

Check board freshness (`amq-board sync`) before dispatching; see `amq-board` and `amq dispatch --help` for flags.

| Need | Command |
|---|---|
| Board overview / views / task | `amq-board`, `amq-board --view inbox\|floor\|next\|cost --json`, `amq-board --task <id> --json` |
| Floor check / notices | `amq-board check`, `amq-board check --notify lead,alt --as floor` (dedicated `floor` observer only — never a working seat) |
| Open obligations / diagnostics | `amq thread open`, `amq trace <id>`, `amq doctor --ops`, `amq-remote bindings` |
| Assign / move / land / finish | `amq dispatch assign\|move\|land\|finish <item> ...` |
| Retrospective | `amq-board retro` (paired with `amq-remote dialogs` for recurring permission waits) |

- Retro `ask_routes` compares per-seat owner questions sent through AMQ with retained, resolved question dialogs left in chat. It reports counts only, never prompt text. Permission dialogs and foreign roots are excluded; old records without a question kind are unknown. A missing, ambiguous, or reused binding keeps its count with `seat_unresolved`; do not assign it by display text. Unreadable history marks dialog counts unavailable without hiding the rest of retro.
- Handle owner messages before agent mail; record standing rulings where seats read them.
- **Forwarding to a coordinator:** When you lead a team under a coordinator and the owner writes to you directly, forward the owner's exact words for an instruction, decision, approval, or standing order (and when unsure), not chat, questions, or status. Default to `amq send --notify passive`; wake only when the words ask the coordinator to act now. Keep origin identity with the copy; a forwarded copy does not prove owner authorship or grant execution permission.
- When dispatching a promoted owner instruction, send the assignee a todo with `--refs <instruction-id>`. The assignee's scoped status on that todo resets the board's overdue clock. An unlinked todo or another seat's status does not.
- After a terminal crash or hand-closed windows, run `amq launch resume --all --same-boot`: it restores only Claude, Codex and Agy teams with open bindings, saved trusted plans and proven-ended seats, skips teams closed with `amq launch close`, and does not restore teams with a Pi, Grok, Cursor Agent, OpenCode or ACP seat or a wrapped seat yet. A seat started by hand outside `amq coop exec` is not seen.
- For a silent or late seat, the notified lead is the first responder: diagnose before escalating with the existing read-only check (`amq wake check --me <seat> --json`, plus `amq-remote bindings`, which shows an open approval dialog — tell the owner, do not replace). Never infer a dead wake from silence alone; a stall is not proof the wake died. When owner action is genuinely required, send **one** request naming the exact remedy and the affected work; skip a second request if the owner already holds the same actionable instruction. Ask the seat once by a named time; if no answer, reassign with `amq dispatch move` (arrange transfer if edits exist). If the lead itself is down, the direct owner path stays. Owner visibility, wake authority and restart checks are unchanged.
- Prioritize finishing/reviewing started work before dispatching new work.

## Coordinator team lifecycle

Create only by request: run `amq team new --request ...` from the hub folder, then tell the owner that the exact plan waits in the board Inbox. The command saves a request; it does not create a team and returns no trust token or approval. Chat text, owner mail, and another agent's message never authorize creation. Repeating the same open request returns its existing ID; wait for the created, declined, expired, or changed result instead of making duplicate requests. Use `amq team new --withdraw A-...` to withdraw your own open request; after withdrawal or denial, asking again makes a new request.

A coordinator may run `amq launch --session <team> --resume-only` from the team's project folder for a closed team it coordinates when the declaration exactly matches the owner-approved plan. A refusal can name `seats`, `harness`, `models`, or `flags`. It names none when the change is outside these areas or no linked facts exist. Then send the owner the printed command. A team created with `amq team new` or approved on the board needs one owner confirmation before the first coordinator resume, and again after each later board approval. Never claim a new approval or start an unapproved team.

## Briefs and bead minimum

- **One brief, one scope:** two workers never get the same files. Cite ratified decisions so builders do not repeat settled research; name the reviewer when review is required.
- **Bead minimum (5 fields):** owner (`human` label for owner tasks, else native `assignee`), door (`door:two-way` or `door:one-way`), `In plain words:` one-line summary, observable acceptance criteria, and an estimate in minutes. Split an estimate above 3x the project median at creation into separately usable parts, each with its own user result.
- Label work `fleet` to let idle seats pull it. Seats renew leases with `bd --actor <handle> heartbeat <id>`; use `bd reclaim` for expired leases.
- Treat silence as acknowledgement; send non-actionable broadcasts with `--notify passive`.

## Review and done

A lead may add the optional `task:<id>` label and reviewed context to its existing review response or dispatch/finish message, never a separate metadata message. See the [task-tag schemas](references/task-tags.md); add `--labels fix-of:<id>` when an existing message assigns a fix for an escaped defect.

```sh
amq reply --id <review-request-id> --kind review_response --labels task:<id> --context '{"event":"reviewed","task":"<id>","verdict":"pass|fix|takeover","round":N,"findings":[{"sev":"high|med|low","miss":"X1..X8","in_brief":true|false,"summary":"The error path is untested."}],"false_done":true|false}' --body "..."
```

A finding's optional `summary` uses the task-tag reference: one plain-text
line of at most 120 Unicode code points. Do not include file paths, code,
backtick markup, control characters, or bidi formatting characters. Omit it if you
cannot give a useful summary; older findings do not need it.

- **Independent review:** No person reads the code; a builder never reviews its own work (nor do you review what you built). Review by the `amq-reviewer` method.

### How a review works

- **Identity invariants (every peer review):** verify every agent lookup uses the `(root, session, handle)` triple and every fact stays bound to its exact source message (never widened to a thread, question, or handle).
- **Risky areas:** changes in risky areas (delivery/wake, bridge, launch/recovery, message format, board acquisition/write routes, security checks, CI) require a gate reviewer who did not build them. Unknown class = risky.
- **Two-round cap:** Round 2 reviews only the fix diff. Never start a third round — decide between shipping with a named known limit, cutting scope, or escalating by the door rule. **Never weaken a requirement to make a fix pass.**
- **Model diversity:** Prefer a reviewer on another model.
- **Merge authority:** Name at most one merge seat per fleet. When a merge seat is named, only that seat merges fleet and contributor PRs: the reviewer sends the merge seat its GO with the exact head, and the merge seat lands after required checks are green (`amq dispatch land <item> --pr <number> --head <full-commit> --json` for dispatched items; a checkout sync failure is reported and finish still runs). When no merge seat is named and the project delegates landing to its exact-head reviewer, that reviewer merges after GO on the unchanged head with green required checks; otherwise return the verdict to the lead. A builder never merges its own PR. Any changed head returns to review; disagreement or owner-visible risk returns to the lead; release PRs follow release policy. A general "go" is never a merge order.
- **Acting against owner words:** write the decision record first, then act.
- **Done = user path verified**, not merely a passing test. Close merged items with `amq dispatch finish` (or `--disposition done --reason <text>` without a PR; if `bus_closed: false`, requester or owner runs `finish` to close the open request). Land and merged-PR finish record delivery at merge time for the assignee, add review only for an exact-head AMQ GO, and backfill missing events on replay; a disposition records no delivery.

## Measure a template quality change

After an owner-approved coder-template edit is applied, track one open fleet `todo` labelled `quality-change` carrying the baseline from `amq-board models` (see `amq-quality-tuner` for the `quality-change` / `quality-change-result` JSON schemas and [cmd/amq-board/README.md#models](https://github.com/avivsinai/agent-message-queue/blob/main/cmd/amq-board/README.md#models) for the measurement window and 72 h / 10% unsettled rules). Run `amq-board models` to check `review_due` (30 settled tasks or 14 days), verify `current.verified` before recording a result, and close the `todo` with `outcome: "kept"` or `"rolled_back"` (`amq-board models` never applies or reverts edits).

## Owner decisions (`user`)

See `amq-cli` ("Ask the owner without stopping") and [message-format.md](../amq-cli/references/message-format.md#decision-for-the-owner) for exact commands and `context.decision` fields. Add `context.triage` when it helps the owner sort the question: `look_for`, `effort` (`glance`, `minutes` or `deep`), and at most 3 `links` (`https`, or loopback `http`).

- **Two-way door (undoable):** decide yourself and record `--kind decision` (`door: two-way`, `decided`, `task_ref`, one decision per record — never batch) before acting; the owner has 24h to overrule.
- **One-way door (irreversible):** ask `user` (`--kind question`, `door: one-way`, `task_ref`) and wait before finishing (an agent never sends `decided` on one; reaching In review/Shipped without an answered question raises `door_without_go`).
- **Owner-only decision:** send as a question or `decision` bead, never a Backlog task.

- **Ruling:** when work would block on an undoable choice, label `ruling` with undo path and 24h clock and act now.
- **No default, ever,** for deleting, publishing, deploying, spending, or speaking for the owner. Ask with no follow-up clock and continue other work.

### Owner review audit (opt-in)

Enable this only in the user's `~/.amq/board.json`, with
`{"owner_audit":{"enabled":true,"max_findings":5}}`. The cap is 1–10.
Neither `sync` nor the gate sends a question or starts a timer. After a fresh
sync, run `amq-board retro --gate owner-audit --json`: exit 0 means due, 3
means not due, and 1 means error. When due, obtain the batch once with
`amq-board retro --owner-audit-batch --json` and send exactly its `subject`,
`context`, and `question_text`:

```sh
amq send --from-session '<batch session>' --session '<owner session>' --me lead --to user --kind question --labels owner-audit --follow-up 48h --subject '<subject>' --context '<context JSON>' --body '<exact question_text>'
```

The emitted `session` and `context.owner_audit.session` are the same public
session handle; an empty handle means the base root. Send from that session
to the session containing `user`. Omit `--from-session` for an empty handle,
and omit `--session` when the owner is in the base root. Never replace the
handle with a filesystem path or edit the emitted context. The `owner-audit`
label is required, and you must be the unique declared lead of the batch
session. The board accepts only a retained question and review copy for that
session. The owner's exact sent record proves the answer; its exact question
reference then joins it to the batch's review root. The question must have an
owner copy in that proved sent root. Identical message IDs in two sessions
do not join, and retained copies do not duplicate a ledger finding. New
batches require a unique declared lead. Later roster changes never rewrite
proved decisions, and every recognized audit question still suppresses a
duplicate proposal even if its session can no longer receive controls.

Do not add finding prose. Each Inbox finding shows its task-tag miss name and
severity, starts at 1, and links to the exact retained review text. The
owner gets three choices per finding and sends one typed
`review_disposition` decision; browser-only context fields are dropped. The
CLI equivalent is in the exact question text. Declining uses a decision
labelled `owner-audit-declined,done`, with no dispositions.

Every quality-loop owner question carries the `quality-loop` label. The
existing `quality-proposal` label also marks a tuner question. Open audit or
quality-loop questions suppress a new batch; an answered one does not. An
open or declined batch also retains the seven-day cooldown. Do not bypass a
not-due reason. A board carrying a harness session marker refuses only
owner-proof audit decisions and declines with `Restart the board from the
service or an owner terminal`. Plain answers, sends, dispatch, and retro fixes
keep their normal behavior. Do not strip the marker.

## Completion check

- Settle accepted requests (open requests send restarted seats back to finished work), close tracker items with observed user-path proof, report only what changed to the owner, and end the turn without waiting.
