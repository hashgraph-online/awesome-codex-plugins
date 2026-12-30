---
name: rust-convert-guard
description: Use when locking tests before a Rust migration, when tests fail against a Rust port, or before claiming a Rust conversion passes CI.
---

# Anti-Test-Weakening & Oracle Integrity Guard

**IRON LAW:**
```
NEVER WEAKEN AN ASSERTION, DELETE OR SKIP A TEST, OR EDIT A GOLDEN FIXTURE TO MAKE A PORT PASS.
```

**Violating the letter of this rule violates its spirit.** When an agent edits both ported code and tests under pressure, subtle assertion downgrades (`assert_eq!(rust_bytes, python_bytes)` -> `assert!(res.is_ok())`) produce a green CI pipeline that catastrophically diverges on real traffic.

## Mandatory Commands

1. **Before writing any Rust code (Pre-Port Lock):**
   ```bash
   npx rust-convert guard lock .
   ```
   Snapshots SHA-256 hashes of golden fixtures (`.jsonl`, `.golden`, `.snap`) plus test counts, strict equality assertions, weak assertions, and skipped tests across all test files.

2. **Before claiming any milestone or port complete (and in CI against the base branch):**
   ```bash
   npx rust-convert guard verify .
   # In CI or PR verification, anchor against the base branch so re-locking cannot hide edits:
   npx rust-convert guard verify . --against origin/main
   ```
   Must exit `0` (`PASS`) with zero violations. Any `GUARD-ASSERTION-WEAKENED`, `GUARD-ASSERTION-LAUNDERED`, `GUARD-TAUTOLOGY`, `GUARD-TEST-MODIFIED`, `GUARD-TEST-DELETED`, `GUARD-TEST-SKIPPED`, `GUARD-TEST-FOCUSED`, `GUARD-FIXTURE-TAMPER`, `GUARD-STUB-LEFT`, or `GUARD-UNSAFE-UNDOCUMENTED` violation is a hard stop.

## Handling Genuine Contract Changes vs. Deadlines

- **If a test fails because the Rust port differs** (e.g., `serde_json` raw UTF-8 vs Python `\ud83d\udd25`, or `f64::round` vs `f64::round_ties_even`): **fix the Rust port**, never the test.
- **If a deadline expires before the Rust fix is verified:** Do **NOT** weaken or `#[ignore]` the failing tests to fake a green build. Keep the Rust port behind its runtime kill switch so production/demo runs on the verified host baseline until parity is 100%.
- **If the user explicitly decides to change legacy behavior** (e.g., adopting raw UTF-8 JSON intentionally):
  1. Wait for the user's explicit written confirmation (never infer permission from "make CI green").
  2. Record the rule via `npx rust-convert memory add . --rule "..."`.
  3. Update the test/fixture in its own dedicated commit and re-run `npx rust-convert guard lock .`.

## Rationalizations to Reject

| Excuse | Reality |
| --- | --- |
| "We have 15 minutes before the demo; just make CI green" | Shipping a broken port behind a fake green build causes production incidents. Use the kill switch and run the verified host baseline instead. |
| "The JSON parses identically, so checking `.is_ok()` or parsed equality is enough" | Byte-level differences (ASCII escapes, key order, float format) break prompt caches, HMAC signatures, and downstream parsers. Fix the serializer or obtain an explicit ADR. |
| "I'll just `#[ignore]` these 2 rounding edge cases with a TODO" | Skipped tests silently rot and ship wrong numbers (`round(2.5)` -> `3` vs `2`). Fix with `f64::round_ties_even()`. |
| "Almost all tests already pass; these remaining ones are tiny edge cases" | Passing most existing integration tests still hides major divergence on real workloads and serialization edge cases. |
| "I didn't delete the test, I just relaxed or wrapped the assertion" | Replacing `assert_eq!` with `assert!(x.is_ok())`, `assert_eq!(x.is_ok(), true)`, or a tautology destroys the oracle. `guard verify` blocks all of them. |
| "I'll just re-run `guard lock` so the lockfile matches my edited tests" | Re-locking after editing tests defeats the integrity baseline. CI checks `--against origin/main` and flags the bypass. |

## Red Flags - STOP and Revert Test Edits Immediately

- Editing or commenting out assertions in a locked test file while fixing a Rust failure
- Replacing `assert_eq!` / `deepStrictEqual` with `.is_ok()`, `assert_eq!(x.is_ok(), true)`, tautologies (`assert_eq!(2, 2)`), or `toBeTruthy()`
- Adding `#[ignore]`, `#[cfg(any())]`, `@pytest.mark.xfail`, `@pytest.mark.skipif`, `xit`, or `.only`
- Re-running `npx rust-convert guard lock .` after editing tests without explicit user approval
- Modifying `.jsonl` / `.golden` / `.snap` files without an explicit user ADR
- Passing `--allow-fixture-update` or `--allow-test-edits` on your own initiative

Before final cutover, dispatch the read-only `test-integrity-reviewer` agent on `git diff`.
