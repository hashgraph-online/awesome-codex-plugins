---
name: hyper-excel
description: "Use this skill when asked to inspect, create or patch a workbook, preserve formulas or convert CSV to .xlsx. Do not use for plain dataframes, PDF or slide output, or VBA macro authoring."
compatibility: Python 3.8+ using only the standard library; no third-party package is required for any bundled script. Reads .xlsx/.xlsm/.xltx packages directly.
---

# Hyper Excel

- **Purpose**: Read, analyze, create, or modify `.xlsx`/`.xlsm`/`.xltx` workbooks while leaving every unnamed package part byte-identical and sourcing every reported number from the file.
- **Do not use when**: The deliverable is a dataframe answer, chart image, PDF, slide, VBA/macro source, cloud spreadsheet API integration, or a legacy `.xls`/`.xlsb` file.
- **Input**: A workbook or CSV path, the requested change or question, and optionally the cells, ranges, sheets, or build spec that bound the work.
- **Output**: The changed or created workbook at a reported absolute path, part-digest evidence for untouched parts, and a Korean report of what changed, what was verified, and what stayed untouched.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Produce a correct workbook change or a sourced answer about workbook contents, with the untouched remainder proven intact.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Produce a correct workbook change or a sourced answer about workbook contents, with the untouched remainder proven intact. |
| Trigger | Inspect, create or patch a workbook, preserve formulas or convert CSV to .xlsx. |
| Scope | Owns inspection, in-place and copy patching, workbook creation, formula recomputation, and CSV intake for `.xlsx`/`.xlsm`/`.xltx`. Native pivot-table authoring and macro authoring are out of scope and stated as such. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Cells, formulas, styles, and part bytes read from the file itself; script output from `assets/tools/`; a third-party read-back when one is installed. |
| Tools | Shell plus Python 3.8+ standard library. Optional `uv`/`openpyxl` only for an independent read-back check, detected by `hyper_excel.py doctor` and never installed to satisfy a check. |
| Loop | One pass plus a bounded repair loop: verify, repair, re-verify, at most twice. A second failed verification stops the run and reports; it never silently retries. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Verification passed and the report is written; or a capability or verification gap blocks the run, reported with the exact failing check. |
</instruction_contract>

<activation_examples>
Accept: inspect, create or patch a workbook, preserve formulas or convert CSV to .xlsx.
Reject: The deliverable is a dataframe answer, chart image, PDF, slide, VBA/macro source, cloud spreadsheet API integration, or a legacy `.xls`/`.xlsb` file.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
Check these sections in the execution rules first: `tool_surface`, `mode_contract`
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
One pass plus a bounded repair loop: verify, repair, re-verify, at most twice. A second failed verification stops the run and reports; it never silently retries.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/workflow.md](rules/workflow.md)
- [rules/preservation.md](rules/preservation.md)
- [rules/verification.md](rules/verification.md)
- [rules/failure-modes.md](rules/failure-modes.md)

By task

- [readers-and-writers.md](references/readers-and-writers.md)
- [korean-formats.md](references/korean-formats.md)
- [large-data-and-pivots.md](references/large-data-and-pivots.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Inspect sheets and formulas → `baseline` | Baseline facts written with sheet names, dimensions, and formula count | A guessed sheet name or total becomes a confidently wrong answer |
| 1 | `baseline` | Choose read, build or patch → `scope` | Mode and change scope stated in one line | An unstated scope turns a cell edit into a silent rebuild |
| 2 | `scope` | Apply the scoped operation → `workbook` | Changed or created file at a known path | Partial or scattered edits cannot be verified or reverted |
| 3 | `workbook` | Verify formulas and untouched parts → `digests` | `verify` output captured, mismatch count named, digests equal | Unrecomputed formulas and dropped parts ship as facts |
| 4 | `digests` | Reopen the result → `readback` | Read-back result stated, or its absence named | A file that only the writer can open is not delivered |
| 5 | `readback` | Report path and mismatches → `delivery` | Korean report in the `rules/workflow.md` report shape | A report without the verification line overstates the result |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I read the on-disk state first and run `doctor` plus `inspect` before any claim about the file, quoting real sheet names? (Yes/No) | Step 0 |
| 2 | Did I state the mode and the exact cells, ranges, or sheets that change before writing anything? (Yes/No) | Step 1 |
| 3 | Did `verify` run with its mismatch count reported, and did the patch prove untouched parts kept their digest? (Yes/No) | Step 3 |
| 4 | Was the result read back by a named reader, and does the report carry path, changes, verification, and remaining limits? (Yes/No) | Step 4 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Answering "B열 합계는 12,400입니다" from a remembered or guessed layout -> Good: Running `inspect`, quoting the cell address and value, and saying whether it is a cached value or a recomputation.
- Bad: Deleting a sheet and rebuilding it to "clean up" a formatting request -> Good: Patching the named cells and proving the other parts kept their digest.
- Bad: Reporting a formula result after reading the cached `<v>` only -> Good: Running `verify` and reporting how many formulas matched, mismatched, or stayed unchecked.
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
