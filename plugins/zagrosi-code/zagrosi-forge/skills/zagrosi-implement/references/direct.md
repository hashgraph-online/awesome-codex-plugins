# Direct

An opt-in route for a small change: one record, `status.json` with mode `direct`,
beside append-only `notes.md`. No plan contract, `sections/index.md` or per-section
postflight. Use it only when the user opts in, or when the planning directory
already holds a Direct `status.json`; every later command follows that file.

## Fit

Start refuses, naming each reason, unless every criterion holds:

- the target is a Git work tree, since scope is measured against the tree Direct starts from;
- one owner: team coordination is not configured;
- the request names none of [state-first's risk triggers](state-first.md#risk-triggers),
  such as auth, payments, migration, security, a public interface, a `risk:` tag or
  REQ IDs, and no schema or public contract; camelCase names such as `PaymentService`
  count word by word.

Every later stage measures scope again: at most 100 changed lines, counting
insertions plus deletions since start; no changed path that names a risk word,
such as `src/auth.py` or `src/AuthService.ts`; and no binary change, whose lines Git
cannot count or show to the review. Start before editing: edits made
before start, like Direct's own files, stay outside its scope, diff and review.

## Record

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" direct --planning-dir "{planning_dir}" --stage start --target-dir "{target_dir}" --request "{the request, verbatim}"
python3 "{plugin_root}/scripts/zagrosi_skills.py" direct --planning-dir "{planning_dir}" --stage red -- <targeted check argv>
python3 "{plugin_root}/scripts/zagrosi_skills.py" direct --planning-dir "{planning_dir}" --stage green -- <targeted check argv>
python3 "{plugin_root}/scripts/zagrosi_skills.py" direct --planning-dir "{planning_dir}" --stage integration -- <full suite argv>
```

- `red` must fail before the change; a command that cannot run (exit 126 or 127)
  does not count. Capture each new failing test this way.
- A behavior-preserving change with no failing test captures `--stage baseline --
  <check>` before any non-test edit instead.
- `green` reruns a red, or the baseline, and must pass on a tree changed since that
  red ran. Every red needs a passing green that reran it; status names the next one.
- `integration` follows a passing green for every red, or for the baseline, on a
  change since start. It runs the full suite and saves the whole change, new files
  included, as `{planning_dir}/implementation/code_review/whole-change.diff`.

Each capture binds the tree it ran on. A failing green or integration stays
recorded; fix and rerun it. `--notes` on a stage that records a check, or on
review, adds a decision to `notes.md`.

## Review

Review the saved diff once, as in the [whole-change review](finish-review.md): one
fresh-context reviewer gets the request, the diff and the checks run, never your
claims that it is correct. Wait for
[delegated agents](../../zagrosi-forge/references/providers.md#delegated-agents) before recording or editing what they inspect.
Fix confirmed findings in one wave: a red check for each behavioral defect, then
green and integration again. Integration clears earlier rulings, so save them after
the last run:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" direct --planning-dir "{planning_dir}" --stage review --notes 'Whole-change rulings: {model}: {rulings}'
```

Write `Not reviewed: {reason}` when no review ran. The command returns the
postflight: scope, red-to-green proof, a current integration run and the rulings.

## Outgrown

When a stage reports `direct-scope`, or the change needs more than Direct allows,
convert in place; undoing the growth instead and rerunning the stage measures scope again:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" direct --planning-dir "{planning_dir}" --stage convert
```

The folder becomes a [state-first](state-first.md) plan: `request.md` holds the
request, `plan.md` a `section-01-direct` row with the files changed so far, its
check and a `risk:` tag for any risk-word path, and `status.json` keeps that
section's red, baseline and green. The section is done only if green passed on the
current tree; `implementation/direct-record.json` keeps the Direct record. Replace
each TODO, rerun `plan-setup --state-first` and continue there.

## Resume

A new session starts with `status --path "{planning_dir}"`: the request, each step
and whether it still matches the tree, scope as last measured, the latest notes, any
open [debug](../../zagrosi-debug/SKILL.md) case and the next command. Other setup, progress and verify commands refuse a Direct record
by name.
