# Learn from a correction

After a confirmed failure, keep the regression test and ask what would stop the whole class: one owner, an
interface that rejects invalid states, or an existing check. `prevention` links a failure to the control that
now catches it, and a ratchet stops new violations. The commands read local evidence, never run a command from a
report, and change no verdict.

## Pair a finding with a control

A formatter collapses the two spaces in ` Ada  Lovelace `. A probe checks the expected name and a blank label:
it prints one line and exits nonzero on the broken version, and prints another once both pass. Choose both
lines, at least eight characters each, **before** the first run.

Run these from the target root, with a section plan and a
[checked review](review-packet.md#findings-that-carry-evidence). Replace `helper` with
`python3 /path/to/nicodeen/scripts/zagrosi_skills.py`.

```sh
P=planning/feature
R="$P/implementation/code_review/whole-change-review.md"
helper review-findings check --planning-dir "$P" --report "$R"
helper review-findings confirm --planning-dir "$P" --target-dir . \
  --report "$R" --finding F1 --expect-failure 'internal spaces were collapsed' \
  -- python3 tests/probe_labels.py
```

Fix the formatter, keep the regression, then capture the rerun and record the link:

```sh
helper implement-verify --planning-dir "$P" --section section-01-normalize \
  -- python3 tests/probe_labels.py
helper prevention record --planning-dir "$P" --report "$R" --finding F1 \
  --cause 'normalising all spaces' --area labels --owner 'editor team' \
  --method regression --gap 'Only plain text is covered' \
  --expect-failure 'internal spaces were collapsed' \
  --section section-01-normalize --expect-pass 'internal spaces and blank input preserved'
helper prevention status --planning-dir "$P"
```

`--method` is `architecture`, `types`, `static` or `regression` for a paired check. For `judgement` or
`deferred`, leave out `--section` and `--expect-pass`, and say in `--gap` what remains, who owns it and when to
revisit. Fields are short single lines without secrets.

| State | Meaning |
|---|---|
| `paired` | The latest confirmation failed as predicted, and a later, current capture of the same arguments in this checkout passed without that line. Each output stream stays within 2,000 bytes |
| `survived` (refused) | The latest confirmation passed, so nothing shows the failure. Investigate before you record |
| `stale` | The report, sources, contract or capture changed. Check the evidence and record the link again. It never counts toward recurrence |

A focused capture replaces the section's current receipt, so run its required checks again. Matching output
can't show that an assertion is meaningful: review the failure, the diff and the control.

`implementation/code_review/prevention.json` keeps one entry per finding, and recording again replaces it.
`status` lists causes and areas that recur in two or more current entries, so name them consistently.
[Review packets](review-packet.md) show the links apart from machine verification.

## Stop new violations while working down old ones

Run the project's own compiler, linter or dependency check on the approved base and on the candidate, and
convert its **complete** results:

```json
{
  "check": "billing-api.v1",
  "complete": true,
  "diagnostics": [
    {
      "rule": "private-import",
      "path": "ui/cart.py",
      "line": 9,
      "anchor": "checkout: from billing.private import charge",
      "why": "Billing internals can change without notice.",
      "use": "Import the public function from billing.api."
    }
  ]
}
```

`check` stands for one project, scope and rule version. `path` is repository-relative with forward slashes.
`anchor` names the site, such as its symbol and forbidden operation, since lines move. Identical anchors count
as often as they occur.

```sh
helper prevention ratchet --baseline approved.json --current candidate.json
```

It reports `new`, `resolved` and `retained`, and exits 1 on a new violation or invalid input: fixing one never
pays for another with a different rule, path or anchor. Protect the baseline in CI and refresh it from the
accepted base. The comparison can't see files the check left out.

The [Python example](../examples/prevention/imports.py) lets only billing's own code import `billing.private`.
Run it as `python3 examples/prevention/imports.py path/to/src > candidate.json`. It reads absolute imports only.
