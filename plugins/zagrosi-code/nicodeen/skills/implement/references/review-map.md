# Review map

Shows which changed lines the tests prove, which they only run, and which nothing runs. Build it once at Finish,
in the [review map step](finish-review.md#review-map), from the last integration capture. Ordinary section plans
only. It reports proof and never gates completion.

## Status

- **proven**: a green test runs the line and every mutant there is detected. A covered line without a mutant is
  proven only when current mutation results mutated its whole file or list it in `lines`; its reason reads
  "executed; nothing to mutate".
- **weak**: tests run the line, but a mutant there survives, errored, was skipped or is stale, or no current
  mutation results cover the file.
- **unproven**: no green test runs the line.

A statement mutant proves only its first line. A continuation line takes its statement's status, and an `else`,
`try` or `finally` line that of the first statement in its block. Blank lines, comments and docstrings aren't
measured. Tests, prose, lockfiles, binaries, deletions, pure renames and mode changes aren't scored, while a
code file no report covers, such as a shell script, is unproven. The map leaves out the plan's own records,
attestation statements and untracked cache or dependency folders.

Hotspots rank ranges by gap × complexity × sensitivity, unproven first. Sensitivity rises for auth, money,
migrations and concurrency, read from names in paths and code, so treat those tags as a triage aid.

## Coverage

Reports are coverage.py JSON, Istanbul `coverage-final.json` or lcov, up to 256 MiB, with paths relative to the
target or inside it. Pass `--coverage` once per report. Choose one source:

1. **Integration**, without a second suite run: the integration capture writes the report itself. Its
   `test_command` must hold the options from planning on, since a later edit stales every record. Write into
   `{planning_dir}/implementation/code_review/coverage/`, which receipts ignore. For pytest-cov, spell out
   `{planning_dir}`:

   ```text
   test_command: COVERAGE_FILE={planning_dir}/implementation/code_review/coverage/.coverage python -m pytest --cov=. --cov-report=json:{planning_dir}/implementation/code_review/coverage/coverage.json
   ```

   Set `COVERAGE_FILE` in the host shell before each capture. A report the current capture didn't write, or
   whose file or folder its command never names, counts as `supplied` and gives no credit to lines without a
   mutant. To list the tests per line, also plan `--cov-context=test` and `show_contexts = true` under
   coverage.py's `[json]`; on a large suite, measure only the changed packages.
2. **Captured**, a second run of the argv after `--`. Pass `{coverage_dir}` literally: it becomes the emptied
   coverage folder, which `COVERAGE_FILE` and `NICODEEN_COVERAGE_DIR` also name. Write every report there.

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-map --planning-dir "{planning_dir}" --target-dir "{target_dir}" --base origin/main -- {test command} --cov=. "--cov-report=json:{coverage_dir}/coverage.json"
   ```

   It must exit 0 within `--timeout` (540 seconds by default) and leave the sources unchanged; revert what it
   wrote if it didn't. It spends the plan's verification allowance, which `--allowance-seconds` extends.
3. **None**: only lines a detected mutant proves count.

A `coverage_command` in PROJECT_CONFIG never runs by itself: without a source, `review-map` builds the map and
returns the command as `next_command`. Check it before you run it.

## Mutation results

`--mutations FILE`, or `{planning_dir}/implementation/verification/mutation.json` when present. The built-in
gate writes it. A report from another tool needs `version: 1`, `kind: forge-mutation-results`, `paths: []` and
`mutants`:

| Field | Meaning |
|---|---|
| `path`, `line`, `end_line` | Where the mutant is |
| `original`, `mutated` or `description` | The lines and their change; a mutant whose `original` no longer matches is stale |
| `status` | `killed` or `timeout` detect; `survived` or `no_coverage` survive; `error` or `skipped` prove nothing |
| `origin`, `edited` | `hand-written` marks a wrong version, and the lines it changes |

`paths` lists files mutated in full: without it, every file with a mutant counts as one. `lines` maps a file to
the `[start, end]` ranges where every possible mutant ran. Results whose `snapshot.source_digest` differs from
the receipt's are stale.

## Run

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-map --planning-dir "{planning_dir}" --target-dir "{target_dir}" --base origin/main --coverage "{report}"
```

`--base` is the branch the change targets; the map compares its merge base with the working tree, untracked
files included. It needs a current passing integration receipt and saves `review-map.json`, `review-map.md` and
`review-map-pr.md` in `{planning_dir}/implementation/code_review/`. Add the last to a PR body you write under
existing authorization, and report the score and top hotspot at Finish. If the command fails, report the error;
never rerun it with weaker inputs.

A map names the receipt and mutation results it read, and counts for attestations only while they are unchanged.
