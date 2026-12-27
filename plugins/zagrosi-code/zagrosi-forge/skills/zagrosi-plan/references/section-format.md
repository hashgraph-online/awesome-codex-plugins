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

`test_command` is the suite an integration receipt must run as literal argv: one
program, with no shell syntax, and backslashes only as path separators, never
escapes. Quote words with spaces, and wrap a compound command as `sh -c '...'`.
Plan postflight refuses one that cannot bind.

PROJECT_CONFIG may add `coverage_command: ["<arg>", ...]` on one line: a JSON
array of strings for the [review map](../../zagrosi-implement/references/review-map.md),
where `{coverage_dir}` names its report folder. Add it now; a later edit stales
every receipt. Plan text never runs: the helper offers it as a command to check.
To map coverage without a second suite run, put the map's
[coverage options](../../zagrosi-implement/references/review-map.md#coverage)
in `test_command` instead.

Add [compact-plan metadata](plan-format.md) for a single canonical section.
For detached execution, omit it and follow [physical authoring](detached-plan-format.md).
For multiple sections, use `| Section | Depends on | REQ | Owns | Tests |`;
record execution order/shared sequencing once.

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

Replace the example with inspected facts and keep each label at the start of its
own line; gates read them. Unfinished fields or a blocked review cannot pass.
Keep source IDs exactly; for a brief without IDs, source links must
cover its visible content. Do not hide mappings in comments or fences.

The Contract supplies implementation, tests and acceptance without repeating them
under separate headings. Dependencies/order stay in the index. Log triaged
choices under `## Decisions` as a [decision log](../../zagrosi-forge/references/elicitation.md#log);
add `## Risks` only for material detail; short evidence can hold other facts.
Depth still controls investigation and review, including compatibility, security,
alternatives and consequential failure modes. Legacy Goal/Tests first/Implementation
contract/Acceptance sections remain supported; detached plans use their physical route.

Bind `REQ-*` to observable acceptance and tests: path/case, expected RED, command.
Any language can use `Case:`/`Behavior:`, `Expected:`, and `Command:` labels.
Start each case on its own `Case:`/`Behavior:` line with its own `Expected:`
(other labels, such as `Expected failure now:`, are not read) and a `Command:`
unless the text names one. Gate findings name the missing label.
For documentation/cosmetic-only changes, use `verification_mode: inspection`,
`Inspection: <actual check>`, `Expected: <observable result>`, and
`test_rationale: <documentation-only/cosmetic-only/formatting-only reason>`.
Inspection mode covers the whole section, so keep tested requirements elsewhere;
put its `Expected:` before any `Case:`/`Behavior:` line. With a shared
`codex-plan.md`, sections hold local deltas: a verified section contract supplies
tests, implementation and acceptance; owned files show ownership; goal,
dependencies, risks and rollback stated once in the plan and index count for each.
Keep local inputs/outputs/errors explicit. List owned repo-relative paths as
bullets or a closed `text` fence; separate read-only references. Each file has
one owner unless edits are explicitly sequenced. Include applicable rollback
and stop conditions. Link shared contracts precisely; never copy background.
Review requires a verdict plus actual reviewed scope/result.

## Compatibility

New mutable plans require a `## Compatibility` section in each section file.
Use the [shared declaration and execution contract](../../zagrosi-implement/references/compatibility.md):
one fenced JSON object declares protected source, checks and their provenance,
or `not_required` with a concrete reason. Keep the protected behavior and intended
changes in the existing Contract; do not create another behavior ledger.
An undecided draft cannot pass admission. Existing undeclared plans remain legacy;
the pinned detached protocol retains its own evidence format.

## Acceptance journeys

When a decision depends on actor, starting state or an alternate action, add
`## Acceptance journeys` to the section that implements it. Give each material
case its own check. List the requirement in the section's visible prose.
A prose-only heading remains descriptive. To require captured evidence, use one fenced JSON array under the heading.

```json
[
  {"id":"reopen","requirement":"REQ-001","actor":"eligible approver","starting_state":"Rejected invoice, uploader independence off","action":"Reopen","expected":"Invoice returns to review","check":"tests/test_invoice.py::test_reopen_allowed","argv":["python","-m","pytest","tests/test_invoice.py::test_reopen_allowed"]},
  {"id":"return","requirement":"REQ-001","actor":"eligible approver","starting_state":"Pending invoice, uploader independence off","action":"Return to Finance","expected":"Finance receives the invoice","check":"tests/test_invoice.py::test_return_allowed","argv":["python","-m","pytest","tests/test_invoice.py::test_return_allowed"]}
]
```

For each case, pass `--section SECTION --journey ID -- <exact argv>` to
`implement-verify`. The operator supplies the command. Forge checks it
against the declaration, captures its outcome, and requires fresh evidence
for every case before recording the section. `journey-status --planning-dir
PLAN --section SECTION` lists current outcomes, `traceability` shows planned
coverage, and the section record retains the digest of each passing receipt.
