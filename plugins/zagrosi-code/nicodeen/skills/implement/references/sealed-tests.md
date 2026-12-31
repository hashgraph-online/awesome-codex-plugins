# Sealed acceptance tests

When `sealed_tests.policy` is `required`, someone other than the implementer writes acceptance tests at Plan,
the plan seals them, and Finish reveals, runs and gates them. New standard and deep plans in Git default to it;
`plan-setup --sealed-tests on|off` changes it until sealing or implementation starts. The seal also fixes the
mutation gate's base commit and threshold. A plan is sealed when its `zagrosi_plan_config.json` holds
`sealed_tests.commitment`.

## Seal at Plan

After the contract review and before plan postflight:

1. Write the author's brief, at most 300 words, to `{author_dir}/brief.md` in a new folder outside the
   repository. Start it with `Follow {plugin_root}/agents/test-author.md.`, then give the repository path, test
   framework and command, staging path, the `REQ-*` blocks with expected results, declared signatures, module
   paths, flags and data formats, and each [ruled example](../../nicodeen/references/examples.md) as one line:
   `REQ-002 ex-03: given …, when …, expect …`. Never include bodies, internal designs or test ideas of your own.
2. Make an empty staging folder outside the repository and `{author_dir}`. When another provider is available,
   run it with its output kept out of your context, allowing 10 minutes (a 600-second shell timeout):
   `codex exec --sandbox workspace-write --cd "{staging}" --skip-git-repo-check --ephemeral -o "{author_dir}/report.md" - < "{author_dir}/brief.md" > /dev/null 2>&1`.
   Otherwise give the brief to the `nicodeen:test-author` agent, or a fresh subagent following
   `{plugin_root}/agents/test-author.md`, on the most capable
   [model tier](../../nicodeen/references/providers.md#model-tiers). Wait for
   [delegated agents](../../nicodeen/references/providers.md#delegated-agents) before recording or editing what
   they inspect. Read only its counts, never the tests.
3. The author writes every file under a new folder whose name contains `sealed`, at its target path
   (`{staging}/tests/sealed_orders/test_orders_sealed.py`), and marks each test with a `nicodeen-req: REQ-001`
   comment. Seal refuses files that take no comment line, such as JSON fixtures (`sealed-unmarkable`).
4. Seal with a command that runs exactly those files, without selection options such as `-k`, `--deselect` or
   `--lf`:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" sealed-tests seal --planning-dir "{planning_dir}" --target-dir "{target_dir}" --from "{staging}" --author "{provider}:{model}" -- {command naming the sealed folder}
```

`--mutation-threshold` sets the mutation score (default 0.6). Sealing removes the staging folder and prints
`tests` and `tests_per_requirement`; the plan keeps only a commitment and those counts. Keep sealed folders out
of formatters and rewriting hooks.

For `python -m unittest` commands, seal checks that discovery reaches the sealed files, and adds the
`__init__.py` files it needs inside the sealed folder. It refuses a sealed run that would skip a file
(`sealed-run-uncovered`): start it at that folder, with a pattern the names match. It only warns when the
project's `test_command` would skip one: fix the command, plan the project's missing `__init__.py`, or have a
fresh author write replacements and reseal; otherwise integration runs without them.

Teams share seals with `git push origin 'refs/nicodeen/sealed/*'` and fetch them with
`git fetch origin 'refs/nicodeen/sealed/*:refs/nicodeen/sealed/*'`. Forge-era seals live under
`refs/forge/sealed/*`.

## Finish order

Follow it before Implement's integration capture. Any source change stales the receipts: rerun the sealed run,
the integration capture and the mutation gate, in that order, but never the review.

1. Record every section, then reveal:
   `sealed-tests reveal --planning-dir "{planning_dir}" --target-dir "{target_dir}"`.
2. `sealed-tests run` with the same arguments; failures are implementation defects. Check that its output shows
   every sealed test ran and none skipped, since project configuration can skip them unseen.
3. Capture integration verification and review the whole change; the one fix wave fixes code and never edits
   sealed tests.
4. Run `mutation-gate --planning-dir "{planning_dir}" --target-dir "{target_dir}" -- {full test command}`, as
   the [mutation reference](../../../docs/mutation.md) describes. Check `preflight.mutation_plan` before coding,
   explain missing tools up front, and pass `--allow-download` only after explicit approval. Review every
   package and untested file. For other languages, or after `mutation-untested`, pass the project's tool and its
   report, for example
   `--report reports/mutation/mutation.json -- npx stryker run --reporters json --mutate={changed_ranges}`. To
   test a mistake no operator writes, save a [wrong version](../../../docs/mutation.md#wrong-versions) first.
5. One tests-only round may add tests that kill survivors.
6. After the last capture, save the whole-change rulings, finish [Learn](finish-review.md#learn), then run the
   final postflight. If gates still fail, stop and report them.

A wrong sealed test is never edited: a fresh author writes its replacement from the requirement and the failing
assertion, you reseal with `--reseal-reason`, which the plan keeps, and the Finish summary names each reseal.

A sealed test that starts the project's own test command must skip itself in the nested run, or each run starts
another. Seal warns of one only for `python -m unittest` commands, by a text match that can miss it. The
test-integrity scan flags that guard. Once the sealed run shows every sealed test ran, justify the flag with
`integrity-scan --justify ID REASON`; never edit the test.

## Threat model

The seal is tamper-evident and leak-detecting, not secret: an agent with your file access can read Git objects.
It catches an edited archive, a dropped plan record, copies made before the first reveal, edited or added sealed
tests, and a missing, failed or stale run, but not configuration that skips tests, which step 2 covers.

## Cost

One author run at Plan: about 15,000-50,000 tokens and 2-6 minutes. At Finish: one sealed run, then about one
test-suite run for each of up to 100 mutants, up to 20 wrong versions and five controls.
