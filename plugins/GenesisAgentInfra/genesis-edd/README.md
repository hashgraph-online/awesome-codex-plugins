<p align="center">
  <img src="assets/readme/favicon.svg" alt="Genesis icon" width="52" height="52" align="middle">&nbsp;&nbsp;
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/wordmark-dark.svg">
    <img src="assets/readme/wordmark-light.svg" alt="Genesis EDD" width="390" align="middle">
  </picture>
</p>

<h1 align="center">The eval-driven development framework.<br>Make your agent prove its change.</h1>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue?style=flat-square" alt="License: Apache-2.0"></a>
  <a href="https://github.com/GenesisAgentInfra/genesis-edd/stargazers"><img src="https://img.shields.io/github/stars/GenesisAgentInfra/genesis-edd?style=flat-square" alt="GitHub stars"></a>
  <a href="https://github.com/GenesisAgentInfra/genesis-edd/actions/workflows/test.yml"><img src="https://github.com/GenesisAgentInfra/genesis-edd/actions/workflows/test.yml/badge.svg?branch=main" alt="Tests"></a>
  <a href="https://usegenesis.vercel.app"><img src="https://img.shields.io/badge/Website-usegenesis.vercel.app-111111?style=flat-square" alt="Genesis EDD website"></a>
  <a href="https://discord.gg/gvMxA4X7bv"><img src="https://img.shields.io/badge/Discord-Join-5865F2?style=flat-square&amp;logo=discord&amp;logoColor=white" alt="Join the Genesis Discord"></a>
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/result-dark.svg">
    <img src="assets/readme/result-light.svg" width="860" alt="Two evals for Reportbot, run before and after the fix. Submission rejected (HTTP 503), no success notification: fail with 1 sent before, pass with 0 sent after. Submission accepted (HTTP 201), one success notification: pass with 1 sent before, pass with 1 sent after.">
  </picture>
</p>

Genesis EDD is an open-source **spec-driven development** plugin for Claude
Code and Codex. You describe what a feature should do, and your coding agent
turns that into acceptance tests before it touches the code. It runs the same
tests before and after the change, so you can see what got fixed and what
still works.

The result above comes from Reportbot, a small example project. It told the
team their report was submitted, even when the reporting service had rejected
it. The fix had to stop that message and keep the one people expect after a
real submission.

A bot that never submits anything also sends zero notifications, which would
look like a pass. So the check reads the service's own record of submissions
and notifications, and Genesis records that case as `unknown`.
[See the example and its recorded run](skills/write-eval/examples/reportbot/README.md#what-ran).

## Quick start

### 1. Install

You need Node.js 22.20.0 or later.

**Windows (Cloud client):** Use PowerShell with Git, Node.js and Python 3.10+
(`python`, `python3` or `py -3`) on PATH. Choose `--env instabox` to run
Linux tasks remotely, without installing WSL, Bash, Docker or Harbor locally.
Run `genesis-edd cloud login` and then `genesis-edd cloud status` from the same Windows account.
A WSL login is separate. Windows encrypts the Cloud session with user-scoped
DPAPI. For model-backed runs, let the coding agent start the approved Cloud
run with `--model-source prompt`. Enter a dedicated key once in the local
masked dialog. No PowerShell variable or key in chat is needed. A cancelled
or unavailable dialog stops the run. Explicit `environment` access is also
available. Saved model keys require macOS Keychain or Linux Secret Service.
If you prefer to launch the eval yourself, ask the agent to prepare a
[one-time launch](skills/run-eval/SKILL.md) with `run prepare-launch`.
Review the cases and model endpoint before approving in your own terminal.
Preparing a launch does not upload anything or save a model key.

For an OpenAI-compatible endpoint, use [local model configuration](skills/run-eval/references/runs.md#compatible-model-endpoints).
The agent supplies the application's variable names with `--model-env` and
uses `--model-config prompt --plan-upload`. Enter the trusted HTTPS API root
and model ID to preview the run. After approval the agent reuses the
preview's `model_args` with the exact digest. Check the destination again
in the masked dialog and enter the provider's key there.

Approve the scope (cases, attempts, and loop limits) and possible charges,
not a guessed price. Optional `--max-cost` is a loop stop based on reported
cost after runs, not a hard cap. Missing cost is unknown, not zero.
For an interrupted Cloud eval use `genesis-edd run reconcile NAME --run ID`
to check saved requests without resubmitting, even if a job ID was lost.
For checkpointed direct runs, `genesis-edd run resume NAME --run ID --plan`
shows verified jobs to recover and any starts still needing authorization.
For Cloud Check, preview again with `--plan-upload` to identify existing jobs. See [recovery](skills/run-eval/references/runs.md#direct-cloud-recovery).

In Claude Code, enter these in a session, then start a new one.

```text
/plugin marketplace add GenesisAgentInfra/genesis-edd
/plugin install genesis-edd@genesis-edd
```

For Codex, run these in your terminal, then open a new session.

```sh
codex plugin marketplace add GenesisAgentInfra/genesis-edd
codex plugin add genesis-edd@genesis-edd
```

The first time you use it, the plugin installs its pinned npm dependencies.
On Codex, the plugin keeps them under `~/.cache/genesis-edd/installs/` so
first use preserves the hook fingerprints. Review the hooks with `/hooks`
in the CLI if prompted. If your agent has no plugin
support, [install from a checkout](guide/setup.md#install-into-one-project-from-a-checkout).

That first use also installs
[Genesis Map](https://github.com/GenesisAgentInfra/genesis), a separate tool
that maps the business flows of a project, and your agent tells you when it
has. It needs [uv](https://docs.astral.sh/uv/getting-started/installation/)
and stays optional: Genesis EDD works the same when the install fails or you
skip it with `GENESIS_EDD_SKIP_MAP=1`. Setup says
[what it installs, where, and how to remove it](guide/setup.md#genesis-map).

### 2. Describe the task

Describe what you want in your own words. With the prompt hook enabled,
Genesis suggests a workflow even in a project without instructions. You can
also pipe a request into `genesis-edd workflow route --stdin`. A suggestion
grants no permission to upload, run or spend.

| Request | Workflow |
| --- | --- |
| Build a small program, define its checks first and show results before and after implementation. | Develop |
| Fix the bug and show results before and after the change. | Develop |
| Check whether this application is ready for release. Keep the code as it is. | [Evaluate-only](skills/evaluate-only/SKILL.md) |
| Supply the missing service so my existing tests can run unchanged. | [Twin-only](skills/twin-only/SKILL.md) |

In an empty folder, the Direct plan can include permission for local
`git init`. No staging, initial commit or remote is required. The CLI
records the test results for your review before you decide on acceptance.

For an existing recorder-backed Harbor task with pinned Twin bindings, use
`genesis-edd cloud pack --mode eval --task <dir> --twin-sidecar` to preview the
archive. Simple JSON-lines applications can use the project's Dockerfile as
their launch contract. The packer adapts a temporary copy.

Open your project and tell the agent one behavior you want to change and one
you want to keep. For Reportbot, that would be:

```text
When a report submission fails, nobody should get a success notification.
When it succeeds, the team should still get exactly one. Write the spec
and acceptance scenarios for these two cases before changing the code.
```

The agent writes an [OpenSpec](https://github.com/Fission-AI/OpenSpec) change
under `openspec/changes/`. Before it goes further, it sends you one message:

- the rules it guessed that would change the result, each with where it came
  from and a suggested answer
- the scenarios it plans to test
- the path it recommends, and why

Answer once to confirm or correct, and the CLI records your words. This step
needs only the plugin.

### 3. Check the change

The agent recommends one of two paths, and you pick.

| | Direct path | Eval path |
| --- | --- | --- |
| Good for | Small, deterministic changes a reviewer can read: rules, formats, error handling | Behavior that depends on an outside environment or a model, and long-lived code many people change |
| Checked by | Your project's own tests, run by the CLI | One happy path against the candidate, with before-and-after comparison for an existing change |
| You need | Git, and a test command that writes a JUnit XML report | Git, plus Docker and [Harbor](https://docs.harborframework.com) for local runs; hosted runs use `genesis-edd cloud login` |

On the direct path, the agent implements the change, the CLI runs the tests
named in the plan, and you accept or decline. The tests run on your machine
with no container or network isolation.

**Prepare the eval locally.** After Spec export and before authoring, the
[prepare skill](skills/prepare/SKILL.md) uses your coding agent to inspect
the app, review its entry point and propose a launch contract, even when
metadata is complete. `genesis-edd inspect <change> --repo <app>` prints the
brief. For a manual declaration use `genesis-edd prepare <change> --repo <app>
--dry-run` to preview Node or Python detection without executing scripts. [Declaring a runtime, including for a new project](skills/agent-spec/references/prepare.md).

**Check startup before writing the first eval.** For an existing Node, Python or Dockerfile-artifact CLI
or HTTP server that exchanges JSON, with your approval the Runner can execute one
safe request: `genesis-edd run verify <change> --repo <app> --env instabox
--authorize-upload --input .genesis/inputs/probe.json`. For local execution
replace both Cloud flags with `--env docker`. This checks install, build, startup and
JSON exchange, not the business result. Use `genesis-edd catalog slack` to
inspect a bundled mock offline and add `--service slack` to `prepare` to use
it in verification and evals. `ready` means healthy but unused; `observed`
means it received traffic. If a required service is unsupported, use
`run verify <change> --defer needs-standins`. For a new project,
`prepare <change> --harness` can generate the launch files without running
the app. To extend the offline catalog without a cloud account, set
`GENESIS_EDD_CATALOG_DIR` to an absolute directory of [local stand-in
files](skills/agent-spec/references/prepare.md#select-local-mock-services).
Keep the same files available for preparation, verification, authoring and runs.
To update a generated kit, preview `prepare <change> --refresh --dry-run`.

**Verify with synthetic data.** If the request reads a business record, pass
`--probe-seeds .genesis/inputs/records.json` with either `--input` or `--proposal`.
Preview with `--env cloud --plan-upload`. After approval replace `--plan-upload`
with `--approved-plan <plan.digest> --authorize-upload`. The records are isolated
to the probe. See the [JSON format and example](skills/agent-spec/references/prepare.md#synthetic-probe-data).

**Without an EDD project**, use `genesis-edd intake request.json --repo <parent>`
to resolve the runtime without writing or running anything. See the [request
format and Docker execution options](skills/agent-spec/references/prepare.md#run-a-standalone-request). Only the optional [managed agent](skills/agent-spec/references/prepare.md#optional-managed-agent) contacts a configured model endpoint.

**Choose once for the change.** `--env instabox` (alias `cloud`) selects the
[hosted runner](skills/run-eval/references/runs.md#instabox) after GitHub sign-in with `genesis-edd cloud login`. Follow the device prompt in your terminal. The default Cloud endpoint needs no setup. New sign-ins last seven days without automatic renewal. Use `genesis-edd cloud status` to check the local session and `genesis-edd cloud logout` to remove it.
`--env docker` selects local execution with Docker and Harbor (`uv tool install harbor==0.27.0`).
`prepare <change>`, `eval environment`, `run verify`, `eval check` and `run start`
can save the selection. `workflow status --env` only previews it. Cloud failures
never trigger a local run.

**Approve each upload separately.** Review the files before using `--authorize-upload`
with Cloud `run verify` or `eval check`. For example, after Cloud verification use
`genesis-edd eval check <change> --authorize-upload`. A local proof is not a Cloud
proof. Inherited Cloud `run start` also requires `--authorize-upload`; explicitly
passing `run start <change> --env instabox` still approves that one upload.
Without a selection, `run start` offers both choices and starts nothing.

**New project.** Once you confirm the Spec, your coding-agent host can start
two separate sessions together. One implements the candidate. The other
writes and proves the evals from the same Spec in an isolated workspace.
When both are ready, the evaluator runs the sealed package in the environment you chose. A passing first
candidate goes to human review. An evidenced business failure goes back to
the implementer. [Parallel workflow](skills/agent-spec/SKILL.md#dispatching-a-new-projects-eval-path)

**Existing change.** To compare against its baseline, continue in the same session:

```text
Write the evals for the agreed spec and check them against known outcomes.
Run them on the current code to record a baseline. Then implement the fix
and run the same evals again. Stop after five runs and show me what changed.
```

A reviewer in a fresh context writes counterexamples that the checks must
reject. Before the loop starts, you see each expected outcome with its
checks, the reviewer's verdict, the number of attempts and the budget, and
the loop waits for your confirmation.

While the loop runs, the spec, the checks, the baseline and the plan stay
fixed. If one of them changes, the loop ends and tells you why. You can read
the before-and-after reports in `.genesis/edd/<change>/reports/`.

Genesis EDD can also
[start on a branch that already holds work](guide/how-it-works.md#work-already-in-progress).

## Skills

| Skill | What it does |
| --- | --- |
| [edd-entry](skills/edd-entry/SKILL.md) | Selects a workflow from the requested scope. |
| [evaluate-only](skills/evaluate-only/SKILL.md) | Assesses current behavior and reports evidence without changing application code. |
| [twin-only](skills/twin-only/SKILL.md) | Adds mock services to existing Harbor tests and keeps their verifier intact. |
| [agent-spec](skills/agent-spec/SKILL.md) | Writes the spec: each requirement with its source, plus the acceptance scenarios. |
| [prepare](skills/prepare/SKILL.md) | Reviews the entry point and verifies a launch proposal before writing evals. |
| [write-eval](skills/write-eval/SKILL.md) | Writes one end-to-end happy path and proves that its checks can reject wrong results. |
| [run-eval](skills/run-eval/SKILL.md) | Runs a joined first candidate, trials or baseline comparisons and records the evidence. |
| [loop-and-implement](skills/loop-and-implement/SKILL.md) | Implements the change, or judges code already written, with a report for each full run. |

Each skill works on its own, and your agent picks the order. To pick one
yourself, use `/genesis-edd:agent-spec` in Claude Code, or type `$` in Codex
and choose `agent-spec`.

Genesis uses your coding agent for reasoning, so you don't need a separate
Genesis service or model key for authoring. If the application under test
needs its own model, write-eval asks how long to keep its key locally.
Choose this run only, 1 hour, 24 hours or until removal.
[Hosted model access](skills/run-eval/references/runs.md#model-access)
requires approval for the run and uses a temporary VM gateway.

## Your decisions

- A rule the agent inferred counts only after you confirm it. "I don't know"
  confirms nothing.
- You accept or decline a passing run, and you make the commits.
- Before any run that calls a model, Genesis EDD waits for your go-ahead. The
  loop stops at the budget you confirmed.
- An environment variable, such as a model key, reaches an eval only when you
  allow it by name.
- You confirm how an eval reaches an outside service: the real service, a
  test account, a recording or a stand-in. A run that would go without a key
  such a service needs waits until you allow the key or say to run without
  it, and a run without it cannot be accepted.

The guide has [the full list](guide/how-it-works.md#your-decisions).

## Learn more

| Read | For |
| --- | --- |
| [How it works](guide/how-it-works.md) | The two paths and the two tiers in detail, one small change step by step, and every decision point |
| [Setup](guide/setup.md) | Docker and Harbor options, using it with [Genesis Map](https://github.com/GenesisAgentInfra/genesis), installing from a checkout, and updating |
| [Reference](guide/reference.md) | Every command, and every file it writes in your project |
| [Hosted runs](services/runner/README.md) | Sign in with GitHub and run a sealed evaluation on managed InstaBox |
| [Simulation services](services/twins/README.md) | Run isolated HTTP fixtures, seed data, inspect evidence and reset a session |
| [Changelog](CHANGELOG.md) | What changed in each version. Some versions change a file format, so read it before you update a project with work in progress |

To update, run `/plugin marketplace update genesis-edd` in Claude Code or
`codex plugin marketplace upgrade genesis-edd` for Codex, then start a new
session.

## License

Apache-2.0. Built with OpenSpec; see [third-party notices](THIRD_PARTY_NOTICES.md).
