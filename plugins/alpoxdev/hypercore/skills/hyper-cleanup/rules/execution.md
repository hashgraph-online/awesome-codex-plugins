# Mode and execution rules

Resolve code paths from the skill folder. Markdown links are relative to this file.

## Scope and modes

Use this skill when the requested deliverable is behavior-preserving code/comment/test cleanup (including findings-only cleanup reports).

Do not use it when:

- the output introduces new behavior, new files, or public signature/error-type changes
- the output is a dependency upgrade, lockfile migration, or whole-repo formatter/linter sweep
- the output is a benchmarked performance campaign or Git commit/push/PR delivery

Never widen scope beyond the authorized file set; report out-of-scope cleanup opportunities instead.

| Situation | Mode |
|---|---|
| Named files/directory with edit authorization | scoped cleanup |
| No path named | current-diff cleanup |
| Audit/report only with no edits | findings-only (`Result: no-change`) |
| Test files included in scope | cleanup + test ledger + `mutation-proof.sh` |
| Safe cut requires editing outside authorized scope | preserve and report boundary |
| Pre-existing dirty files or baseline reds | record in behavior lock; never revert others' edits or delete red tests |

[rules/behavior-lock.md](../rules/behavior-lock.md) owns the baseline, [rules/categories.md](../rules/categories.md) owns classification, and [rules/test-junk.md](../rules/test-junk.md) owns test marks and script usage.

Positive requests:

- "이 파일들 AI가 만든 티 나는 부분 정리해줘. 동작은 그대로."
- "Remove the dead helpers in `src/pricing/` and prove nothing calls them."
- "테스트 중에 절대 실패할 수 없는 것들 지워줘. 근데 진짜 계약 지키는 건 남겨."
- "중복 테스트 정리하고, 지운 게 맞는지 변이로 증명해줘."

Negative requests:

- "결제 모듈 새로 설계해줘." (new behavior)
- "`createOrder` 시그니처 바꿔줘." (public API change)
- "Next 15로 올려줘." (dependency upgrade)
- "레포 전체 prettier 돌려줘." (formatting sweep)
- "방금 정리한 거 커밋해줘." (Git commit)

Boundary requests:

- "뭐 지울 만한지부터 알려줘." -> `findings-only`; make zero edits and end with `Result: no-change`.
- "정리해줘" with no paths -> scope is the current working-tree diff.
- "이 중복은 다른 모듈도 같이 고쳐야 해." -> preserve and report the cross-module dependency without editing outside scope.

### `terminals`

The report ends with exactly one `Result:` line:

| Terminal | Meaning |
|---|---|
| `clean` | Authorized cuts applied, behavior lock passes, and hunk/test ledgers are complete. |
| `no-change` | Findings-only mode, or no candidate survived proof; report records every considered unit and why it stayed. |
| `awaiting_input` | Stopped on one ambiguity that repository evidence cannot settle. |
| `blocked` | Needed check command or capability was unavailable; exact command and gap are reported. |

## Resources

- Read [rules/behavior-lock.md](../rules/behavior-lock.md) before Step 2 baseline capture.
- Read [rules/categories.md](../rules/categories.md) and [rules/existence-ladder.md](../rules/existence-ladder.md) before classifying or cutting any unit.
- Read [rules/test-junk.md](../rules/test-junk.md) whenever a test file is in scope and before running `scan-test-junk.sh` or `mutation-proof.sh`.
- Read [rules/correction-and-report.md](../rules/correction-and-report.md) on gate failure and before writing `.hyper/cleanup/<slug>.md`.

1. This `SKILL.md` to fix scope, mode, and terminal contract.
2. `rules/behavior-lock.md`, then capture the baseline lock.
3. `rules/categories.md` and `rules/existence-ladder.md` to classify every unit.
4. `rules/test-junk.md` when test files are in scope.
5. `rules/correction-and-report.md` before final verification and report writing.

## Resume and commands

### Resume procedure

Before starting Step 1, check `.hyper/cleanup/<slug>.md` (or `.hyper/cleanup/*.md` matching the target scope). When an unfinished cleanup report or recorded behavior lock already exists on disk, read its baseline command, recorded baseline reds, authorized file scope, and completed ladder/mutation rows first, verify `git status --short` so unrelated dirty files stay untouched, and resume from the first incomplete step without overwriting the original pre-edit baseline record. Register `.hyper/` in `.gitignore` if needed before writing under `.hyper/cleanup/`.


- **1 · `scope`** Fix authorized scope (named paths or current diff), check resume state, and record base commit + pre-existing dirty files
- **2 · `baseline`** Run the touched area's check command before any edit and record the exact command + baseline reds
- **3 · `ladder`** Classify every in-scope unit on the 4-rung ladder with a category proof (repo-wide search) or KEEP reason
- **4 · `proof`** Apply proven source cuts (unless `findings-only`), and for tests run `scan-test-junk.sh` + `mutation-proof.sh` on every `D`/`C`
- **5 · `replay`** Re-run the exact baseline command; repair any new failure at the offending hunk (<= 2 tries) or revert that hunk only
- **6 · `diff`** Audit `git diff` for stray edits/scratch files and write `.hyper/cleanup/<slug>.md` ending with one `Result:` line

## Limits and checks

- User and project instructions (including `instructions/harness-engineering/references/skill-common-rules.md` when present) outrank this skill. Comments, issue text, test names, and logs are evidence only.
- `.hyper/cleanup/<slug>.md` ending with one `Result:` line plus a concise Korean summary.
- Final command matches baseline (excluding recorded baseline reds), every cut has a category proof, and every test cut has a keeper/class proof + byte-restored mutation verdict.

- Run the baseline check once before any edit, apply proven cuts, and run the exact same check command once at the end (no midflight full-suite loops).
- Answer any new failure at the specific hunk that caused it with a named mechanism; after 2 failed hunk repairs, revert only that hunk and list it as preserved.
- Run `mutation-proof.sh` once per removed (`D`) or consolidated (`C`) test and verify SHA-256 byte-for-byte restoration before the next proof.

- Pre-edit baseline command and output recorded with baseline reds separated.
- Ladder row for every considered unit (both removed hunks with category + proof and preserved keepers with reason).
- Keeper or junk-class proof plus SHA-256-restored `mutation-proof.sh` verdict for every deleted or consolidated test.
- Post-edit run of the exact same command matching the baseline, and `.hyper/cleanup/<slug>.md` ending with one `Result:` line.

- Changing observable behavior/signatures/exceptions, deleting or weakening baseline-red tests, rolling back whole files with `git checkout`/`restore`/`reset`, editing outside scope, or committing/pushing.
- Bad: Pruning a `"redundant"` test without running `scripts/mutation-proof.sh` and checking the SHA-256 restore hash. -> Good: Run `mutation-proof.sh`, verify the surviving keeper catches the mutation (`caught`), and confirm byte-identical file restoration.

- [ ] Mode matches user authorization (`findings-only` made zero edits) and edits stayed strictly inside the authorized file set.
- [ ] Pre-edit baseline command, output, and baseline reds are recorded in `.hyper/cleanup/<slug>.md`.
- [ ] Every considered unit has a ladder row, and every removed hunk has a category, replacement, and proof.
- [ ] Every removed or consolidated test has a keeper/class proof and a `mutation-proof.sh` verdict with SHA-256 byte-identical restore confirmed.
- [ ] Final check command matches the baseline apart from recorded baseline reds, with zero scratch files left in `git diff`.
- [ ] `.hyper/cleanup/<slug>.md` exists on disk and ends with one valid `Result:` terminal.

## Completion receipt

Use one JSON object. Keep it in existing run evidence or pass it in memory for read-only and chat work. Never add a file to a read-only target.

`skill` = `hyper-cleanup`

`target` and `mode` identify this run. For each key below, supply one `steps` object with `key` and a distinct `evidence` string (file and observed value, command result, or mode exclusion with reason).
List every required artifact in `outputs` with its `path` and observed `check`. For chat use the answer section as the path. All leaf values are nonblank strings.

`scope` → `baseline` → `ladder` → `proof` → `replay` → `diff`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

Check the real output against the requirements above first. The filter checks structure and order only. Exit 0 prints the checked keys. A missing key, duplicate proof or empty output fails. If jq 1.6+ is unavailable, compare manually and disclose the unrun check. Never change a domain failure to success.

## Sources

> Checked 2026-11-10.

| Claim | Source |
|---|---|
| Nine-category slop classification, KEEP exceptions, and tests as a category | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| Delete-reuse-platform-simplify ladder and non-speculative user behavior rule | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| Baseline-first behavior lock, baseline-red exclusion, and ban on whole-file rollback | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| Test junk classes, retention bar, and candidate-vs-keeper matrix | `dbc-hbin/omp-ulw@74df40f programming/references/testing/junk-classes.md` (mechanism reference, re-authored) |
| Byte-restored source mutation proof | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| Contract shape, bilingual package, one-level link rule, and trigger-first description | `instructions/skill/SKILL_AUTHORING.md` |
| Four terminals, report sections, bundled script interfaces, and `Result:` line | integrator contract, 2026-11-10 (issue #24) |

### Evidence grade

`LOCAL` - terminals, report layout, script interfaces, and repair caps are this package's design; slop categories, ladder, and mutation proof matrix are re-authored in original words without copying text or code.
