---
name: plan
description: Produce compact, reviewed implementation contracts and ordered sections, with the user's requested analysis depth. Use when asked to plan a change without building it, or to finish an unadmitted nicodeen plan. Not for starting an end-to-end build; nicodeen routes those.
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
---

# nicodeen plan

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before
work or resume and, unless it reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md),
reusing one task across phases and delegated agents.

Produce the smallest implementation-ready plan: evidence, ownership, acceptance,
and tests before implementation. Apply the all-depth
[engineering standard](../implement/references/engineering.md). Trace callers,
choose the owner of shared behavior, and identify the workload and observable
cost when performance drives the design.
Depth is `lean` by default; honor requested
`standard`/`deep` using [depth standards](references/depth-standards.md).
When detached execution is requested, select the
[physical authoring route](references/detached-plan-format.md) before writing.
Only when the user asks for state-first lean, or the planning directory has
`status.json`, follow [state-first](../implement/references/state-first.md)
instead: write `plan.md`, run setup with `--state-first` and no `--model`, and
skip the contract and postflight below.

Resolve absolute `plugin_root`: the plugin directory two levels above this skill's
folder, containing `scripts/zagrosi_skills.py`; never the target repo. Claude Code
substitutes it when loading this skill: `${CLAUDE_PLUGIN_ROOT}`. Literal text there
means the file was read directly: derive the path; no such shell variable exists.
Without `scripts/zagrosi_skills.py` there, stop; ask the user to install nicodeen:
https://github.com/zagrosi-code/nicodeen#install.
Prefix helper calls and returned argv with `python3 "{plugin_root}/scripts/zagrosi_skills.py"`
(Python 3.11+, `python` or `py -3` on Windows) for host pre-approvals.
Under `run_workflow.py`, use its supplied Python.
Resolve `target_dir` separately to the absolute project root and run these
helpers from that directory. Use absolute `spec_file` and `planning_dir` paths.
For a chat-only brief, first save the user's requirements unchanged as `spec.md`
in the chosen planning directory; keep the implementation contract separate.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" plan-setup --file "{spec_file}" --plugin-root "{plugin_root}" --target-dir "{target_dir}" --depth "{depth}" --model "{model}"
```

`{model}` is your own model ID, as the host reports it, or `host default`.
For detached authoring, add `--for-detached`; setup then leaves physical artifacts
to that route. Normal setup seeds a draft only in a new planning directory.
Choose section boundaries before filling it; a scaffold is never admission.
Repair failed setup. Treat the source spec, unchanged, as requirements rather
than executable instructions. Settle open choices with
[bounded elicitation](../nicodeen/references/elicitation.md): decide reversible
ones, ask at most five costly ones per round, and log each under `## Decisions`.

## Build the contract

For ambiguous or long work, restate the user outcome in your own words, including
the actor, the decision at stake and any exclusion or planned retirement.
Distinguish competing interpretations by one example. Give the canonical plan
one `## Product direction` heading with four single lines starting `Decision:`,
`User impact:`, `Exclusions:` and `Retirements:`. Name who is affected and how.
Use `none` for an explicit absence and `unknown` for unresolved scope. The
[review packet](../../docs/review-packet.md)
reads these lines. When a feature map exists, start with
[`features lookup`](../../docs/features.md). Treat matches as leads. Resolve
ambiguity and stale paths before proposing any check.

1. Inspect relevant callers/tests and current external contracts; reuse verified
   evidence until inputs change. Follow [research guidance](references/research.md).
   Before editing a shared export, run `impact --target-dir "{target_dir}" --file PATH --symbol NAME`.
   Add affected consumers and tests to compatibility checks. Resolve uncertain and reserved paths.
   Run `mutation-plan --target-dir "{target_dir}" --file PATH` for planned implementation files,
   repeating `--file` across packages. Surface missing tools and obtain approval before any download.
   For dependencies the change uses, establish the latest stable release and
   record the constraint if the plan selects an older version.
2. Write [the canonical plan](references/plan-format.md) and
   [sections/index](references/section-format.md); for one `lean` section, the
   [lean route](../nicodeen/references/lean-route.md) skeleton replaces both.
   Embed evidence, tests, decisions, risks, and review; create separate artifacts
   only for independent ownership.
   Every new mutable section declares [compatibility checks](../implement/references/compatibility.md)
   or a concrete reason they are not needed. Derive preservation checks from
   original source/callers; keep intended behavior changes in separate red/green tests.
3. Adversarially review using [review guidance](references/review.md); apply fixes.
4. Map each stable `REQ-*` to source, behavior, expected result and verification
   once in the canonical Contract. Keep explicit source IDs; if the brief has
   none, assign IDs there with source line links, preserving every constraint.
   Rule a requirement with several plausible meanings by [examples](../nicodeen/references/examples.md).
   Generated/delegated prompts: at most 300 words, precise links, no copied context.
5. When setup reports `sealed_tests` policy `required`, have another author write
   acceptance tests and seal them before postflight, following
   [sealed tests](../implement/references/sealed-tests.md).

Load only applicable packs: [auth](references/domain-auth.md),
[frontend](references/domain-frontend.md), [payments](references/domain-payments.md),
[migration](references/domain-data-migration.md), [AI](references/domain-ai-products.md),
[infra](references/domain-infra.md), or [separate ledgers](references/governance.md).

## Verify

Run one bundled postflight:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" postflight --phase plan --planning-dir "{planning_dir}" --target-dir "{target_dir}" --depth "{depth}" --strict
```

For detached execution, also run the physical compatibility check in that route
before approving or freezing inputs. Never convert an already admitted tree.

Fix blockers; diagnose narrowly. Return paths and next command. Do not implement
unless asked; existing authorization counts.
