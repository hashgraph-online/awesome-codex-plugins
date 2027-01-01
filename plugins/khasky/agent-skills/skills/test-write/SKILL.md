---
name: test-write
description: "Designs and writes tests that catch real regressions: unit, integration or E2E placement, fixtures, behavior-first assertions, characterization and property tests. Use when asked to write tests, add coverage or a regression test."
license: MIT
metadata:
  author: Khasky
  tags: "testing, quality, regression, fixtures"
  documentation: "https://github.com/khasky/agent-skills/tree/main/skills/test-write"
---

# Test Writing

Write tests that fail when the behavior breaks and stay green through refactors. The deliverable is not coverage — it is a tripwire: for every realistic way the code under test could regress, at least one test goes red. A test that cannot fail against broken code is documentation wearing a test's costume.

## When to Activate

- "Write tests for X", "add coverage", "this module has no tests".
- A bug fix needs its regression test (bug-fix hands off here).
- A review or audit finding says "needs a test" (code-review, security-audit, dependency-audit).
- Legacy code needs a safety net before a refactor (characterization tests).

Do not activate to review test quality in a diff (code-review Phase 4 owns that) or to find the root cause of a failure (bug-fix).

## Work Process

1. Discover the incumbent setup first — runner, assertion style, fixture/factory conventions, file placement, naming pattern. New tests match the repo's existing shape; never introduce a second test framework or a parallel convention. No runner at all → propose the ecosystem default and wait for approval (it is a new dependency).
2. Read the code under test end to end — public seams, inputs, outputs, side effects, error paths. The seam you test through must be one a caller actually uses; needing to export a private function to test it is a design signal to report, not to work around.
3. Choose placement by the lowest level that can catch the defect — pure logic gets unit tests; wiring, queries, and contracts get integration tests; only critical user flows get E2E. A bug that a unit test can catch, caught only by an E2E suite, costs 100× per run forever.
4. Agree the seams before writing a line of test code — write down which seams the tests will run against (the public entry points, the boundaries you will observe through) and put that list to the user. Nothing gets tested at an unconfirmed seam. You cannot test everything, and agreeing the seams up front is what puts the effort on the critical paths and the complex logic instead of spreading it evenly over every edge case; it also surfaces the disagreement while it is still cheap, rather than after twenty tests exist at the wrong level. Where the shape of the interface is itself the question (how deep the module is, where the seam belongs), the vocabulary is in `architecture-audit/references/design-vocabulary.md`; without that skill installed, agreeing the seam list still binds and only the shared words are missing.
5. Design the case list before writing code — happy path, boundaries (empty, one, many, max), error paths (invalid input, dependency failure, timeout), and the bug class this code invites (off-by-one in pagination, timezone in date math, race in check-then-act). A guard, catch, fallback or normalization exists because some input once needed it: find that input and make it a case. Reading the code finds the cases, never their answers: each expected value comes from the contract (docs, types, what the caller needs), because a value copied from what the code returns today turns its bug into the test's expectation. For each state or enum value, check it against each consumer with two lists: the values the definition declares, and the branches that actually handle them, with line numbers; a value in the first list and not the second is an untested (often unhandled) case. Write the list down; each case becomes one test with one behavioral focus.
6. Write behavior-first — assert observable outcomes through the public seam (return value, state change, emitted event, recorded call), never internals (private fields, call order of helpers). Test name states scenario and expectation ("rejects expired token with 401", not "test token 2").
7. Prove every test can fail — run the new test against intentionally broken code (revert the fix, flip the branch, break the constant) and watch it go red, then restore and watch it go green. A regression test is proven both ways: fails without the fix, passes with it. A test that has never failed has proven nothing. Allow three attempts at a test that will not go red on broken code, or will not go green on code you have shown to be right. Then stop and report the test, what was tried and what it shows: usually the wrong seam, a hidden dependency or a real bug in the code. Loosening the assertion until it passes is not an attempt.
8. Run the suite and report — full relevant scope, exit code read, flaky behavior reported (a test passing only on re-run is a defect, not a pass — quarantine and report, never silently retry to green). Report the new tests as passed, failed, errored and skipped, separately: a setup error, a missing fixture, or a skip for a missing dependency is not a pass, and a new test that was skipped proves nothing.

## Rules by area

- Fixtures and factories — each test owns its data: factories with per-test overrides, no shared mutable seed corpus, no test depending on another test's leftovers. Integration tests get per-test isolation (transaction rollback, per-test schema, or unique keys).
- Determinism — freeze time and run under `TZ=UTC`; seed or inject randomness; never `sleep` — wait on a condition with a deadline. A test that depends on wall clock, network weather, or execution order is flaky by construction.
- Mocking — mock only what the process doesn't own (external HTTP, third-party SDKs, payment providers); real code for everything inside the boundary. When mocking, assert the request made to the mock (payload, headers, idempotency key), not only the canned response's effect.
- Characterization tests (legacy) — before refactoring untested code, pin its current observable behavior with tests that assert what it *does* (including the weird parts), not what it should do; they are the safety net that makes the refactor verifiable, and they get revisited once behavior is intentionally changed.
- Property and fuzz tests — anything parsing untrusted bytes (file formats, protocol frames, user markup) gets property-based or fuzz coverage with the failing corpus committed as regression seeds; example-based tests alone systematically miss the inputs attackers try. A standing hostile-input fixture set (`../../etc/passwd`, `' OR 1=1--`, `<img onerror=…>`, 10MB strings, RTL/zero-width Unicode) runs against every input-handling seam. Any serialize/parse or encode/decode pair gets a round-trip property: `decode(encode(x)) == x` over generated inputs, empty, maximal and non-ASCII values included — it catches the field one side forgot without a single hand-written example. Harness rules (determinism, size validation, resetting global state), per-ecosystem fuzzers (libFuzzer/AFL++/cargo-fuzz/Atheris/Go), sanitizer builds (ASan/UBSan), coverage-as-signal, and `wycheproof` crypto vectors are in [references/fuzzing.md](references/fuzzing.md). Read it when the seam under test parses untrusted bytes, and not for ordinary unit work.
- The red → green loop — one seam, one test, one minimal implementation per cycle, in vertical slices: write the failing test, watch it fail, write only enough code to pass it, repeat. Writing every test first and then all the implementation tests *imagined* behavior — the tests pin the shape you guessed at rather than the behavior that turned out to matter, and they go insensitive to the changes that count. The exception is acceptance tests for autonomous work (next bullet). Refactoring is not a third step of this loop: reshaping the code belongs to the review stage (`code-review`, or `code-cleanup` for a repo-wide pass), where the tests written here are what makes it safe.
- Acceptance tests first, for work an agent will finish on its own — write three to seven tests before any implementation, each checking the result the way a user would see it (through the UI, the CLI or the public API), one per outcome the request promises. Show them to the user and wait for the review: they are far shorter to read than the finished change. Then they are locked: the implementing run does not edit, skip or delete them, and the user is offered a deny rule on their path, since a run that may change the test can always finish. A locked test that looks wrong is reported with the reason. Unit tests still follow the red → green loop inside that frame.
- Differential tests — for a rewrite, a port, a migration or a refactor that must keep behavior, send the same inputs to the old and the new code and compare the outputs. Take inputs from fixtures, generated values and, where the user allows it, recorded real calls with personal data removed. Compare results, errors and side effects, and normalize only what is expected to vary (timestamps, generated ids, ordering the contract leaves open). List each intended difference by name, so any other difference fails. Keep the old code callable until the comparison is clean, and report the number of inputs compared.
- Coverage — a weak signal, never the goal: use it to find untested *branches* you meant to test, not to chase a number. 100% coverage with mirror assertions is 0% protection.
- Mutation testing — the suite-level version of step 7 — step 7 proves one test can fail; mutation testing asks whether the *suite* notices when the code changes. A tool rewrites the production code (flip a comparison, swap a boundary, drop a statement, return a constant) and reports which mutants no survivors killed. A surviving mutant is a hole with a name: a line the suite executes but does not check. Run it scoped — one module, the one carrying money, auth, or a parser — never the whole repo on a first pass; a full-repo mutation run is minutes-to-hours of CPU for a report nobody reads. Tools per ecosystem: Stryker (JS/TS, .NET, Scala), `mutmut`/`cosmic-ray` (Python), PIT (JVM), `cargo-mutants` (Rust), `go-mutesting` (Go). Act on survivors, not on the score — a mutation percentage chased for its own sake buys the same padding as a coverage number. Equivalent mutants (a change that cannot alter observable behavior) are noise: mark them and move on.
- Other languages — everything above is runner-independent; only the mechanism names change (fake timers vs `freezegun` vs injected clocks; `t.Parallel()` isolation vs transaction rollback). Discover the idiom from the repo's existing tests, not from another ecosystem's habits.

## Output

```text
Tests written — <module / behavior> — <N> tests

Cases covered:
- <scenario> → <expectation>   [unit|integration|e2e]
...

Proven to fail: <which mutation/revert made each go red>
Run: <command> → <N passed, 0 failed, 0 errored, 0 skipped, exit 0>  (new tests counted apart from the existing suite)
Not covered (and why): <cases deferred, with reason — not silence>
```

## Common rationalizations

| Excuse | Reality |
| --- | --- |
| "It passes, so it works" | A test that has not been seen to fail may be checking nothing. Break the code and look. |
| "The code returns this, so I'll assert this" | That pins today's bug as the requirement. Take the expected value from the contract. |
| "It only fails sometimes, a retry will do" | The retry hides a race that users will meet. Report it and find the cause. |
| "The assertion is too strict, I'll relax it" | Relax it only when the contract allows the other value. Otherwise the code is wrong. |
| "It's hard to test, I'll mock the rest" | With everything around it mocked, the mocks are what is tested. Move to a seam where the real parts run. |
| "Too simple to need a test" | Then the test takes a minute, or the behavior is not worth listing. Say which. |

## Anti-patterns

| Anti-pattern | Instead |
|---|---|
| Mirror assertion — expected value computed the same way as the code | Hardcode the known-correct value from the spec or a hand calculation |
| Change-detector test — snapshot of internals that fires on any redesign | Assert the observable contract; snapshot only true output surfaces |
| Assertion roulette — many bare asserts, unclear which failed | One behavioral focus per test; messages on non-obvious asserts |
| Testing the mock — asserting the stub returned what it was told to | Assert the system's behavior around the mock, and the request into it |
| Shape-only assertion — checks a value is there, not what it is | Assert the value itself |
| First-match-only check — finds one correct item among many and stops | Assert the whole collection: count, order, and that no wrong item is present |
| One-sided negative test — on rejection, asserts one consequence is absent | Assert every consequence is absent: no write, no event, no side effect, state unchanged |
| A mutation or boundary input the validator rejects first | Use an input that passes validation, so the test exercises the logic and not the validator (test the validator separately) |
| New framework beside the incumbent runner | The repo's runner, even if another is nicer |
| Coverage-driven padding — trivial getters tested, error paths bare | Case list from behavior and risk, boundaries and failures first |
| An acceptance test edited by the run it judges | Leave it as reviewed, report why it looks wrong, let the user decide |
| A test written after the fix and never seen red | Revert the fix, watch red, restore, watch green — both ways, every time |
