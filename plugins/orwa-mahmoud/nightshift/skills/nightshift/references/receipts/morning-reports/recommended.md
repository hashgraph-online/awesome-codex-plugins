# Recommended — how the shift ended, what it cost, and what to read first

## When to use

Every shift, unless its profile names another. A section with nothing to report is left out.

## Sections

- **How it ended** (`shift`) — the shift, host and work target, when it started and ended, how it
  ended, the items ticked and open, the commits, the policy, and which checks ran green, were
  turned off or were unavailable.
- **Time and tokens** (`usage`) — the span, working and paused time with the reason for each
  pause, wall time, and the host's token totals by kind.
- **Items** (`items`) — one line per item with its state and its receipt, and what troubled it:
  parked decisions, snags, more than one session, paused time.
- **Review first** (`review`) — up to three items to read first, ranked by evidence problems,
  decisions, snags, sessions and the size of their change, and the command that shows every
  commit.
- **Interruptions** (`interruptions`) — revivals, API failures, stalls, usage-limit waits and how
  the shift was stopped.
- **Decisions for you** (`parked`) — each decision still waiting, in full, with the default chosen
  and how to roll it back.
- **Found but not fixed** (`snags`) — the shift's findings not fixed, each with its disposition.
- **Baseline** (`baseline`) — each tool that measured the work, with its command, environment and
  digests.
- **What changed** (`changed`) — every finding against its baseline, and one line per fix with how
  to check it again.
- **Architecture** (`architecture`) — the shift's diagram as it was left.
- **Unsupported / unmeasured** (`unsupported`) — judgement calls, unsupported checks and anything
  left unmeasured.
- **Next step** (`next`) — the open items and the last handover line.
