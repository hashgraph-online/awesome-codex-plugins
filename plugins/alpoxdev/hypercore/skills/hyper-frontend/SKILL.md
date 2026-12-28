---
name: hyper-frontend
description: "Use this skill when asked to build or repair a web UI, match a supplied reference or verify responsive states in a browser. Do not use it for choosing or auditing the visual direction, project structure or tooling, native app UI, or reading a blocked page."
compatibility: "Needs file read, search, and edit over the target project and its own build and test commands. Rendered checks use an already available browser capability and are reported as static-only (`not verified`) when none exists; the skill never installs a browser, driver, or dependency. Writes only under the project's source and `.hyper/frontend/`."
---

# Hyper Frontend

- **Purpose**: Build, fix, reference-match, or browser-verify web UI code (HTML, CSS, JS, React, Vue, Svelte, Astro) so layouts survive stress content, controls keep fixed dimensions across states, motion degrades safely, and claims carry rendered proof.
- **Do not use when**: Choosing visual direction or auditing AI-slop aesthetics, setting up repo architecture/linting, building native mobile/desktop UI, reading blocked external web pages, or committing code.
- **Input**: A web UI build, fix, match, or verify request, target frontend source files, optional visual reference (`--match`), and project build/browser capabilities.
- **Output**: Scoped frontend edits (none in `verify` mode) plus `.hyper/frontend/<slug>/report.md` labeling every claim `static`, `rendered`, or `not verified` and ending with one `Result:` line.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Deliver web UI changes that hold real content, preserve control dimensions across states, move safely, and are proven in a rendered browser.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Deliver web UI changes that hold real content, preserve control dimensions across states, move safely, and are proven in a rendered browser. |
| Trigger | Build or repair a web UI, match a supplied reference or verify responsive states in a browser. |
| Scope | Detect stack and tokens; select mode (`build`, `fix`, `match`, `verify`); define scroll ownership and state matrix; implement minimal edits; verify in browser; write `.hyper/frontend/<slug>/report.md`. Brand direction, dependency installs, deployments, commits, and unrelated refactors stay out. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Every claim carries `static`, `rendered` (with viewport, theme, and state), or `not verified` per [rules/rendered-verification.md](rules/rendered-verification.md). |
| Tools | File read/search/edit, project build/test commands, and any already available browser capability (if absent, mark rendered rows `not verified` -> `delivered_unverified`; never install browsers or drivers). |
| Loop | Bounded repair loop: capture, isolate failing layout/state relationship, apply smallest fix, recapture. Cap at two repair passes before ending as `blocked`. `verify` mode never edits or loops. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Report ends with exactly one `Result:` terminal: `delivered`, `delivered_unverified`, `awaiting_input`, or `blocked`. Never commits or pushes. |
</instruction_contract>

<activation_examples>
Accept: build or repair a web UI, match a supplied reference or verify responsive states in a browser.
Reject: Choosing visual direction or auditing AI-slop aesthetics, setting up repo architecture/linting, building native mobile/desktop UI, reading blocked external web pages, or committing code.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
Bounded repair loop: capture, isolate failing layout/state relationship, apply smallest fix, recapture. Cap at two repair passes before ending as `blocked`. `verify` mode never edits or loops.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/layout-and-states.md](rules/layout-and-states.md)
- [rules/motion-and-interaction.md](rules/motion-and-interaction.md)
- [rules/rendered-verification.md](rules/rendered-verification.md)

By task

- [reference-fidelity.md](references/reference-fidelity.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 1. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Print the `[현재 단계: …]` banner in the execution rules at every transition.
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 1 | Request + disk | Identify framework and mode → `stack` | Mode, stack, and token conventions recorded | Inventing parallel styles breaks project consistency |
| 2 | `stack` | Read adjacent components → `patterns` | Neighbor component patterns noted before editing | Blind authoring duplicates primitives already in the repo |
| 3 | `patterns` | Assign scroll owner and states → `states` | Scroll owner and state matrix written down | Unassigned scroll or missing states cause clipped footers and layout jumps |
| 4 | `states` | Extract reference constraints → `reference` | Reference contract recorded (or non-`match` noted) | Eyeballing screenshots drifts spacing, hierarchy, and breakpoints |
| 5 | `reference` | Edit only in write mode → `change` | Scoped source edits saved with zero unrequested dependencies (`verify` untouched) | Unscoped refactors or layout-property animations create regressions |
| 6 | `change` | Stress content and static checks → `stress` | Typecheck/tests pass and static stress checks recorded | Happy-path copy hides overflow and truncation bugs |
| 7 | `stress` | Exercise the capture matrix → `browser` | `rendered` observations captured (or explicitly marked `not verified` when no browser exists) | Source reading alone cannot prove CSS layout, focus visibility, or CLS |
| 8 | `browser` | Label evidence and limits → `report` | `report.md` written on disk with evidence labels and valid `Result:` terminal | Unlabeled claims or missing `Result:` misrepresent static edits as browser-proven |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Were neighboring components, existing tokens, scroll ownership, and the state matrix defined before editing markup/CSS? (Yes/No) | Step 3 |
| 2 | Do interactive controls keep identical box dimensions across states, with zero hover-only actions and `prefers-reduced-motion` support? (Yes/No) | Step 5 |
| 3 | Did the project's own typecheck/build/test commands run and pass without installing unrequested packages or browsers? (Yes/No) | Step 6 |
| 4 | Is every claim in `report.md` labeled `static`, `rendered` (with viewport/theme/state), or `not verified` (`delivered_unverified` if no browser)? (Yes/No) | Step 7 |
| 5 | Did `verify` mode edit zero files, preserve unrelated user work, and end `.hyper/frontend/<slug>/report.md` with one valid `Result:` line? (Yes/No) | Step 8 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Read JSX/CSS and claim "모바일과 로딩 상태에서 깨지지 않습니다 (`delivered`)" without opening a browser -> Good: Measure viewports and states in an available browser (`rendered`), or label them `not verified` and end `Result: delivered_unverified`.
- Bad: Swap `"저장"` for `"처리 중..."` without fixed min-width/height so the button jumps on click -> Good: Lock control dimensions across idle/loading/disabled states and verify computed box size in Step 7.
- Bad: Run `npx playwright install` or add a new animation library to complete a check -> Good: Use only already-available project/browser tools, native CSS `transform`/`opacity` with `prefers-reduced-motion`, and report missing capabilities honestly.
</forbidden>

<validation>
- [ ] Target and mode still match.
- [ ] Every applicable step has distinct proof.
- [ ] Required outputs exist and pass their own checks.
- [ ] State any unverified item and respect the mode terminal.
</validation>

## Sources

> Checked 2026-12-12.

`rules/execution.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.md` (LOCAL)
