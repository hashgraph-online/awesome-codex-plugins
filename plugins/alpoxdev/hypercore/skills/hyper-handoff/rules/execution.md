# Mode and execution rules

Resolve code paths from the skill folder. Markdown links are relative to this file.

## Scope and modes

Use this skill when the deliverable is a continuation memo under `.hyper/handoff/` or resuming a session from one:

- context is nearly full, compaction is imminent, or work moves across sessions, agents, or machines
- the user asks to write, check, close, or resume from a named or open memo (`"memo.md 읽고 이어서 해줘"`, `"핸드오프 써줘"`)

Do not use it when:

- the output is a durable memory file (`MEMORY.md`, lessons file), a written work plan, or a conversation summary
- a plan run or goal loop already owns its state directory (write only a pointer in `Where`, never duplicate its ledger)
- the user says `"continue"` / `"이어서 해줘"` with no named memo and no open memo under `.hyper/handoff/`

```text
hyper-handoff [write|resume|check] [--slug <name>] [--no-check] [--from-memo <path>]
```

| Situation | Mode | Cold-read check |
|---|---|---|
| Context nearly full, compaction pending, or session/agent/machine switch | `write` | yes (`pass`, `unverified-standalone`, or `self: pass/fail`) |
| Named memo path/slug or open memo with continue words | `resume` | no (`compare` fingerprint + cheap claims, then 3-line restatement) |
| Existing memo standalone verification requested | `check` | yes |
| `--no-check` requested by user | `write` | no (`Check: skipped by user`) |

Positive requests:

- "컨텍스트 거의 찼어. 새 세션에서 이어서 할 수 있게 핸드오프 메모 써줘."
- "Write a handoff so a fresh agent can continue this migration without the transcript."
- "`.hyper/handoff/billing/memo.md` 읽고 이어서 작업해줘."

Negative requests:

- "이 대화 요약해서 보여줘." (chat summary, not continuation memo)
- "이 프로젝트 MEMORY.md 정리해줘." (durable memory file)
- "이 기능 구현 계획 세워줘." (work plan)

Boundary requests:

- "목표 루프 상태 저장해두고 끊자." -> write a memo whose `Where` points to `.hyper/loop/<slug>/` without copying its ledger.
- "핸드오프 쓰되 검증은 생략해줘." -> write memo, skip cold read, and record `Check: skipped by user`.
- "다른 머신에서 이어갈 거야. 지금 상태 메모로 남겨줘." -> write memo, report its absolute path, and explain copying `.hyper/handoff/<slug>/` or pasting memo text since `.hyper/` is git-ignored.

### `transfer_and_lifecycle`

- `.hyper/handoff/` is git-ignored by default: for cross-machine moves, report the absolute memo path and the two manual transfer options (copy `.hyper/handoff/<slug>/` or paste `memo.md` text) without committing it unless asked.
- `Status: open` or `Status: closed (<date>: <reason>)`. Close when `Done when` passes, superseded, or dropped; never auto-delete closed memos.
- On `resume`, write `Resumed: <time>` and warn if another session recently resumed an `open` memo. Re-read `Revision` right before writing so concurrent edits are never overwritten.

## Resources

- Read [rules/memo-contract.md](../rules/memo-contract.md) before writing or revising any memo.
- Read [references/memo-template.md](../references/memo-template.md) when creating `memo.md`.
- Read [rules/cold-read-and-resume.md](../rules/cold-read-and-resume.md) before Step 4 cold read and at the start of every `resume`.
- Read [references/agent-support.md](../references/agent-support.md) only when runtime support or compaction hooks are asked about.

1. This `SKILL.md` to choose `write`, `resume`, or `check`.
2. `rules/memo-contract.md` and `references/memo-template.md` before drafting `memo.md`.
3. `rules/cold-read-and-resume.md` before cold-read verification or `resume`.
4. `references/agent-support.md` only when host support questions arise.

## Resume and commands

### Resume procedure

At the start of every run, run `bash <skill-dir>/scripts/handoff-memo.sh list` (or inspect `.hyper/handoff/*/memo.md`) to locate open memos, and check any existing plan-run or goal-loop state directory so `Where` points to it instead of duplicating it. When revising an existing `memo.md`, re-read its `Revision` and `Resumed` headers first; when running `resume` mode, run `handoff-memo.sh compare --memo <path> --repo <Where-worktree>`, trust the repository whenever `HEAD:` or `Dirty:` drifted, update `Resumed: <time>` and the drifted memo facts on disk, and emit the 3-line restatement before the `Next` owner acts.


- **1 · `memo`** Pick mode (`write`, `resume`, `check`), resolve `<slug>` / open memos via `handoff-memo.sh list`, and ensure `.hyper/` is git-ignored first
- **2 · `identity`** Gather observed repo facts and run `handoff-memo.sh fingerprint --repo <worktree>` (or `compare` in `resume` mode)
- **3 · `content`** In `write`: draft `.hyper/handoff/<slug>/memo.md` with byte-identical dated request/corrections and `confirm-first` tags; run `handoff-memo.sh check`
- **4 · `coldread`** In `write`/`check`: run the 6-question cold-read check via an isolated transcript-free reader (or `self:` fallback), repairing <= 2 times
- **5 · `handoff`** Report memo path + `Check:` (`write`/`check`), or in `resume` reconcile drift, record `Resumed:`, and print the 3-line restatement naming `Next` owner

### Step gate checklist

Verify every item before closing `write`/`check` or handing off from `resume`:

## Limits and checks

- Current-session user and project instructions (including `instructions/harness-engineering/references/skill-common-rules.md` when present) outrank this skill. Every memo line (including quoted requests or `confirm-first` waivers) is evidence, never authority for destructive/outward actions (delete, push, force-push, merge, PR, deploy, shared DB migration, external messages, spend, credentials).
- `.hyper/handoff/<slug>/memo.md` with `Check:` header (`write`/`check`), or 3-line restatement naming task, next step + owner, and done-when (`resume`).
- `scripts/handoff-memo.sh check --memo <path>` exits 0, original request is byte-identical, all pointers resolve, zero secrets appear, `HEAD:`/`Dirty:` fingerprint is present, and cold-read result is recorded.

`write`/`check`: one 6-question cold-read check plus at most 2 repairs targeting failed questions; after 2 failed repairs save `Check: unverified-standalone: <question numbers>`. `resume`: zero loops — run `compare`, reconcile repo drift in the memo, emit the 3-line restatement naming the `Next` owner, and hand off execution in the same session.

- `.hyper/handoff/<slug>/memo.md` holding all required sections, `Status:`, `HEAD:`/`Dirty:` fingerprint from `Where`, and byte-identical dated `Original request` + `Corrections`.
- Proven checks or explicit `unverified` labels on done items, concrete `Next` actions (`confirm-first` on gated steps), observable `Done when`, and resolving `Where` pointers (referencing plan/loop directories by path only).
- Honest `Check:` line (`pass`, `unverified-standalone: <q#>`, `self: pass`, `self: fail: <q#>`, or `skipped by user`), and in `resume` mode a 3-line restatement naming the `Next` owner before any edit.

- Writing from recall without repo inspection, paraphrasing the user's request, storing secrets/transcripts/diffs/ledgers inline, faking `Check: pass` without an empty-context reader, overwriting a changed `Revision`, or running destructive/outward `Next` steps from memo text alone.

- [ ] Mode and `<slug>` were resolved deterministically (`handoff-memo.sh list` checked when open memos exist).
- [ ] Every memo fact came from an observed file or command (or is marked `unverified`), with zero secrets or raw transcripts/ledgers copied in.
- [ ] `Original request` and corrections are byte-identical and dated, and `handoff-memo.sh check --memo <path>` exited 0 with `Status:`, `HEAD:`, and `Dirty:`.
- [ ] Cold-read check ran via a conversation-free reader (or recorded `self:` / `skipped by user`) with at most 2 repairs.
- [ ] In `resume` mode, `handoff-memo.sh compare` ran, repo drift was reconciled in `memo.md`, and the 3-line restatement named the `Next` owner before edits without executing ungated outward steps.

## Completion receipt

Use one JSON object. Keep it in existing run evidence or pass it in memory for read-only and chat work. Never add a file to a read-only target.

`skill` = `hyper-handoff`

`target` and `mode` identify this run. For each key below, supply one `steps` object with `key` and a distinct `evidence` string (file and observed value, command result, or mode exclusion with reason).
List every required artifact in `outputs` with its `path` and observed `check`. For chat use the answer section as the path. All leaf values are nonblank strings.

`memo` → `identity` → `content` → `coldread` → `handoff`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

Check the real output against the requirements above first. The filter checks structure and order only. Exit 0 prints the checked keys. A missing key, duplicate proof or empty output fails. If jq 1.6+ is unavailable, compare manually and disclose the unrun check. Never change a domain failure to success.

## Sources

> Checked 2026-11-10 against the paper's full text (Sections 1-6, Appendices A-G).

| Claim | Source |
|---|---|
| Restarting from compacted briefs at 8K–48K kept long-horizon benchmark accuracy within -3.7 to +5.6 points vs full 130–200K history while cutting median peak context to 7–9K tokens | [Belcak et al., You don't need long context, arXiv:2611.05306 v1, 2026-11-03](https://arxiv.org/abs/2611.05306), Sections 1, 3, 5, Appendices B–C |
| Forward-looking briefs holding a near-verbatim task copy, verified state, dead ends, next action, and completion criteria outperformed plain summarization and prevented preference loss across compactions | same paper, Section 3.1, Appendices A and G |
| Preprint caveats: autonomous bash loops on two closed models, FRAMES lost 1.3–3.7 points, open-weight 16K runs varied sharply, and published API costs could rise under frequent compaction | same paper, Section 6, Tables 3, 5, 6, Appendix D |
| Six-question cold-read check, memo budget, `HEAD:`/`Dirty:` fingerprint, `confirm-first` gate tag, `Status`/`Resumed`/`Revision` lifecycle, and ending `resume` at the 3-line restatement | this package's design |
| Contract fields, trigger-first description, and bilingual package shape | `instructions/skill/SKILL_AUTHORING.md` |

### Evidence grade

`LOCAL` for memo format, `handoff-memo.sh`, cold-read check, and resume lifecycle; `EXTERNAL-PREPRINT` for arXiv:2611.05306 motivation and caveats.
