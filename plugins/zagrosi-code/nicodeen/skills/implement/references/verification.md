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

## Receipt history

Ordinary verification preserves superseded receipt bytes under
`implementation/verification/history/<receipt-stem>/<sha256>.json`, including
bounded output tails. Identical bytes are stored once per scope; archives cannot
establish run counts or cumulative execution time. Only current receipts determine
completion. Archives are never pruned automatically.

## Blocked or disputed

When a section cannot be done as written, end it with evidence instead of
weakening a check or claiming done. Ordinary plans only:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage blocked --reason "{one line}" --receipt "{receipt}"
```

Use `blocked` when something the section needs is missing and `disputed` when
its contract is wrong. `--reason` is one printable line. Cite `--receipt`, this
section's current `implement-verify --section` capture that failed with the
check's own nonzero exit or timed out against current inputs; `--requirement`, a
`REQ-*` the section names; or both. Activate a required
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
