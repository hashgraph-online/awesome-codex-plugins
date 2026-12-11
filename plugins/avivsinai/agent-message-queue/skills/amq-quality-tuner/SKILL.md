---
name: amq-quality-tuner
version: 0.254.0 # x-release-please-version
description: "Propose one coder-template edit from reviewed model-quality misses when the AMQ tuner gate is due. Use only when a host explicitly invokes this opt-in workflow."
metadata:
  short-description: Evidence-backed coder-template tuning
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ quality tuner

Turn one well-evidenced miss pattern into one owner decision. This skill is opt-in and runs a model only when the host calls it. Default model: Sonnet; the host may override it. Do not install a timer, run on every board read, start a background process, or add a second metrics collector. The gate and model report are deterministic.

## 1. Check the gate

Run:

```sh
scratch=$(mktemp -d)
printf '%s\n' "$scratch"
amq-board models --gate tuner --json > "$scratch/tuner-gate.json"
```

- Exit `0`: continue.
- Exit `3`: the tuner is not due. Stop without reading examples, proposing an edit, or sending a message. The gate requires at least 30 tagged findings of one miss type for one model and no quality change or proposal in flight.
- Exit `2` with `unexpected arguments: models`: the installed `amq-board` predates `models --gate`. Stop.
- Any other exit: report the command error and stop.

## 2. Read the report and three examples

Run:

```sh
amq-board models --json > "$scratch/models.json"
```

Keep `tuner-gate.json`, `models.json`, `proposal.md`, `decision.json`, and `change.json` in this scratch directory, not the current folder. Read `model`, `miss`, and `count` from `tuner-gate.json`; the gate already skipped held keys and chose among qualifying rows. Use that exact model and miss to find their tagged entries and three examples in the schema `1` report. Because the gate count is summed across teams, collect the three examples across all rows for that model and miss, newest first, not from one row. Do not select another model or miss from the JSON. Confirm that the gate count is at least 30 and that the selected entries have three examples. If those facts are absent, the report is incomplete: report that to the host and send no owner question.

Read all three examples, newest first as supplied by the report. Each example carries `task`, `msg_id`, `sha`, `repo`, `team`, `lead_verdict`, `sev`, and `in_brief`. Use `amq trace <msg_id>` to find its thread, then read the bodies without changing inbox state:

```sh
amq thread --id <thread> --include-body --json
```

Read the exact review message, its evidence, and the original task brief. Never use `amq read`: it moves the lead's inbox copy. Keep each fact attached to its exact message. Do not substitute another example, infer a brief from the task id, or look up a later live model configuration.

The count alone is not enough. Continue only when the three reviewed examples support one common cause that a coder-task template can address. If they support different causes, the brief is unavailable, or the evidence does not support a template intervention, report the limit to the host and send no owner question.

## 3. Propose one edit

Draft exactly one edit at one place in one existing coder-task template. Keep the current template's terminology and scope. Do not combine miss types, templates, or independent hunks. Do not edit the template directly.

Write `proposal.md` with:

- the model, miss code, finding count, settled-task denominator, and report window;
- one evidence line per example: its task id, message id, `path:line` citation, and reason. Do not include diff text, code lines, or message bodies;
- the template path and the exact old and new text for the single edit;
- why this edit addresses the examples, and what it must not change;
- the baseline: `baseline_rate = count / baseline_n`, where `baseline_n` sums `tasks.delivered - tasks.awaiting_review` over that model's `size:"all"` rows across every team. The rate is findings per settled task and can exceed 100%;
- the measurement rule below, including who applies the edit and who measures it;
- `Default: Leave unchanged`.

Write `decision.json` with `event: "quality-proposal"`, the selected `model` and `miss`, and a `decision` with two options, `Apply edit` and `Leave unchanged`. Recommend `Apply edit` only when the evidence supports it. Set `blocking` to false and `if_later` to state that the template stays unchanged and no measurement starts. Use the `context.decision` contract in the `amq-cli` message-format reference; do not invent extra decision fields.

Send one owner question as the lead so the owner's answer returns to the lead:

```sh
amq send --me <lead> --to user --kind question --labels quality-proposal --follow-up 48h \
  --subject "Question: Apply one coder-template edit for <model> <miss>" \
  --context @"$scratch/decision.json" --body @"$scratch/proposal.md"
```

Then stop. Do not apply the edit, open a quality-change todo, or send another owner question in this run. The `quality-proposal` label makes an open proposal in flight. A `Leave unchanged` answer for the same model and miss is in flight for 14 days, so the tuner does not ask again nightly. No answer by the default time means `Leave unchanged`, not silent approval; the lead closes the question with that default.

## 4. Measure an approved change

After approval, the lead applies exactly the approved edit. Track exactly one open todo labelled `quality-change` across the fleet. Write the context below as `change.json` in the scratch directory, then send:

```sh
amq send --to <lead> --kind todo --labels quality-change \
  --subject "Measure the <miss> template change" \
  --context @"$scratch/change.json" \
  --body "30 settled tasks or 14 days makes the review due; neither closes the fixed, equal-length window; record a rate only when current.verified is true, with n = current.n."
```

The context carries these fields, with no parallel store:

```json
{
  "event": "quality-change",
  "model": "example/large",
  "miss": "X1",
  "template": "templates/coder.md",
  "edit": "Require a failing test before the fix.",
  "baseline_rate": 0.75,
  "baseline_n": 40,
  "baseline_since": "2026-11-24T12:00:00Z",
  "baseline_until": "2026-12-01T12:00:00Z",
  "started": "2026-12-01T12:00:00Z",
  "window_seconds": 604800
}
```

Refresh `amq-board models --json` when applying the edit. Recompute `baseline_rate` as the selected miss count divided by the sum of `tasks.delivered - tasks.awaiting_review` over that model's `size:"all"` rows across every team, and set `baseline_n` to that denominator. The rate is findings per settled task and can exceed 100%. Set `baseline_since` and `baseline_until` from its RFC 3339 report window, set `started` equal to `baseline_until`, and set `window_seconds` to the integer difference between the baseline bounds. `baseline_since` must be before `baseline_until`, and the difference must equal `window_seconds`.

`amq-board models` compares the baseline with the settled tasks of a fixed, equal-length window that starts at `started`. 30 settled tasks or 14 days makes the review due; neither closes the window. Record a rate only when current.verified is true, with n = current.n; until then the current rate is unknown.

The lead decides whether to keep or roll back the edit; neither the board nor this skill applies or reverts it. Close the todo normally and put the measured result in the closing reply context:

```json
{"event":"quality-change-result","outcome":"kept","rate":0.1,"n":30}
```

Use `rolled_back` when the edit was reverted. Record the actual post-change `rate` and settled-task count `n`. Never mark a change `kept` from an incomplete comparison.
