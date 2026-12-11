### Phase 3: Incremental Implementation *(Team Lead)*

Report progress function-by-function with one-line status updates (e.g.,
"implemented `func_name`"); never paste implementations or summarize across
functions.

Before writing any entry point, re-read **Technical Standards & Safety
Patterns** in `references/patterns.md` — those invariants apply to every
function; Phase 4 will fail the run on any violation.

1. Implement using only names extracted during Phase 2 bootstrap — never
   names from `references/patterns.md`.
2. Write a `.test` file (see `references/environment.md` for
   conventions). **Test files are user-facing documentation**, not a log
   of how the skill thinks about the work. Write `.test` comments that
   describe the behavior being asserted to a future maintainer who has
   never read this skill. Do not use any vocabulary from the forbidden
   terms list in `references/cto-checklist.md` → Testing Integrity. If a
   comment is a paraphrase of an acceptance criterion, rewrite it as a
   behavior description ("Validation rejects uppercase prefix" — not
   "Criterion 5: uppercase prefix").
3. Build, package, and install. **If Rust:** use `cargo vsql install`
   (see `references/rust-workflow.md → Phase 3: Build & Test Commands`).
   When reinstalling via shell, run `UNINSTALL` and `INSTALL` as
   **separate** `mysql -e` invocations.
   **After first install,** run the behavioral probes deferred from
   Phase 1 (aggregates, upgrade path — see `references/capabilities.md`)
   and record results in `.claude/tracking/limitations.md`. Use the same
   entry format established in Phase 2 step 3: constraint, workaround,
   `search_terms.technical`, and `search_terms.user_facing`. **Reconcile
   speculative limitations:** any entry written in Phase 1 as "deferred
   to Phase 3" must now be confirmed (kept), downgraded (kept with
   weaker phrasing), or deleted. Only confirmed limitations may remain
   in the file at the end of Phase 3.
4. Generate result files from actual output — never write by hand.
   **If Rust:** `cargo vsql test --record` / `cargo vsql test`.
   **If C++** (must run from `{build_dir}/mysql-test/` — any other directory
   fails with a Perl module path error):
   ```bash
   # Record:  perl mysql-test-run.pl --suite=/absolute/path/to/extension/mysql-test --record
   # Run:     perl mysql-test-run.pl --suite=/absolute/path/to/extension/mysql-test
   ```
5. **CRITICAL:** Show test runner output after every run. NEVER claim
   a test passes without evidence. Output rules:
   - If output is ≤100 lines, paste in full.
   - If output exceeds 100 lines, save the full output to
     `.claude/tracking/test_output_<n>.txt` and paste only: the
     summary line (pass/fail counts) plus every FAILED test's block.
   Never summarize passing tests in prose — show the summary line.
   If ANY test fails, halt — debug, fix, re-run, show new output.
6. **Code Simplification.** After all functions pass, launch three agents
   **in parallel** — send all three `Agent` tool calls in a **single
   assistant message** with `subagent_type=general-purpose`. Embed the
   `src/` file contents directly in each subagent's prompt — do not print
   them to the conversation. Do not continue until all three results have
   returned.

   **Scope for all three agents:** Review only the new extension's source
   files (`src/`). Do not search or reference other extensions. For each
   finding, cite file:line and state the specific fix to apply — vague
   findings ("this could be cleaner") are not actionable and must be
   rejected.

   **Agent 1 — Reuse & AI-Slop:** Flag (1) internal duplication — near-
   identical functions, repeated logic blocks, or copy-paste with slight
   variation that should be unified; (2) hand-rolled reimplementations of
   things the VEF SDK or C++ stdlib already provides — manual string
   manipulation, bespoke parsing where standard utilities exist; (3) AI-
   slop patterns — unnecessary defensiveness for conditions the VEF
   contract makes impossible, over-abstraction for a single caller,
   redundant comments that restate the code, empty catch blocks,
   indirection layers that serve no purpose; (4) unnecessary C++ casts —
   `static_cast` on a value already of the correct type, casting to the
   same type twice, or `reinterpret_cast` where the typed API already
   returns the right type.

   **Agent 2 — Quality:** Flag redundant state, parameter sprawl, copy-
   paste variation across functions, leaky abstractions, stringly-typed
   code, and any interface that requires callers to know internals.

   **Agent 3 — Efficiency:** Flag unnecessary work on every call, hot-
   path allocations that could be avoided, TOCTOU anti-patterns, memory
   issues (bounds, leaks, use-after-free), and overly broad reads where
   a narrower access pattern exists.

   Wait for all three. If any agent fails or times out, re-run it alone
   before proceeding — Phase 3 is not complete until all three results
   are posted. Save each agent's findings and your disposition (applied /
   rejected with reason) to `.claude/tracking/simplification.md` — do
   not paste verbatim agent output into the conversation. Report a
   one-line summary per agent: "N findings, M applied." Apply every
   valid fix. Re-run the full test suite and show output before handing
   off.

**Gate:** All three simplification agents have returned results, all
tests pass with output shown. Hand off to CTO (Phase 4).
