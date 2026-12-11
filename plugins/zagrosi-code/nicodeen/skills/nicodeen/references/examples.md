# Decide by examples

When a requirement can mean two or three different things, ask with concrete
examples instead of an abstract question. The user judges results, not wording:
one round of 5–12 examples, each pre-filled with your recommended answer.
Examples are one question type of the plan's questions; ask other open choices
as ordinary questions.

## Write candidates

Name each ambiguity `AMB-1`, `AMB-2`… against an existing requirement ID. Give it
2–3 interpretations (capital letters), the one you recommend and a one-line reason.
Then write candidate inputs, each with the outcome every interpretation predicts.
Search for inputs where the interpretations disagree, and cover each edge kind:
`empty`, `boundary`, `error` and `concurrency`. Waive a kind only with a reason.

Outcomes that differ only in case, spacing or a final period count as one result,
so spell such differences out ("keeps the leading tab", not " Ada"). Keep every
text on one line without `|` or HTML comments, outcomes within 80 characters, and
never phrase an outcome like an answer label (`None of these`, `Not this`, `Other`,
`(Recommended)`).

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

The sample is abridged: a round needs at least five candidates. `actor` is who acts
in every example. `test` (required) names the check that will prove each example:
`{slug}` becomes `ex_01` for `EX-01`, and `{check}` must be one whole `argv` element.
`waive` is optional.

## Run one round

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" examples-round --planning-dir "{planning_dir}" --candidates candidates.json
```

The helper picks examples whose results separate every pair of interpretations,
adds one per unwaived edge kind, and fills to five. Example IDs continue after the
highest `EX-<n>` or `ex-<n>` in the planning Markdown, so their journeys never reuse
an acceptance journey ID. It refuses interpretations no candidate separates, missing
edge kinds, a round that cannot fit in 12 examples and a second round, and saves
the round in `examples-round.json`. Do not edit that file. To show the
round again, run the same command with `--show` instead of `--candidates`. To start
over, delete it and every binding it produced. Prepared team plans carry only
Markdown and refuse both commands, so answer and bind the round before `team prepare`.

Show the examples to the user:

- **Claude Code:** ask the returned pages in order, one structured question call per
  page, as given: the recommended result comes first; alternatives name their
  interpretation.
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

On an example where interpretations disagree, ✓, a choice or an edit rejects every
interpretation it contradicts. Examples where every interpretation agrees check
shared behavior and rule nothing out; an edit there records the corrected result.
✗ on any example leaves its ambiguity unruled: it binds nothing and is listed under
`unruled` until you ask for the right result and record it as an edit. Rerecord to
fix a transcription; the round itself stays fixed.

## Bind the rulings

Add what `examples-record` returns, unchanged, to the plan or its sections; leave the
spec as the user wrote it. Notes and generated reports do not count.

- `journeys`: JSON objects for the owning section's fenced `json` array under
  `## Acceptance journeys` ([format](../../plan/references/section-format.md#acceptance-journeys));
  Implement captures each one before recording the section. A journey's `check` and
  `argv` may name another test that proves the same result, never a
  [sealed test](../../implement/references/sealed-tests.md) file. A sealed
  plan's test author also gets each ruled example as one brief line.
- `clarifications`: one `REQ-… clarified by examples:` line, on its own line under
  each requirement.
- `decisions`: rows for the [decision log](elicitation.md#log) under `## Decisions`,
  a table with the header
  `| ID | REQ | Decision | Reversibility | Decided by | Rationale |` and its
  `|---|` separator. IDs continue after the highest `DEC-<n>` in the planning
  records; replace a row that has the same ID.

Plan postflight then requires answers (`examples-unanswered`), an unedited round
(`invalid-examples-round`), a ruling for each ambiguity (`ambiguity-unruled`) and
every binding (`example-test-gap`, `example-clarification-gap`,
`example-decision-gap`). After a rerecord it names each clarification and decision
row the answers no longer support (`example-clarification-stale`,
`example-decision-stale`): remove it. Bindings for ambiguities and examples outside
the round are left alone. Plans without `examples-round.json` are unaffected.
