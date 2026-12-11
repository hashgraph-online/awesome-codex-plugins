# Review map

The review map shows which changed lines the tests prove, which they only run,
and which nothing runs. Ordinary section plans only. Build it once at Finish, in
the [review map step](finish-review.md#review-map) after the whole-change
rulings, from the last integration capture. It reports proof; it never gates
completion.

## Status

- **proven**: a green test runs the line and every mutant there is detected, by
  the normal suite or by sealed acceptance tests. A covered line with no mutant
  is proven only when mutation results bound to the receipt's sources mutated
  its whole file or list the line in `lines`, so no edit an operator could make
  there goes unnoticed, and the coverage came from the integration capture or a
  captured run. Its reason reads "executed; nothing to mutate".
- **weak**: tests run the line, but a mutant there survives, errored, was
  skipped or is stale, or no current mutation results cover the file.
- **unproven**: no green test runs the line.

A detected mutant also shows that its first line ran. A built-in statement mutant
drops, empties or moves a whole statement, so it proves only that first line; the
statement's later lines need a mutant of their own or `lines` credit. Blank lines,
comments and Python docstrings, `global` lines and bare local annotations are not
measured.
In Python, a line takes the status of the statement coverage.py reports it on: a
continuation line that of its statement's first line, and an `else`, `try` or
`finally` line that of its block's first statement; a statement no report
measures, such as dead code, is unproven. In other languages, a line no report
measures takes the coverage of the nearest measured line above it, as a
continuation line does; an `else`, `finally`, `try` or `do` line takes the one
below it. Not scored: tests, prose, lockfiles, metadata, binaries and other
non-text files, deletions, removal-only edits, pure renames, empty files, mode
changes, comment-only edits, and files that neither a report nor the mutation
results cover, unless their suffix marks code: such a code file, such as a shell
script, is scored as unproven. Each surviving mutant is shown once as a diff
that passes every test, or by its description when the tool gave no replacement
text.

The map lists only the change. A plan folder inside the target is left out
whole; a plan at the target root leaves out what nicodeen writes there (section
files, configuration and state, progress, locks, verification and review
records, generated plan outputs and prompt folders), while plan documents such
as `decisions.md` or `codex-plan.md`, the brief and `.nicodeen/lessons.md` stay
listed, since a user may keep files under those names. Attestation statements
are left out wherever the plan is. Untracked files inside cache, dependency or
environment folders (`__pycache__`, `.pytest_cache`, `node_modules`, `venv`,
`.venv`) are left out too, so a new package under such a name counts once
`git add` tracks it; untracked bytecode elsewhere still counts.

Hotspots list unproven ranges first, then weak ones, each ranked by gap ×
complexity × sensitivity: gap is the line count (halved when weak), complexity
is 1 + decision points, and sensitivity is 1 + 2 per matched category: auth,
money, migrations, concurrency. Tags come from identifiers in paths and code,
so treat them as a triage aid; every range stays listed.

## Coverage

Reports are recognized by content: coverage.py JSON, Istanbul
`coverage-final.json` or lcov. Pass `--coverage` once per report. Choose one
source:

1. **Integration** (no second suite run): the integration capture itself writes
   a report. Only a capture that already ran counts; never capture again for
   the map. That capture must run the declared `test_command`, so add the
   options there while planning: a later edit stales every section record.
   Write the report and coverage data into
   `{planning_dir}/implementation/code_review/coverage/`, which receipts
   ignore; output elsewhere in the target stales the receipt. For pytest with
   pytest-cov, spelling out `{planning_dir}`:

   ```text
   test_command: COVERAGE_FILE={planning_dir}/implementation/code_review/coverage/.coverage python -m pytest --cov=. --cov-report=json:{planning_dir}/implementation/code_review/coverage/coverage.json
   ```

   Set `COVERAGE_FILE` in the host shell before each capture: the receipt binds
   only the command after it.

   The source is `integration` when the current passing capture wrote every
   report: during its run, to a file or folder its command names. Otherwise it
   is `supplied`, and a supplied report earns no credit for lines without a
   mutant. To list proving tests per line, also declare `--cov-context=test` and
   set coverage.py's `[json]` `show_contexts = true` while planning: a later config
   edit stales the receipt. Contexts grow the report with every test that runs a
   line, and the map reads reports up to 256 MiB, so on a large suite measure
   only the changed packages or leave contexts out.
2. **Captured**: `review-map` runs the argv after `--`, a second suite run.
   Pass `{coverage_dir}` literally: it becomes the coverage folder, which is
   emptied first and is the only folder read. `COVERAGE_FILE` and
   `NICODEEN_COVERAGE_DIR` point there, and `.coverage*` data files are never read
   as reports. Write every report and data file there:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-map --planning-dir "{planning_dir}" --target-dir "{target_dir}" --base origin/main -- {test command} --cov=. "--cov-report=json:{coverage_dir}/coverage.json"
   ```

   The run must exit 0 within `--timeout` (default 540 seconds) and leave the
   sources unchanged. Give the host command a longer timeout than that, or run
   it in the background. Its time is charged to the plan's verification
   allowance; `--allowance-seconds` extends it as with `implement-verify`. If
   the run changes sources, delete or revert what it wrote: the receipt is
   current again once the sources match. Do not capture again.
3. **None**: lines that no detected mutant proves are unproven.

PROJECT_CONFIG may declare `coverage_command`, a JSON array of strings on one
line that may use `{coverage_dir}`. Declare it while planning: a later edit
stales every receipt. Plan text never runs: given no source, `review-map`
builds the map without coverage and returns the explicit command, with your
`--mutations` and `--timeout`, as `next_command`. Check that argv before you
run it; it is a second suite run.

If no changed code file appears in the reports, the map says so: report paths
must be relative to the target or absolute inside it.

## Mutation results

Pass `--mutations FILE`; otherwise
`{planning_dir}/implementation/verification/mutation.json` is read when present.
The file has `version: 1`, `kind: forge-mutation-results` and a `mutants` list.
Each mutant names its `path`, `line`, optional `end_line`, the `original` text
of those lines, the `mutated` text or a `description`, and a `status`:

- `killed` or `timeout`: detected
- `survived` or `no_coverage`: survives
- `error` or `skipped`: no evidence; its lines stay weak

A mutant whose `original` text no longer matches its lines is stale. Results
whose `snapshot.source_digest`, a SHA-256 hex digest, differs from the receipt's
are stale as a whole, and only results with a matching digest credit lines that
have no mutant. If no changed code file appears in the results, the map says so.
`paths` lists the files mutated in full. Without it, every file with a mutant
counts as mutated in full, so a run limited to some lines must give `paths`,
even `[]`. A mutant may carry `origin: hand-written`, a builder's wrong version:
the map counts these in its sources line, notes them in detected reasons, such
as `2 mutants detected (1 hand-written)`, proves or weakens only the lines its
edits change, listed in `edited` (else found by comparing `original` and
`mutated`), not unchanged lines between them, and heads a surviving one
`+++ mutant H001 (hand-written)`, showing those unchanged lines as context.
`lines` maps a file to the `[start, end]`
ranges of changed lines where every mutant the built-in gate could make ran; a
line there without a mutant had nothing to mutate. The built-in gate writes
both, and the final gate regenerates them; a tool report gives `paths: []` and
no `lines`.

## Run

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-map --planning-dir "{planning_dir}" --target-dir "{target_dir}" --base origin/main --coverage "{report}"
```

`--base` names the branch the change targets; the map compares its merge base
with the working tree, untracked files included, and leaves out the plan's
own files as above. The command needs a current passing integration receipt. It saves
`review-map.json`, `review-map.md` and `review-map-pr.md` under
`{planning_dir}/implementation/code_review/`, which receipts ignore. When you
write a PR body under existing authorization, add `review-map-pr.md` to it.
Report the score and top hotspot with the Finish summary. If the command fails,
report the error; do not rerun it with weaker inputs.

The saved map binds the integration receipt's digest and run, and the digest of
the mutation results it read. `review_map.attestation_summary()` returns its
digest-bound summary for evidence attestations. It returns nothing once that
receipt, its sources or those mutation results change, and raises an error for
a malformed or inconsistent map. A failed save leaves no map behind.
