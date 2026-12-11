# Task tags

Task tags are optional model-quality metadata on messages that agents already send. Do not send a separate metadata-only message.

## Delivered

A builder's completion reply may carry the label `task:<id>` and this context:

```json
{"event":"delivered","task":"<id>","sha":"<commit>","size":"S|M|L"}
```

`size` is `S` under 50 changed lines, `M` under 300, and `L` above 300.

## Reviewed

A lead's review response or dispatch/finish message may carry the label `task:<id>` and this context:

```json
{
  "event": "reviewed",
  "task": "<id>",
  "verdict": "pass|fix|takeover",
  "round": 1,
  "findings": [
    {"sev": "high|med|low", "miss": "X1..X8", "in_brief": true, "summary": "The error path is not tested."}
  ],
  "false_done": false
}
```

- `verdict`: `pass` means accepted as delivered, `fix` means sent back, and `takeover` means the lead finished it.
- `round`: 1 for the first review of the task, plus 1 for each later review.
- `in_brief`: true when the brief asked for the thing that was missed.
- `false_done`: true when the worker said done but the commit is missing, CI is red, or the work does not run.
- `summary` is optional plain-language evidence for the owner: one trimmed,
  non-blank line, at most 120 Unicode code points. Say what the finding
  missed. Do not include file paths, code, diffs, or backtick code markup.
  Absolute Unix, home-relative, and Windows drive-letter path tokens are
  refused. Before writing
  it, replace control and bidi formatting characters with ordinary spaces
  and remove outer whitespace. The text must be valid UTF-8, with no control
  or bidi formatting characters remaining. Omit the member if you cannot
  provide an accurate summary; older events without it remain valid.
- An empty findings list with verdict `pass` is the normal good case.

Miss types, one per finding:

| Code | Meaning |
| --- | --- |
| X1 | Tests missing or weak |
| X2 | Edge or error path missed |
| X3 | A requirement in the brief ignored |
| X4 | Changed what was not asked |
| X5 | False claim |
| X6 | Security or guard gap |
| X7 | Quality-bar miss |
| X8 | Documentation not updated |

A later fix for a bug that escaped a passed task may add `fix-of:<id>` to the existing message's labels, for example `--labels fix-of:<id>`.
Tag honestly: the numbers measure the models, not the agent.

For the independent `audited` event, nullable audit agreement, exact field rules and forward-compatible extra members, see [task quality events](../../amq-cli/references/message-format.md#task-quality-events).
