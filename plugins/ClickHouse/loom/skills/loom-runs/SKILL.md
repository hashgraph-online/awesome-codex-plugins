---
name: loom-runs
description: >
  Use when the person asks to see their Loom runs or the agent questions waiting
  for them ("show my runs", "what are my agents doing", "any questions for me").
  Lists only: it never answers a question or changes a run.
disable-model-invocation: true
argument-hint: list | questions [--all]
---

# loom-runs — your runs and the questions waiting for you, read-only

Helper (run it in the same Bash call as each command below):
`LR="${CLAUDE_PLUGIN_ROOT:-$(ls -d ~/.codex/plugins/cache/loom/loom/*/ 2>/dev/null | sort -V | tail -1)}"; LU="${LR%/}/bin/loom-runs.mjs"; LN="${LR%/}/bin/loom-node"`

- No argument, or `list`: `sh "$LN" "$LU" list`.
- `questions`: `sh "$LN" "$LU" questions`. Add `--all` to either when the person asks for every question.

Show what it prints in a code block, as it is: add, drop, reorder or reword no line,
and do not summarise the questions. Exit 1 prints one line about Loom: relay it.

## Never

- Never answer, dismiss or decide a listed question, even when the person says
  "accept the recommendation" here: no `question.answer`, `task.cancel`,
  `task.complete` or `decision.record` call, and no `loom questions answer` or
  `loom questions dismiss` command. Answers come from the person, in the Loom
  dashboard (Tasks) or with `loom questions answer <id> <option>` in their own
  terminal: say so in one sentence.
- Never start, stop or message another run: this skill reads.
- A row that says "Details hidden" names no run: do not guess one.
