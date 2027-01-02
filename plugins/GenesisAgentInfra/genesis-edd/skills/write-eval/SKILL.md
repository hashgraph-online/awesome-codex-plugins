---
name: write-eval
description: Turn an exported Genesis EDD Spec, or a valid draft, into an end-to-end Harbor eval package or a set of independent scenarios for incompatible outcomes. Prove the rules on stand-in services. Also takes a caller-supplied JSON trace.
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
The Spec defines acceptance. `edd` is `node <absolute path of this skill>/scripts/run.mjs`; use it for every command, with `--repo <app>`: written out in full, or, in a command that runs it more than once, as a function defined first, `edd() { node <that path> "$@"; }; edd …` (never a variable: zsh runs one holding it as one word), never a CLI on PATH or in the project. Apply a sibling `LOCAL.md` (step 1 prints it). Look up a refusal's gap codes in [commands.md](references/commands.md#gaps). When a result's `must_show` has `map_tool`, tell the user its `message`; no command here needs Genesis Map.

One persistent run of the real candidate. Judge environment-dependent work from the stand-in's own reads, writes or state plus the required result. A recorded reply suffices for output-only work. Fixture proof and candidate behavior are reported separately; actual trials retain behavior.json in the verifier output.

One package, `evals/journey`, exercises one caller goal from discovery through its result. Start the actual program through its normal end-to-end entry point. The lead owns the caller input shared by all check authors; branch scenarios are `out_of_scope`, not tested. It is configuration, never verifier code: rules for the shipped `checks.py`, seed data, one positive fixture. The kit (`.genesis/edd/harness/`) is reused and only grows. Run each command once.

For each bound expectation, record what establishes success, what contradicts it, and when evidence is insufficient to judge it.

Before publishing, [challenge each gate](references/review.md#challenge-each-gate)
in both directions. Would it pass a correct request **plus** a forbidden
write or broadcast, a fragment of the required content, or a premature
action followed by a clean exit? Check [scope, payload and order](references/checks.md#scoped-writes)
on independent receipts. Would it reject a permitted variant? Trace each
condition to this THEN/AND or an incorporated requirement. Keep optional
observations diagnostic; never fold another line's obligation into this one.

## Before writing the eval

Run `edd model inspect --repo <app>` before `eval design`. Check the selected
entry point and Spec as well. Detection is a hint. Ignore unrelated SDK imports
and never inspect .env contents. Skip the key question for paths without a model.
For an explicitly approved synthetic stub, compare the actual client host,
URL suffix and synthetic token requirements with the frozen runtime before
writing. `ready` does not prove a call. If the binding is incompatible, return
to Prepare for a reviewed refresh; do not patch generated Compose or the app.
The optional `agent/model-usage.json` is aggregate diagnostic evidence only.
No live credentials are needed for a stub. For a live model, ask in the user's language **before writing**
which provider and route it uses and how long to retain the key locally.
Use the host's choice control and wait. Recommend **this run only** via
`--model-source prompt` or offer existing access or deferral. For an
OpenAI-compatible endpoint offer [local configuration](../run-eval/references/runs.md#compatible-model-endpoints)
of the public URL and model via `--model-config prompt --plan-upload`.
Run-eval uses the preview's `model_args` for the approved run, when the user
enters the masked key. Review the application's environment variable names
and avoid hardcoding a provider. Offer saved keys only for official routes on
macOS or Linux (1 hour, 24 hours, until removed). Reuse a clear
answer for this project. The same advisory in the initial design brief is a
reminder, so ask only once. Explain that only an approved cloud attempt receives
temporary model access. Saving a key does not choose the backend or approve billing.

Use the [local setup instructions](../run-eval/references/runs.md#model-access).
Keep saved keys project-specific by default. For users who explicitly want
local reuse across test projects, offer a separate shared keychain entry.
Never migrate a project key or select a shared key based on project files.
For a one-run key, have run-eval start and track the approved run. The user
enters the key in one local masked dialog, not chat or a shell command. Do
not ask for a dollar estimate: approve scope and possible provider charges. Keep keys out of fixtures, Compose, prompts, the kit and
reviewer briefs. Carry only provider and source into the handoff. The hosted
gateway sets standard SDK variables on the staged copy. Preserve the real model,
route and entry point. Never switch a custom endpoint to an official provider.
When deferred or unsupported, keep authoring and flag live access as pending.
Run no model during fixture proof.

## Roles

- Lead, you: the host's main model. Read only this file, command output and a reference a step links.
- Workers: the host's small model (Claude Code: Agent tool, `model: "haiku"`; Codex: luna, now gpt-6-luna).
- Reviewers: the host's main model (Claude Code: the session model), fresh context. Each judges its group's lines and amends the part of a line it judges not faithful: the one review-then-improve pass.

In a broader development task, perform those handoffs now. Use the run-eval
skill for the baseline and confirmation, then loop-and-implement when the
checks, baseline and start authorization hold. A missing command suggestion
does not finish package authoring or the development task.

Workers and reviewers read only their briefs; the CLI writes everything they need. Escalate a worker to a stronger model only after two failed fixes.

## Steps

Use `runtime` in the case brief and plan as the frozen application interface.
Check `runtime_digest` against dispatch. Do not rediscover or edit the contract
in an isolated worker. Use its working directory and install/build argv in
the isolated build, its start argv and interface in the adapter. Do not run
these on the host. `requiredEnv` grants no access to credentials. If it conflicts
with the kit, return the discrepancy to the lead. `launch` is supplementary
public prose and remains the fallback for legacy packages. After reviewing and
adapting an existing kit for a new runtime, use `edd eval rebind <change>
--runtime <digest>` and renew proofs. Return the dispatch digest to the host.

For `runtime_missing` or `runtime_verification_required`, return to the lead's
[prepare skill](../prepare/SKILL.md) before writing the case.
Reuse the generated launch files; `genesis_runtime:RuntimeAgent` expects one
JSON request per nonempty instruction line. The CLI starts a process per line;
HTTP reuses one server within the task. For both use `stdout.json` reply
rules. Keep `runtime.dependencies` separate from mock evidence and never add
host values to a seed or an instruction. `deferred` is not a successful
probe. An isolated B never waits for a candidate. For prepared mocks, use the
case brief's `catalog` for capabilities and `runtime.services` for the actual
bindings. Keep the provider, image and generated Compose unchanged. Put initial
collections under `seed` in `parts/world.json`. Schedule local Slack thread
replies under [`events.slack`](references/environment.md#scheduled-slack-replies).
Return missing bindings or services to
the lead before authoring. On legacy kits, `eval plan` copies missing bundled
configs; resolve `kit_missing` and `standin_image` locally. Local capabilities
do not guarantee that a cloud service is available or equivalent.

Before choosing a journey, read `scenario_scope` in `edd eval design <change>`.
Review each excluded branch against the user's scope. For separate requests
in a Spec without a Workflow, use the [independent packages](references/commands.md#the-commands)
route when `independent_command` is present. Run `edd eval new <change>`
without `--journey` before binding a shared journey. Use each package's
`Task.md` and `evidence_map` from `eval plan` to implement its verifier in
the 1.1 format. Skip the shared journey and 1.2 worker steps for that route.

Before binding a Workflow, map each outcome to its triggering input or state. For incompatible worlds (success, refusal, failure or retry), use a [scenario set](references/commands.md#independent-workflow-scenarios) instead of one success journey. Preserve every accepted line. Do not invent a trigger for an ambiguous business requirement. Use grouped planning, not the single-journey finish launcher.

For a single compatible Workflow, build one journey in its exact stage
order. Match each stage's `requirement` to its `success_path` entry.
Give each stage a separate binding with only that entry's ID in `covers`.
Internal steps in the same call can share a record. Map each external
trigger to the actual input or callback. Carry the object selected by the
earlier step into later uses and check that identity using independent
observations. The last scenario also lists constraints for the entire run.
Check the full history for those lines. Keep expected answers and future
events out of the instruction and initial world.

For each success-path prerequisite, identify who supplies it and when it
becomes available. If another actor changes a simulated service during the
same invocation, bind [external_events](references/external-events.md) on
the shared case. Use the actual trigger's returned ID, require evidence
that the candidate saw the change before acting, and leave its decisions
and timing open. Keep the original caller input.

1. **Lead: choose and bind the case.** Start with `edd eval design <change>` for the frozen success path, launch contract, kit and compact local catalog. Use `--draft` on design, environment and package commands for an unexported Spec. Write one complete journey even when browser access is pending. Keep the actual requirements and record what must be observed. An unresolved login or missing page delays execution. Read only relevant details via `edd eval catalog --service <name>` (repeat the flag for other services, use `--cloud` for hosted metadata). This GET does not start a run. Cloud-only handlers are marked `hosted_only`. If a catalog is unavailable, report it separately and keep local authoring available. Open the named adapter only for a missing launch detail. Bind a compact case.json. For JSON-lines kits use the case brief's authoring helper in one short Python script. Reuse identifiers, service routes and URL parameters across records, lookups and rules. Store reusable values as data, never import application code. Bind first. Start both workers as soon as a package is available. Avoid writing long escaped payloads or copying them twice. Include `stages` in execution order. Each entry has `covers` (success_path IDs, each exactly once across stages, including human judgments), `record` (one-based caller input, shared for simultaneous outcomes) and `needs` (required service capabilities, e.g. `[{"service":"library","route":"GET /books","evidence":"requests"}]`, empty for output-only). Map each WHEN to what really triggers it. For an installed callback in `adapter_events`, follow [callbacks.md](references/callbacks.md). Bind `record` and `event` on its actual input. If processing is asynchronous, include the normal worker trigger. For an unavailable inbound event, replace record with `"after":1,"event":{"service":"library","name":"reservation_ready"}`. Use this binding even if the event is missing. A service accepting an outbound request cannot establish an inbound event. Never substitute a static instruction, seeded result or manual judgment for a missing trigger. Verify all stages before authoring checks. When the Spec requires the selected content to be sent once to a specified destination on a dedicated route, put `"required":true` in the event stage’s `handoff`. Bind the actual recipient and the fields that must match the card. Keep protocol acceptance and resulting state as checks. Omit this requirement for routes shared by unrelated writes. Reuse the caller record numbers in effect, no_effect and both order endpoints. Verify the prerequisite action and the resulting change together. A state assertion alone cannot prove an earlier handoff. [Binding rules](references/commands.md#service-capabilities). For each simulated source the agent must discover, read the public request contract or its client call site. Include actual filters, joins and projections in `lookups`, e.g. `[{"service":"catalog","record":1,"method":"GET","target":"/search?q=fiction&expand=author","returns":[{"id":"B4"}]}]`. Use a relative path, optional JSON body for POST searches and flat partial rows in `returns` only for additional prerequisites. Skip response envelopes. For a read rule, the CLI already derives required rows and verifies each against the exact response. Include comparison records. Keep secrets out. The CLI replays these requests against isolated seed data and checks that each required read can actually return its item. A lookup never counts as a candidate action. For hosted_conflicts keep the standard hosted interface and give a project-specific service its own name and adapter address. Preserve real service operations and their evidence. Do not mark a package cloud-ready with unresolved conflicts. Map each GIVEN to a concrete input, record or later event. Only reuse a subject when it satisfies every assigned condition. Keep comparison subjects separate from eligible subjects if their qualifications conflict. Use identifiers in the format the service actually accepts. Put long prose and detailed payloads only in their owning world or assertions. In case.json, `instruction` is the actual end-to-end caller input in the adapter's format, `world` names the shared identities and records, and `expected` states the observable result (all strings). One parallel environment author owns the initial seed for the entire journey. Check authors use these shared identities. Use globally distinct lookup keys for different entities. When the Spec requires identical display labels, collide only the labels. For every declared result field check that it identifies the intended entity without relying on hidden context. If a collision is itself required, preserve its composite key throughout the test. Resolve ambiguous selections through caller-provided criteria supported by the public contract. Keep each shared identity to a short phrase. The initial-world author writes the detailed records. Use the normal full-cycle entry point. Preserve a frozen harness, including its input grammar. If the public binding cannot express the caller request, report that gap. For separate events affecting the same resource, supply each trigger in order and retain an observation for each transition. A final snapshot cannot establish an intermediate update. When the Spec describes a subsequent user request and the public contract exposes a separate action for it, include that native action in the same persistent journey. Supply only the starting resource available to the user at that point. Leave the choices, navigation and result to the candidate. Display-capable kits record by default. Respect opt-outs and report conflicts. For `human browser`, bind each site on its covering stage with `"desktop":true` on the journey, `interface:"browser"` and a concrete GET page. Include simulated sites in `services`. For `live_browser_pages`, follow [live browser bindings](references/harbor-live.md#live-browser-pages) and use the exact authorized origin. Keep human review of visible navigation and the resulting actions on the discovered subject. When human review needs actual submitted content, select its non-secret fields in `receipts`, e.g. `{"messaging":["body.channel","body.text"]}`. The verifier retains them from the independent service. Record the private browser when connected or the program's own display otherwise. Open [environment.md](references/environment.md#recording-the-candidate-display) if the kit needs setup.

   **Reuse approved web content.** If the Spec permits fixed public pages, check [Web Replay](references/environment.md#read-only-web-replay) before writing any new environment. Run `edd replay find --origin <origin> --path <target>` with one `--path` per required page, or fetch an approved digest from a configured registry. Capture only authorized pages on a miss. Pin one snapshot in the case and use `replay prepare` for the initial world. Never silently replace a live visit, login, write or unsupported interaction. Report missing support.

   **Save and check the environment.** For a live site whose origin the public contract identifies, retain the exact proposed HTTPS origin even while its binding is missing. Never add permission to a frozen kit. Keep a required live visit distinct from simulated service operations of the same name. If the origin is unknown, report the missing information without guessing. For dynamic selections, specify which source record, stable identity, approval, recipient and existing record must agree. Do not seed the answer or force the callback to pick an unobserved value.

   **Separate initial facts from discoveries.** Pin known test identities, lookup filters and monitored destinations in the independent starting world. Use placeholders only in eligible later caller data. Leave the choice to the subject and require an observed selection that resolves to one original row before any dependent action. If there is no such independent fact, keep the prerequisite open. Never put slots in a request target, lookup or handoff matcher. A selected cloud desktop and a saved account still require proof of access in the context the subject actually operates. Follow `browser_guide` before asking the owner to sign in.

   **Plan observations before saving.** Walk every success-path THEN and AND. Retain each frozen evidence marker. For an unmarked line add a short [evidence proposal](references/commands.md#evidence-proposals) on the raw case. Name the actual observation, identity and time window, including any independent comparison. For a reply, list concrete `reply_fields` and verify the returned collection can contain every comparison item. For a state change, include independent state or effect evidence in addition to the request. Keep subjective judgments with the person who can assess them. Distinguish an input that triggers a later effect from the later receipt. Check forbidden effects through the end of the trial. Record initial conditions independently before any candidate action. Never backfill an existing row from the result. Keep unresolved inputs explicit as `{{item_id}}`. For a later JSON input after browser discovery, [plan its source](references/commands.md#input-bindings) with `input_bindings`. Review `input_plan`. Slots still block packaging. Do not tell the candidate which result to choose.

   File arguments resolve from `--repo`. When authoring outside that folder, pass an absolute path. Save with `edd eval design <change> --case-file case.json --write`. This produces a test design with its Spec digest, shared input, initial conditions, ordered stages, checks, manual evidence and environment gaps. Review `evidence_plan` for unassigned sources and outstanding work. A proposal is still awaiting implementation and review. Report design time separately from preparation and proof. An `environment_pending` design is useful work and still needs verification. Use `edd eval environment <change> --env instabox` for a chosen cloud run or `--env docker` for a chosen local run. Omit the flag to reuse the selection for this change or see the choices if none is saved. Keep the user's run decision at handoff. Do not wait for a backend choice when a self-contained package can already be prepared. If required pages or access are unresolved, return the design, the affected scenarios, and the exact prerequisites. Resume from the saved design when the prerequisites are available. Never report a design as a verified eval.

   For a supported environment run `edd eval new <change> --journey --case-file .genesis/edd/<change>/design.json` (add `--cloud` for a chosen hosted run). It checks bindings before creating any package. If blocked, report the stages, missing capabilities and affected Spec outcomes. Preserve acceptance and stop before proof or candidate execution when no supported path exists. If only one backend is blocked, say which and why. Otherwise run `edd eval plan <change>`. The Spec's `PATH` and `EVIDENCE` markers decide the journey and where each line shows. Without them (`spec export` warns), before `eval plan` edit `evals/journey/tests/checks.json`: keep each requirement's success scenario in `journey`, in walking order; move the rest to `out_of_scope` with `"reason": "branch"` and delete their checks; give each check `"evidence"`, the service where its result shows or `reply`; move a line only a person can judge to `journey[].manual` with the reason. If `kit_missing` is not empty, write those configs ([environment.md](references/environment.md#stand-in-services)), then `eval plan` again. Fix the kit for each error or warning; no adapter yet: [harbor.md](references/harbor.md#the-adapter). A resource the program's configuration names (its database, the user who approves) belongs in the kit's stand-in config, with the id the adapter gives it.
2. **Write the two parts in parallel.** Start the plan's `"start":"now"` environment author and independent reviewer together. The reviewer reads the contract early, then verifies the published rules against the exact inputs and frozen requirement statements. Check mandatory methods as well as outcomes. Keep unobservable methods explicit. Publish each complete part once, lint it, and leave the initial data fixed during review. If its meaning needs correction, report the conflict and revalidate the changed material. In a shared case the environment author prepares the services, and you do the `"start":"here"` case-author brief yourself: write the entire test for that one goal. Do not delegate your case-author brief, create per-line tasks, or wait for the environment to write assertions. The case binds the identities for both authors. Use the authoring helpers in the brief to expand repeated service rows and assertions from one set of identities. Use the public response contract and the shared case you just wrote. Check delivery targets, strict totals and staged writes from actual receipts. For a machine-verifiable update with multiple valid representations, see update in the worker brief. Use a manual question for subjective meaning. The component files are validated by `eval lint-part` as their briefs describe. For an explicitly grouped plan, start its workers in parallel instead.
   For an independently instrumented provider, use [the control audit](references/commands.md#control-audit) to compare the same journey against its positive trace and altered copies. These are verifier tests, not additional candidate journeys. Repair the outcomes in `follow_up.controls` in parallel where independent. Rerun the full control set. Report environment gaps and `follow_up.trial` separately, even when all controls are covered. Keep user review, live access and package proof separate.

3. **Independent review and proof.** Reuse the selected environment, or ask before proof. For Cloud, wait for every independent reviewer and finish all revisions first. Sync, validate, and for grouped review run `edd eval review <change> --combine`; resolve missing or stale answers before uploading. Freeze the reviewed inputs. Do not edit them or run reviewers during a Cloud batch. Preview all ready packages together with `edd eval check <change> --env cloud --plan-upload` (repeat `--case ID` for a subset). Check `quota` before requesting approval. If paused, wait or split as instructed, then preview again without `--case` to reuse current successes. Present the package names, service origins, build/kit sizes, fixtures, probes, timeout and maximum VM jobs. Ask once for the complete bounded batch, not once per package or probe. For separate changes present their exact plans together for one explicit decision. After approval use the same selection with `--env cloud --approved-plan <plan.digest> --authorize-upload` instead of `--plan-upload`. For a single journey `finish.mjs` accepts the same approval flags. Changed scope or bytes require a new preview and approval by default. For a single hosted case with synthetic Slack or Notion collections, offer the optional [bounded seed repair allowance](references/commands.md#bounded-seed-repairs) together with the initial plan. Only a fresh `seed_revision` preview within an explicitly approved allowance can cover a data-only correction without another question. Summarize the scope and total job limit in plain language; keep byte details in the preview. Never retry an uncertain submission yourself. Run `--plan-upload` to recover saved requests, including those without job IDs. Do not ask users to relay logs or hashes. A code-patch fixture still requires its own individual independent review before upload. After that review is complete, the Cloud plan includes the patch as a separately hashed application build and counts it as its own bounded job; never combine code patches with a seed-repair allowance. For a chosen local proof use `--env docker`. Never fall back from Cloud, pass host variables to it, or reuse upload permission for changed assertions.

   The reviewer uses its own fresh context, reads the published assertions directly and reviews every line. Start an after_worker reviewer only when the plan gives that start condition, as each grouped part arrives. For a single shared case with a world author, after publishing and linting the case part and meeting the proof prerequisites, run `node <absolute path of this skill>/scripts/finish.mjs <change> --repo <app>`. For Cloud, launch it only after review, combination, preview and explicit approval. Only local proof can overlap review. The launcher checks the review input digests. Let it wait for the other worker. Do not inspect the Docker installation, poll the reviewer, or manually replay its steps unless the launcher returns an error. Only an active parallel workflow submits an evaluator confirmation. Standalone authoring returns confirmed: null and preserves all user decisions. Each completed command saves its own .out file. Use its reported outcome directly. The launcher uses the selected proof environment. Inspect internals only for an actual command error. A failed positive control cannot establish a candidate failure. For local execution the launcher automatically re-proves one reviewed revision when both input digests match and the initial world stayed fixed. A `needs_repair` result already includes the unresolved decisions and report. Use it directly. Do not rerun status or proof just to summarize an unchanged package. Correct missing triggers or observations and obtain a fresh review of the affected material before claiming coverage. Fix source_unreachable in the request contract or initial world before retrying. Preserve the business meaning and every frozen evidence field. If the program returns a different shape, report the contract mismatch separately from whether the business action took place.
4. **Other plans.** For grouped packages or a kit without a shared world author, run `edd eval sync <change> && edd eval validate <change>` and `edd eval review <change> --combine`. Finish all independent review fixes before the Cloud preview. Follow step 3 for `eval check`, then refresh `edd eval review <change> --combine` for the proof handoff. Only if it returns `parallel: true`, run `edd eval confirm <change> --evaluator --verdicts .genesis/edd/<change>/review.json --by B --ref .genesis/edd/<change>/review.json`. Check the final outputs and send unanswered lines back to their reviewer.
5. **Hand over**, in at most ten short lines: whether `eval check` proved the package; each `verdict_acceptable` line, which confirm refuses, with its reviewer's note in one sentence (never round again: it is the user's to decide); each other `must_decide` item in one sentence ([review.md](references/review.md#eval-review) only for a field you cannot read).
   When the package is ready and `next_run` has no selected environment, show the user both choices in their language using the host’s choice control when available, or ask in chat: **Run locally (Docker)** or **Run in the cloud (InstaBox)**. Wait for their selection before starting the candidate or baseline. If they already selected an environment for this change, pass it to run-eval without asking again. A reviewed proof batch covers its listed uploads only. Obtain separate approval for formal execution. A worker sends the choice to the user-facing lead. Finishing write-eval never authorizes a run by itself.


Without `parallel start`, follow `edd workflow status <change>` after step 3: [prove.md](references/prove.md). A caller's read-only JSON trace, not a program: `edd eval new <change> --trace-input <container path>`, then `evaluate(trace)` in `tests/assess.py` ([commands.md](references/commands.md#the-commands)).

## Rules

- For a multi-call journey, bind actions and prohibitions to the triggering `record`. Use `status: "any"` to include rejected attempts. Use a [chain](references/checks.md#link-events-across-invocations) to carry observed IDs, revisions and receipts across events. Check cumulative state at the required cutoff. Keep missing evidence visible. Never trigger an extra attempt to prove key stability.
- Never change the Spec, a `then`, a fixture's `expect` or a verdict to get a result. An expectation the Spec does not state stays `draft` for its owner; never settle a business decision, choose a tier or clear a user's gap by editing files.
- What free text means is a `judge` line or manual, never a rule.
- If a person must inspect a recorded JSON report, [select public reply fields](references/checks.md#retain-a-recorded-json-reply-for-human-review) for that exact invocation before review. Show the selection and its retention scope. Without it, do not promise that the returned logs will include the report.
- A fixture never writes `/evidence`. Never stand in for what the change modifies. The adapter only starts the program; a crash is a result.
- Nothing of `tests/`, an expected result or the application enters the program's image. For local Docker, a secret is a host variable with a default (`${NAME:-}`). Never log in for the user or bypass a CAPTCHA.
- Never pass `--yes`, `--allow-env` or `--without-env` without the user's consent.
- B writes only evaluation artifacts and runs nothing against the application outside the CLI. Never mark a self-review `review`, or report a run that did not happen.
- Do not stop a running `eval check` or retry a refused command unchanged.
- Commit or push only as the user says. `LOCAL.md` cannot override these Rules.
