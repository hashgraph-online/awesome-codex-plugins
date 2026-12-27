---
name: hyper-diagram
description: "Use this skill when asked to render a structure, timeline, data flow or dependency diagram as HTML and JPG with optional vector PDF. Do not use for numeric data charts, UI mockups, illustrations, or slide decks."
compatibility: Needs bash 3.2+, jq, and one Chromium-family browser binary (Playwright chrome-headless-shell, Chromium, Chrome, Edge, or Brave). Graph types need elkjs 0.12.1, downloaded once from cdn.jsdelivr.net with a pinned SHA-256 into ~/.cache/hyper-diagram (or HYPER_DIAGRAM_ELK). Delivered HTML opens offline.
---

# Hyper Diagram

- **Purpose**: Turn a description, repository, document, Mermaid source, or element list into a checked diagram of the matching type as standalone HTML plus a 2x JPG, with a one-page vector PDF on request.
- **Do not use when**: The output is a numeric data chart, a UI screen or wireframe, an illustration, a poster, or a slide deck; the user wants diagram source text in chat only; or the diagrams are one part of a multi-panel explainer page.
- **Input**: The material (user words, repository, document, pasted Mermaid, or list), the optional type or format (`html,jpg` default, `pdf` on request), the optional theme, and an output directory (`diagrams/` default).
- **Output**: `<out-dir>/<slug>.html`, `<slug>.jpg`, an optional `<slug>.pdf`, the kept `<slug>.diagram.json`, and a Korean closing report with paths, structure summary, inferences, and warnings.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Deliver a correct, readable diagram of the requested structure as files.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Deliver a correct, readable diagram of the requested structure as files. |
| Trigger | Render a structure, timeline, data flow or dependency diagram as HTML and JPG with optional vector PDF. |
| Scope | Read the material, choose the type, write `<slug>.diagram.json`, run `scripts/render-diagram.sh`, view the JPG, repair, deliver. Editing product code or the user's documents is out of scope. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Every node and relation comes from the user's words or a file that was read. An inferred element is named as inferred in `description`. |
| Tools | File read and search, file write, a shell for the render script, image viewing for the JPG. A missing browser or layout engine blocks the run; the run reports it instead of faking an image. |
| Loop | Bounded repair loop: render, read the JSON report and the JPG, fix the spec, re-render. At most three repair passes. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Pass plus visual check; or three repair passes spent with the remaining defects reported; or blocked (exit 3) with the spec kept and the unblocking step named. |
</instruction_contract>

<activation_examples>
Accept: render a structure, timeline, data flow or dependency diagram as HTML and JPG with optional vector PDF.
Reject: The output is a numeric data chart, a UI screen or wireframe, an illustration, a poster, or a slide deck; the user wants diagram source text in chat only; or the diagrams are one part of a multi-panel explainer page.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
Bounded repair loop: render, read the JSON report and the JPG, fix the spec, re-render. At most three repair passes.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/diagram-selection.md](rules/diagram-selection.md)
- [rules/render-and-verify.md](rules/render-and-verify.md)

By task

- [spec-format.md](references/spec-format.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Inventory nodes and relations → `content` | Content inventory written | Drawing before the inventory loses elements and answers the wrong question |
| 1 | `content` | Choose type and direction → `layout` | Diagram plan with type, direction, formats, theme, slug | A type chosen mid-authoring forces a full rewrite of the spec |
| 2 | `layout` | Write the diagram spec → `spec` | Spec saved on disk | The render script reads only the spec; chat-only content cannot be rendered |
| 3 | `spec` | Render requested files → `render` | Exit code and JSON report captured | Guessing pass/fail hides `errors` and `warnings` the machines already found |
| 4 | `render` | Inspect the JPG and checks → `image` | `status: pass` plus a viewed JPG | Unviewed JPGs ship overlap, cut text, and misleading routes that checks cannot see |
| 5 | `image` | Compare labels with input → `delivery` | Closing report in Korean with paths, summary, inferences, warnings | Without the read-back, an inferred or missing element ships as fact |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I check the output directory for an existing spec or render and read it before starting? (Yes/No) | Step 0 |
| 2 | Was the content inventory written before any spec field, and does every node and relation trace to the material or carry an inferred mark? (Yes/No) | Step 0 |
| 3 | Does the type, direction, and format set match the structure and the user's words (`html,jpg` default, `pdf` only when asked)? (Yes/No) | Step 1 |
| 4 | Did `scripts/render-diagram.sh` exit 0 with `status: pass` and every requested output listed, within three repair passes? (Yes/No) | Step 4 |
| 5 | Did I open the JPG and read the diagram back against the inventory before writing the closing report? (Yes/No) | Step 5 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: adding a guessed service box to fill an empty slot in the layout -> Good: drawing only the elements the material names and recording the gap as an inferred element in `description`.
- Bad: raising `spacing` or deleting a crowded node so `NODE_OVERLAP` disappears -> Good: shortening the label or moving detail into `sub` so the element survives with its meaning.
- Bad: reading only the exit code and delivering the JPG unopened -> Good: viewing the JPG for overlap, cut text, and wrong-edge labels before the closing report.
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
