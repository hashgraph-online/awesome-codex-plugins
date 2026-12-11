# Judgment: writing checks and environments

How to decide what a check expects, where its evidence comes from, what a
failed `eval check` points at, and what goes in the kit. Also what the user
must hear while you write packages.

## Judgment

**Expectations.** Start each check from one sentence: pass if and only if an
observable outcome holds. A check needs the scenario to be triggered and the
relevant activity fully observed. No input, no execution and no log are not a
pass. A check does not say whether it should pass before the change; that is
declared for a baseline in `baseline-expectations.json`.

**Checks that assert absence.** Mark a gating check `"absence": true` when
it passes because something is not found, such as "no success notice was
sent". Such a check passes on missing evidence unless its verifier tells
"none sent" from "nothing could be read". The probe never runs the
scenario, so in the full tier the package needs a fixture that runs the
scenario, leaves the evidence missing or from another run, and expects
`unknown`. The reviewer checks that every such check carries the mark.

**Lines a program cannot judge.** A line about tone or answer quality goes in
`scenario.manual` with the reason, and the user judges it at acceptance. A
judge check (`kind: judge`) may run the project's own judging program for
such a line. Its result stays diagnostic, and needs no proof, unless the user
makes the line gating when they confirm
(`eval confirm --judge-gating CASE:THEN`). A line made gating that way is
confirmed only with a `faithful` verdict and a proof, in either tier, that
its judge check can fail: its failure at a baseline, or a reviewer's
counterexample whose `then` names the line, which expects `fail` for the
judge checks and `pass` or `unknown` for every other gating check, proved by
the last `eval check`. `loop accept` holds that line the same way.

**Lines that can only fail together.** Prefer one line per result in the
Spec. When two to four lines of a scenario truly can only fail together, one
gating check may name them in `then_group`. The user then decides whether
they belong together (`then_group` in `must_decide`). Each line still needs
its own verdict and a counterexample that breaks it alone. A failure of a
check that several lines share, at a baseline, never proves any of them.

**Code tests.** A check of `kind: code_test` runs a test program frozen in
the package, under `tests/code/`, against the application code in the
container, with no adapter. The probe does not hold it to `unknown`. Its
counterexample is a code patch; a script fixture never counts for it. In the
light tier its failure at a baseline proves its line too. The user is told
that it tests code directly.

**Dependencies.** Keep the program's own code and interfaces as production
has them. Replace the service or data behind an interface. A stand-in may
replace a model when the scenario tests the code around it. When the result
depends on the model's reply, a prompt or the model configuration, the model
is `live`. [environment.md](environment.md) covers how to choose.
A live package is on a public network and takes its key from the user's
machine as a host variable; [harbor-live.md](harbor-live.md#network) says
what the user is told about the first, and
[harbor-live.md](harbor-live.md#host-variables) how to declare the second
so that `eval check` needs no key. How each live dependency is reached goes
in its `access`, which the user confirms
([environment.md](environment.md#how-a-live-dependency-is-reached)).

**Evidence.** Read final state from the service or the store the program
wrote to. Never read the program's own account of what it did as evidence
of any effect other than the reply itself. A line about the reply, such as
what a command prints, its exit status or an agent's answer, reads it from a
recorder the program cannot reach
([verifier.md](verifier.md#when-the-reply-is-the-outcome)). Map
each check to `pass`, `fail` or `unknown` as
[verifier.md](verifier.md) describes. The common faults are
these:

- a count that reads 0 when the log is missing;
- a verifier that runs the program itself, which the probe catches;
- evidence the agent could write;
- a check that also matches another run's leftovers;
- a check that reads a 401, 403 or 429, a CAPTCHA, a login wall or a
  missing credential as `fail`. Mark it blocked, with evidence that starts
  with `blocked:` and the cause
  ([verifier.md](verifier.md#three-results)), unless the program's own
  request is what is wrong.

**A failed `eval check`.** Read `checks/<case>/<fixture>/logs` and
`checks/<case>/_probe/logs`. Each kind of failure points at a fault of its
own:

- A fixture that got another result than it expects shows a fault in the
  verifier, the environment or the fixture script.
- A reviewer's counterexample that does not fail shows a verifier that misses
  what the line rules out.
- A probe that judged a result shows a verifier that decides without
  evidence of the run.
- An execution error usually points at the environment.

**Kit or package.** Put a file in the kit when a second package would
otherwise repeat it. Keep one package's exact input, expected results and
scenario settings in the package. Record in `PROJECT.md` how the program
starts, each dependency and its stand-in, where evidence is read, and the
traps you met. It says how the program is started and what it writes where,
never how a check judges it: no expected value, comparison or tolerance, and
not which check reads what. `eval review` gives the file to the reviewer,
who reads it before writing counterexamples, and those have to be written
without knowing the verifier. What each check reads belongs in a package's
`Task.md`, which the reviewer gets only after the counterexamples are
proved.

## What the user must hear

The `must_show` of the Spec export comes first when the user has not seen it
for this export.

Before the user confirms the checks, `eval review`'s `must_show` must be in
front of them. It holds:

- every line with the GIVEN and WHEN of its scenario, its checks, verdict
  and proof;
- `must_decide`;
- the run plan with the tier and its reasons, and for each package that is
  not sealed that it can reach any host (`open_network`);
- dependencies, their stand-ins and how each live one is reached
  (`external_access` in `must_decide`);
- packages with their own adapter;
- re-bound packages, code checks, judge checks and line groups;
- the choices recorded under "Choices made here" in a `Task.md`;
- the state of the run ledger.

The wording and the number of messages are yours. While you write packages,
say these as they come up:

- a line you leave to the user, and why;
- an expectation the Spec does not state;
- a scenario whose result depends on a live dependency;
- that a package with a live dependency can reach any host during a trial,
  and which host variables its runs need the user to allow;
- how each live dependency is reached, what a run may change there, and
  any risk under the service's terms;
- that a run without one of its credentials is refused unless the user
  names it with `--without-env`, and that such a run is never a pass;
- that `eval check` did not run the program, so the program did not call
  the live dependency (`live_not_contacted`);
- that a stand-in model tests the code around the model, not its answers;
- whether a counterexample or a verdict comes from a self-review.

Keep three things apart: a `confirmed` package status, the user's
confirmation of the checks, and a runnable package. They are not the same.
