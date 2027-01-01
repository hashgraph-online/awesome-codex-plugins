# Sections

Start `sections/index.md` with detected values and sequential names:

```markdown
<!-- PROJECT_CONFIG
runtime: <runtime>
test_command: <command>
END_PROJECT_CONFIG -->
<!-- SECTION_MANIFEST
section-01-foundation
END_MANIFEST -->
Dependencies: none.
Execution order: section-01-foundation.
Parallel: no siblings.
```

`test_command` is the suite an integration receipt runs as literal argv: one program, no shell syntax, and
backslashes only as path separators. Quote words with spaces, and wrap a compound command as `sh -c '...'`. Plan
postflight refuses one that cannot bind.

To map coverage, optionally put the [review map's options](../../implement/references/review-map.md#coverage) in
`test_command` now, or add `coverage_command: ["<arg>", ...]` to PROJECT_CONFIG on one line, where
`{coverage_dir}` names the report folder. A later edit to either stales every receipt. Plan text never runs by
itself.

Add [compact-plan metadata](plan-format.md) for a single canonical section. For detached execution, omit it and
follow [physical authoring](detached-plan-format.md). For multiple sections, use
`| Section | Depends on | REQ | Owns | Tests |` and keep the execution-order and parallel lines.

For a canonical section, use these headings and bind each requirement once:

````markdown
## Contract
### REQ-001
Source: spec.md#L1-L3
Behavior: Trim label edges in the existing helper; preserve case, internal spaces and errors.
Expected: test_trim_edges maps " Ada Lovelace " to "Ada Lovelace"; current code preserves edges.
Command: uv run pytest tests/test_labels.py

## Owned files
- src/labels.py
- tests/test_labels.py

## Compatibility
```json
{"version": 1, "mode": "not_required", "reason": "New trimming only; no caller relies on untrimmed labels."}
```

## Evidence
Inspected callers, runtime and existing tests; record actual evidence, assumptions and rationale here.
Risk: an empty label stays empty; record actual compatibility and security risks.
Rollback: revert src/labels.py and tests/test_labels.py.

## Review
Verdict: pass
Reviewed: the actual contract, source coverage, edge cases, ownership and regression evidence; record findings.
````

Replace the example with inspected facts and keep each label at the start of its own line; gates read them.
Unfinished fields or a blocked review cannot pass. Keep source IDs exactly; for a brief without IDs, source
links must cover its visible content. Do not hide mappings in comments or fences.

The Contract supplies implementation, tests and acceptance once. Dependencies and order stay in the index. Log
triaged choices under `## Decisions` as a [decision log](../../nicodeen/references/elicitation.md#log), and add
`## Risks` only for material detail. Older Goal/Tests first/Implementation contract/Acceptance sections still
work.

Bind each `REQ-*` to a path or case, the failure expected now, and a command; the labels work for tests in any
language. Each `Case:` or `Behavior:` line starts a case and needs its own `Expected:` (other labels, such as
`Expected failure now:`, are not read) and `Command:`. One `Command:` before the first case, or a test command
in backticks on an unlabeled line or in a fence tagged with its shell, covers every case. `Expected:` and
`Command:` lines belong to the case above them even under a later heading, so write a test command in Evidence
without the label.

```markdown
### REQ-002
Source: spec.md#L4
Behavior: `normalize(None)` raises `TypeError`.
Expected: test_none_rejected fails now; passes after the change.
Command: uv run pytest tests/test_labels.py
Case: `test_bytes_rejected` passes `b" Ada "`.
Expected: test_bytes_rejected fails now; raises `TypeError` after the change.
Command: uv run pytest tests/test_labels.py
```

For documentation/cosmetic-only changes, use `verification_mode: inspection`, `Inspection: <actual check>`,
`Expected: <observable result>`, and
`test_rationale: <documentation-only/cosmetic-only/formatting-only reason>`. Inspection mode covers the whole
section, so keep tested requirements elsewhere; put its `Expected:` before any `Case:`/`Behavior:` line. With a
shared `codex-plan.md`, sections hold local deltas, and a goal, dependency, risk or rollback stated once in the
plan or index counts for each. List owned repo-relative paths as bullets or a closed `text` fence, apart from
read-only references. Each file has one owner unless edits are explicitly sequenced. Include applicable rollback
and stop conditions. Link shared contracts; never copy background. Review requires a verdict plus the scope and
result reviewed.

## Compatibility

Each section file of a new mutable plan needs a `## Compatibility` section: one fenced JSON object that
[declares](../../implement/references/compatibility.md#declare-once) the protected source, checks and their
provenance, or `not_required` with a concrete reason. Keep protected behavior and intended changes in the
Contract. Detached plans keep their own evidence format.

## Acceptance journeys

When a decision depends on actor, starting state or an alternate action, add `## Acceptance journeys` to the
section that implements it. Prose under the heading only describes. To require captured evidence, add one fenced
JSON array: each material case gets its own check, and its requirement appears in the section's visible prose.

```json
[
  {"id":"reopen","requirement":"REQ-001","actor":"eligible approver","starting_state":"Rejected invoice, uploader independence off","action":"Reopen","expected":"Invoice returns to review","check":"tests/test_invoice.py::test_reopen_allowed","argv":["python","-m","pytest","tests/test_invoice.py::test_reopen_allowed"]},
  {"id":"return","requirement":"REQ-001","actor":"eligible approver","starting_state":"Pending invoice, uploader independence off","action":"Return to Finance","expected":"Finance receives the invoice","check":"tests/test_invoice.py::test_return_allowed","argv":["python","-m","pytest","tests/test_invoice.py::test_return_allowed"]}
]
```

For each case, pass `--section SECTION --journey ID -- <exact argv>` to `implement-verify`. The section can be
recorded only with fresh passing evidence for every case. `journey-status --planning-dir PLAN --section SECTION`
lists outcomes, and `traceability` shows planned coverage. Have the driver
[report what happened](../../../docs/features.md#report-a-journey-observation) in a short, safe observation; the
exit code still decides.
