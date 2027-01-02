---
name: pendulum-report
description: "Report what Pendulum's Objectives cost and the tokens they used, from pendulum report's own figures. Use when the user asks what Pendulum or an Objective cost, where spend or tokens went, which review findings repeat, which model to try, or for a cost table, chart or page. Not for whether Objectives needed a person (pendulum-score) or what is running now (pendulum-status)."
---

# Pendulum cost report

Run the report and present its figures. Its JSON carries every figure precomputed: you only arrange them. Change nothing on GitHub. `<plugin root>` is `${CLAUDE_PLUGIN_ROOT}` in Claude Code, elsewhere two directories above this SKILL.md; where `pendulum` is not on PATH (only Claude Code puts the plugin's `bin/` there), run `node <plugin root>/scripts/local.mjs` instead.

## Run it

1. Pick the scope: a period (`--since 2026-11-01`, `--until 2026-11-15`; dates or times with their zone), or a set (`--issue 12,15`, `--label NAME`, `--parent N`: its sub-issues). Neither: the last 30 days, and say so. Two experiment arms: `--compare A,B` (`pendulum:experiment:<name>` labels), or `--compare-label X --compare-label Y`.
2. In a clone of the repository (else add `--repo OWNER/NAME`), run `pendulum report --json [scope]`. Add `--by account` only when asked per account. The App id comes from the repository variable `PENDULUM_APP_ID`; when `source.missing` says `app-not-given` or `app-unreadable`, offer `--app ID` (the App's numeric id) or its text's fix. Add `--self LOGIN` only for a login the user says posts Pendulum's comments (a teammate's local mode).
3. Its stderr says first how many GitHub API calls it plans; it stops at `--max-calls` (300). Exit 3: the budget stopped it, so the JSON is partial (`source.complete` false); say so and offer a narrower scope or a higher `--max-calls` on the user's yes. Exit 64: the flags; fix them. Any other failure: relay its last line.
4. Parse stdout as JSON. Check `schema` is `pendulum-report/2`; for another version, show the Markdown (`pendulum report` without `--json`) instead.

## Present it

Shape it as asked (table, chart, page, doc). The schema is in [reference.md](reference.md).

- **Use the figures as given.** Never add, subtract, average, convert, extrapolate or estimate a dollar figure, and never compute a new one: no total across kinds, no per-day or per-Objective average the JSON does not hold, no "would have cost". Rounding for display is fine.
- **Keep each kind apart**, labelled with `words`: `api` is billed per use; `subscription` reads "API-equivalent at list prices, on the subscription"; `credits` reads "Copilot AI credits, billed to the seat"; `unknown` is billing not recorded; `sandbox` is the cloud sandbox vendor's cost. A chart may stack kinds only with each labelled, never as one sum.
- **Always show the unknown count** (`unknown.runs`), even at 0, with its reasons (`unknown.reasons[].text`). Never show unknown spend as $0 or as a number.
- **Say what was read and what was missing**, from `source`: the calls made, the comments, artifacts and records read, and each `source.missing` entry's text.
- **A comparison** (`comparison` set): the two `arms` side by side, each measure's median, p25..p75, n and `leftOut` as given. No difference or ratio between arms, no "better", no significance. Show each arm's `objectives` rows. Name `untrusted`, `unverifiable`, `unchecked` and `inBoth` issues. No `totals` figure is an arm's.
- **Hot spots** and **faults** are lists ranked by exact counts (`rankBy`); show them as ranked, calling none too high: there is no threshold.
- Show no account unless `--by account` was asked for. The JSON holds no reasons, Block text, transcripts or credentials; add none from elsewhere.

## After

End with one line: the scope, the Objectives counted, and the unknown count. Only when the user asks what to try, write proposals by [proposals.md](proposals.md). Asked which review findings repeat, follow [repeats.md](repeats.md). For what the model calls and their context were, follow [context.md](context.md).
