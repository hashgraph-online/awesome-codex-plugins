# Verification

## Allowance

Verification time is unlimited unless the user sets an allowance; thorough work doesn't imply one. Per-command
timeouts still apply.

Pass `--allowance-seconds TOTAL` to `implement-verify`. TOTAL is in seconds, for the plan and target, shared by
ordinary, integration and compatibility captures and `debug-record` runs in every host. Later calls inherit it.
Passed, failed and timed-out runs spend it; zero blocks the next capture.

- Only the user may raise the total: pass the new total, not the extra seconds. Never lower, delete or recreate
  the accounting in `implementation/verification/allowance.json`.
- A run whose time is unknown blocks further captures until the user extends the total.
- When it blocks you, report the checks still needed and wait. Reuse fresh receipts, keep missing checks
  incomplete, and never get around it through the shell, manual evidence or a skipped check.
- It covers the captures above, `review-findings confirm` and `review-map`, not sealed runs, the mutation gate,
  differential checks, shell commands, external CI or detached runs.

[Build measurements](../../../docs/build-measurements.md) shows durations, repeats and review rounds by section.

## Integration

A captured integration receipt runs the declared `test_command` as literal argv. Set its leading `NAME=value`
words in the host shell, or put `env` before them; `status` names them as `integration_inputs`. Only the program's
directory, Windows suffix or Python version may differ. `implement-verify` refuses other argv, and postflight
rejects a receipt with another command.

Shell syntax such as `&&`, `|` or `>` can't bind: declare one program, such as `sh -c "..."`. A backslash before
whitespace, a quote, `$`, a backtick or another backslash is refused, so quote instead. When `test_command`
can't bind, `status` says why in `test_command_error`. Changing it stales recorded sections: verify and record
each again. State-first plans declare no suite. Manual evidence stays labeled as attestation or inspection.

## Red runs

A section that changes behavior shows its check failing before the change: before source edits, capture it with
`implement-verify --section`, failing for the missing behavior rather than a setup or collection error. Exit
125, 126, 127 or 130 doesn't count, nor a run whose inputs changed while it ran. After the change, rerun the
same argv, with its `--journey` if any. A last section's full-suite `--integration` run pairs only with a
full-suite red: after a targeted red, rerun the targeted check last and record that receipt. An
`implement-progress --stage red` note only helps resume.

Recording pairs the green with the latest earlier red of that argv on another source tree, saved as `red_run`. A
manual green pairs with the latest captured red of any argv, so it then needs no waiver.

- `missing-red-run`: this plan folder captured none; a run copied from another path doesn't count. For a change
  already here, such as [a teammate's section](../../../docs/collaboration.md#record-a-teammates-section), add
  `--before`, naming the commit before it where the helper finds none. In copies of this checkout, the check
  then has to fail with that source and pass as it is, so give it no install step. The import error of a file the
  section adds counts. `undone` lists what was taken for the change of a section without a record: where someone
  else's work is in it, name a later commit.
- `unchanged-since-red`: the check also failed on the green's own tree, so it is flaky or reads something
  outside the tree, such as a dependency installed since. Only a changed tree lifts it. A teammate's merged code,
  which has no change left to make, starts over in a new worktree.
- `invalid-red-evidence`: a saved red run or waiver contradicts its green.

When no captured check can fail first, record a waiver with a one-line reason:
`implement-record-section ... --red-waiver KIND "REASON"`, saved as `red_waiver`. `invalid-red-waiver` names the
fix. A waiver never excuses `unchanged-since-red`.

- `docs`: every `--file` and `--test-file`, at least one, is prose, such as Markdown. Files that build tools
  read, such as `requirements.txt` or `CMakeLists.txt`, aren't, nor is anything in a test, spec, `e2e`, fixture,
  snapshot, mock or golden folder: that prose takes an inspection green and a `manual` waiver.
- `config`: configuration only, taken on trust.
- `refactor`: behavior-preserving, with the green's argv captured passing by plain `implement-verify --section`
  before the change (compatibility `--stage baseline` runs do not count), or probes in
  `{planning_dir}/differential-probes.json` for the
  [differential check](../../cleanup/references/differential.md).
- `manual`: an attestation or inspection green.

Older records stay complete; [attestations](../../../docs/attestations.md) label them pre-gate.

## Another checkout

Plans go on in any clone or worktree: install its dependencies first. `carried_sections` names each section
recorded elsewhere. Later ones can build on it; postflight and `attest-build` count only runs made here, so
`next_action` ends by proving each with `--before`. A required pair keeps its origin but needs both captures
again. Where the target is unsure, commands name the setup that settles it.

## Receipt history

A rerun keeps the superseded receipt under `implementation/verification/history/<receipt-stem>/<sha256>.json`.
Only current receipts count toward completion, but a [re-anchored](compatibility.md#re-anchor-after-review) pair
needs the one it superseded. Archives are never pruned automatically. Recording stops at an archived receipt it cannot read,
naming it, unless it was damaged when archived.

## Blocked or disputed

When a section cannot be done as written, end it with evidence instead of weakening a check or claiming done.
Ordinary plans only:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage blocked --reason "{one line}" --receipt "{receipt}"
```

Use `blocked` when something the section needs is missing and `disputed` when its contract is wrong. Cite
`--receipt`, this section's current capture that failed or timed out; `--requirement`, a `REQ-*` it names; or
both. Activate a required [compatibility](compatibility.md) section first.

The outcome stands, taking no other stage or record, until `--stage started` reopens the section.
`unproven_sections` lists it, `ready_sections` never does, and final postflight fails with `unproven-sections`.
At Finish, list unproven sections first with their reasons and evidence, claim only recorded sections done,
naming `deferred` ones as still awaiting the whole-change review, and ask the user to rule: amend the contract,
supply what is missing, or drop the requirement. Once reopened and recorded, a section needs rulings saved after
its record.
