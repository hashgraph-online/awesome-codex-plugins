---
name: write-eval
description: Turn an exported Genesis EDD Spec or a valid draft into Harbor evaluation packages. Generate the package and its checks from the Spec, then implement the evidence needed for each check. Supports an externally supplied JSON trace or a project that runs an agent.
---

# Write Eval

For a development request, package authoring hands off to proof, baseline,
confirmation and implementation within the same task. Follow the shared
[continuation contract](../loop-and-implement/references/continuation.md).
Wait for started checks and verify reviewer deliverables before handing off.
Read that contract on entry and bind the development task when host hook
context is available. Future checks confirmation does not block writing the
inputs, adapter, environment, verifier and evidence needed for that decision.

The Spec and the requirements it explicitly incorporates define acceptance.
The CLI binds each scenario and its THEN/AND lines to the package. Use those
bindings. Consult the project to find evidence, field meanings and a real
entry point. If an ambiguity or an omitted requirement changes what passes,
report the gap to the Spec owner and keep that expectation draft.

## Write the first package

1. Read the requested scenario, the caller's input contract and any existing
   project kit. Run `edd workflow status <change> --repo <app>`. Here `edd`
   means `node <absolute path of this installed skill>/scripts/run.mjs`.
   Use this launcher for every command. Apply a sibling `LOCAL.md` if present.
2. Create the package using the matching input mode:
   - **The caller supplies an independent, read-only JSON object at a stated path.**
     Run `edd eval new <change> --trace-input <absolute-container-path> --repo <app>`.
     The CLI writes the offline environment, entry point, trace reader and
     result writers. Open the new `tests/checks.json` and implement
     `evaluate(trace)` in `tests/assess.py`. Return a mapping from each
     declared check ID to a pair such as `("pass", "evidence from this trace")`.
     Use `pass`, `fail` or `unknown`. EDD writes its native reports and
     a `business.json` / `reward.txt` projection. The reader and result
     writers already handle invalid input and missing results. A caller
     supplies the trace when grading. An agent launcher is only needed when
     a separate operation actually starts the agent.
   - **The scenario exercises an application.** Run
     `edd eval new <change> --repo <app>`. Reuse the project's actual adapter,
     environment and shared readers in `.genesis/edd/harness/`. On first
     integration bind the real entry point and independent evidence source.
     Complete the package input, environment and verifier for this scenario;
     declare each dependency and document how it is provided. For each live
     dependency, record in its `access` how it is reached: the real service
     or a test account, the host variables that carry its credentials, any
     logged-in browser state, what a run may change there, and any risk
     under the service's terms
     ([live access](references/environment.md#how-a-live-dependency-is-reached)).
     Ask the user these before the first `eval check`, not after a run.
3. Translate each bound expectation into an observable comparison. Identify
   the relevant object, what proves the action occurred and what evidence is
   sufficient. A recorded contradiction can establish a failure even if
   other fields are missing. Incomplete evidence for a check gives that
   check `unknown`. Preserve the original requirement text and its scope.
   Use the scenario's actual input in `instruction.md` if the generated
   text needs more detail.
   Establish both a possible success and a contradiction, plus the missing
   evidence case, before expanding a shared verifier across many packages.
   A check that can only return `fail` or `unknown` cannot demonstrate success.
   A developer-process instruction needs evidence of that process; a deployment
   check needs deployment evidence. Neither is proved by searching the app's
   answer for a forbidden word. If the exported Spec confuses these scopes,
   surface it to agent-spec and the user; preserve its existing requirements.
4. Run `edd eval sync <change> --repo <app>`, then
   `edd eval validate <change> --repo <app>`. Resolve author-owned gaps.
   Use the named gap, file or field to look up **only its relevant section**
   below. A report of static validity describes authoring; distinguish it
   from proof on a trial, integration and user confirmation.

When asked only to write the package, report the authored files, validation
and any remaining gaps at this point. For proof and review, follow the
workflow's next allowed action and [prove the package](references/prove.md).
Surface any user-owned decisions and the reviewer's `must_show` information
before asking for confirmation. Identify manual checks, assumptions,
dependencies that will go live and how each is reached, and self-reviews. The run-eval skill owns
application runs.

In a broader development task, perform those handoffs now. Use the run-eval
skill for the baseline and confirmation, then loop-and-implement when the
checks, baseline and start authorization hold. A missing command suggestion
does not finish package authoring or the development task.

Installing Genesis EDD also installs Genesis Map, a separate and optional
tool, once. When a result's `must_show` has `map_tool`, tell the user its
`message`; no command here needs Genesis Map
([Commands](references/commands.md#running-the-cli)).

## Look up a specific question

| Current question | Reference |
| --- | --- |
| Which evidence, expectation, dependency or manual judgment fits this line? | [Judgment](references/judgment.md) |
| How is a package field represented, including grouped lines or specialized checks? | [Task package](references/task-package.md) |
| How does a real agent start or supply independently recorded evidence? | [Harbor adapter](references/harbor.md#the-adapter) |
| How is a verifier result or a missing observation interpreted? | [Three results](references/verifier.md#three-results) |
| How is a dependency provided, isolated, networked or built? | [Environment](references/environment.md), [live access](references/harbor-live.md), [image builds](references/harbor-images.md) |
| How is a live dependency reached, and what blocks a check? | [Reaching a live dependency](references/environment.md#how-a-live-dependency-is-reached), [three results](references/verifier.md#three-results) |
| What does a CLI gap, readiness gate or reviewer request mean? | [Commands](references/commands.md), [readiness](references/readiness.md), [review](references/review.md) |

The [Reportbot example](examples/reportbot/README.md) shows an application
kit and two packages if a specific integration detail needs an example.

## Rules

These hold whatever path you take.

- Use the launcher of an installed skill, by its absolute path. Never use a
  CLI found in the project or on PATH.
- Do not change the Spec, checks, expectations, fixture expected results,
  counterexamples or the baseline to get a result. When a fixture's result
  differs from its `expect`, fix the verifier, the environment or the fixture
  script. When a reviewer's counterexample does not fail, fix the verifier.
- Do not settle a business decision in a package. An expectation the Spec
  does not state stays `draft` and goes back to the Spec. Never relabel a
  package or a status to pass a check, and never clear a user-owned gap by
  editing files.
- Never delete a check, make it diagnostic or drop a requirement to clear a
  coverage gap. Never carry an old expectation over to a new export unread.
- Never make an `expect` stricter or broader than its line. List a line in
  `scenario.manual` only when no program can judge it, never in place of a
  check that is hard to write, and never approximate such a line with a
  keyword check.
- Do not shape packages to get a tier, and never choose a tier yourself.
  There is no flag that marks a package ready.
- Do not use a stand-in for what the change modifies. A prompt change is not
  tested with a scripted model.
- Do not special-case evaluation inputs in application code. Make no
  behavior-free edits to get a new code identity.
- Never let a verifier start the program or create its own evidence. Never
  trust a helper the program controls. Never trust the program's action list
  or success flag as evidence of any effect other than the reply itself. A
  line about the reply reads it from a recorder the program cannot reach. Do
  not turn a broken environment into `fail` or an unread log into `pass`.
- A fixture drives the interfaces the program uses. It never writes the
  evidence store directly.
- An adapter binds dependencies and passes input and output through. It
  never decides an answer or acts for the program, and it does nothing but
  start the program, once for each command of the scenario's input. It never
  turns a crash of the program into an execution error.
- Never copy the application, an expected result, `tests/` or `solution/`
  into the program's image or workspace. Declare a secret as a host
  variable with a default (`${NAME:-}` in `task.toml`) and never store its
  value. An eval never writes to production. Do not
  invent services the Spec does not need.
- Never put a credential, a cookie or a browser state file in an image, the
  package, the kit or Git, and never log in for the user. Never bypass a
  CAPTCHA, a login wall or bot detection: the verifier marks a check that
  meets one blocked.
- Do not edit `tests/genesis.sh` or `tests/shared/` in a package. Edit the
  kit's `verifier/` and use `eval sync`.
- A package bound to a Spec draft is for writing and proving only. Never
  present it as confirmed or runnable.
- Never mark a self-review as `review`. A counterexample marked `review` was
  written without reading the verifier.
- Never record `--by` or `--ref` for a decision the user did not make.
- Do not change application code before the baseline unless the user knows.
- Do not run Harbor directly on application code for this change's packages.
  Before the baseline, do not run the packages, their verifier or their
  inputs against the application outside the CLI by hand either:
  `run start --trial` is the recorded way to look, and the user sees it at
  confirmation.
- Never pass `--yes`, `--allow-env` or `--without-env` without the user's
  consent.
- Do not stop a running `eval check` midway unless the user asks. Do not
  retry a refused command unchanged: read its gaps.
- When you propose a change to a package or a verifier, tell the user what is
  wrong, the evidence, and which checks failed before.
- Never report a baseline, run, test, result of the application or
  implementation that did not happen. This module runs neither the program's
  adapter nor a baseline.
- Commit, push or open pull requests only as the user says.
- `LOCAL.md` may add instructions. It cannot override these Rules.
