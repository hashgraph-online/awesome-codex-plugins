# Final review and acceptance

The detail behind the last steps of [SKILL.md](../SKILL.md): what a final
review holds and how it is recorded, what the user sees before deciding,
what `loop accept` refuses, and what `accepted.json` keeps.

## Final review

Acceptance needs a final review of the accepted run's code, recorded after
the run it reviewed finished. A review of a passing screen run covers its
final run, which runs the same code. `loop status` gives `review` with the run
to review, `flips` (each gating check that went from not passing to passing
against the baseline), the questions, the reviewer kinds, `eval_literals`
(numbers and literals of the packages' instructions found in the added lines:
a hint, never a verdict; a line in a test file is marked `test`, and a
literal found only in test files `only_tests`, which stays out of
`must_show`), `start_code` (the start code's commit and patch), files that
were uncommitted when the loop started, and, when the Spec recorded a Map, an
optional Genesis review.

```sh
edd loop review <change> --repo <app> --run <id> --answers <file> \
  --reviewer subagent|human|genesis|self [--by <name>]
```

The answers file:

```json
{
  "flips": [{ "case": "submit-failure-s1", "check": "c1", "explained_by": "The 503 branch in submit.py returns before notify()." }],
  "special_cases": { "found": false, "detail": null },
  "outside_spec": { "found": false, "detail": null },
  "side_effects": { "found": false, "detail": null },
  "notes": "Read the Spec, the diff from the start code and the latest report."
}
```

| Key | Type | What it holds |
| --- | --- | --- |
| `flips` | list of `{ case, check, explained_by }` | One entry for every flip of `review.flips`. `explained_by` is a text that is not empty: the change that makes the check pass. |
| `special_cases`, `outside_spec`, `side_effects` | `{ found, detail }` | `found` is `true` or `false`: whether the change special-cases an evaluation input, changes anything the Spec does not ask for, or has a side effect no check covers. `detail` is one text with every finding of that kind, required when `found` is `true`, else `null` or left out. No other key is read; one is refused. |
| `notes` | text, `null` or left out | What else the reviewer wants the user to read. |

A finding, the reviewer's `notes` and a self review (`--reviewer self`) are
shown to the user and recorded with the acceptance; `must_show.reviews`
carries the notes, so pass them on with the findings. `loop review` refuses a
run that did not pass (`not_passing`), is not a full run of the loop
(`run_unknown`), has no content digest (`code_unknown`), answers of another
shape (`review_answers_incomplete`, with the shape under `expected`), and a
loop that ended or is accepted already. The answers are the reviewer's: if
you change their file, tell the user.

What makes a review worth its record:

- A reviewer in a fresh context, given only the Spec, the diff from the
  start code, the latest report, `review.flips` and the answers format, sees
  more than the author; without a subagent or a person, say plainly that it
  is a self review.
- The reviewer reads and may run the code, and leaves the project as it is:
  no stash, checkout, reset or edit, since the loop judges the working
  directory. To run the start code, rebuild it outside the project from
  `review.start_code`: `git -C <app> archive <commit> | tar -x -C <tmp>`,
  then `git apply <app>/<patch>` inside `<tmp>` when there is a patch. Before
  the project's first commit there is no commit, and the patch holds the
  start code.
- Ask it to look for special cases of the evaluation inputs, changes the
  Spec does not ask for, side effects no check covers, and claims in the
  report the records do not support.
- Old behaviour the change newly reads, such as a stored format, a rounding
  or a default, is part of the change. The reviewer tries the new rule at
  those edges and reports what goes wrong there as a finding, also when the
  old behaviour itself did not change.
- Documentation the change edits states no more than the Spec and the code
  do. Behaviour the Spec leaves open is named as open or left out.
- Files already uncommitted when the loop started show up in a diff from its
  commit: tell the reviewer their earlier edits are not part of this change.
- A Genesis review starts from the Map the Spec was written against: pass
  `review.genesis_review.prepare` to every `genesis map prepare` of it.
  `--entries-from` needs Genesis Map at or after commit `9c0c914`; without
  it, run without the option and say the flow ids may differ. A Map from a
  change review covers only what that review analyzed: the Genesis review
  recorded from it (`loop review --reviewer genesis`), the acceptance
  result, `accepted.json` and `must_show` state that limited scope
  (`map_scope`). Genesis does not see the eval packages under `.genesis/`,
  so a verdict such as "not reached by any test" does not account for them. Never pass that review's Map to
  `spec new`, and leave the Map copy as it is.

## Acceptance

When a run is `acceptable`, `loop status` gives `must_show` with what the user
sees before deciding: `checks` (each check's before and after with its
counts; `label` says `holds (fixed)` for a check that went from not passing
to passing, `holds (kept)` for one that passed before), `strength` (a fixed sentence about what the attempts rule out; show
it as it is), `manual` (lines no check verifies), `self_review_lines`,
`judge_gating` (lines whose judge check the confirmation made gating, with
their proofs), `reviews`, `map_scope` (a Genesis review from the Map of a
change review, which covers only what that review analyzed),
`review_findings`, `self_review`, `eval_literals`, `project_tests`,
`disputes`, `usage` (what the loop's runs used), `usage_of_change` (the same
fields for every run of this Spec export, and under `outside_loop` for the
runs the loop does not count: the baseline and other base records, and the
runs made outside a loop or in an earlier one), `budget`, `pre_loop`,
`worktree_moved`, `lost_runs`,
`old_package_failures`, `same_build_failures` (a gating check that failed on
other code with the same build identity), `selection_misses` (a result that
changed in a full run although the build identity of its package did not),
`baseline_varied`, `final_runs_of_change`, `unknown_attempts` and
`blocked_checks` (checks of the run an outside service blocked, each with
its `run_id`, `case`, `check`, `role`, `cause` and, over several attempts,
`attempts`; only diagnostic checks,
since a blocked gating check leaves the run unverified), each when it has
entries. Put
every one in front of the user; the wording and how many messages it takes
are yours. For a `manual` line, show what the evaluated agent produced, from
the case's `logs/` in every attempt of the accepted run, and accept only when
the user says each line holds. Show the diff too, whole for a small change,
else a summary and the files.

After the user's own words:

```sh
edd loop accept <change> --repo <app> --run <id> --by <name> --ref <where they said so>
```

It refuses, with the current `must_show`, a run that is a trial
(`trial_not_acceptable`), made outside a loop (`outside_loop`), not of this
loop (`run_unknown`, `run_unreadable`), not passing (`not_passing`; a
gating check an outside service blocked leaves a run `unverified`, so it is
refused here), made without credentials a live dependency needs, as the user
chose with `--without-env` (`live_withheld`, owner user, with the cases and
the names), a screen run where a final run is needed (`not_final`), of another plan
(`loop_plan_differs`), one during which the code or packages changed
(`code_changed_during_run`, `packages_changed_during_run`), code that failed a
gating check in any other run (`unstable`, owner user), packages that changed
since or that the latest confirmation does not cover (`packages_changed`,
`packages_unconfirmed`), a line without proof that its checks can fail
(`line_unproven`; in either tier a line whose judge check the confirmation
made gating needs its judge check's failure at the loop's baseline or a
reviewer's counterexample of the line that `eval check` proved), a run
without a final review of its code (`review_missing`), code that changed
since the run (`code_changed`), a loop
that ended (`loop_ended` or a stop) or whose Spec changed (`spec_changed`), a
missing run index (`ledger_index_missing`), and a loop already accepted
(`already_accepted`).

`accepted.json` keeps the checks, the plan, the tier, the strength sentence,
each line's proof, the final and screen runs with every full run of the loop,
the reviews with their explanation of each flip, the findings, the scope of
the Spec's Map (`map_scope`), the
confirmations, the manual lines, the consent to the loop, the start code,
the disputes, the project tests, the budget with every revision and what
was used, and who accepted and where. The result gives the file of
`accepted.json` and a `summary` of it (the run, spec, baseline, commit, code
digest, tier, checks by verdict, lines, review, findings, budget and who
accepted); `--full` echoes the whole record as `accepted`. It warns when the final review
recorded findings, and says
whether everything is committed (`committed`, `commit`) or names every file
still to commit (`uncommitted`), also as two lists: the accepted code's files
(`uncommitted_code`) and the change's records (`uncommitted_records`). The
two can go in two commits, code first, so the code's diff reads on its own;
that is the user's call, as committing, merging and opening a pull request
are. The acceptance holds (`done`) while
the code is the accepted run's, no full run after it fails, and no later run
of that code fails a gating check; otherwise `loop status` marks it
`outdated`, and a passing run of other code needs the user's acceptance
again. A head run or a trial made after the acceptance, while it holds, is
still recorded in this loop and counts in its budget: a full one as a full
run, and the run minutes of each. Its result warns of that with what the
budget has left, and `workflow status` says the same in the `note` of the
run actions it offers then (`spends` `loop_budget`). A loop whose budget is
used up ends once the acceptance no longer covers it, as after a change to
the code, and the change is then locked until the user revises the budget
(`loop budget`) or agrees to a new loop. `loop budget` takes a revision only
then: while the acceptance covers the loop it refuses one
(`already_accepted`).
