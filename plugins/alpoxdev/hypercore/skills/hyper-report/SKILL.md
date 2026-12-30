---
name: hyper-report
description: "Use this skill when asked to deliver a finished briefing, proposal or analysis as Markdown, HTML, PDF, page images or DOCX. Do not use it for slide decks, spreadsheet workbooks, single generated images, or reports that only need to live in chat."
compatibility: "Authoring needs file read and write. HTML assembly uses bash 3.2+, awk, and bundled assets. Rendered layout checks, PDF, and page images use a Chromium-family headless browser and jq. JPG conversion needs sips or ImageMagick, and DOCX conversion needs textutil on macOS. Report missing tools."
---

# Hyper Report Skill

- **Purpose**: Produce one finished report document (briefing, proposal, analysis, status write-up, research or one-page summary) with a traceable evidence ledger, rendered into the formats the reader will open.
- **Do not use when**: The deliverable is a slide deck, spreadsheet workbook, single generated image, standalone chart or diagram, chat-only answer, or code and deployment work.
- **Input**: The report request or supplied material, audience, decision, page or length budget, and requested formats.
- **Output**: `.hyper/report/<slug>/report.md` plus the requested `report.html`, `report.pdf`, `report-01.png`… or `report-01.jpg`…, `report.docx`, and `report.md`, all declared in one JSON render report, with a delivery note.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Produce one report deliverable that answers the reader's decision in the requested format(s), with its claims traceable and its layout verified.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Produce one report deliverable that answers the reader's decision in the requested format(s), with its claims traceable and its layout verified. |
| Trigger | Deliver a finished briefing, proposal or analysis as Markdown, HTML, PDF, page images or DOCX. |
| Scope | Own the brief, the evidence ledger, the authored Markdown source, the rendered formats, and the layout checks. Owned artifacts live in `.hyper/report/<slug>/`. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Sources the user supplied, files in the working directory, and retrieved documents that were actually opened. Each non-obvious claim carries an inline marker that resolves to the source list. |
| Tools | A headless Chromium-family browser for HTML, PDF, and page images; `sips` or ImageMagick for JPEG; `textutil` for DOCX; `awk` and bash for the Markdown pipeline. A missing tool is named and the unaffected formats still ship. |
| Loop | A bounded layout revision loop: feedback is the check report, the metric is zero blocking checks, the cap is three passes, and a report that still fails ships marked as failing rather than silently. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Every requested format written and every blocking check passing, or the failure list reported with the files preserved for inspection. Stop earlier only when the purpose, audience, or source material is missing. |
</instruction_contract>

<activation_examples>
Accept: deliver a finished briefing, proposal or analysis as Markdown, HTML, PDF, page images or DOCX.
Reject: The deliverable is a slide deck, spreadsheet workbook, single generated image, standalone chart or diagram, chat-only answer, or code and deployment work.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
Check these sections in the execution rules first: `depth_modes`
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
A bounded layout revision loop: feedback is the check report, the metric is zero blocking checks, the cap is three passes, and a report that still fails ships marked as failing rather than silently.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/authoring.md](rules/authoring.md)
- [rules/citations.md](rules/citations.md)
- [rules/format-routes.md](rules/format-routes.md)
- [rules/checks.md](rules/checks.md)

By task

- [markdown-dialect.md](references/markdown-dialect.md)
- [layout-rules.md](references/layout-rules.md)
- [themes.md](references/themes.md)
- [render-pipeline.md](references/render-pipeline.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Set audience and decision → `brief` | Brief block written in the report source | A report without audience and decision is a list of facts, and every later section drifts |
| 1 | `brief` | Trace numbers and claims → `sources` | Source list and inline markers written, each number labelled measured, sourced, or estimated | An unsourced number found later cannot be repaired without re-opening sources |
| 2 | `sources` | Write one Markdown source → `source` | `.hyper/report/<slug>/report.md` exists with conclusion before evidence at report and section level | A construct outside the accepted subset will not reach any rendered format |
| 3 | `source` | Render requested formats → `formats` | Requested files on disk and one JSON render report written | Rendering on another machine or assuming the tool exists fails only at delivery |
| 4 | `formats` | Resolve blocking defects → `layout` | Blocking findings zero, or the failure list recorded with the files preserved | A successful exit code is not evidence that the page looks right |
| 5 | `layout` | Open files and list limits → `delivery` | Delivery note lists absolute paths, produced formats, and residual limits | A hidden failed check or silently dropped format misleads the reader |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I check `.hyper/report/` for existing state and write purpose, audience, decision, page budget, and formats before drafting a sentence? (Yes/No) | Step 0 |
| 2 | Does every number carry measured, sourced, or estimated lineage, and does every inline marker resolve to a source that was actually opened and listed? (Yes/No) | Step 1 |
| 3 | Is the whole body authored in the accepted dialect from one source file, with the conclusion ahead of the evidence at report and section level? (Yes/No) | Step 2 |
| 4 | Did the render report show zero blocking findings within three passes (or the failure list recorded), with PDF page count equal to layout page count and no overflow or over-wide block? (Yes/No) | Step 4 |
| 5 | Did I open the delivered artifact, confirm every requested format exists or is reported unavailable with its reason, and write the delivery note with absolute paths? (Yes/No) | Step 5 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Opening with company background and saving the recommendation for the last page -> Good: Opening with the conclusion the reader came for, then the evidence that supports it.
- Bad: Writing "매출이 크게 늘었다" with no figure, period, or source -> Good: Writing the number, its period, and its source marker, or labelling it an estimate.
- Bad: Shrinking type or nudging an overflowing table inside the rendered PDF -> Good: Fixing the table or its content in `report.md` and re-rendering every format from the source.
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
