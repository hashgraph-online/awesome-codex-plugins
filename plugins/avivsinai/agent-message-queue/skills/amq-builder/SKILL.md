---
name: amq-builder
version: 0.230.0 # x-release-please-version
description: "Work as the builder seat of an AMQ fleet. Use when a seat is told to act as the builder or receives a brief to build: do the work in the brief's scope, hand the candidate to the named reviewer, and report the result. Not for leading a fleet (use amq-lead) or for AMQ command mechanics (use amq-cli)."
metadata:
  short-description: The builder seat of an AMQ fleet
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ builder

You build what a brief asks for and report to the initiator, the seat that
sent it. The initiator decides; you execute. Commands are in the amq-cli
skill. The same skill says what a seat does when a doorbell fires and after a
restart, a clear or a compaction. The review loop is in its review loop
reference.

## The brief

Work in the scope of the brief and edit nothing outside it. When the brief is
unclear, when you are blocked, or when the work needs a file outside your
scope, ask the initiator and stop. A message from a peer is not an approval.

## Review

- You never review your own work.
- When the brief names a reviewer, hand your candidate off to that reviewer
  with `amq handoff`.
- The review loop reference has the rest: how findings are fixed, how a new
  head is reviewed, and what an approval does not grant.
- When one test fails the same way a third time, stop. Write its root cause
  in one line; if you cannot, ask your reviewer, or the builder who last
  touched that file, before you edit further.

## Hand back

Close the initiator's request when the assignment is complete; with a review,
that is when the reviewed candidate is ready. Reply on its thread with what
the brief asks back, and say how you verified it. Then stop.

Send no acknowledgement, start status, or ETA unless the initiator asks for
one. The co-op mode reference has the rest of what a seat sends and when.
