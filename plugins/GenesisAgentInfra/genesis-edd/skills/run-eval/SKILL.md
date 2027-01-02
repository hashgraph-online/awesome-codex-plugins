---
name: run-eval
description: Verify a prepared Node, Python or Dockerfile-based CLI or HTTP JSON app before writing evals, or run Genesis EDD eval packages with Harbor on managed InstaBox, local Docker or Daytona. Record baselines, run trials and comparisons, compare checks, and record the user's confirmation of the checks and run plan.
---

# Run Eval

Preserve the user's task scope. A single requested run ends with its report;
a run inside authorized development hands its result back to the owning
skill and continues. Follow the shared
[continuation contract](../loop-and-implement/references/continuation.md)
for handoffs, background work and recovery after interruptions.
On entry for development, read that contract and bind the task when host
hook context is available. A standalone run does not need a task binding.

## Verify before package authoring

For a runtime proposal, follow [Prepare Runtime](../prepare/SKILL.md) for
review, `--proposal FILE` and bounded repairs. Do not switch to `--input`
after a failed proposal. For an already prepared declaration, use `--input`:

With approval for the application files and synthetic input, use
`edd run verify <change> --env instabox --authorize-upload --input FILE --repo <app>`.
For approved local execution replace both Cloud flags with `--env docker`. This uses the
Runner with one temporary technical task. Follow the [probe instructions](../agent-spec/references/prepare.md#verify-an-existing-application-before-writing-the-first-package)
for consent, safe inputs, supported interfaces and deferral. No eval package
or business assertion is needed. Report `verified`, `blocked` or `deferred`
to the lead, never a business pass or failure. Do not substitute `eval check`
or `run start --trial`. Reuse the selected backend, never the upload permission.
Report each prepared service as `ready` (healthy, not exercised) or `observed`
(received traffic). For `stage: services` return the specific technical gaps
to the lead. Do not use real tokens or edit the pinned provider to pass.

For a required business record, use [synthetic probe data](../agent-spec/references/prepare.md#synthetic-probe-data).
Pass `--probe-seeds FILE` with either probe input form. Preview the Cloud
upload with `--plan-upload`, then use `--approved-plan <plan.digest>` and
`--authorize-upload` for the reviewed scope.
On Docker only, use `--allow-env NAME[,NAME]` with permission for the declared test inputs.
An HTTP readiness check must be followed by a successful JSON exchange.
For an explicit external JSON request without an EDD project, follow the
[standalone intake instructions](../agent-spec/references/prepare.md#run-a-standalone-request).
It does not replace a formal run or an acceptance decision.

## Start a configured run

For prepared changes, a stale application runtime or a mismatched package
binding is a technical blocker. Return it to the lead for preparation and
kit review. Do not change a sealed package, run install commands on the host,
or treat a resolved runtime contract as proof the application started.

If the author handed over only `design.json`, run `edd eval environment
<change>` with the user's selected backend when known. Resolve reported
prerequisites, then resume write-eval from this design for packaging,
review and proof. A design cannot be confirmed or run by itself.
For a result involving a dynamic choice, trace the observed subject through
the approvals and effects. Use [receipt inspection](references/observed-subject.md)
to diagnose a mismatch. Retain the original trial evidence and verdict.

Only when this change has no selected environment, offer **Run locally (Docker)** and **Run in the cloud (InstaBox)** in the user's language. Use the host's choice control when available, or ask in chat, and wait for the answer. Reuse an explicit selection already made for this change. An explicit project-level or conversation-level Cloud-only instruction is a selection: use `--env instabox` for every mock-backed EDD run and never offer Docker as an equivalent. If Cloud is unavailable or blocked, stop and report the Cloud blocker. Credentials, a running Docker daemon, a previous unrelated run or a generic “go ahead” do not select a backend. If Cloud sign-in is missing, show `edd cloud login` as the next step; do not switch to local automatically.

For a sealed Cloud baseline, head or trial, first add `--plan-upload` to
the intended `edd run start <change> --env cloud` command. Include the
actual package selection, attempts, jobs, timeout, expectations and any known
model route. Review [the upload inventory](references/runs.md#review-a-cloud-upload)
and summarize the data, skipped cases and limits. Check `cloud_access` and
explain that quota is unchecked. This preview writes no run and uploads nothing.
After approval for that scope, replace `--plan-upload` with
`--approved-plan <plan.digest> --authorize-upload`. Use the full digest
yourself. If the scope or files change, preview again. A Check or Verify
approval does not cover an Eval. For a locally selected model route also
use the preview's `model_args` below. Private browsers have a separate approval flow.

If the app needs a model, use the [model access handoff](references/runs.md#model-access).
Confirm the provider, exact trusted API root, model, data transfer and scope of
possible charges. Prefer **baseline only** (show cases and attempts per case),
or offer the proposed loop (show full-run and minute limits) or custom scope.
Do not require a dollar amount or assume a price per attempt. Explain that one
attempt may make multiple model calls. Show and respect any existing spend
limit. A hard cap requires provider enforcement. Do not extend a baseline
approval to later runs. Reuse explicit approval only within its stated scope.

For a custom OpenAI-compatible service, preview with
`--env cloud --plan-upload --model-config prompt` and the application's
reviewed `--model-env` mapping. The user enters just the public HTTPS API root
and model ID locally. After cancellation or timeout, reopen the preview on
request. After approval of the exact route, data and possible charges,
replace `--model-config prompt` and `--model-env` with the reviewed preview's
`model_args` array as literal arguments. Keep the other run options and use
`--approved-plan <plan.digest> --authorize-upload --approved-by <name> --ref <reference>`.
The masked dialog confirms the selected route and collects the key before submission.
The provider owns the key. Never send a user to a different provider for one.
See [compatible endpoints](references/runs.md#compatible-model-endpoints).

For one-run access with an already selected destination, **start and follow the run yourself** with
`--env cloud --approved-plan <plan.digest> --authorize-upload --model-provider openai|anthropic --model-source prompt`
and the user's own `--approved-by` and `--ref` after approval. The user enters
the key once in the local masked dialog. Do not ask them to export variables,
paste commands in PowerShell or send secrets in chat. If unavailable or
cancelled, stop. Use `environment`, `keychain` or `shared-keychain` only by
explicit choice; never switch sources on failure. No saved keys for custom roots.
For local runs keep the existing Docker host-variable approval flow.

**User-operated launch.** If the user wants to launch a full Cloud model run
locally, first rule out a pending or submitted attempt using the ledger. Where
local execution is permitted, `edd run prepare-launch <change> --repo <app>
--model-provider openai --attempts 1` accepts the same public model routing flags
and, for a baseline, `--baseline --expect <repo-relative file>`. No upload,
key or approval flags. Give the user the returned Windows review launcher (or
the returned absolute CLI command if no launcher is available). Only the user opens it,
checks scope, types RUN and enters a key in the masked dialog. Never use it to
override a refusal or a host policy. It expires after 30 minutes; stale inputs
or a used launch require checking the ledger first. Follow the normal run
records yourself. Do not request terminal output or duplicate the start.
Windows redirected CLI JSON escapes Unicode for PowerShell 5.1.

A saved choice grants no upload permission. Inherited Cloud uses the same
preview and approval flags. Use `run start --env docker` for approved local execution. Start the requested run unless an existing host task for it is pending. After an interruption,
inspect that task before starting another run; read a finished result instead
of repeating it. Use the installed skill directory given at invocation.
For a trial the user selected to run locally:

```sh
node "<absolute skill directory>/scripts/run.mjs" run start <change> --trial --result --env docker --repo .
```

For compatibility, explicit `run start --env instabox` without either plan
flag still authorizes one upload. Never use it as a preview.
Status `--env` only previews the backend.
Comparisons and retries inherit the target but require their own approval. The hosted
runner receives the selected task, its Python adapter and portable build
inputs. It provisions one isolated VM per attempt and collects the actual
service records before grading. Use [hosted setup](references/runs.md#instabox)
and report the cleanup receipt. Users sign in with `edd cloud login` before their first hosted run. Keep
InstaBox and Railway credentials on the controller. Never fall back to a
local run when a cloud run fails. Explicit `--env daytona` still selects
[Harbor's Daytona adapter](references/runs.md#daytona). Without a selection, `run start` returns the two choices and starts nothing.

For a [private browser](references/runs.md#private-browser-authorization),
confirm the exact test site and recording permission for this run before
adding `--browser-origin`. A saved session alone grants no run permission.
The private browser supplies the single `desktop_recording` for each attempt.
Keep a required live visit live. On `browser_login_required`, ask the owner
before opening the private sign-in desktop with `browser connect`. Only the
owner signs in, with recording off. They check the account, approve work
screen recording if they agree, and click **Finish sign-in** in the opened
tab. On `browser_awaiting_owner`, wait for the existing request. Check
`browser status` for `saved` before starting the authorized run. Never
request a password, code, desktop link or browser profile. Verify access
from the actual worker context. A missing provider, an unsupported adapter or
a network denial requires a separate diagnosis. Never silently switch
to replay or a test page. Keep a blocked visit unverified. Label any
separately authorized simulation in the recording and results.

For a configured head run, omit `--trial`. For a requested baseline, use
the baseline flags and expectations described below. Preserve the selected
cases, attempts and any approved run plan. Apply project instructions from a
sibling `LOCAL.md` if present.

The launcher uses the configured Harbor executable and checks prerequisites,
the plan and permissions itself. Leave its environment intact. Additional
status calls, version checks and inspection of the package are unnecessary
when the job is already identified. Wait for the single command to finish.

Report the backend, elapsed time and any execution error. For every recorded
attempt, link the local `desktop_recording` even when a check failed. Label
`diagnostic` footage as interrupted or unverified. Report a missing recording,
a black display or a short capture explicitly. Never substitute reconstructed
screens or claim visible navigation from HTTP requests alone. Use the video
for visible actions and verifier observations for service effects. See
[recordings](references/runs.md#desktop-recordings) for the returned fields.
Report directly from its JSON in the format the caller requested. Each
case's `business_verdict`, `checks` and `trials` give this run's actual
observations, reward and original trial result path. The top-level `verdict`
describes EDD's workflow. A failed business check is a completed result.
Consult other files only for evidence the output does not contain.
When acceptance depends on identity, compare observed keys across the source,
the selected action and the affected record. Check that other records stayed
separate. State which links the verifier enforces and which required manual
inspection. Keep missing links unresolved.

If the caller has not selected a change or run kind, use the current context
and the workflow status below to identify the next action. If start reports
a gap, use its code and owner to resolve it. A recorded run can be inspected
by ID. For a standalone one-run request, another run needs another request.
Within an already authorized implementation loop, continue its iterations
under the confirmed plan and remaining budget; do not ask again for each
run. Classify the result and hand code fixes to loop-and-implement or package
faults to write-eval, preserving the loop's rules about changes to its inputs.

On `cloud_pause`, stop new submissions. Already-started work can finish.
Reconcile it yourself without asking the user to relay logs or hashes. Use
`edd run reconcile <change> --run <id>` for the original direct run, not
`cloud resume`, even if a job ID is missing. Follow `next` and inspect each
record. For a checkpointed run, execute `edd run resume <change> --run <id> --plan`
yourself. Recover verified results without another key or upload. Ask once for
only the remaining starts and possible charges if the current scope needs it;
pass the plan digest yourself, never ask the user to relay it. See the recovery
reference for the exact execution command. If still blocked, give a
short status and diagnostic ID. Report handoff, remote status, cleanup and usage
separately. Do not retry uncertain writes, modify the ledger or count a
technical failure as a business result. See [recovery](references/runs.md#direct-cloud-recovery).

## First candidate of a parallel workflow

The same B who authored the package can run it. Wait for the candidate
and eval receipts for the same Spec. On `ready_to_run`, run
`edd run start <change> --repo <app> --result` in the assembled workspace.
The CLI checks the candidate, eval and plan identities. An empty baseline
and a repair loop are unnecessary for this first run. Use only access and
model spending the user has authorized. B's `eval confirm --evaluator`
records authorship and technical review of the plan.

Report the first run and its evidence. A completed passing run goes to
review, including outstanding manual judgments and the user's acceptance.
For a business failure, give A the failed Spec clause and observed behavior.
For blocked access or missing evidence, identify the dependency that needs
attention. Refer an unsound check to B for a new package revision. A trial
or partial run supplies diagnostic evidence only.

## The main path

For a baseline-based workflow:

`edd workflow status <change> --repo <app>` lists the actions allowed now,
with the exact command, who takes each, and what blocks it. In the light
tier the order is: probes (write-eval), baseline, counterexamples for the
lines the baseline did not prove (write-eval), the user's confirmation, then
the loop.

### The baseline

1. Write `.genesis/edd/<change>/baseline-expectations.json` before any base
   record shows a result: a JSON array with one entry per check,
   `{ "case", "check", "expected": "fail" | "pass" | "any", "reason" }`.
   `fail` for behaviour the change adds or fixes, `pass` for behaviour it
   keeps, `any` when neither is known; decide from what the change does. In
   a new project every entry is `fail`.
2. `edd run start <change> --repo <app> --baseline --expect
   .genesis/edd/<change>/baseline-expectations.json`. Once a loop of the
   change has started, and until one is accepted or the change is abandoned,
   add `--at-start`.
3. Read `is_baseline`, `baseline_mismatch`, `baseline_unstable`,
   `unverified_by` and `loop_baseline`. A base record that ended in an
   execution error is not a baseline: fix what failed, usually the adapter,
   and run it again. A mismatch means the expectation or the code is wrong;
   find out which before recording again.

The kinds of run, their flags and what refuses them:
[references/runs.md](references/runs.md#run-records).

### Confirming the checks

1. The reviewer's counterexamples and verdicts come first: write-eval's
   [review.md](../write-eval/references/review.md) says who reviews and what
   they get. `edd eval review <change> --template <file>` writes the answer
   template to a file outside the project (use an absolute path in a
   temporary folder; the CLI refuses one inside it); the reviewer writes
   `.genesis/edd/<change>/review.json` from it, with its digests kept.
2. Run `eval review` again once `review.json` is written. Put its
   `must_show` in front of the user, every key of it (what the user has not
   yet seen of the Spec export's `must_show` goes first). It holds each line
   with its scenario's GIVEN and WHEN, checks, verdict and proof;
   `must_decide`; the run plan with the tier and its reasons, the estimate,
   the budget and the cost cap, and `open_network` in it; `dependencies`
   with how each live one is reached (`access`), `adapters`, `rebound` and
   `carried`, `code_checks`, `judge_checks`, `then_groups`,
   `recorded_choices` and `ledger`. The wording and how many messages it
   takes are yours. Explain what `run_plan.not_counted` excludes. Do not
   guess provider costs. `--max-cost` is an optional Loop stop based only on
   reported costs after runs; it may overshoot. Unknown is not zero.
3. Ask one closed question: whether the user confirms the checks and the run
   plan, and whether implementing starts right after. Ask for each decision
   that is the user's (the number of attempts, the access to each live
   dependency that `external_access` lists, a judge made gating, a weaker or stronger
   check accepted) in the same question.
4. After the user's own words, record them:

   ```sh
   edd eval confirm <change> --repo <app> --verdicts .genesis/edd/<change>/review.json \
     --by <name> --ref <where they said so> [--start-loop] [--reason TEXT] \
     [--tier light|full] [--attempts N] [--agent A] [--model M] [--max-iterations N] \
     [--max-minutes M] [--max-cost USD] [--stop-on-stuck] [--judge-gating CASE:THEN]... \
     [--accept-verdict CASE:THEN --accept-reason TEXT]...
   ```

   The two answers are two decisions, each with who and where: the
   confirmation (`--by`, `--ref`), and the start of the loop, which
   `--start-loop` records in the same entry and `loop start` then records as
   its consent with the same `by` and `ref`. Pass `--start-loop` only when
   the answer to the second part is clear; an unclear answer counts only for
   the confirmation, and the loop's start is asked again before
   `loop start`.
5. Read the result's `summary`, `must_decide`, `warnings`, `baseline` and
   `new_loop_needs`. `eval confirm` refuses with `CONFIRM_INPUT_BLOCKED` and
   writes nothing while a gap holds.
   If this confirmation records `--start-loop`, complete any remaining
   baseline work and enter loop-and-implement immediately using that consent.
   Do not end a development task at "checks confirmed" or ask to start again.

The tiers, the full list of `must_show` and `must_decide` keys, every flag
of `eval confirm`, what it refuses and what `confirmed.json` keeps:
[references/confirming.md](references/confirming.md).

### Runs outside a loop, and reporting a run

- `edd run start <change>` with no flag is a head run: compared check by
  check with a baseline, and outside a loop a comparison only
  (`not_acceptance: true`). `--case <id>` runs some packages and never
  passes. `--trial` runs structurally valid packages before or without a
  baseline; a trial is never a baseline, a loop run or a proof, and its
  failures count. `--affected` is in
  [references/build-identity.md](references/build-identity.md).
- Hosted model access and any model run before confirmation need the user's
  approval: `--approved-by NAME --ref REF`.
- Host variables reach Harbor only with the user's consent:
  `--allow-env NAME[,NAME]` for the names they allowed, `--yes` for all. A
  run in which a package with a live dependency would go without a
  credential it needs is refused (`live_env_withheld`) unless the user says
  to run without it, `--without-env NAME[,NAME]`; such a run is never a pass
  and cannot be accepted. A suggested command never carries any of the
  three.
  [references/runs.md](references/runs.md#runs-and-what-refuses-them) says
  what is declared, passed and refused.
- Report every check with its before and after result, its passes out of
  its attempts, and which kind of evidence stands behind the verdict; only
  gating checks decide it. Name every check an outside service blocked,
  with its cause (`blocked_checks`): it is unknown, never a code failure
  or a pass. Report minutes, adapter-reported cost and available tokens
  from [usage](references/run-records.md#usage). Identify application-reported
  tokens (`verifier_token_attempts`), mark subtotals (`partial_fields`) and
  keep missing figures unknown. Say which packages ran and which
  did not (`skipped`, `not_run`). Read the case's `logs/` and
  `attempts.json` before calling anything noise. `edd run list`, `run show
  --run <id>` and `run compare --run <id> [--against <base id>]` are
  read-only.

## The CLI

The CLI starts through this skill's own launcher,
`node <absolute path of this skill>/scripts/run.mjs`; below, `edd` stands for
that command. To keep it in a shell, define a function,
`edd() { node "<absolute path>/scripts/run.mjs" "$@"; }`: a variable that
holds the whole command is one word in zsh and does not run. Use that path,
never a `genesis-edd` found on `PATH` or inside the project; the launcher
refuses a CLI inside the project it judges (`runtime_inside_project`, owner
user, layer machine). When a `LOCAL.md` sits beside this file, read it too:
it may add instructions; it cannot override the Rules at the end of this
file.

Installing Genesis EDD also installs Genesis Map, a separate and optional
tool, once. When a result's `must_show` has `map_tool`, tell the user its
`message`; no command here needs Genesis Map
([references/runs.md](references/runs.md#the-cli)).

Every command prints JSON and takes `--repo <app>`. A refusal prints
`{ error, code, gaps[, must_show] }` and exits 1. Each gap has a `code`, an
`owner` (`agent` or `user`), a `layer` and a `message` with the facts. A gap
whose owner is the user is cleared by the user's decision, never by editing
files. A result carries at most one `suggestion`; the next step is yours to
choose. `eval review`, `eval confirm`, `eval check`, `loop status`,
`loop accept` and `workflow status` print a short shape by default, which
leaves out what they repeat or echo but nothing of `must_show`,
`must_decide`, gaps or warnings; `--full` prints the whole result. The JSON
is on one line unless stdout is a terminal.

Runs use Harbor 0.27.0. Local Docker needs a running daemon and Compose. Hosted InstaBox runs use the Genesis runner. Daytona needs Harbor's Daytona extra and provider credentials.
`run start` prints only its final JSON on stdout; progress goes to
stderr. A run can take minutes. Keep its host task handle and wait for it to
exit, using the host's wait operation if the command yields. Give progress
updates while waiting; do not launch repeated status commands or duplicate
runs. Redirected output is complete only after the process exits. A
stopped run can leave containers behind: `edd run cleanup <change> --run
<id>` removes only that run's. [references/runs.md](references/runs.md#the-cli)
gives the rest: `GENESIS_EDD_HARBOR`, `--jobs`, `--timeout` and which
packages run alone.

## Input, output and run records

| | |
| --- | --- |
| Input | The current Spec export of the change (read by digest), the eval packages under `.genesis/edd/<change>/evals/`, the project kit under `.genesis/edd/harness/`, and the application code in the working directory. A trial needs packages that are structurally valid; every other run needs packages that are ready: connected and proved by their latest `eval check`. |
| Output | One run record per run under `.genesis/edd/<change>/runs/`, each listed in `runs/index.jsonl`; `baseline-expectations.json`; the user's confirmation in `confirmed.json`; cost approvals in `decisions.jsonl`. |
| Alone | A before-and-after comparison of any change. A baseline comparison outside a loop reports the observed change. A passing first parallel candidate is eligible for human review and acceptance. |

The results of `run start`, `run show` and `run compare` give what a report
needs; read
[references/run-records.md](references/run-records.md) only when a record
looks wrong or a field is not clear from its name.

## Judgment

- **Expectations come from the change**, not from a first run: read the code
  before the change, or ask the user.
- **`unknown` is missing evidence**, not a failure: the adapter, the
  environment or the machine kept the scenario from happening or being read,
  or an outside service blocked it (`blocked_checks`): fix the access, not
  the code.
- **A check that fails in one attempt fails.** Failures of the same code,
  packages, agent and model add up across runs, and a later pass never
  cancels one.
- **Where a problem lies**: an unclear requirement belongs to the Spec, a
  wrong check, adapter or stand-in to the packages or the kit, and code that
  does not meet a confirmed requirement is the result.

The rest, with unstable baselines and the order of steps:
[references/runs.md](references/runs.md#judgment).

## References

- [references/confirming.md](references/confirming.md): tiers, `eval review`
  and `eval confirm` in full, `confirmed.json`.
- [references/runs.md](references/runs.md): the CLI's settings, baseline
  expectations, every kind of run and what refuses it, the run plan, host
  variables, reading a run, `workflow status`.
- [references/build-identity.md](references/build-identity.md): build
  identities, `run start --affected`, the selection check.
- [references/run-records.md](references/run-records.md): the files a run
  writes, field by field.

## Rules

- Never change a Spec, a check, an expectation, a fixture's expected result,
  a reviewer's counterexample or a baseline to get a result: neither a
  failing baseline nor a passing head. Never change an expectation because a
  check was unstable at the baseline.
- A baseline is the code before the change. Never record one on changed code,
  never treat a head run as one, and never change application code before the
  baseline unless the user knows.
- Never special-case the evaluation inputs, and never use a stand-in for what
  the change modifies. Never shape a package, drop a live dependency or swap
  out what the change edits to get a tier.
- Never make an edit without behaviour to get a new code identity: a run of
  the same code only adds to its count.
- Do not edit the code, a package or the project kit while a run executes.
- Never change the number of attempts, the agent or the model without the
  user's agreement, and never edit `harness.json` to get another agent or
  model.
- Never run Harbor yourself on the application code with this change's
  packages: a recorded run or trial does that, and its results count. Before
  the baseline, do not run the packages, their verifier or their inputs
  against the application outside the CLI by hand either:
  `run start --trial` is the recorded way to look, and the user sees it at
  confirmation.
- Never pass `--yes`, `--allow-env` or `--without-env` without the user's
  consent to the host variables they pass or go without. A model run may incur charges: `--approved-by` and `--ref`
  record the user's own approval, never yours.
- For a user confirmation, run `eval confirm` only after the user's own
  words, with `--by` and `--ref`
  naming them and where they said it. Never confirm for them, and never
  confirm a check the reviewer did not judge `faithful`, unless the user
  accepted it as `weaker` or `stronger` after you showed them the
  reviewer's note. Never suggest accepting a weaker check to save work.
- When you propose a change to a package or a verifier, tell the user what is
  wrong, the evidence, and which checks failed before.
- Never report a baseline, test, run or result that did not happen. `unknown`,
  a blocked check and a blocked execution are never a business failure.
  Meeting a requirement and showing an improvement are separate claims: "improved" needs a baseline
  in which that check failed.
- A package that was not run has no result on this code. Never report an
  earlier run's result as this code's result unless that run ran this very
  code (`same_code`): name the packages a run left out (`not_run`,
  `skipped`), and call nothing passing that only a run of some packages
  showed.
- A rule you derived from the code or the evals is never recorded as one the
  user stated.
- Never delete, move or edit `runs/`, its `index.jsonl`, `decisions.jsonl`,
  `loop.json` or `confirmed.json` by hand.
- Commit, push or open a pull request only as the user says.
- A `LOCAL.md` may add instructions; it cannot override these Rules.
