# nicodeen Evaluation Fixtures

This directory documents the benchmark surface used by `eval-suite`.

Keep internal evaluation reports and quality follow-ups under `docs/development/`
(ignored by Git and excluded from plugin packages). Historical citations point to
frozen repository snapshots.

## Current Valid Tracks

- `examples/saas/01-authentication`: Python-style SaaS OAuth foundation.
- `examples/typescript-app/01-auth`: TypeScript OAuth plus preferences.

Both tracks retain the supported physical layout: source spec, `codex-plan.md`,
`reviews/codex.md`, section index, and bounded section files. These filenames
also work in Claude Code. They preserve compatibility coverage; new plans can use
the [compact format](../../skills/plan/references/plan-format.md) at any
depth, with evidence and review embedded in the canonical artifact.

## Deep Review Track

- `examples/deep-review/zero-downtime-migration`: input scenario for deep-mode
  planning and review comparisons. It is intentionally not a completed eval row; use it
  to generate new deep artifacts, then score the result with the same strict
  gates.

## Scoring

Run:

```bash
python3 scripts/zagrosi_skills.py eval-suite --examples-dir examples --check-snapshots --output examples/evals/latest.json
```

The report scores plan depth, section readiness, traceability, evidence
quality, and implementation readiness. When `suite.json` exists, it is the
benchmark contract: row names, row order, planning directories, depth, and the
golden snapshot directory come from that file. If a suite file is absent,
`eval-suite` discovers valid `codex-plan.md`, `claude-plan.md`, and compact
`sections/index.md` fixtures outside `invalid/` paths. Omitted row depths use
compact metadata or the command's default.

Golden snapshots live in `examples/evals/golden/`. They record the expected
score component shape for the current valid tracks and are checked by the
test suite so scoring changes are deliberate. Use `--check-snapshots` for
normal verification. Use `--update-snapshots` only after intentionally changing
scoring behavior and reviewing the new golden payloads.

## Session-Break Protocol

[`session-break-protocol.md`](session-break-protocol.md) tests whether durable
state is nicodeen's core value. It forces a session break after section 2 of a
five-section task and compares nicodeen `lean`, a plain agent keeping
`.planning/NOTES.md`, and a plain agent. It reuses the existing coding oracles.
`tools/session_break_trials.py` runs it, including the withheld-decision probe;
every run needs model usage and the user's approval. In the
[first Codex run](https://github.com/zagrosi-code/nicodeen/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/session-break-results-2026-10-20.md), free-form notes kept a
pre-break decision as well as `lean` did, at a sixth of its tokens. A
[second run](https://github.com/zagrosi-code/nicodeen/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/session-break-results-2026-10-21.md) added state-first `lean` as a
fourth arm: it cost 0.57× today's `lean` but missed all four of its rollout
criteria. A [partial Claude Code run](https://github.com/zagrosi-code/nicodeen/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/session-break-results-2026-10-21-claude.md)
stopped after two of four repetitions, without blind review. Its `plain` agents
kept notes on their own, so the probe could not separate them from `notes`.

## Follow-up and Design Trials

[`followup-trials.md`](followup-trials.md) compares two versions of one change by the follow-up that fresh editors
make to them. `tools/followup_trials.py` runs it. [`six-briefs.md`](six-briefs.md) has one designer build pages for six
unlike clients, and `tools/six_briefs.py` names the pairs that look alike.

## Trigger Evals

[`evals/`](../../evals) holds `claude plugin eval` cases that check whether skill
descriptions start the right workflow. A new multi-file service should start the
`nicodeen` router, a pasted stack trace should start `debug`, and a
typo fix should start no nicodeen skill. Run them from the repository root:

```bash
claude plugin eval . --tag triggers --ablation none --runs 5 --threshold 0.8 --no-publish
```

The runner takes every `prompt.md` or `case.yaml` under a folder named `evals` as
a case. The coding trial prompts in `examples/evals/` have no graders and fail to
load, so `--tag triggers` skips them. `--ablation none` skips the
baseline arm without the plugin, which cannot start a nicodeen skill and would only
double the cost. Each run is a Claude Code session billed to your account. Results go to `evals/results/`, which Git ignores. When a
description changes, add a pair: one request the skill should take and one that
should start no nicodeen skill.

## Comparison Protocol

When comparing nicodeen against another planning system, use the same input brief,
same codebase snapshot, same allowed tools, and same depth target. Store raw
outputs under a date-stamped directory and score them with the same gates where
possible.

For real-world trials, record the pass with:

```bash
python3 scripts/zagrosi_skills.py e2e-trial-record --planning-dir path/to/plan --name repo-feature-pass
```
