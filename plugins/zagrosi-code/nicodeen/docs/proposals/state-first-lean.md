# Proposal: state-first `lean`

Status: built as an opt-in mode (`plan-setup --state-first`, described in
[state-first](../../skills/implement/references/state-first.md)). It becomes the default `lean` only if it
passes the [rollout](#rollout) and the user approves. The first run of the
[session-break protocol](../../examples/evals/session-break-protocol.md), on Codex, missed all four criteria
([results](https://github.com/zagrosi-code/zagrosi-forge/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/session-break-results-2026-10-21.md)),
so step 4 applies for now. The
[first version](https://github.com/zagrosi-code/nicodeen/blob/f98ad75/docs/proposals/state-first-lean.md#evidence)
holds the evidence behind the proposal.

`lean` would keep only what a later session needs to continue: one plan file, a status per section, free-form
notes and one final integration receipt bound to the tree. A fresh session needs the next step and the reasons
behind earlier choices more than proof that bytes did not change.

## What moves

| Mechanism | Proposed `lean` | `standard` / `deep` |
|---|---|---|
| Compatibility baseline/candidate pairs | Off; run existing tests before and after and note it | Required for refactors and interface changes |
| Red checkpoint (`implement-progress --stage red`) | Optional; note the failing test | Required |
| Per-section `implement-verify` receipts | Optional | Required |
| `lint-plan`, `lint-plan-artifacts`, `lint-sections`, `traceability`, `lint-implementation-readiness` | Off | On |
| `forge-score` | Off | On for physical plans |
| Word budgets and the eight-file section limit | Guidance only | As today |
| Source-linked REQ contract | Optional IDs | Required |

[Risk triggers](../../skills/implement/references/state-first.md#risk-triggers) give a section the `standard`
mechanism; the plan stays lean.

## Fewer round trips

| Path | Today | Proposed |
|---|---|---|
| Plan | `plan-setup`, then `postflight` until it passes | `plan-setup`, which checks structure on write |
| Each section | `implement-setup` with `--section`, baseline, red, candidate, `implement-verify`, `implement-record-section` | One `implement-progress` call |
| Finish | `implement-verify`, `postflight` | One call |
| Resume | `status`, then section-specific actions | `status` |

## Compatibility

- Admitted plans keep their semantics, and nothing converts in place. To promote a state-first plan, add the
  `standard` contracts to it.
- Detached execution and team reservations stay unchanged.

## Rollout

1. Run the protocol's pilot and main run with today's `lean` (`forge-lean`, `notes`, `plain`).
2. Run it again with state-first lean as a fourth arm.
3. Make it the default `lean` only if it accepts at least as many attempts as today's lean and the `notes` arm,
   has no more regressions, uses at most half of today's lean whole-tree tokens per accepted result, and needs
   at most N + 3 helper calls for N sections.
4. Otherwise keep today's `lean` and remove only the gates the evaluation shows unused.

The user decides the budget for the pilot (12 sessions) and main run (48 sessions).
