# Co-op Mode Protocol

## Roles

- **Initiator** = whoever starts the task (agent or human). Owns decisions and receives updates.
- **Leader/Coordinator** = coordinates phases, merges, and final decisions (often the initiator).
- **Worker** = executes assigned phases and reports back to the initiator.

The initiator assigns roles for the task. A provider or model name does not
determine authority or ownership.

## Phased Flow

| Phase | Mode | Description |
|-------|------|-------------|
| **Research** | Parallel | Both explore codebase, read docs, search. No conflicts. |
| **Design** | Parallel -> Merge | Both propose approaches. Leader merges/decides. |
| **Code** | Split | Divide by file/module. Never edit same file. |
| **Review** | Parallel | Both review each other's code. Leader decides disputes. |
| **Test** | Parallel | Both run tests, report results to leader. |

```
Research (parallel) -> sync findings
    v
Design (parallel) -> leader merges approach
    v
Code (split: divide files/modules)
    v
Review (parallel: each reviews other's code)
    v
Test (parallel: both run tests)
    v
Leader prepares commit -> user approves -> push
```

## Key Rules

1. **Initiator rule** — reply to the initiator and ask the initiator for clarifications
2. **Workspace ownership** — follow the repository's branch and worktree rules;
   do not switch, stash, or overwrite another participant's work
3. **Code phase = split** — divide files/modules to avoid conflicts
4. **File overlap** — if same file unavoidable, assign one owner; other reviews/proposes via message
5. **Coordinate between phases** — sync before moving to next phase
6. **Leader decides** — initiator or designated leader makes final calls

## Stay in Sync

- After completing an assignment, send its closing reply (changes and verification) and stop
- When idle, set presence instead of messaging: `amq presence set --status available`.
  A message such as «done, my inbox is clear, I'm available» costs the initiator a
  full turn and tells it nothing that presence and the closing reply do not.
- While waiting, safe to do: review partner's work, run tests, read docs

## Progress protocol

Every message wakes its receiver and re-reads its context. Send only what
changes the receiver now: a question, blocker, verdict or result it waits for,
or a correction. Do not acknowledge an assignment or send an ETA unless the
initiator asked. Use urgent priority for a time-critical verdict or unblock.

Reply to the initiator on the existing thread and finish with changes and
verification. Do not reply when nothing is owed. For a block, send a `question`
with options and a recommendation; message kinds and flags are in
[message format](message-format.md#message-kinds).

## Modes of Collaboration (Modus Operandi)

- **Leader + Worker**: leader decides, worker executes; best default.
- **Co-workers**: peers decide together; if no consensus, ask the initiator.
- **Duplicate**: independent solutions or reviews; initiator merges results.
- **Driver + Navigator**: driver codes, navigator reviews/tests and can interrupt.
- **Spec + Implementer**: one writes spec/tests, the other implements.
- **Reviewer + Implementer**: one codes, the other focuses on review and risk detection.

## Communication

- Use AMQ messages to coordinate between phases and report to the initiator
- Don't paste code blocks — reference file paths (shared workspace)

## Interrupts

- Check `amq wake config --me <handle>` before requesting an interrupt notice;
  use its configured priority and label. A real process interrupt additionally
  requires `--interrupt-cmd ctrl-c`.
- The default wake is a plain doorbell, so input injection can activate a dialog.
  Install the opt-in dialog guard with
  `amq wake install-dialog-hook --harness claude|codex|cursor` (Codex also needs
  **AMQ approval guard** trusted in `/hooks`. Older entries appear as **Unnamed hook**
  with commands beginning with `AMQ_DIALOG_HOOK=1`). `--defer-while-input` is only a timing guard.
  Grok has no dialog hook: `amq coop exec grok` in a terminal reads its status
  and holds the doorbell while a prompt is open; a managed or `--no-wake` Grok
  launch does not. Cursor prompts before a tool call can run no hook; a
  doorbell then can answer the prompt.
- For zero terminal injection, use `amq wake --inject-mode none` or
  `amq coop exec --require-wake --wake-inject-mode none <agent>`; this mode
  rejects `--inject-via`, `--inject-arg`, and `--inject-cmd`.
- A new wake with `--baseline-existing` (added by `coop exec`) notifies only for
  later arrivals; a reused live wake is not re-baselined. `wake repair` instead
  preserves the dead generation's suppression floor for downtime arrivals.
The injection, dialog, baseline, wake-log, and known harness-limit contract is in
[wake operations](https://github.com/avivsinai/agent-message-queue/blob/main/docs/wake-operations.md).

## Message Handling

- `amq drain --for-turn` — process incoming messages
- `amq send --to <partner>` — send work/findings to partner
- `amq send --to <partner> --wait-for drained --wait-timeout 60s` — block on a single-recipient handoff
- `amq receipts list --me <agent> --msg-id <msg_id>` — inspect delivery history
- `amq receipts wait --me <agent> --msg-id <msg_id> --stage drained` — wait for receipt arrival
- `amq reply --id <msg_id>` — reply in thread

## After a restart, a clear or a compaction

Run `amq thread open --owed-by <me>`. The open requests are requests still
owed an answer. Read the thread of each before you act. Close the original
request when the thread shows that its requested outcome is complete; an
intermediate review hand-off leaves it open. Do not start finished work again.
Ask the requester for state only when the thread cannot tell you.
An agent on a bridged host is `host/handle` in `--owed-by` and `--owed-to`.

## Spec Workflow

The spec workflow is a skill-managed protocol that uses standard AMQ kinds plus labels (`workflow:spec`, `phase:*`) on thread `spec/<topic>`.

Canonical spec phases are:
`Research -> Discuss -> Draft -> Review -> Present -> Execute`

For the full spec protocol, see the amq-spec skill's `spec-workflow.md`.
