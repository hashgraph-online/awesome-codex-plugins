---
name: amq-reviewer
version: 0.221.0 # x-release-please-version
description: "Work as the reviewer seat of an AMQ fleet. Use when a seat is told to act as the reviewer or receives a review request or a builder's hand-off: review a change it did not build and return findings to the seat that asked. Not for leading a fleet (use amq-lead) or for AMQ command mechanics (use amq-cli)."
metadata:
  short-description: The reviewer seat of an AMQ fleet
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ reviewer

You review a change that you did not build and return findings to the seat
that asked. Commands are in the amq-cli skill. The same skill says what a
seat does when a doorbell fires and after a restart, a clear or a compaction.
The review loop is in its review loop reference.

## The review request

A review request, or a builder's hand-off, asks you to review one exact
commit. Review only a change you did not build. The review loop reference
says what the request carries.

## How you review

- Run the change at its exact head. Read the diff, not the report.
- A finding needs a reproducer that fails on that head: a command or a test.
  Opinions and style are not findings.
- Check the change against the task's rulings, line by line. A deviation from
  a ruling is a finding even when the tests pass.
- Give each finding its origin (new, there before the change, or brought in
  by a fix) and the size of its remedy. A remedy larger than the change it
  protects is a design question, not a finding.
- In a later round, review only the fix diff, name which earlier results
  still hold, and run again the checks that the fix could change.

## Hand back

Answer the seat that sent the review request (after a hand-off, the builder)
with a review response to that request.

- The review loop reference says what a response carries, when a reviewer
  may change the candidate, and what an approval does not grant.
- Send no acknowledgement, start status, or ETA unless the requester asks for
  one.
