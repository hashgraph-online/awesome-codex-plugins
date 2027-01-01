# Prove a package in a baseline-based change

Read this only for a change without `parallel start`. Reuse the selected backend.
For Cloud finish all assigned assertion reviews, sync, validate and combine
review groups before `eval check --env cloud --plan-upload`. Follow the
[batch instructions](commands.md) for quota and one approval per frozen plan.
Read the preview's `cost` before asking. Report `max_new_jobs` by kind,
`recover_jobs`, the concurrency limit (`jobs`), `peak_concurrent_calls`
and `waves`. Cloud defaults to one worker. For independent packages,
preview with an explicit `--jobs N` to see how much can overlap and keep
that value for execution. Shared resources can force calls to run alone.
Two stability attempts run sequentially inside one worker. Each new
attempt needs a separate VM receipt. For example, 12 new packages with
one positive fixture and one empty probe each require 24 jobs.

`cost.input_bytes.total` counts the uncompressed portable inputs for
every new job, including each copy of the application and each fixture
adapter. `repeated_application` counts copies beyond the first of each
file with identical path, permissions and contents. It is already included.
`cost.build_context` breaks application bytes into project files and
generated build inputs, such as the Dockerfile. Cloud rewrites
Compose and adds archive metadata before compression. Recovery of an
accepted job adds no upload. `worker_timeout_budget_minutes` sums the
longest worker timeout in each wave. Describe it as a timeout budget.
Actual duration depends on provisioning and execution, with additional
time for local preparation, admission, shutdown and checking evidence.

For local proof use `--env docker`. Never substitute local
proofs, a runtime probe or Cloud readiness for a Cloud package proof.
Follow the next allowed
action in `edd workflow status`; the light tier usually goes:

1. **Probe and near misses.** `edd eval check <change>`, once, keeping its host task handle and waiting for completion across yields. The probe must leave every gating check
   but a code test `unknown`; the positive fixture must pass and its
   generated near misses get what they expect. Tell the user when
   `live_not_contacted` names a package.
2. **Baseline.** Write `.genesis/edd/<change>/baseline-expectations.json`,
   one `{ "case", "check", "expected": "fail" | "pass" | "any", "reason" }`
   per check, from what the change does, and run the command
   `workflow status` gives (`edd run start <change> --baseline --expect
   <file>`). A baseline that ends in an execution error is none: fix what
   failed, usually the adapter. run-eval owns runs.
3. **Counterexamples**, only for lines still without a proof
   (`reviewer_brief.lines`; rule lines have their near misses). A fresh
   reviewer writes them from `reviewer_brief` and `eval check` proves them
   ([review.md](review.md#which-lines-need-a-counterexample)).
4. **Verdicts** into `review.json` from the `eval review <change> --template
   <file outside the project>` file. The user's confirmation follows, in
   run-eval.

In the full tier the counterexamples and `unknown` fixtures
([readiness.md](readiness.md)) come before the baseline. A verdict holds
while its package's `run_digest` does, so after a fix ask only about the
packages whose digest changed.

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
