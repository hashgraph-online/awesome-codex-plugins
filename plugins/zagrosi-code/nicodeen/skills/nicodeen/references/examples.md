# Decide by examples

When a requirement can mean two or three different things, ask with concrete examples instead of an abstract
question. The user judges results, not wording: one round of 5–12 examples, each pre-filled with your
recommended answer. Ask other open choices as ordinary questions.

## Write candidates

Name each ambiguity `AMB-1`, `AMB-2`… against an existing requirement ID. Give it 2–3 interpretations (capital
letters), the one you recommend and a one-line reason. Then write candidate inputs, at least five per round,
each with the outcome every interpretation predicts. Look for inputs where the interpretations disagree, and
cover each edge kind, `empty`, `boundary`, `error` and `concurrency`, or waive it with a reason.

Outcomes that differ only in case, spacing or a final period count as one, so spell such differences out ("keeps
the leading tab"). Keep every text on one line without `|` or HTML comments, outcomes within 80 characters, and
never phrase an outcome like an answer label (`None of these`, `Not this`, `Other`, `(Recommended)`).

```json
{
  "actor": "contact importer",
  "test": {"check": "tests/test_contacts.py::test_{slug}", "argv": ["python", "-m", "pytest", "{check}"]},
  "waive": {"concurrency": "Deduplication is a pure function over one list."},
  "ambiguities": [{
    "id": "AMB-1", "requirement": "REQ-001", "question": "Which contacts count as duplicates?",
    "interpretations": {"A": "Emails match ignoring case", "B": "Emails match byte for byte"},
    "recommended": "A", "reason": "The importer already lowercases emails.",
    "candidates": [
      {"kind": "ordinary", "given": "A@x.com and a@x.com", "when": "dedupe runs",
       "outcomes": {"A": "one contact", "B": "two contacts"}},
      {"kind": "empty", "given": "no contacts", "when": "dedupe runs",
       "outcomes": {"A": "no contacts", "B": "no contacts"}}
    ]
  }]
}
```

`actor` is who acts in every example. `test` names the check that will prove each one: `{slug}` becomes `ex_01`
for `EX-01`, and `{check}` must be one whole `argv` element. `waive` is optional.

## Run one round

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" examples-round --planning-dir "{planning_dir}" --candidates candidates.json
```

The helper picks examples that separate every pair of interpretations, adds one per edge kind, and saves the
round in `examples-round.json`. IDs continue after the highest `EX-<n>` or `ex-<n>` in the plan. It refuses
interpretations no candidate separates, missing edge kinds, a round over 12 examples and a second round. Never
edit that file: `--show` instead of `--candidates` shows the round again, and to start over, delete it and every
binding it produced. Answer and bind the round before `team prepare`.

- **Claude Code:** ask the returned pages in order, one structured question call per page, as given.
- **Codex:** show the returned `content` checklist; every box starts checked.

## Record the answers

Save one answer per example ID: a page's option label, or a verdict object.

| User says | Answer |
|---|---|
| ✓ recommended | `{"verdict": "approve"}` |
| Another listed result | `{"verdict": "choose", "choice": "B"}` |
| ✗ none of the shown results | `{"verdict": "reject"}` |
| Their own result (Other) | `{"verdict": "edit", "expected": "…"}`, plus `"choice"` when it refines one listed result |

Add `"quote"` with the user's words when they explain. Then run:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" examples-record --planning-dir "{planning_dir}" --answers answers.json
```

✓, a choice or an edit rules out every interpretation it contradicts. ✗ leaves the ambiguity under `unruled`:
ask for the right result and record it as an edit. Record again to fix a transcription.

## Bind the rulings

Add what `examples-record` returns, unchanged, to the plan or its sections; leave the spec as the user wrote it.

- `journeys`: JSON objects for the owning section's fenced `json` array under `## Acceptance journeys`
  ([format](../../plan/references/section-format.md#acceptance-journeys)). A journey's `check` and `argv` may
  name another test that proves the same result, never a
  [sealed test](../../implement/references/sealed-tests.md) file, whose author gets each ruled example as one
  brief line.
- `clarifications`: one `REQ-… clarified by examples:` line, on its own line under each requirement.
- `decisions`: rows for the [decision log](elicitation.md#log) under `## Decisions`, with its header `| ID | REQ
  | Decision | Reversibility | Decided by | Rationale |` and separator. Replace a row that has the same ID.

Plan postflight then checks the round:

| Code | Missing or wrong |
|---|---|
| `examples-unanswered` | An answer |
| `invalid-examples-round` | The round was edited |
| `ambiguity-unruled` | A ruling for an ambiguity |
| `example-test-gap`, `example-clarification-gap`, `example-decision-gap` | A binding |
| `example-clarification-stale`, `example-decision-stale` | A binding the answers no longer support: remove it |
