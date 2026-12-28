---
name: hyper-pptx
description: "Use this skill when asked to build, inspect or edit PowerPoint .pptx slides, transitions or animations and verify slide images. Do not use for slide images only, PDF-only output, Google Slides, or Keynote."
compatibility: Needs bash 3.2+, jq, zip, unzip, xmllint, perl, and one Chromium-family browser binary (Playwright chrome-headless-shell, Chromium, Chrome, Edge, or Brave) for the preview, slide images, PDF, and layout checks. No Python, Node, or office suite is required, and nothing is installed.
---

# Hyper PPTX

- **Purpose**: Build, edit, or read a `.pptx` through a typed JSON spec, a bundled renderer, and a slide-by-slide image check.
- **Do not use when**: The deliverable is slide images only, a PDF only, Google Slides or Keynote, or a theme design with no content to place.
- **Input**: The material (notes, outline, document, CSV, existing `.pptx`), the audience and the decision, plus optional palette, format list, and output directory.
- **Output**: `<out-dir>/<slug>.pptx` with `<slug>.deck.json` kept beside it, `<slug>.html` and one `<slug>.png` per slide (`<slug>.pdf` on request), and a closing report.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Deliver a correct, readable, editable `.pptx` that opens without a repair prompt.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Deliver a correct, readable, editable `.pptx` that opens without a repair prompt. |
| Trigger | Build, inspect or edit PowerPoint .pptx slides, transitions or animations and verify slide images. |
| Scope | Read the material, choose slide kinds, write `<slug>.deck.json`, run `scripts/render-deck.sh`, read every slide image, repair, deliver. For an existing deck, `scripts/inspect-deck.sh` then `scripts/edit-deck.sh`. Transitions and element animations are written from a closed list of effects; building themes or SmartArt, and motion that needs PowerPoint to verify, are out of scope. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Every claim, number, and label comes from the user's words or a file that was read. A claim that was inferred is marked as inferred in the closing report. |
| Tools | File read and search, file write, a shell for the three scripts, image viewing for the slide PNGs. A missing browser or `zip` blocks the run; the scripts report it instead of writing a partial file. |
| Loop | Bounded repair loop: render, read the JSON report and every PNG, fix the spec, re-render. At most three repair passes. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Pass plus a read of every slide image; or three repair passes spent with the remaining defects reported; or blocked (exit 3) with the spec kept and the unblocking step named. |
</instruction_contract>

<activation_examples>
Accept: build, inspect or edit PowerPoint .pptx slides, transitions or animations and verify slide images.
Reject: The deliverable is slide images only, a PDF only, Google Slides or Keynote, or a theme design with no content to place.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
Bounded repair loop: render, read the JSON report and every PNG, fix the spec, re-render. At most three repair passes.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/deck-narrative.md](rules/deck-narrative.md)
- [rules/layout-and-typography.md](rules/layout-and-typography.md)
- [rules/render-and-verify.md](rules/render-and-verify.md)

By task

- [spec-format.md](references/spec-format.md)
- [motion.md](references/motion.md)
- [research-charts.md](references/research-charts.md)
- [pptx-internals.md](references/pptx-internals.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
For existing decks replace steps 2–4 with the edit table in the execution rules. Keep the same keys for edit evidence.
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Inventory content → `inventory` | Content inventory written down | A deck built without the source loses the numbers the room will ask about |
| 1 | `inventory` | Order slides and claims → `story` | Deck plan states one claim per slide | Wrong slide kinds force a full re-render later |
| 2 | `story` | Save the deck spec → `spec` | Spec file on disk | Guessed fields and units fail the renderer's schema |
| 3 | `spec` | Render the deck → `render` | Exit 0 with report and files written | Exit 3 means a partial run, and that output is never deliverable |
| 4 | `render` | Inspect every slide image → `images` | `status: pass` and every slide image viewed | Overflow and collisions are visible only in the images |
| 5 | `images` | Inspect the saved package → `package` | Exit 0 | Proves the package opens without a repair prompt |
| 6 | `package` | Report paths and slide count → `delivery` | Closing report delivered | Unmarked inference reads as fact |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I check `<out-dir>` for an existing spec, deck, or passing render and read the material before writing the spec? (Yes/No) | Step 0 |
| 2 | Does every slide `title` carry one claim from the material, with every number keeping its unit and base? (Yes/No) | Step 1 |
| 3 | Did I read the JSON report and view every PNG before calling the render passing? (Yes/No) | Step 4 |
| 4 | Did `inspect-deck.sh --check` exit 0 on the delivered file, with the spec kept beside it? (Yes/No) | Step 5 |
| 5 | For an edit, did I write a new file and leave the input deck untouched? (Yes/No) | Step 2 |
| 6 | Does the closing report name the files, palette, fonts, checks, and every inference or limit? (Yes/No) | Step 6 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Delivering a `fail` render, an exit-3 run's `.pptx`, or a file the scripts did not write -> Good: Deliver only after `status: pass`, every PNG viewed, and `inspect-deck.sh --check` exits 0, and report the measured slide count.
- Bad: Editing `assets/runtime/` or a baked HTML file so a check passes -> Good: Fix the spec or the source data and re-render.
- Bad: Generating images, SmartArt, or a corporate theme, or claiming a template was applied -> Good: Place pictures that already exist by path, use the shipped palettes, and say the template was not applied.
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
