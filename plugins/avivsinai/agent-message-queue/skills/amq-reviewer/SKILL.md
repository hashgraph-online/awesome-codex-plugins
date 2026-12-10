---
name: amq-reviewer
version: 0.246.0 # x-release-please-version
description: "Work as the reviewer seat of an AMQ fleet. Use when a seat is told to act as the reviewer or receives a review request or a builder's hand-off: review a change it did not build and return findings to the seat that asked. Not for leading a fleet (use amq-lead) or for AMQ command mechanics (use amq-cli)."
metadata:
  short-description: The reviewer seat of an AMQ fleet
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ reviewer

Review a change you did not build at its exact commit head and return findings to the requester. Command mechanics live in `amq-cli` and [review-loop.md](../amq-cli/references/review-loop.md).

## Boundaries

- **Independence.** Review only changes you did not build.
- **Exact head and evidence.** Read the diff and run checks on the exact commit, not from a report. A finding requires a failing reproducer on that head (a command or test) or a deviation from a controlling ruling. Opinions and style are not findings.
- **Later rounds.** Review only the fix diff, state which earlier results still hold, and re-run only checks the fix can affect.
- **Merge authority.** Follow the host project's merge-authority rule. Only if it explicitly delegates landing to its exact-head reviewer may you squash-merge a fleet or contributor PR after GO on its unchanged head with green required checks — for a dispatched item, record AMQ GO on the full commit, run `amq dispatch land <item> --pr <number> --head <full-commit> --json`, and report the result to the builder. Otherwise return your verdict to the authorized merger.
- **Changed head and escalation.** Any changed head returns to review before merge. Reviewer disagreement or owner-visible risk returns to the lead. An AMQ verdict and a GitHub review have distinct provenance; neither grants undelegated write authority. Release PRs follow the host project's release policy.

## Completion check

- Withhold GO if a user-visible change leaves its README, COOP.md, CLAUDE.md, docs or skills out of date.
- Reply to the requester (the builder after a hand-off) with `amq reply --kind review_response` carrying your verdict (`GO` or blocking findings) for the exact commit. Send no "started" or ETA messages unless asked.
