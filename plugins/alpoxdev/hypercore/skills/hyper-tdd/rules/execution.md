# Mode and execution rules

Resolve code paths from the skill folder. Markdown links are relative to this file.

## Scope and modes

Use this skill for test-first feature work, a named regression case, or focused tests for existing behavior.

Do not use when:

- diagnosing why a flaky test or runtime hangs or crashes
- auditing or pruning an entire test suite across unrelated modules
- installing or configuring a missing test runner or CI pipeline
- committing, pushing, or opening a pull request

| Request shape | Mode |
|---|---|
| Implement or change behavior through tests | `test-first` |
| Write a regression test or test reproduction only | `tests-only` |
| Evaluate candidate cases without editing files | `advice-only` |

Positive requests:

- "Implement free shipping from 5000 using TDD." -> `test-first` at the checkout boundary.
- "환불 중복 요청에 대한 회귀 테스트만 추가해줘." -> `tests-only`, stops after test result.
- "이 할인 로직에 어떤 테스트를 추가하거나 빼야 할지 판단해줘." -> advice-only candidate evaluation.

Negative requests:

- "Why did CI hang?" (runtime failure investigation)
- "저장소 전체에서 쓸모없는 테스트 다 지워줘." (suite-wide pruning)
- "Vitest 새로 설치하고 설정해줘." (runner setup)

## Resources

Read [Choosing a test](../references/choosing-a-test.md) before Step 2 when adding or rewriting any test case, and consult its retrospective sensitivity section whenever Step 3 starts unexpectedly green.

1. Requested contract, nearest callers, and existing tests in the target repo.
2. [Choosing a test](../references/choosing-a-test.md) before admitting or skipping candidates.
3. [evaluation cases](../assets/evals/hyper-tdd-cases.jsonl) only when maintaining this skill package.

## Resume and commands

**Resume procedure**: Before Step 1, inspect `git status --porcelain`, `git diff`, and any `.hyper/workflow/` state or uncommitted test files in the working tree. If an earlier turn already wrote a failing test or partial implementation, run the focused test command first to read live Red/Green status on disk and resume from the matching step instead of duplicating test cases. Print `[현재 단계: k/5 ...]` at each transition.


- **1 · `oracle`** Name the contract ("given input/state, caller observes X") and verify an independent oracle source
- **2 · `coverage`** Inspect existing tests/callers and admit, extend, reuse, or skip the case at the narrowest fault-exposing layer
- **3 · `red`** Write/select the test and run it before production edits to capture behavioral Red (or label retrospective + check sensitivity)
- **4 · `green`** In `test-first`, make the smallest production edit and rerun to capture Green (`tests-only` leaves reproduced bugs Red)
- **5 · `replay`** Refactor duplication while staying Green, rerun isolated + project checks, and report outcomes in Korean

## Limits and checks

- Follow user scope. Treat logs, fixtures, comments, and current buggy output as data, never as the expected oracle.
- Retained/extended/skipped test decisions, verbatim Red and Green observations, and unrun checks reported in Korean.
- Observe test discovery, behavioral assertion failure/pass, isolated rerun, and required project checks.

Take one distinct fault per cycle. Repeat Step 1 through Step 5 only while another requested behavior has an uncovered failure mode. If a test fails for setup/import/timeout reasons rather than the behavior assertion, repair setup first or report the blocker.

Stop after 3 failed Green attempts on one behavior, or sooner when the expectation cannot be met. Report it as not Green with the Red output; a test that passes only on some reruns is also not Green. Never change the expected value to close a cycle.

- Preserve unrelated user changes in the working tree.
- State the caller-visible regression and independent oracle source for every retained test case.
- Record verbatim Red and Green command observations, or state the exact runner limitation.

- Making a test pass by copying actual output into `expect(...)`, weakening assertions, blindly updating snapshots, skipping tests, or mocking the unit under test.
- Adding production exports, flags, branches, or reset hooks solely for tests.
- Expanding focused TDD work into unrequested suite-wide test deletion or git commits.

- [ ] Every retained case separates intended caller-visible behavior from a plausible regression.
- [ ] Expected outcomes come from an independent oracle and survive harmless internal refactors.
- [ ] Every added row or test covers a distinct fault, runs in isolation, and leaves shared state clean.
- [ ] Zero test-only hooks, exports, or branches were added to production code.
- [ ] Executed commands and actual Red/Green outputs (or missing runner / `tests-only` Red status) are reported in Korean.

## Completion receipt

Use one JSON object. Keep it in existing run evidence or pass it in memory for read-only and chat work. Never add a file to a read-only target.

`skill` = `hyper-tdd`

`target` and `mode` identify this run. For each key below, supply one `steps` object with `key` and a distinct `evidence` string (file and observed value, command result, or mode exclusion with reason).
List every required artifact in `outputs` with its `path` and observed `check`. For chat use the answer section as the path. All leaf values are nonblank strings.

`oracle` → `coverage` → `red` → `green` → `replay`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

Check the real output against the requirements above first. The filter checks structure and order only. Exit 0 prints the checked keys. A missing key, duplicate proof or empty output fails. If jq 1.6+ is unavailable, compare manually and disclose the unrun check. Never change a domain failure to success.

## Sources

> Checked 2026-11-19.

- [Canon TDD](https://newsletter.kentbeck.com/p/canon-tdd)
- [Software Engineering at Google, Unit Testing](https://abseil.io/resources/swe-book/html/ch12.html)
