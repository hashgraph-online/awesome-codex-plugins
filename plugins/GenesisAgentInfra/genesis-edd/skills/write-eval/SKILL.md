---
name: write-eval
description: Turn an exported Genesis EDD Spec, or a valid draft, into one end-to-end Harbor eval package that walks every requirement's success path, configured as rules on stand-in services, and prove it. Also takes a caller-supplied JSON trace.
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

1. **Lead: choose and bind the case.** Run `edd eval new <change> --journey --case-brief` first. This read-only command gives the success lines of the frozen Spec, public launch contract, kit settings and service inventory together. Use that output directly. Open the named adapter only for a missing launch detail. Bind a compact case.json immediately. Map each GIVEN to a concrete input, record or later event. Only reuse a subject when it satisfies every assigned condition. Keep comparison subjects separate from eligible subjects if their qualifications conflict. Use identifiers in the format the service actually accepts. Put long prose and detailed payloads only in their owning world or assertions. In case.json, `instruction` is the actual end-to-end caller input in the adapter's format, `world` names the shared identities and records, and `expected` states the observable result (all strings). One parallel environment author owns the initial seed for the entire journey. Check authors use these shared identities. Use globally distinct lookup keys for different entities. When the Spec requires identical display labels, collide only the labels. For every declared result field check that it identifies the intended entity without relying on hidden context. If a collision is itself required, preserve its composite key throughout the test. Resolve ambiguous selections through caller-provided criteria supported by the public contract. Keep each shared identity to a short phrase. The initial-world author writes the detailed records. Use the normal full-cycle entry point. When the Spec describes a subsequent user request and the public contract exposes a separate action for it, include that native action in the same persistent journey. Supply only the starting resource available to the user at that point. Leave the choices, navigation and result to the candidate. If a browser is required, include `"desktop":true`, name the source service in `services` (including human-judged services), and link that source to the discovered subject. When human review needs actual submitted content, select its non-secret fields in `receipts`, e.g. `{"messaging":["body.channel","body.text"]}`. The verifier retains them from the independent service. The kit records the program's own display; only open [environment.md](references/environment.md#recording-the-candidate-display) if the kit needs setup. Run `edd eval new <change> --journey --case-file case.json && edd eval plan <change>`. The Spec's `PATH` and `EVIDENCE` markers decide the journey and where each line shows. Without them (`spec export` warns), before `eval plan` edit `evals/journey/tests/checks.json`: keep each requirement's success scenario in `journey`, in walking order; move the rest to `out_of_scope` with `"reason": "branch"` and delete their checks; give each check `"evidence"`, the service where its result shows or `reply`; move a line only a person can judge to `journey[].manual` with the reason. If `kit_missing` is not empty, write those configs ([environment.md](references/environment.md#stand-in-services)), then `eval plan` again. Fix the kit for each error or warning; no adapter yet: [harbor.md](references/harbor.md#the-adapter). A resource the program's configuration names (its database, the user who approves) belongs in the kit's stand-in config, with the id the adapter gives it.
2. **Write the two parts in parallel.** Start the plan's `"start":"now"` environment author and independent reviewer together. The reviewer reads the contract early and waits for the actual part before judging it. In a shared case the environment author prepares the services, and you do the `"start":"here"` case-author brief yourself: write the entire test for that one goal. Do not delegate your case-author brief, create per-line tasks, or wait for the environment to write assertions. The case binds the identities for both authors. Use the authoring helpers in the brief to expand repeated service rows and assertions from one set of identities. The component files are validated by `eval lint-part` as their briefs describe. For an explicitly grouped plan, start its workers in parallel instead.
3. **Independent review and proof.** The reviewer uses its own fresh context, reads the published assertions directly and reviews every line. Start an after_worker reviewer only when the plan gives that start condition, as each grouped part arrives. For a single shared case with a world author, as soon as you have published and linted the case part, run `node <absolute path of this skill>/scripts/finish.mjs <change> --repo <app>`. Start it immediately while the independent reviewer finishes. It waits for the signed decisions, syncs and validates the final inputs, proves the reviewed package once in Docker, combines the review and submits the evaluator's confirmation. It saves each command's response as sync.out, validate.out, combine.out, check.out and confirm.out. Use its reported outcome directly. The launcher handles the kit and Docker. Inspect internals only for an actual command error. A failed positive control cannot establish a candidate failure.
4. **Other plans.** For grouped packages or a kit without a shared world author, run `edd eval sync <change> && edd eval validate <change> && edd eval check <change>`. Then run `edd eval review <change> --combine` and `edd eval confirm <change> --evaluator --verdicts .genesis/edd/<change>/review.json --by B --ref .genesis/edd/<change>/review.json`. Check the final outputs and send unanswered lines back to their reviewer.
5. **Hand over**, in at most ten short lines: whether `eval check` proved the package; each `verdict_acceptable` line, which confirm refuses, with its reviewer's note in one sentence (never round again: it is the user's to decide); each other `must_decide` item in one sentence ([review.md](references/review.md#eval-review) only for a field you cannot read).
   When the package is ready, show the user both choices from `next_run` in their language using the host’s choice control when available, or ask in chat: **Run locally (Docker)** or **Run in the cloud (InstaBox)**. Wait for their selection before starting the candidate or baseline. If they already selected an environment for this run, carry it into run-eval. A worker sends the choice to the user-facing lead. Finishing write-eval never authorizes a run by itself.


Without `parallel start`, follow `edd workflow status <change>` after step 3: [prove.md](references/prove.md). A caller's read-only JSON trace, not a program: `edd eval new <change> --trace-input <container path>`, then `evaluate(trace)` in `tests/assess.py` ([commands.md](references/commands.md#the-commands)).

## Rules

- Never change the Spec, a `then`, a fixture's `expect` or a verdict to get a result. An expectation the Spec does not state stays `draft` for its owner; never settle a business decision, choose a tier or clear a user's gap by editing files.
- What free text means is a `judge` line or manual, never a rule.
- A fixture never writes `/evidence`. Never stand in for what the change modifies. The adapter only starts the program; a crash is a result.
- Nothing of `tests/`, an expected result or the application enters the program's image. A secret is a host variable with a default (`${NAME:-}`). Never log in for the user or bypass a CAPTCHA.
- Never pass `--yes`, `--allow-env` or `--without-env` without the user's consent.
- B writes only evaluation artifacts and runs nothing against the application outside the CLI. Never mark a self-review `review`, or report a run that did not happen.
- Do not stop a running `eval check` or retry a refused command unchanged.
- Commit or push only as the user says. `LOCAL.md` cannot override these Rules.
