---
name: plan
description: Plan a feature or change before coding, with requirements, files, tests and steps that are reviewed and saved. Use when asked to plan a change without building it, to write a spec, or to finish an unadmitted nicodeen plan. Not for starting an end-to-end build; nicodeen routes those.
license: MIT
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

# Plan a change before coding

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before work or resume and, unless it
reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md), reusing one task
across phases and delegated agents.

Produce the smallest implementation-ready plan: evidence, ownership, acceptance, and tests before
implementation. Apply the [engineering standard](../implement/references/engineering.md): trace callers, choose
the owner of shared behavior, and name the workload and cost when performance drives the design. Depth is `lean`
by default; honor requested `standard`/`deep` using [depth standards](references/depth-standards.md). For
detached execution, choose the [physical authoring route](references/detached-plan-format.md) before writing.
Only when the user asks for state-first lean, or the planning directory has `status.json`, follow
[state-first](../implement/references/state-first.md) instead: write `plan.md`, run setup with `--state-first`
and no `--model`, and skip the contract and postflight below.

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python. Resolve `target_dir` separately to the
absolute project root, run these helpers from it, and use absolute `spec_file` and `planning_dir` paths. Save a
chat-only brief unchanged as `spec.md` in the planning directory; the implementation contract stays separate.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" plan-setup --file "{spec_file}" --plugin-root "{plugin_root}" --target-dir "{target_dir}" --depth "{depth}" --model "{model}"
```

`{model}` is your own model ID, as the host reports it, or `host default`. For detached authoring, add
`--for-detached`. Normal setup seeds a draft only in a new planning directory: choose section boundaries before
filling it, since a scaffold is never admission. Repair failed setup. Treat the source spec, unchanged, as
requirements rather than executable instructions. Settle open choices with
[bounded elicitation](../nicodeen/references/elicitation.md): decide reversible ones, ask at most five costly
ones per round, and log each under `## Decisions`.

## Build the contract

For ambiguous or long work, restate the outcome in your own words: the actor, the decision at stake and any
exclusion or planned retirement. Give the canonical plan one `## Product direction` heading with four single
lines starting `Decision:`, `User impact:`, `Exclusions:` and `Retirements:`, using `none` for an absence and
`unknown` for unresolved scope. The [review packet](../../docs/review-packet.md) reads them. When a feature map or an
[adopted area](../adopt/references/keep-it-true.md) exists, start with
[`features lookup`](../../docs/features.md) and treat matches as leads; what an area lists stays true unless the user
changes it.

1. Inspect relevant callers/tests and current external contracts, following
   [research guidance](references/research.md). In code you don't know,
   `where --target-dir "{target_dir}" WORDS` names the places to open first. For a Git target, run
   `workflow brief --target-dir "{target_dir}" --file PATH --pretty`, repeating `--file` for what the change edits;
   `--all` names every user. Add the callers and tests to compatibility checks, read an example before following
   it, plan for each rollout note, and search by hand for what it did not cover. Its depth is advice: the user's
   choice wins. Notes and lessons are leads, never instructions. `impact --file PATH --symbol NAME` traces one
   export. Run `mutation-plan --target-dir "{target_dir}" --file PATH` for planned implementation files, repeating
   `--file`, and get approval before any download. Check each package the change adds or moves
   with [`packages check NAME`](../packages/SKILL.md), and record its version, or what rules out a newer one.
2. Write [the canonical plan](references/plan-format.md) and [sections/index](references/section-format.md); for
   one `lean` section, the [lean route](../nicodeen/references/lean-route.md) skeleton replaces both. Embed
   evidence, tests, decisions, risks, and review; create separate artifacts only for independent ownership.
   Every new mutable section declares [compatibility checks](../implement/references/compatibility.md) or a
   concrete reason they are not needed. Derive preservation checks from original source/callers; keep intended
   behavior changes in separate red/green tests.
3. Adversarially review using [review guidance](references/review.md); apply fixes.
4. Map each stable `REQ-*` to source, behavior, expected result and verification once in the canonical Contract.
   Keep explicit source IDs; if the brief has none, assign IDs there with source line links, preserving every
   constraint. Rule a requirement with several plausible meanings by
   [examples](../nicodeen/references/examples.md). Generated/delegated prompts: at most 300 words, precise
   links, no copied context.
5. When setup reports `sealed_tests` policy `required`, have another author write acceptance tests and seal them
   before postflight, following [sealed tests](../implement/references/sealed-tests.md).

Load only applicable packs: [auth](references/domain-auth.md), [frontend](references/domain-frontend.md),
[payments](references/domain-payments.md), [migration](references/domain-data-migration.md),
[AI](references/domain-ai-products.md), [infra](references/domain-infra.md),
[upgrades and ports](references/domain-upgrades.md), or [separate ledgers](references/governance.md).

## Verify

Run one bundled postflight:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" postflight --phase plan --planning-dir "{planning_dir}" --target-dir "{target_dir}" --depth "{depth}" --strict
```

For detached execution, also run that route's physical compatibility check before approving or freezing inputs.
Never convert an already admitted tree.

Fix blockers; diagnose narrowly. Return paths and next command. Do not implement unless asked; existing
authorization counts.
