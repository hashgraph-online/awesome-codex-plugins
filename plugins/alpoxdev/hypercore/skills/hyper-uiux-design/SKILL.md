---
name: hyper-uiux-design
description: "Use this skill when asked to produce both a screen mockup image and matching standalone HTML before implementation. Do not use it for one image that is not a product screen, a visual-direction brief or audit, production frontend or native code, or a requirements document."
compatibility: "Needs file read and write under `.hyper/uiux-design/`, renders images via `../hyper-imagegen/SKILL.md` using the runtime's exposed image tool, and compares HTML in an already available browser (or reports the match check skipped). Never installs tools, logs into reference sites, or uses API keys."
---

# Hyper UIUX Design

- **Purpose**: Design 1 to 6 app or web screens before implementation by settling tokens, abstracting public UI patterns, generating mockup images, building matching standalone HTML screens, and recording approval and handoff notes.
- **Do not use when**: Requesting a non-UI image, a code restyle/slop audit, production React/native implementation, bulk reference scraping, or a PRD/text wireframe.
- **Input**: Screen/flow request, platform (`mobile`, `tablet`, `web`), theme (`light`, `dark`, `both`), and optional project `DESIGN.md` or user references.
- **Output**: Mockup images, standalone `.hyper/uiux-design/<slug>/html/*.html` files, and Korean `.hyper/uiux-design/<slug>/mockup-notes.md` ending with one `Result:` line.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Deliver approved product-screen mockups plus matching standalone HTML files and implementer handoff notes.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Deliver approved product-screen mockups plus matching standalone HTML files and implementer handoff notes. |
| Trigger | Produce both a screen mockup image and matching standalone HTML before implementation. |
| Scope | Resolve screens/platform/theme, settle tokens, log public references, summarize patterns, write complete content + briefs, render via `hyper-imagegen`, review/revise within 3 briefs, build/match standalone HTML within 3 passes, and save `.hyper/uiux-design/<slug>/mockup-notes.md`. No project source file is edited. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Log URL, read date, and public-access status per [rules/reference-use.md](rules/reference-use.md); label image checks `seen`, `computed`, or `not checkable in an image` per [rules/mockup-is-evidence.md](rules/mockup-is-evidence.md); label HTML bands `match`, `differs`, or `not checkable` per [references/html-match.md](references/html-match.md). |
| Tools | File read/write, optional public web read, `hyper-imagegen` with its default runtime image tool, and optional browser screenshot capability. |
| Loop | Per screen/theme: at most 3 briefs (changing one item while restating invariants); per HTML screen: at most 3 browser comparison passes in band order. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | End at `approved`, `awaiting_approval`, `briefs_saved`, `awaiting_input`, or `blocked`; never write production app code, commit, or push. |
</instruction_contract>

<activation_examples>
Accept: produce both a screen mockup image and matching standalone HTML before implementation.
Reject: Requesting a non-UI image, a code restyle/slop audit, production React/native implementation, bulk reference scraping, or a PRD/text wireframe.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
Per screen/theme: at most 3 briefs (changing one item while restating invariants); per HTML screen: at most 3 browser comparison passes in band order.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/reference-use.md](rules/reference-use.md)
- [rules/mockup-workflow.md](rules/mockup-workflow.md)
- [rules/mockup-is-evidence.md](rules/mockup-is-evidence.md)

By task

- [review-checklist.md](references/review-checklist.md)
- [reference-sites.md](references/reference-sites.md)
- [visual-quality-recipe.md](references/visual-quality-recipe.md)
- [mockup-brief.md](references/mockup-brief.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Confirm screens and platform → `scope` | Scope line recorded | Prevents wrong viewport, theme, or duplicate slug collisions |
| 1 | `scope` | Resolve design tokens → `tokens` | Token table with source recorded | Ensures every screen and HTML file shares one visual system |
| 2 | `tokens` | Record public patterns → `references` | Source log and pattern summary recorded | Grounds hierarchy in real patterns without copying a brand |
| 3 | `references` | Lock content for each screen → `briefs` | Content sheet and immutable briefs ready | Writing briefs before real copy produces empty wireframe bars |
| 4 | `briefs` | Render or record the capability gap → `images` | Passing mockups or `briefs_saved` / `blocked` | Unchecked renders ship garbled Hangul, missing states, or low density |
| 5 | `images` | Compare HTML in nine bands → `html` | HTML files and 9-band match tables recorded | Proves the HTML opens offline and matches the approved mockup |
| 6 | `html` | Record the approval state → `approval` | `mockup-notes.md` saved with exact `Result:` terminal | Separates visual evidence from final production code contracts |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Were tokens settled with their source before any brief, and were all references read publicly without login or bulk scraping? (Yes/No) | Step 1 |
| 2 | Was complete, internally consistent copy written before each brief, with zero placeholder bars or third-party brand names? (Yes/No) | Step 3 |
| 3 | Did every image get a checklist review table, token-computed contrast, character-level `정확 n/m`, and `<= 3` briefs? (Yes/No) | Step 4 |
| 4 | Does every HTML file open offline with real text, inline SVG, zero embedded mockup image, and a 9-band match table (`<= 3` passes or skipped reason)? (Yes/No) | Step 5 |
| 5 | Does `.hyper/uiux-design/<slug>/mockup-notes.md` end with one valid `Result:` terminal and zero edits to project source files? (Yes/No) | Step 6 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Writing a brief with "placeholder bars" or fewer Korean labels so text rendering is easier -> Good: Writing every exact label, number, and date in the content sheet first and auditing `정확 n/m` after render.
- Bad: Embedding the generated mockup image as a `background-image` or `<img>` inside the HTML file -> Good: Building standalone semantic HTML/CSS from the token block, real text, and inline SVG icons only.
- Bad: Marking `Result: approved` when no browser was available to run the 9-band HTML comparison -> Good: Delivering the HTML while recording why comparison was skipped and holding `approved` until verified or approved with that caveat.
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
