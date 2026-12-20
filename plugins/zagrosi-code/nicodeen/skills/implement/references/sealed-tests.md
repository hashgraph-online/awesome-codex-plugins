# Sealed acceptance tests

When `sealed_tests.policy` is `required`, someone other than the implementer writes
acceptance tests at Plan, the plan seals them, and Finish reveals, runs and gates
them. New standard and deep plans in Git default to it; `plan-setup --sealed-tests on|off`
changes it until sealing or implementation starts. The same seal fixes the
mutation gate's base commit and threshold. A plan is sealed when its
`zagrosi_plan_config.json` holds `sealed_tests.commitment`.

## Seal at Plan

After the contract review and before plan postflight:

1. Write the author's brief, at most 300 words, to `{author_dir}/brief.md` in a
   new folder outside the repository. Start it with `Follow
   {plugin_root}/agents/test-author.md.`, then give the repository path,
   test framework and command, the staging path, the `REQ-*` blocks with expected
   results, declared signatures, module paths, flags and data formats, and each
   [ruled example](../../nicodeen/references/examples.md) as one line:
   `REQ-002 ex-03: given …, when …, expect …`.
   Never include bodies, internal designs or test ideas of your own.
2. Make an empty staging folder outside the repository and `{author_dir}`. When
   another provider is available, run it with its output kept out of your
   context, allowing 10 minutes (a 600-second shell timeout):
   `codex exec --sandbox workspace-write --cd "{staging}" --skip-git-repo-check --ephemeral -o "{author_dir}/report.md" - < "{author_dir}/brief.md" > /dev/null 2>&1`.
   Otherwise give the brief to the `nicodeen:test-author` agent, or a
   fresh subagent following `{plugin_root}/agents/test-author.md`, on the
   most capable [model tier](../../nicodeen/references/providers.md#model-tiers). Wait for
   [delegated agents](../../nicodeen/references/providers.md#delegated-agents)
   before recording or editing what they inspect. Read only its counts, never the tests.
3. The author writes every file under a new folder whose name contains `sealed`,
   at its target path (`{staging}/tests/sealed_orders/test_orders_sealed.py`),
   and marks each test with a `nicodeen-req: REQ-001` comment. Seal refuses files
   that take no comment line, such as JSON fixtures, since the canary marks
   every copy (`sealed-unmarkable`).
4. Seal with a command that runs exactly those files, without selection options
   such as `-k`, `--deselect` or `--lf`:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" sealed-tests seal --planning-dir "{planning_dir}" --target-dir "{target_dir}" --from "{staging}" --author "{provider}:{model}" -- {command naming the sealed folder}
```

Seal reads `python -m unittest` discovery, also under `coverage run -m`, in the
sealed run and in PROJECT_CONFIG `test_command`. It adds a canary-marked
`__init__.py` to each folder inside a sealed folder that discovery must import,
never outside one, so both commands run the revealed tests; other runners get
nothing. A sealed run that would skip a sealed test file is refused
(`sealed-run-uncovered`): start it at the sealed folder, with a pattern the file
names match. When the project's command would skip one, seal warns with a count
and the reason: discovery starts elsewhere, a folder above the sealed folder has
no `__init__.py`, the file name is not a module name or the pattern skips it,
`-k` may skip its tests, or a sealed file imports a module beside it by its
top-level name, which fails in a package, so seal leaves that folder out. Fix
the command or plan the project's `__init__.py`, or have a fresh author write
replacements and reseal; otherwise the integration capture runs without them.

Sealing removes the staging folder and prints `tests`, one per marker comment
naming a requirement, and `tests_per_requirement`, where a test naming two
requirements counts for each; the plan records only a commitment and those
counts per requirement. `--mutation-threshold` sets the mutation score (default
0.6). Keep sealed folders out of formatters and rewriting hooks. Teams share
seals with `git push origin 'refs/nicodeen/sealed/*'`; teammates fetch them with
`git fetch origin 'refs/nicodeen/sealed/*:refs/nicodeen/sealed/*'`.
Forge-era seals live under `refs/forge/sealed/*`.

## Finish order

Follow it before Implement's integration capture. Every source change makes the
receipts stale, so after any change rerun the sealed run, the integration capture
and the mutation gate, in that order; the review is not repeated.

1. Record every section, then reveal:
   `sealed-tests reveal --planning-dir "{planning_dir}" --target-dir "{target_dir}"`.
2. `sealed-tests run` with the same arguments; failures are implementation
   defects. Check that its output shows every sealed test ran and none skipped:
   project configuration (pytest `addopts`, conftest hooks, plugins) or a command
   that runs nothing can skip them unseen.
3. Capture integration verification and review the whole change; the one fix
   wave fixes code and never edits sealed tests.
4. `mutation-gate --planning-dir "{planning_dir}" --target-dir "{target_dir}" -- {full test command}`
   mutates changed lines outside tests in a copy of the target. It counts from
   the seal's base plus work from the remote default branch (`origin/HEAD`, else
   `origin/main` or `origin/master`) merged or rebased in since. Files with a
   generator header (`@generated`, `Code generated ... DO NOT EDIT`) are listed
   as `generated`, not mutated; an edited file counts only if its base version
   had the header.
   Check `preflight.mutation_plan` before coding. Narrow the scope with
   `mutation-plan --target-dir "{target_dir}" --file src/price.ts` (repeat
   `--file` for more). For [TypeScript and Vitest](../../../docs/mutation.md)
   the gate runs Stryker per affected package alongside any Python mutants.
   Explain missing prerequisites up front. Only after explicit approval for a
   temporary npm install, pass `--allow-download` before `--`. The test command
   must also work in the copy. Review every package and any untested files.
   `--estimate` projects Python-only time or previews the affected TypeScript
   packages without running tools. Leave source-byte checks, such as hash or manifest tests, out
   of the command. The copy holds no virtual environment, so run Python through
   the target's interpreter (`.venv/bin/python -m pytest`), and drops variables
   named like secrets unless `--keep-env NAME` passes one.
   The built-in gate mutates Python: operators, constants, conditions and
   returns first, then statements. It drops a call whose result goes unused,
   deletes an assignment, `del`, `raise`, `break`, `await` or `yield`, empties a
   `for` loop's iterable, and swaps two adjacent statements, neither binding a
   name the other uses, when one may fail and the other records lasting state,
   such as journaling before a send. Logging calls, `return`, `continue`, `assert`, imports and
   docstrings get no statement mutant.
   It runs at most 100 built-in mutants; statement mutants fill only the slots
   the others leave, so earlier mutants keep their ids.
   To test what no operator writes, save wrong versions: make the mistake in a
   copy of one changed non-test file, on lines the change touches, and from the
   target folder save `diff -u FILE COPY`, naming FILE with `/`, as
   `{planning_dir}/implementation/verification/wrong-versions/NAME.diff`; keep
   nothing else in that folder. The gate places each edit by the diff's own line
   numbers: lines it only adds count for the line just before them, or the line
   after when only that one is changed. Up to 20 run in name order after the
   built-in mutants as `H001` onward, with origin `hand-written`; survivors name
   their origin. They run beside the 100 built-in mutants, under their own cap,
   and never change which built-in mutants run. A file other than Python gets a
   comment line in the no-op control, so tests that read its bytes are caught.
   Wrong versions count like built-in mutants, but never lift built-in mutants
   that fail the threshold on their own, and a
   change with unmutated files stays `untested` until a built-in mutant scores.
   The final gate reads the folder again, so rerun the gate after editing it;
   `--report` runs refuse wrong versions.
   For other languages, or after `mutation-untested`, pass the project's tool and
   its report, for example
   `--report reports/mutation/mutation.json -- npx stryker run --reporters json --mutate={changed_ranges}`
   (PIT `mutations.xml` and `cosmic-ray dump` output also work). A tool run
   stopped at `--timeout` is refused, not scored (`mutation-tool-timeout`). A whole
   `{changed_files}` or `{changed_ranges}` argument becomes one argument per file
   or range; inside a longer argument they join with commas. `NICODEEN_CHANGED_FILES`
   and `NICODEEN_CHANGED_RANGES` list them one per line.
5. One tests-only round may add tests that kill survivors.
6. After the last capture, save the whole-change rulings, finish
   [Learn](finish-review.md#learn), then run the final postflight. If gates
   still fail, stop and report them.

A wrong sealed test is never edited: a fresh author writes its replacement from
the requirement and the failing assertion, you reseal with `--reseal-reason`,
which the plan keeps, and the Finish summary names each reseal.

A sealed test that the project's command reaches and that starts that command
again must skip itself in the nested run, or each run starts another. For a
`python -m unittest` command, seal warns, with a count, when a file it reaches
holds every word of that command and calls no skip: a match by text that can
miss a loop or flag a nested run narrowed to other files. On a warning, have the
author make any such nested run skip and seal again. The test-integrity scan flags that guard, like any skip inside
a sealed test, since it cannot tell one from a skip that hides a check. Never
edit or revert the sealed test: once the sealed run shows every sealed test ran,
justify the flag with `integrity-scan --justify ID REASON` in your own words, or
have a fresh author write a replacement and reseal.

## Threat model

The seal is tamper-evident and leak-detecting, not secret: an agent with your
file access can read Git objects. The commitment catches an edited archive or
plan record, and `implement-setup` pins the seal so a dropped record fails too;
the canary, sealed folder and history checks catch copies before the first
reveal (later reveals skip review and verification records, which quote the
tests, so a planted reveal record hides copies there); reveal waits until every
section is recorded; the gates catch edited or
added sealed tests, test-runner caches aside, and a missing, failed or stale run. The guard refuses common selection options; step 2
covers configuration that skips tests. The mutation gate checks which mutants
ran on the current change; their statuses are local evidence, like other receipts.

## Cost

One author run at Plan: about 15,000-50,000 tokens and 2-6 minutes. At Finish:
one sealed run, then two baselines, two controls, up to 100 built-in mutants,
up to 20 wrong versions and a final run, each about one test-suite run.
