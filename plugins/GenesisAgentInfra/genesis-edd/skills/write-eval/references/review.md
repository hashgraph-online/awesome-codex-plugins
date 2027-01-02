# Reviewing the checks

A second reader tests the checks against the Spec before the user confirms
them. A loop compares every run with the confirmed checks.

## Who reviews

The reviewer is a fresh context on the host's main model, started with its
group's `briefs/review-<n>.md` (written by `eval plan`) or `eval review`'s
`reviewer_brief`, and nothing else. A person or two reviewers is fine too.
Whoever did not write the checks is `review`; say who in `review.note`. When
you review alone, mark what you write `self-review`, never `review`; the user
is told (`self_review_only`, `self_review_verdict`).

For a line that needs a counterexample fixture, the reviewer writes it from
`reviewer_brief.give` before reading what `withhold` lists (the verifier
code, `Task.md`, `checks/`, `runs/`, `review.json`); a reviewer who has read
those writes only verdicts. Rules in `checks.json` are given from the start.

## Verify delivery

A reviewer task ending is not proof that it reviewed anything. Give a scoped
brief with the change, assigned lines, allowed files and required output
paths. If it reports that the payload was omitted or files are unavailable,
deliver a small readable brief or file containing only `reviewer_brief` and
its allowed context, and retry within the authorized task. Do not send the
whole development transcript or reveal withheld material to repair delivery.

Wait for the actual artifacts. Check that counterexamples exist and are
proved before sending the verdict-phase material. Then inspect `review.json`
and rerun `eval review`: `delivery.state` must be `ready` for the current
Spec, package digests and every required answer. `missing`, `invalid` and
`stale` name unfinished work. A ready delivery can still contain an adverse
verdict; the confirmation gates continue to enforce that verdict.

If independent review remains unavailable after bounded recovery, disclose
that limitation. If completing a separate self-review, mark it `self-review`
and show that fact to the user. Never convert a missing independent review
to `review`, fill in verdicts on a reviewer's behalf, or claim that a task's
completion status establishes delivery. Final code review follows the same
artifact rule: record actual answers for the code being accepted.

## Challenge each gate

Read the bound THEN/AND, its prerequisites and the **expanded** rule.
Generated near misses test predicates that exist; they cannot tell you
which predicates the author forgot. A `Filtered count` warning points to
one such risk. Even without that warning, check alternate routes and
multiple recipients in one request. For each line, try both directions:

- **Would a violation pass?** Keep the valid request and add a prohibited
  write to another target, a copy or a broadcast. Keep the expected words
  but truncate the rest or append unapproved text. Leave the exit code and
  final state unchanged but move an attempt before its prerequisite. The
  affected gate must fail when the line forbids that change. A failure of
  another line, or `unknown` from broken evidence, does not establish this.
- **Would a valid result fail?** Change an incidental field, omit an optional
  report or use another permitted encoding. Ask which words of this line or
  its incorporated contract require each predicate. A sample ID, preferred
  method or another line's outcome is not a requirement here. Keep separate
  obligations on their own lines. A diagnostic covers no line; never demote
  a required check to clear a failure.

When reviewing a handoff, try a correct recommendation followed by a
decision to defer. Compare the reported recommendation with the original
proposal and the decision with the user's reply. A deferred decision can
leave the recommendation intact. Read attempts from the complete operation
trace, including rejected requests, and effects from the service's records.
Keep these facts separate even when the application uses a single field.

When the user sees advice, test a correct numeric field paired with incorrect
prose, then reverse the mismatch. For example, a service might require a count
below 10. Would a field containing 9 let “retry at 10” pass? If the contract
defines an exact rendering, check the whole visible output against that
contract. Otherwise route the meaning of independent prose to a judge or
human review. Distinguish omitted optional advice from missing evidence
and from an explicit unsafe instruction.

These are review questions, not extra candidate actions. Give the concrete
counterexample in the verdict if a gap remains. For a [control audit](commands.md#control-audit),
use the verifier's actual results on isolated copies, not predicted grades.

## Which lines need a counterexample

- A line whose every gating check has a `rule`: none. The generated near
  misses prove it can fail (proof `near_miss`).
- **Full tier:** every other line a program checks.
- **Light tier:** every other line without a real failure at the baseline.
  A baseline failure proves a line when every gating check of the line
  failed with evidence in a completed attempt, on the package as it is, every
  baseline of this export expected `fail`, no run on that code passed it,
  and no check of the line is shared with another line.
- A line in a `then_group` check always needs its own, naming it in `then`.
- In a new project every such line needs one: the baseline runs on a
  skeleton and proves nothing.
- A manual line needs none, unless the user makes its judge gating
  (`--judge-gating`); then it needs a baseline failure of the judge or a
  counterexample, in either tier.

`eval review` lists them in `reviewer_brief.lines`, and each line's proof so
far in `must_show.lines[].proof`.

## What counts as a counterexample

A fixture with `origin` `review` (or `self-review`) whose `expect` names
every gating check of the package (a script may leave out another line's code
test), `fail` for the checks of its line and `pass` or `unknown` for the
others, `then` naming the line when given. A line a code test checks needs a
code patch. An author's fixture never counts. If it does not get `fail`, fix
the check, never the counterexample.

## Verdicts

| Verdict | The checks of the line |
| --- | --- |
| `faithful` | pass exactly when the line holds |
| `weaker` | also pass for some results the line rules out |
| `stronger` | also fail for some results the line allows |
| `different` | check something else |
| `vacuous` | cannot fail, or cannot pass |
| `not_observable` | no program can judge this line |

`eval confirm` takes `faithful` for a line a program checks; `weaker` or
`stronger` only when the user accepts the line as it is with a reason
(`--accept-verdict`); never `different` or `vacuous` (`line_not_faithful`).
A manual line takes only `not_observable` (`manual_disputed`). Write the note
of a `weaker` or `stronger` verdict as a concrete counterexample: the result
the check lets through, or rejects, that the line does not. Say in
`review.note` whether every check that passes on something not found carries
`"absence": true`.

## review.json

`.genesis/edd/<change>/review.json`. In the journey flow each reviewer
fills its group's `.genesis/edd/<change>/review/<n>.json`, a template
`eval plan` writes inside the project, and `edd eval review <change>
--combine` merges them into `review.json`, listing lines still `unanswered`.
Otherwise write it from the file `eval review <change> --template <file>`
writes (outside the project). Keep each digest as the template gives it.

If two scenarios in a package use the same THEN or AND text, the template
includes `requirement` and `scenario` on those lines. Preserve both fields
and review each scenario separately, even when the expected result is the
same. For older grouped reviews missing these fields, run `eval plan` again,
have an independent reviewer answer the affected lines and run
`eval review <change> --combine`. Check that each answer names its own
scenario before requesting an upload preview.

```json
{
  "schema_version": "1.0",
  "spec": "sha256:<handoff id>",
  "review": { "origin": "review", "note": "A fresh subagent reviewed the rules from briefs/review-1.md." },
  "lines": [
    { "package": "journey", "then": "审批人收到一条通知",
      "run_digest": "sha256:...", "verdict": "faithful", "note": "One POST /messages to the approver; a second one fails." }
  ],
  "packages": [
    { "package": "journey", "run_digest": "sha256:...", "loosens": false, "note": "The diff only adds seed data." }
  ]
}
```

A verdict holds while what its package checks is unchanged (`carried` in the
template); a new fixture does not change it. `packages` answers, for each
package changed since the last confirmation, whether its diff loosens a THEN
line; before the first confirmation there is none. `questions` lists only
what is unanswered; your own `self-review` answers stay questions.

## eval review

`edd eval review <change>` is read-only and needs the current export. It
returns:

- `must_show`: what the user sees before confirming: `lines` (with GIVEN,
  WHEN, checks, verdict, proof), `must_decide`, `run_plan` (tier and reasons,
  attempts, minute estimates, `not_counted`, budget, cost cap,
  `open_network`, `live_unmeasured`, `live_withheld`, `cost_basis`),
  `adapters`, `rebound`, `dependencies`, `code_checks`, `judge_checks`,
  `then_groups`, `recorded_choices`, `ledger`, and `carried` packages that
  keep an earlier confirmation's verdicts. Tell the user each in your own
  words, with your estimate of what `not_counted` names.
- `must_decide`: the user's decisions, each with a code and message:
  `then_uncovered`, `manual_line`, `expect_differs`, `then_group`,
  `judge_check`, `self_review_only`, `self_review_verdict`,
  `changed_since_confirmation`, `plan_changed_since_confirmation`,
  `spec_changed_since_confirmation`, `package_rebound`,
  `baseline_plan_recorded`, `expectation_changed_after_baseline`,
  `expectation_added_after_baseline`, `code_changed_before_baseline`,
  `trial_before_baseline`, `cost_approved_runs`, `failed_with_old_package`,
  `ledger_runs_lost`, `ledger_incomplete`, `network_undeclared`,
  `external_access` (ask how a live dependency without `access` is reached,
  `access_missing`), and the hints `variability_signals`, which decide
  nothing.
- `questions`, `reviewer_brief`, `review_template`, `confirmation`,
  `current`, `gaps`, `warnings`, `confirm` (what a confirmation needs).

## Confirming, revisions and loops

`eval confirm` records the user's confirmation of the checks and run plan,
only after their own words; run-eval explains it
([run-eval/references/confirming.md](../../run-eval/references/confirming.md)).
A package changed after confirmation is a revision (a new fixture alone is
not): prove it, review its diff, and confirm again, telling the user what
changed and why. A package change ends a running loop (`packages_changed`),
and so does a confirmation with another plan, tier or packages
(`confirmation_changed`).
