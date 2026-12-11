# Judgment

What a check expects, what a failure points at, and what the user must hear.

## Expectations

- A check passes if and only if an observable outcome holds, after the
  scenario happened. No input, no execution and no log are not a pass.
- `expect` restates its line concretely, never stricter or broader. An
  expectation the Spec does not state makes the package `draft`; take it to
  the Spec owner.
- Mark a check that passes because something is not found
  `"absence": true`.
- A line about tone or answer quality goes to `manual` with the reason; the
  user judges it. A `judge` check may run the project's judging program for
  it; it stays diagnostic unless the user makes the line gating
  (`eval confirm --judge-gating CASE:THEN`), which then needs a `faithful`
  verdict and a proof that the judge can fail.
- Two to four lines that can only fail together may share one gating check
  in `then_group`; the user decides, and each line still needs its own proof.
- A `code_test` check runs a program under `tests/code/` against the code; its
  counterexample is a code patch. The user is told it tests code directly.

## Common faults

- a count that reads 0 when the evidence is missing;
- a check that runs the program or makes its own evidence (the probe catches
  it), or reads evidence the program could write;
- a check that matches another run's leftovers, a stale version, a negated
  record or an empty result, or rejects an equivalent form;
- a check that decides by words in free text, or accepts a value found
  outside its own record;
- a stand-in that answers every request the same, or does the work the line
  is about;
- a line said to be covered elsewhere or "once connected" when nothing checks
  it: say so under "Not covered" in `Task.md`;
- a 401, 403, 429, CAPTCHA, login wall or missing credential read as `fail`
  instead of `blocked:`.

## A failed eval check

Read `checks/<case>/<fixture>/logs` and `checks/<case>/_probe/logs`.

| Failure | Points at |
| --- | --- |
| the positive fixture got `fail` or `unknown` | the rule, `happened`, the seed data or the fixture script |
| `near_miss_failed` | the rule: too loose when a mutation expected to fail passed, too strict when one expected to pass failed |
| the probe judged a result | a check that decides without evidence of the run |
| a reviewer's counterexample did not get `fail` | the check misses what the line rules out |
| an execution error | the environment: a stand-in that does not start, an image, the compose file |

Send the worker of the check's group one fix naming the check, the evidence
and the file. After two failed fixes of the same failure, give it a stronger
model.

## What the user must hear

Before the user confirms, put `eval review`'s `must_show` in front of them:
the lines with their checks, verdicts and proofs, `must_decide`, the run plan
and tier (`open_network` for packages that can reach any host), dependencies
and how each live one is reached (`external_access`), and the choices under
"Choices made here". The wording is yours. While you write, say:

- the scenarios moved to `out_of_scope` as branches, and that they are not
  tested;
- a line left to the user, and why; an expectation the Spec does not state;
- each live dependency: how it is reached, what a run may change, any risk
  under its terms, and which host variables runs need the user to allow;
- that a run without a credential is refused unless the user names it with
  `--without-env`, and is never a pass;
- that `eval check` did not run the program (`live_not_contacted`);
- that a stand-in model tests the code around the model, not its answers;
- whether a verdict comes from a self-review.

A `confirmed` package status, the user's confirmation of the checks and a
runnable package are three different things.
