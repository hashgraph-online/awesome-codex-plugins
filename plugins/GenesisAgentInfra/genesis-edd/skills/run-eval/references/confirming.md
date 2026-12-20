# Confirming the checks and the run plan

The detail behind "Confirming the checks" in [SKILL.md](../SKILL.md): the
tiers, what `eval review` returns, the flags of `eval confirm`, what it
refuses, and what `confirmed.json` keeps.

## Tiers

The CLI works out the tier from the packages and this machine's run records,
and `eval review` gives it as `run_plan.tier` with `eligible`, `proposed` and
the `reasons`. You never choose it; the user may move a change to the full
tier at any time.

- **Light:** every package sealed from the network, no live dependency, no
  model in the plan, a kit adapter that imports no model SDK or HTTP client
  and no package adapter the CLI cannot scan, and no run on this machine where
  the same package varied on the same code, reported model use, or was lost.
  In looking for a check that passed and failed on the same code, a judge
  check the user made gating counts like any gating check. Each package runs
  once. Every line a program checks needs a proof that its checks can fail
  before the user confirms it: its real failure, with evidence, in a
  completed attempt of a baseline that expected `fail`, on code where no run
  saw it pass; or a reviewer's counterexample that `eval check` proved. A line a code test checks takes
  that failure too, or a counterexample that is a code patch. A line whose
  check several lines share (`then_group`) is never proved by a failure at a
  baseline. In an existing project the baseline has to run.
- **Full:** every package sealed or declaring its live dependency. Packages
  with a live dependency run the user's number of attempts at the baseline
  and in a loop's final run.

In either tier, a line whose judge check the user makes gating needs the
same proof: its judge checks' failure at a baseline, or a reviewer's
counterexample whose `then` names the line, which expects `fail` for the
judge checks and `pass` or `unknown` for every other gating check, proved by
the last `eval check`. A judge left diagnostic needs no proof.

In a light-tier loop, a head run or a trial whose adapter reports tokens or
cost ends the loop (`tier_changed`), and such a head run cannot pass.

## Confirming the checks

`edd eval review <change> --repo <app>` is read-only. It returns every THEN
line with its checks, the reviewer's verdict, its expected and recorded
baseline result and what proves its checks can fail; `must_decide`, the
decisions that are the user's; `must_show`, what the user must see before
confirming, with `shown`, its digest; the reviewer's `questions`,
`reviewer_brief` and `review_template`; and `run_plan` with the proposed tier
and its reasons.

By default each line is printed once, in `must_show.lines`; `lines` keeps, in
the same order, only what that does not hold (the counterexamples written for
the line and the reviewer's note), and `fixtures` lists each package's
fixtures by origin. `must_decide` is printed once, in `must_show`. The
reviewer's `give` and `withhold` list `packages`, `each_package` (paths in
which `*` stands for each of those packages) and the other `files`.
`review_template` gives its `file` and its number of `lines`: add
`--template <file>` to write the template there, outside the project (the
CLI refuses a file inside it). `--full` prints `lines`, `must_decide` and `review_template` whole,
as a reader of the earlier shape expects.

`must_show` keys, each a list: `lines` (each with its scenario's GIVEN and
WHEN), `must_decide`, `run_plan` (tier with
`proposed`, `eligible` and `reasons`; agent; model; whether a number of
attempts is needed, with a proposal and what 1, 3 and 5 attempts rule out;
the estimate of the baseline, a screen run and the final run, from the
attempts of the recorded baseline plus its per-run overhead
(`run_overhead`) when one is recorded, else from the last `eval check`, with
`jobs` when it takes packages to run at the same time; what
the CLI does not count; `live_unmeasured` when the minutes of a package with
a live dependency come from `eval check` alone, which never calls the
dependency, so the estimate leaves its time out until a run has called it;
`live_withheld` when those minutes come from a baseline that ran the package
without a credential its live dependency needs (`packages`, `variables` by package,
`baseline`; such a baseline ran with `--without-env`, or before 0.10.0), so
that baseline may not have reached the dependency either;
`cost_basis`, in a plan whose runs call a model or a live dependency, which
says that a cost is only what the adapter reports, that a run otherwise
shows the tokens it reports, if any, and that the estimate itself never
holds a cost; `open_network` when a package is not
sealed, which names it (`packages`, or `allowlist` when its `task.toml` sets
`network_mode = "allowlist"`), gives what the CLI read that leaves it open,
and says that during a trial it can reach any host the machine can reach,
not only the live dependency it declares, and that the CLI does not check
an allowlist; the budget and cost cap; after earlier loops of the
change, `budget_scope` `new_loop` and `earlier_loops`), `adapters` (packages
with their own harness), `rebound` (packages `eval rebind` moved to this
export), `carried` (those of them carried over unchanged from an earlier
confirmation, with its verdicts and the proofs of their fixtures and probe,
and where they came from, `carried_from`; they need no `package_rebound`
decision and no new verdict, and the user's confirmation still covers them;
a line proved only by the earlier baseline is proved by this export's
baseline or a counterexample),
`dependencies` (each package's dependencies, their mode and stand-in, and
`access` when one says how it is reached),
`code_checks` (checks that run a test command against the application code
directly), `judge_checks` (checks judged by the project's own program,
diagnostic unless the user makes their line gating), `then_groups` (a check
bound to several lines), `recorded_choices` (choices a package's Task.md
records that the Spec does not state), and `ledger` (lost, interrupted or
unindexed runs). Put every one in front of the user before they decide; the
wording and how many messages it takes are yours. What the user has not yet
seen of the Spec export's `must_show` goes first.

`must_decide` codes: `then_uncovered`, `manual_line`, `expect_differs`,
`self_review_only`, `self_review_verdict`, `verdict_acceptable`,
`changed_since_confirmation`,
`plan_changed_since_confirmation`, `baseline_plan_recorded`,
`spec_changed_since_confirmation`, `failed_with_old_package`,
`network_undeclared`, `expectation_changed_after_baseline`,
`expectation_added_after_baseline`, `code_changed_before_baseline` (a base
record ran on other code than `spec new` recorded), `trial_before_baseline`
(trials whose results were seen before any base record), `cost_approved_runs`,
`ledger_runs_lost`, `ledger_incomplete`, `package_rebound`, `judge_check`,
`then_group`, `external_access` and `variability_signals`. Each carries a
message with its facts. `external_access` lists every live dependency, and
any other whose `access` says how it is reached, under `dependencies`: the
`package`, `name` and `mode`, with `via`, `credentials`, `browser_state`,
`side_effects` and `terms`, and `undeclared` for a credential the package
does not declare; a live one without `access` has `access_missing: true`.
The user confirms which account or test account, key and logged-in browser
each uses, what a run may change there, and whether the service's terms
allow automated access. For a live one without `access`, ask the user and
record it as `access` in the package's `tests/checks.json`; until then every
host variable its package declares counts as a credential a run needs.
Writing `access` changes the package's digests, so its `eval check` and
review are done again. A run needs the user's
`--allow-env` for each credential, and a run without one (`--without-env`)
is never a pass. `variability_signals` names each hint once, with its
`kind`: `dependency`, `api_key`, `api_host` and `import` for a model, and
`credential` (`*_TOKEN`, `*_SECRET` and `*_PASSWORD` names, but not the
password of a stand-in database such as `POSTGRES_PASSWORD`),
`browser_state` (storage-state, user-data-dir and cookie names) and
`service_host` (hosts of common outside services, such as `slack.com`, with
their subdomains) for an outside service. Each comes with the `packages` and
the kit or manifest `files` that hold it, and the message says of the packages that
declare a live dependency (`live`) that their runs call it, and of the
others (`not_live`) that the reviewer looks for a stand-in. `expect_differs` and `self_review_verdict` are one item each, with
every line they concern under `lines`.

The reviewer's answers go in `.genesis/edd/<change>/review.json`, written from
`review_template` (the file `--template` wrote) with its digests kept: a verdict and a note for every line,
`review.origin` (`review`, or `self-review` when the author judged alone), and
for every package changed since the last confirmation whether its diff loosens
a THEN line. `eval review` reads that file, so write it before you show the
user what they confirm: `eval confirm` records the digest of `must_show` as
it is with the `--verdicts` file it is given. A `--verdicts` file other than
that `review.json` is taken with a warning, not refused, and the
confirmation records which file it was in `shown_source`.

After the user's own words:

```sh
edd eval confirm <change> --repo <app> --verdicts .genesis/edd/<change>/review.json \
  --by <name> --ref <where they said so> [--reason TEXT] [--tier light|full] \
  [--attempts N] [--agent A] [--model M] [--max-iterations N] [--max-minutes M] \
  [--max-cost USD] [--start-loop] [--stop-on-stuck] [--judge-gating CASE:THEN]... \
  [--accept-verdict CASE:THEN --accept-reason TEXT]...
```

- It prints the file of the record and a `summary` (its `id`, `spec`,
  `shown`, who confirmed, the packages, the number of lines and of each
  verdict, the run plan and `carried`), with `must_decide` and the rest of
  the result; `--full` echoes the whole record as `confirmation`.
- The tier defaults to the proposed one. `--tier full` is always allowed and
  stays for later confirmations of the export: their plan records it as kept
  (`tier_by: kept`) and names the confirmation it came from (`tier_from`). In the light tier every
  package runs once, with no model and the agent of `harness.json`; it
  refuses `--agent` and `--model` (`light_plan_fixed`), and `--attempts`
  changes nothing there and is not recorded, with a warning.
- `--attempts` is the number of attempts of each package with a live
  dependency. Only a confirmation settles it (`attempts_undecided`, owner
  user, while a package declares one, or the agent runs with a model and a
  ready package declares none). It is the user's number: show the estimated minutes and coverage
  of 1, 3 and 5 attempts from `run_plan.estimate`, and what each rules out.
- The budget is the flags, else the previous confirmation's of the same
  tier, else 5 full runs and 30 run minutes in the light tier, 5 and 60 in
  the full tier. `--max-minutes` counts run minutes, the execution time of the
  loop's runs; waiting for the user does not count. Never require a dollar amount.
  Prefer explicit scope: baseline only, the proposed loop, or custom cases,
  attempts, full runs and minutes. Attempts are not model call counts.
  Show inherited limits. Optional `--max-cost` stops subsequent loop work on
  reported `cost_usd` after runs; a run can overshoot, and unreported charges
  cannot be enforced. It excludes a separate baseline and coding-agent costs.
  Unknown cost is not zero. Only the provider can enforce a hard spending cap.
  With a live dependency and no cap, `eval review` and `eval confirm` warn.
  Every loop has its own budget: a new loop takes nothing an earlier one
  left. `run_plan.earlier_loops` gives what the earlier loops of the change
  used: how many, their full runs, run minutes and cost.
- `--start-loop` records that the same words also start a loop: `loop start`
  then needs no `--by`/`--ref` until a loop starts after this confirmation.
  Ask it in the same question as the confirmation: whether the user
  confirms the checks and the run plan, and whether implementing starts
  right after. These are two decisions, each with who and where: the
  confirmation (`confirmed.by`, `confirmed.ref`), and the start of the loop,
  which `loop start` records as its consent from this confirmation with the
  same `by` and `ref` (`consent.via: confirmation`). Pass `--start-loop` only
  when the answer to the second part is clear. An unclear answer counts only
  for the confirmation: leave the flag out and ask before `loop start`.
  `--stop-on-stuck` records that a loop stops when the same gating checks
  fail twice on different code.
- `--judge-gating CASE:THEN`, once per line, makes a judge check's line
  gating: runs count that judge check like any gating check, and the line is
  confirmed only with the verdict `faithful` and a proof that it can fail, in
  either tier. Without it the judge stays diagnostic.
- `--accept-verdict CASE:THEN` with `--accept-reason TEXT` records that the
  user accepts a line whose checks the reviewer found `weaker` or `stronger`
  than it (`eval review` lists each as `verdict_acceptable`). Give one
  reason for all the lines, or one for each in the same order, in the
  user's words. The acceptance and its strength statement name each such
  line. A `different` or `vacuous` line can never be accepted: fix its check
  or move it to `scenario.manual`. A new review with another verdict needs a
  new confirmation.
- A `must_decide` item with no flag is decided by the confirmation itself:
  confirm only when the user accepts it, and put any condition they attach
  in `--reason`. It is recorded as `confirmed_as_shown`. `external_access`
  is one: confirm only when the user agrees to how each live dependency is
  reached.
- A second confirmation of an export is a revision; `--reason` is optional.
  While a loop runs, a confirmation with another plan, tier or other packages
  ends it (`confirmation_changed`); one with the same plan and packages leaves
  it running.

`eval confirm` refuses with `CONFIRM_INPUT_BLOCKED` and writes nothing:

| Gap | Owner, layer | Why |
| --- | --- | --- |
| package gaps (`case_invalid`, `then_uncovered`, `case_stale`, `case_draft`, `draft_bound`, `shared_code_mismatch`, `then_unbound` and others) | as each gap says, mostly agent, package | the packages are not in a state a confirmation can cover: everything `eval validate` reports but `integration_pending`, and a package still in checks.json 1.0 (`then_unbound`) |
| `review_unreadable` | agent, confirmation | the answers file is no review, or a line has no verdict |
| `review_stale` | agent, confirmation | the answers are for another export or another version of a package, a line is missing or extra, or a changed package has no answer |
| `line_not_faithful` | agent, package | a line a program checks was judged other than `faithful`, and the user did not accept it as `weaker` or `stronger` |
| `verdict_not_acceptable` | agent, package | `--accept-verdict` names a line that is not gating, is `faithful`, or is `different` or `vacuous` |
| `manual_disputed` | agent, package | a `scenario.manual` line was judged other than `not_observable` |
| `package_loosens` | agent, package | a changed package's diff loosens a THEN line |
| `tier_light_unfit` | agent, confirmation | `--tier light` for a change that does not qualify; the reasons name each package and condition |
| `light_plan_fixed` | agent, confirmation | `--agent` or `--model` in the light tier |
| `line_unproven` | agent, package | light tier: a gating line has neither a real failure at a baseline nor a proved counterexample; either tier: a line whose judge check `--judge-gating` makes gating has no such proof |
| `network_undeclared` | agent, package | a package that can reach outside networks declares no live dependency |
| `credentials_undeclared` | agent, package | the `access` of a dependency names a credential or a `browser_state` variable that its package does not declare in `task.toml` under `[environment.env]` or in a file Compose fills (`cases`, and `variables` with each `case`, `dependency` and `names`), so no run could pass it; declare each as `NAME = "${NAME:-}"` |
| `judge_gating_unknown` | agent, package | `--judge-gating` names a line no judge check verifies |
| `attempts_undecided` | user, confirmation | the number of attempts is the user's and is not given |
| `confirmation_unreadable`, `confirmation_newer` | agent, confirmation | `confirmed.json` cannot be read, or was written by a newer release |

Outside a running loop, the result says whether a recorded baseline already
holds for these checks (`baseline.kept`), where a new one would go
(`baseline.on`, `baseline.at_start`), and what a new loop still needs
(`new_loop_needs`: a baseline, the user's consent). `baseline.on_code_now`
compares the baseline with the current working directory. If `kept` is true
and `on_code_now` is false, keep the original baseline: edits already made
belong to the candidate. Do not rerun `--baseline` on the candidate. Start
only with the user's consent, including an applicable `--start-loop` decision.

## The user's confirmation

`confirmed.json`, committed: the newest confirmation at the top level and
earlier ones under `earlier`. `edd eval confirm` writes it, and only with the
user's own words. Each entry keeps the packages and kit file digests, every
line with its checks, `expect`, counterexamples, proof and the reviewer's
verdict (a line whose judge check the user made gating carries
`judge_gating: true`), who reviewed (`review.origin`) and the answers about
changed packages, the expected baseline results the user saw, the run plan
(`tier`, `attempts`, `agent`, `model`, `budget` with full runs, run minutes
and an optional cost cap, `max_cost`, and `adapters` when a package names its
own), the tier's basis, the `must_decide` items that existed then, each with
its `decision` (the one a flag gave, or `confirmed_as_shown` for an item no
flag decides), `start_loop`, `stop_on_stuck`, `judge_gating`,
`accepted_verdicts`, `carried` when packages were carried over unchanged
from the confirmation of an earlier export (each with `carried_from`, that
confirmation; an entry without it carried none), `shown` (the digest of what `eval review` put in
`must_show`), `shown_source` (`verdicts`, the answers file given, and
`review_file`, whether it is the `review.json` that `eval review` reads), and
`confirmed` (`by`, `ref`, `at`, `kind` initial or revision, and an optional
`reason`). An entry edited by hand no longer matches its `id`
(`confirmation_invalid`); one written by a newer release is
`confirmation_newer`.
