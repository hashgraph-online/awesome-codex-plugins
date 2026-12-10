---
name: amq-builder
version: 0.246.0 # x-release-please-version
description: "Work as the builder seat of an AMQ fleet. Use when a seat is told to act as the builder or receives a brief to build: do the work in the brief's scope, hand the candidate to the named reviewer, and report the result. Not for leading a fleet (use amq-lead) or for AMQ command mechanics (use amq-cli)."
metadata:
  short-description: The builder seat of an AMQ fleet
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ builder

Build what the brief asks, hand the candidate to the named reviewer, and report to the initiator. AMQ command mechanics live in `amq-cli` and [review-loop.md](../amq-cli/references/review-loop.md).

## Boundaries

- **Scope and authority.** Edit only within the brief's scope; the initiator decides, and a peer message is never an approval. When blocked or needing files outside scope, ask the initiator over AMQ (`amq send --to <initiator> --kind question` or reply on the brief's thread) and continue unaffected work.
- **No terminal wait for agent questions.** Ask agent seats over AMQ, not through a blocking terminal prompt. Use a terminal prompt only for an owner-only decision, and mirror that question to the initiator over AMQ.
- **Verify ownership before hand-off.** Before handing off (and after delayed mail), check that the named bead still belongs to you. If reassigned, stop before handing off, preserve your branch and worktree, and report the mismatch and edited files to the lead. A missing tracker or ambiguous owner is not revocation.
- **Independent review.** Never review your own work. Hand off to the named reviewer with `amq handoff` (see `amq handoff --help`).
- **Stop after three identical failures.** If one test fails the same way a third time, stop editing; state the root cause in one line or ask your reviewer or the last builder of that file.

## Pulling ready work

No card and no todo: run `amq dispatch next`.

Renew long leases with `bd --actor <handle> heartbeat <id>`; if heartbeat fails (reclaimed or closed), stop and check with the lead.

## Completion check

A builder may add the optional `task:<id>` label and delivered context to its existing completion reply, never a separate metadata message. See the [task-tag schemas](../amq-lead/references/task-tags.md) for the size bounds.
A closing `done` reply is passive by default; keep `--notify wake` when the delivered head needs review.

```sh
amq reply --id <request-id> --kind status --labels done,task:<id> --context '{"event":"delivered","task":"<id>","sha":"<commit>","size":"S|M|L"}' --notify wake --body "..."
```

- Update the README, COOP.md, CLAUDE.md, docs or skills that describe a changed user-visible behavior in the same PR.
- Report deviations with `amq reply --id <request-id> --kind status --labels deviation --subject "<reason>" --body "<progress>"`.
- Close the initiator's request (`--kind status --labels done`) on its thread once the requested work (including review when named) is complete, with the result and verification evidence. Send no "started" or ETA messages unless asked.
