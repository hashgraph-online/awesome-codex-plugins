# Verification

## Allowance

Keep cumulative verification unlimited unless the user supplies an allowance.
Thorough work or unlimited time does not imply a cap. Per-command timeouts still apply.

Pass `--allowance-seconds TOTAL` to `implement-verify` with command argv. TOTAL
is finite, nonnegative seconds for the plan and target, shared across ordinary,
integration and compatibility captures and `debug-record` runs in Codex and
Claude Code. Accounting starts when enabled; earlier runs are uncharged. Zero
prevents another capture.

Later calls inherit the saved allowance when the flag is omitted. Repeating the
total never resets spending. Only an explicitly user-authorized higher total
extends it; this is the new total, not additional seconds. Do not lower, delete
or recreate accounting to continue.

Passed, failed and timed-out executions consume measured time. A caught preparation
failure before command execution releases its unused reservation if that update
can be saved; prior charges remain. A pending
allocation has unknown elapsed time and blocks further captures. Explicit
extension retains it as unmeasured. Remaining allowance limits each captured
command's timeout, but cleanup can overrun: this is not a hard wall-clock deadline
or proof that an interrupted process terminated.

When blocked, report remaining required checks and await explicit continuation.
Reuse fresh successful receipts; keep stale or missing checks incomplete. Never
bypass the allowance through shell execution, manual evidence or skipped checks.
Direct shell commands, external CI and detached-frozen execution are outside
enforcement. Accounting is saved in `implementation/verification/allowance.json`;
it is local workflow state, not an authenticated billing record.

Use `build-report --planning-dir <plan>` for recorded check durations, repeats,
review rounds and context usage by section. Add `--group <group-result.json>`
for PR totals. Supply provider or native usage files explicitly. Missing
observations stay unknown. See [Build measurements](../../../docs/build-measurements.md).

## Integration

A captured integration receipt runs the declared `test_command` as literal argv;
set its leading `NAME=value` words in the host shell, which `status` names as
`integration_inputs`. Backslashes stay literal, as in Windows paths, so one
before whitespace, a quote, `$`, a backtick or another backslash, or at the end,
is refused, since a shell may read it as an escape. Quote instead, nesting the
other kind of quote. Only the program's directory, Windows suffix or Python
version may differ.
`implement-verify` refuses other argv before running it, and postflight rejects
a receipt with another command. Shell syntax such as `&&`, `|` or `>` cannot
bind, since its literal words would run only the first program: declare one
program, such as `sh -c "..."`, while planning. When `test_command` cannot
bind, `status` gives the refusal's reason as `test_command_error`. Changing
`test_command` after sections are recorded stales their records: re-verify and
re-record each one.
The binding covers argv, not environment variables or which executable a name
resolves to.
State-first plans declare no suite. Manual evidence stays labeled as attestation
or inspection.

## Red runs

A section that changes behavior shows its check failing before the change:
before source edits, capture it with `implement-verify --section`, failing for
the missing behavior rather than a setup or collection error. Only the check's
own failure counts: not exit 125, 126, 127 or 130, not a run whose inputs
changed while it ran. An `implement-progress --stage red` note only helps
resume. After the change, rerun the same argv, with its `--journey` if any. A
last section's full-suite `--integration` run pairs only with a full-suite red:
after a targeted red, rerun the targeted check last and record that receipt.
Recording pairs the green with the latest earlier red of that argv on another
source tree, saved as `red_run`; a manual green pairs with the latest captured
red that ended by the second it was saved. It refuses `missing-red-run` without
one, and `unchanged-since-red` when the check also failed earlier on the green's
own tree: the check is flaky or reads something outside the tree, and only a
changed tree lifts it. Completion and postflight
refuse a saved red run or waiver that contradicts its green as
`invalid-red-evidence`.

When no captured check can fail first, record a waiver instead:
`implement-record-section ... --red-waiver KIND "REASON"`, saved as `red_waiver`,
where REASON is one line that says why, not a placeholder such as `N/A`. One
that cannot stand is refused as `invalid-red-waiver`, naming the fix. A waiver
never excuses `unchanged-since-red`.

- `docs`: every `--file` and `--test-file`, at least one, is prose, such as
  Markdown or a README; files build tools read, such as `requirements.txt`,
  `constraints.txt` or `CMakeLists.txt`, are not, nor are files in folders
  tests read data from, inside the checkout: one named `spec` or `e2e`, or one
  whose name, split at case changes, digits and punctuation, holds a word that
  starts with test or ends in tests, as in `tests/`, `testdata/`, `testsuite/`,
  `unittests/` or `MyLib.Tests/`, a singular compound such as `unittest/` or
  `smoketest/`, or the word fixture, snapshot, mock or golden, or its plural,
  as in `__snapshots__/`. Prose there takes an inspection green and a `manual`
  waiver.
- `config`: configuration only, taken on trust.
- `refactor`: behavior-preserving, with the green's argv captured passing by
  plain `implement-verify --section` before the change (a baseline;
  compatibility `--stage baseline` runs do not count), or probes in
  `{planning_dir}/differential-probes.json` for the
  [differential check](../../cleanup/references/differential.md).
- `manual`: an attestation or inspection green.

Records saved before this gate have neither field. They stay complete, and
[attestations](../../../docs/attestations.md) label them pre-gate.

## Receipt history

Ordinary verification preserves superseded receipt bytes under
`implementation/verification/history/<receipt-stem>/<sha256>.json`, including
bounded output tails. Identical bytes are stored once per scope; archives cannot
establish run counts or cumulative execution time. Only current receipts determine
completion, but a [re-anchored](compatibility.md#re-anchor-after-review)
compatibility pair is refused once a receipt it superseded leaves its history.
Archives are never pruned automatically.

## Blocked or disputed

When a section cannot be done as written, end it with evidence instead of
weakening a check or claiming done. Ordinary plans only:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage blocked --reason "{one line}" --receipt "{receipt}"
```

Use `blocked` when something the section needs is missing and `disputed` when
its contract is wrong. `--reason` is one printable line, not a placeholder. Cite
`--receipt`, this section's current `implement-verify --section` capture that
failed with the check's own nonzero exit or timed out against current inputs;
`--requirement`, a `REQ-*` the section names; or both. Activate a required
[compatibility](compatibility.md) section first.

The outcome stands, even after inputs change, until `--stage started` reopens
the section; meanwhile it takes no other stage, outcome or record. Status,
`next-section` and records list `unproven_sections`, which never count complete
or appear in `ready_sections`; final postflight fails `unproven-sections` and
still runs the test-integrity scan. At
Finish, list unproven sections first with their reasons and evidence, claim only
recorded sections done, naming `deferred` ones as still awaiting the whole-change
review, and ask the user to rule: amend the contract, supply what is missing, or
drop the requirement. Rulings never cover an unproven section: once reopened and
recorded, it needs rulings saved after its record.
