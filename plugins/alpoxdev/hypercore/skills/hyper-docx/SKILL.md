---
name: hyper-docx
description: "Use this skill when asked to create, inspect or revise a Word .docx, track changes or check its layout. Do not use for Google Docs or Hangul (.hwp/.hwpx) files, PDF-only output, spreadsheet or slide formats, or prose that is never rendered into a document."
compatibility: Needs Python 3.8+ and only the standard library for build, inspect, verify, revision, and comment work. A visual proof needs either a Chromium-family headless browser (PDF of the rendered HTML) or LibreOffice (docx to PDF); `doctor` reports which is present and the skill never installs one.
---

# Hyper DOCX

- **Purpose**: Produce or change one `.docx` that a word processor opens without repair, and back every claim about it with a verify report or a rendered page.
- **Do not use when**: The output is a slide deck, spreadsheet, PDF-only artifact, Hangul or Google Docs file, or prose that never becomes a file.
- **Input**: The content and a target path for a new document, or an existing `.docx` plus the change wanted; optional page preset, font, margins, and whether a proof render is needed.
- **Output**: The `.docx` at the requested path, its verify report, a rendered page or PDF when layout matters, and a Korean summary naming every check that did not run.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Produce or change one Word document and prove it opens, reads, and lays out as specified.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Produce or change one Word document and prove it opens, reads, and lays out as specified. |
| Trigger | Create, inspect or revise a Word .docx, track changes or check its layout. |
| Scope | Build from a spec, inspect, verify, render a proof, apply or clear tracked changes, add comments, replace text as a revision. Installing office suites, converting to other document formats as the main output, and publishing are out of scope. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Every claim about a file comes from its bytes: the inspect report, the verify report, a rendered page, or a text extraction. A remembered layout is not evidence. |
| Tools | `assets/tools/hyper_docx.py` for every operation; `doctor` first to learn what the current machine can run. |
| Loop | One bounded repair loop: a verify failure or an unreadable file gets at most two fixes; after that the run reports `blocked` with the failing check and its detail. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | `delivered` when the file exists, verify passes, and the proof is recorded; `prerequisite_missing`, `awaiting_input`, or `blocked` otherwise. This skill never commits or pushes. |
</instruction_contract>

<activation_examples>
Accept: create, inspect or revise a Word .docx, track changes or check its layout.
Reject: The output is a slide deck, spreadsheet, PDF-only artifact, Hangul or Google Docs file, or prose that never becomes a file.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
One bounded repair loop: a verify failure or an unreadable file gets at most two fixes; after that the run reports `blocked` with the failing check and its detail.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/document-model.md](rules/document-model.md)
- [rules/korean-document.md](rules/korean-document.md)
- [rules/review-workflow.md](rules/review-workflow.md)
- [rules/runtime-and-verification.md](rules/runtime-and-verification.md)

By task

- [ooxml-elements.md](references/ooxml-elements.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 1. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 1 | Request + disk | Fix path and edit mode → `scope` | Path, format, language, preset, and new/edit recorded | Writing before reading overwrites the file the user meant to keep |
| 2 | `scope` | Run `doctor` → `doctor` | One JSON object names the interpreter, the headless browser, LibreOffice, and the capabilities derived from them | A capability claimed without the probe fails later at render time |
| 3 | `doctor` | Inspect parts or draft the spec → `source` | Structure JSON or a written spec exists | Guessing from surrounding prose misstates styles, direct formatting, and geometry |
| 4 | `source` | Build or edit selected parts → `document` | `out.docx` exists and the spec sits next to it | Without the spec or its numbers the geometry check cannot rerun |
| 5 | `document` | Run `verify` against the spec → `verify` | `result: pass`, every check `pass` or honestly `skipped` | A red check is the file Word offers to repair |
| 6 | `verify` | Render the affected pages → `layout` | A page image or PDF recorded, or the missing capability named | A structural pass says nothing about appearance |
| 7 | `layout` | Open in another reader → `reader` | Same visible text, no repair prompt or error | One reader agreeing with itself is not independent evidence |
| 8 | `reader` | List files and limits → `delivery` | Summary delivered with every unverified item named | A silent gap reads to the user as a pass |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I read any existing file and record path, format, language, preset, and new/edit before building? (Yes/No) | Step 1 |
| 2 | Did `doctor` run, and does every capability the report relies on read `yes` or get named as a gap? (Yes/No) | Step 2 |
| 3 | Does `verify` report `pass` with no `skipped` check hidden inside it, and is the spec or the same numbers available for the geometry check? (Yes/No) | Step 5 |
| 4 | Is every layout claim backed by a rendered page or PDF, or labelled "structure only"? (Yes/No) | Step 6 |
| 5 | Did a second reader open the file, and did the Korean summary name each unverified item? (Yes/No) | Step 7 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Claiming a file opens or lays out correctly without a `verify` run or a rendered page -> Good: Running `verify` on every delivered file and adding `render --pdf` with the page image when layout is in question.
- Bad: Editing a binary `.docx` as text, or rewriting one part without keeping the other parts byte-identical -> Good: Mutating the part tree through `docxlib`, marking only the changed parts dirty, and leaving every other part byte-identical.
- Bad: Delivering a file whose verify reports `fail`, or folding a `skipped` check into a pass claim -> Good: Fixing the failing check, or delivering `blocked` with that check and its detail verbatim.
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
