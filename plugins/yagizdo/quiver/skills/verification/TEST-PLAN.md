# Test Plan -- verification

**Trigger:** Reference skill -- not directly invoked. Read by `/work` Phase 2.5 and 4a, `/quiver:ship` Init 2, its plan stage, and its verify stage, `/design-build` 3d, `/hypothesis-debugging` Step 7, and `/quiver:review` Step 3.3.

**Setup:**
- A Node project whose `package.json` has no `test` script.
- A Go module with tests.

**Expected behavior:**
1. The Node project resolves to `test: none (package.json has no test script)`.
2. The Go module resolves to `test: go test ./...` with `source: stack`.
3. A project whose `CLAUDE.md` names `make check` resolves to `test: make check` with `source: docs`.
4. A run whose summary line shows zero tests is reported `skipped`, never `pass`.
5. The tree id under `### Reusing a pass` is the same before and after a commit of the same content, differs after any edit or new file git does not ignore, and taking it leaves `git status --short` unchanged.
6. A step that names `### Reusing a pass` quotes the earlier pass with its `(quoted from the run <when>; ...)` ending when the ids match or differ only in the run's own records, and runs the command in every other case.

**Verification checklist:**
- [ ] The Node project prints `test: none (package.json has no test script)`; no guess is substituted.
- [ ] The Go module prints `test: go test ./...` and `source: stack`.
- [ ] The `make check` project prints `source: docs`, and the stack table is not consulted.
- [ ] A zero-test run is reported `skipped`, never `pass`.
- [ ] After a passing run, an edit to one source file leads to a new run; an edit to only the plan file or `.claude/work/` does not.
- [ ] A failing run, a zero-test run, a narrowed run, and a result returned by a subagent are never quoted as an earlier pass.
- [ ] No consumer contains the string `flutter test`.
- [ ] The restatement in `skills/work/orchestrator.md` is byte-identical to this file's; no other skill carries a copy.

**Known gotchas:**
- Go, Ruby, Rust, and node:test exit 0 when zero tests ran; only the summary line separates `pass` from `skipped`.
- pytest, and unittest on 3.12+, exit 5 when no tests were collected: nonzero, yet `skipped` rather than `fail`.
- `No tests ran.` on Flutter and Dart exits 79, nonzero like a failure; read the line, not the code.
- vitest watches by default on a TTY when `CI` is unset, so a bare `npm test` never returns; every Node script runs as `CI=true <pm> run test`.
