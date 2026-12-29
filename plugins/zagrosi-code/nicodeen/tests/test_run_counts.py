"""A captured check counts the tests its runner reports, and one that ran none is no evidence."""

import json
import sys
import time

import pytest

from forge_test_helpers import ROOT
from runtime_support import load_runtime
from test_compact_plan import SECTION
from test_verification_receipts import passing_plan

NODE = "ℹ tests {}\nℹ suites 0\nℹ pass {}\nℹ fail {}\nℹ cancelled 0\nℹ skipped {}\nℹ todo 0\nℹ duration_ms 33.8"
# What each runner printed for a real run, or its documented layout, and its passed, failed and skipped tests.
SUMMARIES = {
    "pytest": ("=== 1 failed, 2 passed, 1 skipped, 3 warnings in 0.12s ===", (2, 1, 1)),
    "pytest quiet": ("2 passed, 2 skipped in 0.00s", (2, 0, 2)),
    "pytest colored": ("\x1b[32m\x1b[1m3 passed\x1b[0m\x1b[32m in 0.01s\x1b[0m", (3, 0, 0)),
    "pytest long": ("======= 3 passed, 1 xfailed in 75.10s (0:01:15) =======", (4, 0, 0)),
    "pytest error": ("1 error in 0.05s", (0, 1, 0)),
    "pytest filter": ("\n4 deselected in 0.00s", (0, 0, 0)),
    "pytest none": ("no tests ran in 0.01s", (0, 0, 0)),
    "pytest collect": ("4 tests collected in 0.00s", (0, 0, 0)),
    "pytest collect filter": ("2/4 tests collected (2 deselected) in 0.00s", (0, 0, 0)),
    "unittest": ("Ran 4 tests in 0.000s\n\nOK (skipped=2)", (2, 0, 2)),
    "unittest failing": ("Ran 4 tests in 0.000s\n\nFAILED (failures=1, errors=1, skipped=1, expected failures=1)", (1, 2, 1)),
    "unittest none": ("Ran 0 tests in 0.000s\n\nOK", (0, 0, 0)),
    "unittest none, 3.12": ("Ran 0 tests in 0.000s\n\nNO TESTS RAN", (0, 0, 0)),
    "unittest windows": ("Ran 4 tests in 0.000s\r\n\r\nOK (skipped=2)\r\n", (2, 0, 2)),
    "unittest skipped": ("ss\n------\nRan 2 tests in 0.000s\n\nOK (skipped=2)", (0, 0, 2)),
    "unittest verbose skipped": ("test_a (t.A.test_a) ... skipped 'x'\ntest_b (t.A.test_b)\nSays b. ... skipped 'y'\n\n------\n"
                                 "Ran 2 tests in 0.000s\n\nOK (skipped=2)", (0, 0, 2)),
    "unittest subtests failing": ("Ran 1 test in 0.000s\n\nFAILED (failures=3)", (0, 1, 0)),
    "jest": ("Test Suites: 1 passed, 1 total\nTests:       1 failed, 2 skipped, 1 todo, 3 passed, 7 total", (3, 1, 3)),
    "jest filter": ("Test Suites: 1 skipped, 0 of 1 total\nTests:       5 skipped, 5 total", (0, 0, 5)),
    "jest unloadable": ("Test Suites: 1 failed, 1 total\nTests:       0 total", (0, 1, 0)),
    "jest none": ("No tests found, exiting with code 0", (0, 0, 0)),
    "vitest": (" Test Files  1 passed (1)\n      Tests  2 passed | 1 expected fail | 1 skipped (4)", (3, 0, 1)),
    "vitest skipped": (" Test Files  1 skipped (1)\n      Tests  3 skipped (3)", (0, 0, 3)),
    "vitest unloadable": (" Test Files  1 failed (1)\n      Tests  no tests", (0, 1, 0)),
    "node": ("✔ one (0.2ms)\n﹣ two (0.03ms) # SKIP\n✔ none.test.js (21.0ms)\n" + NODE.format(3, 2, 0, 1), (1, 0, 1)),
    "node none": ("✔ a.test.js (29.4ms)\n✔ none.test.js (22.2ms)\n" + NODE.format(2, 2, 0, 0), (0, 0, 0)),
    "node tap": ("ok 1 - none.test.js\n1..1\n" + NODE.format(1, 1, 0, 0).replace("ℹ", "#"), (0, 0, 0)),
    "node suite named like a file": ("▶ cart.js\n  ✔ adds (0.3ms)\n✔ cart.js (0.9ms)\n" + NODE.format(1, 1, 0, 0), (1, 0, 0)),
    "node tap suite named like a file": ("# Subtest: cart.js\n    # Subtest: adds\n    ok 1 - adds\n    1..1\nok 1 - cart.js\n1..1\n"
                                         + NODE.format(1, 1, 0, 0).replace("ℹ", "#"), (1, 0, 0)),
    "node tap skipped suite": ("# Subtest: cart\n    ok 1 - adds # SKIP\n    1..1\nok 1 - cart\n1..1\n"
                               + NODE.format(1, 0, 0, 1).replace("ℹ", "#"), (0, 0, 1)),
    "node workspaces": ("✔ adds (0.3ms)\n" + NODE.format(1, 1, 0, 0) + "\n✔ a.test.js (20ms)\n✔ none.test.js (21ms)\n"
                        + NODE.format(2, 2, 0, 0), (1, 0, 0)),
    # Three runs in many packages at once, whose lines stand mixed, each behind a mark.
    "pnpm in packages": ("Scope: 2 of 3 workspace projects\npackages/a test$ node --test\npackages/b test:unit$ jest\npackages/a test: ✔ adds (0.3ms)\npackages/a test: ℹ tests 2\n"
                         "packages/b test:unit: Test Suites: 1 passed, 1 total\npackages/a test: ℹ suites 0\npackages/a test: ℹ pass 1\npackages/b test:unit: Tests:       1 failed, 3 passed, 4 total\n"
                         "packages/a test: ℹ fail 0\npackages/a test: ℹ skipped 1\npackages/a test: Done", (4, 1, 1)),
    "turborepo": ("   • Running test in 2 packages\n\n@acme/a:test: cache miss, executing e7dace83ed3cb947\nweb:test: cache hit, replaying logs 7d93dc1ac9b9974a\n@acme/a:test: \n@acme/a:test: > node --test\n"
                  "web:test:  Test Files  1 passed (1)\n@acme/a:test: ℹ tests 2\n@acme/a:test: ℹ suites 0\nweb:test:       Tests  3 passed (3)\n@acme/a:test: ℹ pass 2\n@acme/a:test: ℹ fail 0\n\n"
                  " Tasks:    2 successful, 2 total\nCached:    1 cached, 2 total\n  Time:    746ms ", (5, 0, 0)),
    "yarn in packages": ("[@acme/a]: Process started\n[@acme/b]: Process started\n[@acme/b]: \n[@acme/a]: 2 passed in 0.12s\n[@acme/b]:   3 passing (5ms)\n[@acme/b]:   1 pending\n"
                         "[@acme/a]: Process exited (exit code 0), completed in 0s 99ms\nDone in 0s 306ms", (5, 0, 1)),
    "pnpm without tests": ("packages/a test$ jest --passWithNoTests\npackages/a test: No tests found, exiting with code 0\npackages/a test: Done", (0, 0, 0)),
    "pnpm with a runner nobody knows": ("packages/a test$ jest --passWithNoTests\npackages/b test$ own\npackages/a test: No tests found, exiting with code 0\npackages/b test: 3 specs ok", None),
    "tape": ("# tests 3\n# pass  3\n\n# ok", (3, 0, 0)),
    "mocha": ("\n  3 passing (5ms)\n  1 pending\n  2 failing\n", (3, 2, 1)),
    "mocha none": ("\n\n  0 passing (1ms)\n", (0, 0, 0)),
    "playwright": ("  1 failed\n    [chromium] › a.spec.ts:3:5 › shows 3 failed items\n  1 flaky\n  2 passed (2.1s)", (3, 1, 0)),
    "playwright skipped": ("Running 3 tests using 1 worker\n\n  3 skipped", (0, 0, 3)),
    "bun": (" 3 pass\n 1 skip\n 0 fail\n 5 expect() calls\nRan 4 tests across 1 file. [10.00ms]", (3, 0, 1)),
    "deno": ("\nok | 1 passed (2 steps) | 0 failed | 1 ignored (2ms)\n", (1, 0, 1)),
    "deno filter": ("ok | 0 passed | 0 failed | 2 filtered out (1ms)", (0, 0, 0)),
    "cargo": ("test result: ok. 1 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.00s\n   Doc-tests a\n"
              "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out", (2, 0, 1)),
    "cargo bench": ("test result: ok. 0 passed; 0 failed; 1 ignored; 2 measured; 0 filtered out; finished in 1.00s", (2, 0, 1)),
    "cargo filter": ("test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 41 filtered out; finished in 0.00s", (0, 0, 0)),
    "nextest": ("     Summary [   0.005s] 3 tests run: 3 passed, 1 skipped", (3, 0, 1)),
    "rspec": ("3 examples, 1 failure, 1 pending", (1, 1, 1)),
    "rspec none": ("0 examples, 0 failures", (0, 0, 0)),
    "rspec unloadable": ("0 examples, 0 failures, 1 error occurred outside of examples", (0, 1, 0)),
    "minitest": ("3 runs, 5 assertions, 0 failures, 0 errors, 1 skips", (2, 0, 1)),
    "test-unit": ("3 tests, 5 assertions, 0 failures, 0 errors, 1 pendings, 0 omissions, 0 notifications", (2, 0, 1)),
    "exunit": ("1 doctest, 3 tests, 0 failures, 1 excluded, 1 skipped", (2, 0, 1)),
    "bats": ("3 tests, 1 failure, 1 skipped", (1, 1, 1)),
    "phpunit": ("OK (3 tests, 5 assertions)", (3, 0, 0)),
    "phpunit issues": ("OK, but some tests were skipped!\nTests: 3, Assertions: 5, Skipped: 1.", (2, 0, 1)),
    "phpunit none": ("No tests executed!", (0, 0, 0)),
    "pest": ("\n  Tests:    1 skipped, 2 passed (3 assertions)\n  Duration: 0.1s", (2, 0, 1)),
    "pest deprecated": ("\n  Tests:    35 deprecated, 1 warnings, 2 notices, 1 risky, 2 todos (80 assertions)", (39, 0, 2)),
    "pest skipped": ("\n  Tests:    3 skipped (0 assertions)", (0, 0, 3)),
    "dotnet": ("Passed!  - Failed:     0, Passed:     3, Skipped:     1, Total:     4, Duration: 5 ms - a.dll", (3, 0, 1)),
    "dotnet logger": ("Test summary: total: 4, failed: 1, succeeded: 2, skipped: 1, duration: 1.2s", (2, 1, 1)),
    "dotnet platform": ("Test run summary: Passed! - a.dll (net9.0|arm64)\n  total: 4\n  failed: 0\n  succeeded: 3\n  skipped: 1",
                        (3, 0, 1)),
    "dotnet filter": ("No test matches the given testcase filter `x` in a.dll", (0, 0, 0)),
    "maven": ("[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.01 s -- in a.B\n"
              "[INFO] Results:\n[INFO] \n[INFO] Tests run: 4, Failures: 0, Errors: 1, Skipped: 1\n", (2, 1, 1)),
    "maven none": ("[INFO] No tests to run.", (0, 0, 0)),
    "ctest": ("100% tests passed, 0 tests failed out of 3", (3, 0, 0)),
    "ctest none": ("No tests were found!!!", (0, 0, 0)),
    "xctest": ("Test Suite 'a' passed at x\n\t Executed 2 tests, with 0 failures (0 unexpected) in 0.001 (0.002) seconds\n"
               "Test Suite 'All tests' passed at 2026-12-23.\n"
               "\t Executed 2 tests, with 1 test skipped and 0 failures (0 unexpected) in 0.001 (0.002) seconds", (1, 0, 1)),
    "xctest failing": ("Test Suite 'All tests' failed at x\n\t Executed 1 test, with 3 failures (0 unexpected) in 0.1 (0.2) seconds",
                       (0, 1, 0)),
    "swift testing": ("✔ Test run with 3 tests in 1 suite passed after 0.001 seconds.", (3, 0, 0)),
    "flutter": ("00:01 +3 ~1: All tests passed!", (3, 0, 1)),
    "flutter skipped": ("00:01 +0 ~3: All tests skipped.", (0, 0, 3)),
    "flutter failing": ("00:01 +3 ~1 -2: Some tests failed.", (3, 2, 1)),
    "behave": ("1 feature passed, 1 failed, 1 skipped\n3 scenarios passed, 1 failed, 2 skipped\n9 steps passed, 1 failed, 4 skipped, 1 undefined\nTook 0m0.010s",
               (3, 1, 2)),
    "behave none": ("0 features passed, 0 failed, 0 skipped\n0 scenarios passed, 0 failed, 0 skipped\n0 steps passed, 0 failed, 0 skipped\nTook 0min 0.000s",
                    (0, 0, 0)),
    "behave dry run": ("0 features passed, 0 failed, 0 skipped, 2 untested\n0 scenarios passed, 0 failed, 1 skipped, 6 untested", (0, 0, 1)),
    "cucumber": ("7 scenarios (1 failed, 1 ambiguous, 1 undefined, 1 pending, 1 skipped, 1 passed, 1 unknown)\n6 steps (1 failed, 5 passed)\n"
                 "0m00.000s (executing steps: 0m00.000s)", (1, 1, 2)),
    "cucumber-jvm": ("1 Scenarios (1 passed)\n3 Steps (3 passed)\n0m0.120s", (1, 0, 0)),
    "cucumber-jvm none": ("0 Scenarios\n0 Steps\n0m0.012s", (0, 0, 0)),
    "godog": ("3 scenarios (2 passed, 1 failed)\n9 steps (7 passed, 1 failed, 1 skipped)\n1.2ms", (2, 1, 0)),
    "godog none": ("No scenarios\nNo steps\n0s", (0, 0, 0)),
    "cucumber none": ("0 scenarios\n0 steps\n0m00.000s (executing steps: 0m00.000s)", (0, 0, 0)),
    "cucumber skipped": ("1 scenario (1 skipped)\n2 steps (1 skipped, 1 passed)\n0m00.000s (executing steps: 0m00.000s)", (0, 0, 1)),
    "karma none": ("Chrome Headless 140.0.0.0 (Linux x86_64): Executed 0 of 0 SUCCESS (0.002 secs / 0 secs)\nTOTAL: 0 SUCCESS", (0, 0, 0)),
    "karma skipped": ("Firefox 140.0 (Linux x86_64): Executed 0 of 5 SUCCESS (0 secs / 0 secs)\n"
                      "Firefox 140.0 (Linux x86_64): Executed 0 of 5 (skipped 5) SUCCESS (0.004 secs / 0 secs)\nTOTAL: 0 SUCCESS", (0, 0, 0)),
    "cypress none": ("  (Run Starting)\n\n  ┌──────────────────────────────┐\n  │ Cypress:        15.0.0       │\n  │ Specs:          0 found ()   │\n"
                     "  └──────────────────────────────┘", (0, 0, 0)),
    "jest changed none": ('No tests found related to files changed since "main".\n', (0, 0, 0)),
    "googletest none": ("[==========] 0 tests from 0 test suites ran. (0 ms total)\n[  PASSED  ] 0 tests.", (0, 0, 0)),
    "ginkgo none": ("Ran 0 of 5 Specs in 0.000 seconds\nSUCCESS! -- 0 Passed | 0 Failed | 0 Pending | 5 Skipped\nPASS", (0, 0, 0)),
    "prove none": ("Files=0, Tests=0,  0 wallclock secs ( 0.00 usr +  0.00 sys =  0.00 CPU)\nResult: NOTESTS", (0, 0, 0)),
    "nx none": ("\n NX   No tasks were run\n", (0, 0, 0)),
    "nx 20 none": ("\n NX   No projects with target test were run\n", (0, 0, 0)),
    "pnpm none": ('No projects matched the filters in "/work/shop"', (0, 0, 0)),
    "gradle none": ("> Task :compileTestJava NO-SOURCE\n> Task :processTestResources\n> Task :testClasses UP-TO-DATE\n> Task :test NO-SOURCE\n\nBUILD SUCCESSFUL in 1s",
                    (0, 0, 0)),
    "gradle skipped": ("> Task :app:compileTestKotlin UP-TO-DATE\n> Task :app:integrationTest SKIPPED", (0, 0, 0)),
    "sbt none": ("[info] Passed: Total 0, Failed 0, Errors 0, Passed 0\n[info] No tests to run for Test / test", (0, 0, 0)),
    "scalatest none": ("[info] Tests: succeeded 0, failed 0, canceled 0, ignored 2, pending 0\n[info] No tests were executed.", (0, 0, 0)),
    "turborepo none": ("\nNo tasks were executed as part of this run.\n\n Tasks:    0 successful, 0 total\nCached:    0 cached, 0 total\n  Time:    9ms ", (0, 0, 0)),
    "go none": ("ok  \texample.com/a\t0.055s [no tests to run]\n?   \texample.com/a/b\t[no test files]", (0, 0, 0)),
    "go verbose": ("--- SKIP: TestSkip (0.00s)\n--- PASS: TestOne (0.00s)\n    --- PASS: TestOne/sub (0.00s)\nPASS", (1, 0, 1)),
    "go json": ('{"Action":"pass","Package":"a","Test":"TestOne","Elapsed":0}\n'
                '{"Action":"pass","Package":"a","Test":"TestOne/sub","Elapsed":0}\n{"Action":"pass","Package":"a"}', (1, 0, 0)),
    "go printing": ("=== RUN   TestOne\nloading--- PASS: TestOne (0.00s)\n=== RUN   TestSkip\n--- SKIP: TestSkip (0.00s)\nPASS", (1, 0, 1)),
    "go json printing": ('{"Action":"output","Package":"a","Test":"TestOne","Output":"--- PASS: TestOne (0.00s)\\n"}\n'
                         '{"Action":"pass","Package":"a","Test":"TestOne","Elapsed":0}', (1, 0, 0)),
    "go json printing a package": ('{"Action":"output","Package":"a","Test":"TestOne","Output":"ok  \\tb\\t(cached)\\n"}\n{"Action":"skip","Package":"a","Test":"TestOne"}\n'
                                   '{"Action":"output","Package":"a","Output":"ok  \\ta\\t0.2s\\n"}', (0, 0, 1)),
    "go json none": ('{"Action":"output","Package":"a","Output":"ok  \\ta\\t0.2s [no tests to run]\\n"}\n{"Action":"pass","Package":"a","Elapsed":0.2}\n'
                     '{"Action":"output","Package":"b","Output":"?   \\tb\\t[no test files]\\n"}\n{"Action":"skip","Package":"b","Elapsed":0}', (0, 0, 0)),
    "go json side by side": ('{"Action":"pass","Package":"a","Test":"TestOne","Elapsed":0}\n{"Action":"output","Package":"b","Output":"ok  \\tb\\t0.1s\\n"}\n'
                             '{"Action":"output","Package":"a","Output":"ok  \\ta\\t0.2s\\n"}', (1, 0, 0)),
    # A zero that may be wrong: skipped classes and subtests are counted with tests, and some tests ran uncounted.
    "unittest skipped class": ("s.\n------\nRan 1 test in 0.000s\n\nOK (skipped=1)", None),
    "unittest skipped subtests": ("test_all (t.F.test_all) ... \n  test_all (t.F.test_all) (kind='avif') ... skipped 'no codec'\n"
                                  "test_all (t.F.test_all) ... ok\n\n------\nRan 1 test in 0.000s\n\nOK (skipped=1)", None),
    "phpunit skipped class": ("OK, but some tests were skipped!\nTests: 1, Assertions: 1, Skipped: 1.", None),
    "phpunit skipped": ("OK, but some tests were skipped!\nTests: 2, Assertions: 0, Skipped: 2.", (0, 0, 2)),
    "rspec pending that ran": ("  1) Cart adds\n     Failure/Error: expect(1).to eq 2\n\n2 examples, 0 failures, 2 pending", None),
    "rspec pending": ("  1) Cart adds\n     # Temporarily skipped with xit\n\n2 examples, 0 failures, 2 pending", (0, 0, 2)),
    "exunit doctests": ("2 doctests, 3 tests, 0 failures, 3 skipped", None),
    "go verbose in part": ("ok  \texample.com/a\t0.1s\n--- SKIP: TestDatabase (0.00s)\nPASS\nok  \texample.com/b\t0.1s", None),
    "go verbose skipped": ("?   \texample.com/a\t[no test files]\n--- SKIP: TestDatabase (0.00s)\nPASS\nok  \texample.com/b\t0.1s", (0, 0, 1)),
    "go unread result": ('=== RUN   TestOne\n{"a": 1}--- PASS: TestOne (0.00s)\n=== RUN   TestSkip\n--- SKIP: TestSkip (0.00s)', None),
    "cargo with its own harness": ("     Running unittests src/lib.rs (target/debug/deps/a-6ee1)\n     Running tests/own.rs (target/debug/deps/own-3aa7)\n"
                                   "test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out", None),
    "gradle in part": ("> Task :web:test NO-SOURCE\n> Task :shop:testDebugUnitTest UP-TO-DATE", None),
    "sbt in part": ("[info] No tests to run for web / Test / test\n[info] Passed: Total 4, Failed 0, Errors 0, Passed 4", None),
    "karma in part": ("Firefox 140.0 (Linux x86_64): Executed 0 of 5 SUCCESS (0 secs / 0 secs)\n"
                      "Firefox 140.0 (Linux x86_64): Executed 1 of 5 (skipped 4) SUCCESS (0.004 secs / 0.001 secs)", None),
    "karma in one of two": ("Firefox 140.0 (Linux x86_64): Executed 0 of 0 SUCCESS (0 secs / 0 secs)\n"
                            "Chrome Headless 140.0.0.0 (Linux x86_64): Executed 2 of 2 SUCCESS (0.004 secs / 0.001 secs)\nTOTAL: 2 SUCCESS", None),
    "googletest in part": ("[  PASSED  ] 0 tests.\n[==========] 5 tests from 1 test suite ran. (0 ms total)\n[  PASSED  ] 5 tests.", None),
    "ginkgo in part": ("Ran 0 of 5 Specs in 0.000 seconds\nPASS\nRan 4 of 9 Specs in 0.001 seconds\nSUCCESS! -- 4 Passed | 0 Failed | 0 Pending | 5 Skipped", None),
    "prove in part": ("Files=0, Tests=0,  0 wallclock secs\nResult: NOTESTS\nt/a.t .. ok\nAll tests successful.\nFiles=1, Tests=5,  0 wallclock secs\nResult: PASS", None),
    "pnpm in part": ('No projects matched the filters "web" in "/work/shop"', None),
    # Nothing to count: a runner that names packages only, other checks, and an application's own words.
    "cypress": ("  │ Specs:          1 found (cart.cy.js)   │\n  ✔  All specs passed!  00:01   3   3   -   -   -", None),
    "a planner": ("3 scenarios\n12 steps", None),
    "gradle": ("> Task :testClasses UP-TO-DATE\n> Task :test\n\nBUILD SUCCESSFUL in 2s", None),
    "turborepo": (" Tasks:    2 successful, 2 total\nCached:    1 cached, 2 total", None),
    "go": ("ok  \texample.com/a\t0.155s\n?   \texample.com/a/b\t[no test files]", None),
    "go cached": ("ok  \texample.com/a\t(cached)", None),
    "go json benchmark": ('{"Action":"output","Package":"a","Output":"?   \\ta\\t[no test files]\\n"}\n{"Action":"run","Package":"b","Test":"BenchmarkInc"}\n'
                          '{"Action":"output","Package":"b","Output":"ok  \\tb\\t0.6s\\n"}\n{"Action":"pass","Package":"b","Elapsed":0.6}', None),
    "go unbuildable": ("FAIL\texample.com/a [build failed]\nFAIL", None),
    "silent": ("", None),
    "ruff": ("All checks passed!", None),
    "eslint": ("✖ 3 problems (2 errors, 1 warning)", None),
    "mypy": ("Success: no issues found in 41 source files", None),
    "application": ("Processed 12 passed 3 failed records in 4s\nno tests ran on 0 servers", None),
}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


@pytest.fixture
def ws(forge, tmp_path):
    """A repository whose check prints what `says.txt` holds and exits with the code in `code.txt`."""
    planning, target = passing_plan(tmp_path / "plan"), tmp_path / "repo"
    target.mkdir()
    (target / "check.py").write_text(
        "import pathlib, sys\nsys.stdout.reconfigure(encoding='utf-8')\n"
        "print(pathlib.Path('says.txt').read_text(encoding='utf-8'))\nsys.exit(int(pathlib.Path('code.txt').read_text()))\n")
    return forge, planning, target


CHECK = [sys.executable, "check.py"]


def says(ws, text, code=0):
    (ws[2] / "says.txt").write_text(text, encoding="utf-8")
    (ws[2] / "code.txt").write_text(str(code))


def call(ws, capsys, *args):
    code = ws[0].entrypoint.main([str(arg) for arg in args])
    return code, json.loads(capsys.readouterr().out)


def verify(ws, capsys):
    return call(ws, capsys, "implement-verify", "--planning-dir", ws[1], "--target-dir", ws[2], "--section", SECTION, "--", *CHECK)


def record(ws, capsys, *extra):
    receipt = ws[1] / "implementation/verification" / f"{SECTION}.json"
    return call(ws, capsys, "implement-record-section", "--sections-dir", ws[1] / "sections", "--target-dir", ws[2], "--section",
                SECTION, "--review-status", "pass", "--flight", "off", "--verification-receipt", receipt, *extra)


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    """Where a command ran: two test files in which Node found nothing to run."""
    root = tmp_path_factory.mktemp("ran")
    (root / "a.test.js").write_text("import {test} from 'node:test';\ntest('adds', () => {});\n")
    (root / "none.test.js").write_text("")
    return root


def counted(forge, folder, *streams):
    counts = forge.run_counts.read(*streams, root=folder)
    return None if counts is None else tuple(counts.values())


@pytest.mark.parametrize("name", SUMMARIES)
def test_each_runners_summary_is_counted(forge, folder, name):
    text, expected = SUMMARIES[name]
    assert counted(forge, folder, text, "") == expected


def test_counts_add_up_over_every_summary_and_both_streams(forge, folder):
    out = "2 passed in 0.10s\nno tests ran in 0.01s\n"
    assert counted(forge, folder, out, "Ran 3 tests in 0.001s\n\nOK (skipped=1)\n") == (4, 0, 1)


@pytest.mark.parametrize("source, expected", [
    ("", (0, 0, 0)), ("// TODO: write these\n", (0, 0, 0)), ("describe.only('cart', () => {});\n", (0, 0, 0)),
    ("import assert from 'node:assert';\nassert.ok(/b/.test('b'));\n", (1, 0, 0)),  # A script of plain assertions is a test.
    ("test('cart.test.js', () => {});\n", None),  # A test with the file's name looks the same.
    (None, None),  # A command that changed folder names a file that isn't here.
], ids=["empty", "comment", "none selected", "plain assertions", "same name", "elsewhere"])
def test_a_file_that_node_counts_as_a_test_is_read(forge, tmp_path, source, expected):
    if source is not None:
        (tmp_path / "cart.test.js").write_text(source)
    assert counted(forge, tmp_path, "✔ cart.test.js (21.0ms)\n" + NODE.format(1, 1, 0, 0)) == expected


@pytest.mark.parametrize("line", ["✔ {} (21.0ms)\n", "ok 1 - {}\n"])
def test_a_name_with_spaces_is_a_files_where_there_is_one(forge, tmp_path, line):
    (tmp_path / "my cart.test.js").write_text("")
    assert counted(forge, tmp_path, line.format("my cart.test.js") + line.format("loads config.js") + NODE.format(2, 2, 0, 0)) == (1, 0, 0)


@pytest.mark.parametrize("says, ran", [
    ("  Total:     3\n  Passed:    3\n  Skipped:   0", True),  # uvu
    ("3 specs, 0 failures", True),  # Jasmine
    ("TOTAL: 42 SUCCESS", True),  # Karma
    ("Total tests: 42\n     Passed: 42", True),  # vstest
    ("[2/2] Testing ShopTests.ShopTests/testAdds", True),  # swift test --parallel
    ("> Task :app:test\n\nBUILD SUCCESSFUL in 5s", True),  # Gradle
    ("[  PASSED  ] 3 tests.", True),  # GoogleTest
    ("[info] Tests: succeeded 3, failed 0", True),  # sbt
    ("│              assertions │               5 │                0 │", True),  # Newman
    ("1..2\nok 1 adds\nok 2 removes # skip no database", True),  # Bats into a pipe
    ("1..1\nok 1 removes # skip no database", False),
    ("│              assertions │               0 │                0 │", False),
    ("> Task :app:test NO-SOURCE", False),
    (" ↓ a.test.ts (3 tests | 3 skipped)\n   Duration  245ms (transform 20ms, tests 3ms)", False),
    ("Build succeeded in 2.3s\n  api succeeded (3.1s) → bin/api.dll", False),
    ("[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 2, Time elapsed: 0.01 s -- in a.B", False),
    (" Tasks:    3 successful, 3 total\nCached:    1 cached, 3 total", False),  # Turborepo counts scripts
    (" NX   Successfully ran target test for 3 projects (2s)", False),
    ("Running 3 tests using 1 worker\nGET /health 200 OK", False),
])
def test_one_runners_zero_is_not_the_whole_runs(forge, folder, says, ran):
    """`npm test` can run several runners: one that found nothing says nothing about one that isn't read here."""
    assert counted(forge, folder, says, "No tests found, exiting with code 0") == (None if ran else (0, 0, 0))


@pytest.mark.parametrize("out, err, idle", [
    ("ruff.......(no files to check)Skipped\nmypy.......\x1b[46;30m(no files to check)Skipped\x1b[m\n", "", True),  # pre-commit
    ("ruff.......(no files to check)Skipped\nmypy.......\x1b[42mPassed\x1b[m\n", "", False),
    ("All checks passed!\n", "warning: No Python files found under the given path(s)\n", True),  # ruff
    ("All checks passed!\nAll checks passed!\n", "warning: No Python files found under the given path(s)\n", False),  # The other folder had some.
    ("", "warning: No Python files found under the given path(s)\n", True),  # ruff format
    ("3 files already formatted\n", "warning: No Python files found under the given path(s)\n", False),
    ("All checks passed!\n", "WARN No python files found under the given path(s)\n", True),  # ty
    ("", "No Python files are present to be formatted. Nothing to do 😴\n", True),  # Black
    ("No source files found.\n0 errors, 0 warnings, 0 informations \n", "", True),  # Pyright
    ("All checks passed!\nSuccess: no issues found in 12 source files\n", "warning: No Python files found under the given path(s)\n", False),  # mypy
    ("All checks passed!\nChecked 0 files\n", "warning: No Python files found under the given path(s)\n", True),
    ("5 passed in 0.01s\n", "warning: No Python files found under the given path(s)\n", False),
    ("1..1\nok 1 adds\n", "warning: No Python files found under the given path(s)\n", False),
    ("All checks passed!\n", "", False),
], ids=["hooks", "hooks in part", "ruff", "ruff in part", "ruff format", "ruff format in part", "ty", "black", "pyright", "and mypy", "and a zero", "and tests", "and TAP", "clean"])
def test_a_linter_that_had_no_files_is_no_pass(forge, folder, out, err, idle):
    ran = {"returncode": 0, "timed_out": False, "stdout": out, "stderr": err}
    assert ("no files to check" in (forge.run_counts.failure(ran, 5, folder) or "")) == idle
    assert forge.run_counts.failure(ran | {"stdout_truncated": True}, 5, folder) is None  # What is cut off may name some.


@pytest.mark.parametrize("line", [
    "a", "12 ", "  3 passed\n", " 3 pass\n", "ok 1 - a.js\n", "ℹ pass 1\n", "1 passed, ", "=", "Test run summary: \n", "1 doctest, ",
    "+3 ", "{\"Action\":\"pass\" ", "{\"Output\":\"ok  a", "{\"Output\":\"ok  \\ta\\t1s [no tests to run]\"}\n", "✔ a b.js ", "7", " ", "--- ", "--- PASS: a", "passed ", " x\n", "ok a 1s\n",
])
def test_a_full_buffer_is_read_quickly(forge, folder, line):
    text = (line * (forge.run_counts.LIMIT // len(line.encode())))[:forge.run_counts.LIMIT]
    started = time.perf_counter()
    forge.run_counts.read(text, "\nno tests ran in 0.01s\n" + text, root=folder)
    assert time.perf_counter() - started < 5  # Milliseconds here; a pattern that backtracks takes minutes.


def test_many_packages_after_long_output_are_read_quickly(forge, folder):
    text = " \n" * 300_000 + '{"Action":"pass","Test":"a"}\n' + '{"Output":"ok  \\ta\\t1s\\n"}\n' * 4000
    started = time.perf_counter()
    assert counted(forge, folder, text) == (1, 0, 0) and time.perf_counter() - started < 5


@pytest.mark.parametrize("text", [
    "3 skipped in 0.01s", "Ran 0 tests in 0.000s\n\nOK", SUMMARIES["cargo filter"][0], SUMMARIES["node none"][0],
], ids=["all skipped", "none found", "filter matches nothing", "empty files"])
def test_a_pass_that_ran_no_test_is_refused(ws, capsys, text):
    for name in ("a.test.js", "none.test.js"):
        (ws[2] / name).touch()
    says(ws, "1 failed in 0.01s", 1)
    assert verify(ws, capsys)[1]["tests"] == {"passed": 0, "failed": 1, "skipped": 0}
    says(ws, text)
    code, result = verify(ws, capsys)
    assert code == 1 and result["outcome"] == "failed" and result["exit_code"] == 0
    assert result["error"].startswith("The check ran no tests")
    code, result = record(ws, capsys)
    assert code == 1 and SECTION not in ws[0].state.completed_sections(ws[1])


def test_a_failure_that_ran_no_test_is_no_red_run(ws, capsys):
    says(ws, "no tests ran in 0.01s", 5)
    code, result = verify(ws, capsys)
    assert code == 1 and "ran no tests" in result["error"]
    says(ws, "1 passed in 0.01s")
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 1 and result["error_code"] == "missing-red-run"


def test_a_counted_red_and_green_are_recorded_with_their_counts(ws, capsys):
    says(ws, "1 failed, 2 passed in 0.01s", 1)
    verify(ws, capsys)
    says(ws, "3 passed, 1 skipped in 0.01s")
    code, result = verify(ws, capsys)
    assert code == 0 and result["tests"] == {"passed": 3, "failed": 0, "skipped": 1} and "warnings" not in result
    code, result = record(ws, capsys)
    assert code == 0, result
    assert result["record"]["verification_result"]["tests"] == {"passed": 3, "failed": 0, "skipped": 1}


def test_a_check_without_a_summary_stays_uncounted(ws, capsys):
    says(ws, "All checks passed!")
    code, result = verify(ws, capsys)
    assert code == 0 and "tests" not in result and result["error"] is None


def test_a_summary_after_long_output_is_still_counted(ws, capsys):
    says(ws, "log line\n" * 100_000 + "2 passed in 0.10s")
    code, result = verify(ws, capsys)
    assert code == 0 and result["tests"]["passed"] == 2
    assert result["stdout_truncated"] is True and len(result["stdout_tail"].encode()) <= 2000


def test_zero_tests_are_not_judged_from_part_of_the_output(ws, capsys):
    says(ws, "2 passed in 0.10s\n" + "log line\n" * 100_000 + "no tests ran in 0.01s")
    code, result = verify(ws, capsys)
    assert code == 0 and "tests" not in result


def test_a_rerun_with_fewer_tests_says_so(ws, capsys):
    says(ws, "1 failed, 4 passed in 0.01s", 1)
    verify(ws, capsys)
    says(ws, "3 passed, 2 skipped in 0.01s")
    code, result = verify(ws, capsys)
    assert code == 0
    assert result["warnings"] == ["This check ran 3 tests; its previous capture ran 5. Name the tests that are gone or skipped, and why."]


def test_a_symptom_that_ran_no_test_is_not_recorded(ws, capsys):
    says(ws, "no tests ran in 0.01s", 5)
    code, result = call(ws, capsys, "debug-record", "--planning-dir", ws[1], "--target-dir", ws[2], "--symptom", "Labels fail",
                        "--", *CHECK)
    assert code == 1 and "the check ran no tests" in result["error"]
    assert not (ws[1] / "implementation/debug.json").exists()
