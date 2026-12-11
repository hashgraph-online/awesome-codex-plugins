# Prove and review the package

Follow the next allowed action in `edd workflow status`. The light tier normally proceeds as follows.

1. **The probes.** `edd eval check <change>` runs each package with
   Harbor's nop agent: every gating check but a code test must come out
   `unknown`. For a package with a live dependency, the result says that
   the program did not run, so it did not call the dependency
   (`live_not_contacted`). Tell the user. It prints only its final JSON on stdout and takes a few
   seconds per call, minutes when an image builds: keep the host task handle
   and wait for completion, including across tool yields. Give progress
   updates; do not end the task or start another check while it is active. In the
   light tier an author fixture is optional: write one only for a reason you
   state, such as proving that the verifier reads its evidence.
2. **The baseline.** Write `.genesis/edd/<change>/baseline-expectations.json`,
   one entry per check, `{ "case", "check", "expected": "fail" | "pass" |
   "any", "reason" }`, from what the change does, then record the baseline
   with the command `workflow status` gives (`edd run start <change>
   --baseline --expect <that file>`). A line whose checks fail there as
   expected is, as a rule, proved able to fail. A base record that ended in
   an execution error is not a baseline: fix what failed, usually the
   adapter. The run-eval skill owns runs; read its references only when a
   record looks wrong.
3. **The counterexamples.** `edd eval review <change>` lists in
   `reviewer_brief.lines` only the lines still without a proof. A reviewer
   in a fresh context gets `reviewer_brief` and nothing else, writes a
   counterexample for each of those lines without reading the verifier, and
   `edd eval check <change>` proves them
   ([review.md](review.md#which-lines-need-a-counterexample)).
4. **The verdicts.** The reviewer then reads the verifier and answers every
   line into `.genesis/edd/<change>/review.json`, written from the template
   `edd eval review <change> --template <file>` writes (an absolute path
   outside the project, in a temporary folder; the CLI refuses one inside
   it). The user's confirmation follows, in run-eval.

In the full tier every line a program checks needs a reviewer's
counterexample, and a check that asserts absence or belongs to a package
with a live dependency a fixture that leaves it `unknown` with the scenario
run and its evidence missing, before a package is ready; the baseline comes
after them. In a new project every line needs a counterexample.
[readiness.md](readiness.md) gives every condition,
the tiers and the new project.

A failed `eval check`: a fixture that got another result points at the
verifier, the environment or the fixture script; a counterexample that does
not fail, at the verifier; a probe that judged a result, at a verifier that
decides without evidence of the run. Read
`checks/<case>/<fixture>/logs` and `checks/<case>/_probe/logs`, which are
kept for a trial that did not get what it expects.

Reuse valid proofs. `eval check` keeps already proved packages and runs new
counterexamples separately. Declare the shared verifier modules each package
uses so an unrelated edit does not invalidate every package. Finish a shared
reader's evidence paths before expanding packages around it; do not force
all proofs to rerun without a cause. Selective application runs are useful
feedback, but acceptance still needs the required full run.
