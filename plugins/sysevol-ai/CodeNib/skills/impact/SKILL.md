---
name: impact
description: List the tests that the current, uncommitted change can reach, with the call path to each, before finishing a change in a Python repository. Use when asked which tests to run, what a change might break, or to check a change before committing.
---

Find the tests a change can reach, run them, and report what you ran.

1. Run `codenib guard check` in the repository root. It compares the working
   tree with `HEAD`; pass `--base <revision>` for another starting point. It
   prints each reachable test with the call path from the test to the changed
   code, and the tests the change itself rewrote come first.
2. In a trusted Python checkout with pytest and coverage.py, run
   `codenib guard verify --recommended --json -- -q` with the same base.
   Preserve the project's test markers and execution limits. Use
   `--python PATH` for its interpreter. If the command is unavailable or the
   project uses a different runner, run the suggested tests with that runner.
   To check only for rewritten Python tests without an index, use
   `codenib guard original-tests --plan` with the same base.
   If the plan lists rewritten tests, review the scope. In a trusted pytest
   project with coverage.py, use the plan's `verify_rewritten_command` with
   project filters to run all those base tests on both implementations.
   For a subset, replace `--rewritten` with explicit base IDs after `--`.
   Other runners can use `codenib guard original-tests`. Check that the same
   tests ran on both versions and passed on the base. For automatic paired
   checks, report `comparison.not_run`. A changed expectation can be
   intentional. Check the old assertion against the requested behavior.
   For repeated edits with a trusted `guard record` JSON for this exact
   base, preview `codenib guard plan --base <revision> --observations <file> --json`.
   Check `advice` and `observations.unmatched_source`. The plan runs no
   tests. If selection looks useful, check changed test files and all
   matching untouched tests together with
   `codenib guard verify --base <revision> --current-tests --observations <file> --json -- -q`
   with the project's filters. Check `current_tests.not_run` for omissions.
   For a repeat check that only needs test outcomes, add `--calls-only`
   before `--`. Report the actual test results. Run with tracing enabled
   when you need evidence that tests reached the changed lines.
   For import-time settings, default arguments or gaps in line matches,
   add `--all-callers` to the plan and current test command before `--`.
   Compare the cost and inspect `observations.additional_tests`. Run a
   wider suite for files still listed in `observations.unmatched_source`.
   Treat `observations.import_uses` as selection hints. A recorded caller
   of an imported name may reveal a failure outside the edited file.
   Report collection and fixture errors separately from failed test calls.
   To compare existing tests on both trusted versions, use
   `codenib guard verify --base <revision> --check-regressions --observations <file> --json -- -q`
   with the same marker filters to check tests that previously ran the
   edited lines. Add `--recommended` for graph suggestions in remaining
   slots. Count only the fresh paired results as verification.
3. Check pytest failures first. If a previously existing test fails,
   both revisions are trusted and the budget allows, run
   `codenib guard verify --base <revision> --check-regressions --json -- -q <test-id>`.
   Use the base test ID and the project's marker filters. Check
   `comparison.witnesses`, `new_errors` and `failed_on_both` before attributing
   a failure to the change. If `fixed_non_python` lists related changes,
   both runs held them at the reported version. Verify the complete
   revisions with matching dependencies before blaming the patch.
   For a pure deletion, use this paired check
   even when ordinary verification reports `no_changed_source`. Look up
   `comparison.deletion_hits` in the base source. Check the actual assertion
   before treating a hit as a regression. Use `comparison.error_locations`
   to inspect exceptions in the indicated version. A frame in an edited
   file alone cannot confirm a regression. Discard stale results. On a measured run,
   inspect each file's `test_gaps`. Read the branch and its `example_test` to
   see whether a realistic input can reach an important untested outcome.
   When testing is in scope, reuse the setup and assert the expected behavior.
   For a regression with several possible causes on trusted, repeatable
   tests, run `codenib guard verify --base <revision> --diagnose 2 --json -- -q <tests>`
   with the project filters and nearby passing tests. Budget up to eight
   pytest runs. Keep the original verdict. Read `diagnosis.selected` as a
   one-based trial index when present. Report the cumulative `files` and
   `remaining` failures. A shifted assertion is unresolved. Check each
   whole-file restoration for lost features. Save the JSON outside the
   checkout. For a selected trial, include the original targets and new
   behavior in `codenib guard check-diagnosis --report <file> --json -- -q <tests>`.
   Add `--changed-tests` before `--` to include edited pytest files. To
   require a test added after diagnosis, use `--add-test <file.py::test>`
   separately. Check `not_run` and `missing_additions`. Keep the project's
   marker filters and budget up to four more runs. Check `added_tests`,
   `lost` and `remaining`. Only `passed` confirms the selected copy on
   those tests. To try smaller restorations on a regression, include
   `--refine 2` in the check and allow up to four extra pytest runs. The
   original candidate still exits 1. Only use a smaller proposal if
   `refinement.status` is `passed`. Read its complete `files` from
   `refinement.trials[refinement.selected - 1]`. Never combine trials.
   For a reviewable diff, add `--write-patch <new-file>` outside the
   checkout to the same command. Only use an output with
   `patch.status == "written"`. Check `patch.stage` for the passing
   candidate or refinement. Review the diff against the current edits
   and run `git apply --check <new-file>` before applying it. Verify the
   actual change separately.
4. Run the focused tests again. With the same source, look for the test ID at
   the suggested line in `tests_by_line` or `branch_tests` (unchanged code
   behind a changed condition). A suggestion disappearing alone proves
   nothing. Report the actual outcome and remaining gaps. Distinguish test
   execution from import-only activity and from a checked assertion.
5. For a Python bug fix with a focused regression test, if both revisions
   are trusted and a second run fits the budget, use
   `codenib guard verify --base <revision> --compare-base --json -- -q <test-id>`.
   Keep the project's marker filters. Inspect `comparison.witnesses` and
   `assertion_lines`. Confirm the actual failed expectation on the base.
   Report `both_passed` or `inconclusive` honestly. A collection error,
   an unavailable API or a changed test selection cannot establish the fix.
6. If several edits could explain a difference, both versions are trusted
   and the tests are repeatable, consider adding `--isolate 1` to a focused
   paired check. Allow up to four extra pytest runs. Inspect the test IDs
   and coordinates of `reproduced` entries in `isolation.trials`. Explain
   which result returned when that edit alone was reverted. Preserve the
   original comparison verdict and report unstable controls explicitly.
   Include passing tests for nearby behavior when available. A partial
   edit can make one test pass by disabling functionality. Check
   `failed_only_in_trial` for failures absent in both controls.
   When edits depend on a changed import or parameter, consider
   `--isolate 1 --isolate-groups 1` on the same paired check. Allow up to
   six extra pytest runs. The group stage shares the controls and runs
   only if no single edit reproduced a contrast. A single success can
   leave other failures unexplained. Inspect each trial with `hunks`.
   Report how many of the file's edits the group restores. When you
   need to know if two or more reproduced trials work together, add
   `--combine` and allow up to two further runs. Check
   `isolation.combination.status` separately. Report `additional` only
   on `reproduced`. Call out lost outcomes and new failures. Never add
   individual results to predict a joint result. Verify the actual
   proposed patch on a wider suite.
   For a regression involving changed files linked by a Python import,
   try `--check-regressions --isolate-imports` as a separate check on trusted,
   repeatable tests. Budget up to eight extra runs. Report a two-file
   interaction only for `import_pair.tests` with status `confirmed`. Compare
   all three trials. A single-file collection failure cannot establish that
   both files are needed. Keep the original verdict and any remaining failures.
7. When a focused test depends on several files, use `--reduce-files N`
   on a trusted, repeatable paired check instead of `--isolate`. Allow up
   to `2 + 2N` extra runs. Read `reduction.kept`, `without_file` and
   `without_siblings` for the final combination. Distinguish a return to
   the base result from an import failure or an untried combination.
   Keep other edits intact and run broader checks before splitting work.
8. To check a proposed split, keep the reduction JSON outside the checkout.
   Use `codenib guard check-reduction --report <file> --json -- -q <tests>`
   with the project's marker filters, the focused tests and additional
   tests. Allow up to six runs. For current tests, `--observations <file>`
   can select edited files and recorded callers. Report `lost` separately
   from any `recheck`. For a narrower diagnostic, inspect `related_tests`
   for the exact IDs sharing changed code with the focus. This cannot
   clear a collection error on the wider suite.
   If collection failed on a missing local module, add `--retry-imports`
   before `--` with the same targets and filters. Allow up to eight runs.
   Report the original error, `import_recheck` and any nested `recheck`
   separately. Keep `not_run` visible even when every executed test passed.

This check is a preview and supports Python only. If `codenib` is missing,
tell the user to run CodeNib's `setup` skill
(`/codenib:setup` in Claude Code).
