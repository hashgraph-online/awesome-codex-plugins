---
name: yolo-merge
description: Use before opening, merging or reviewing a pull request, or when asked "can I yolo merge this", "is this safe to merge", "what is risky in this diff", "where should I look first". Runs the decision.land yolo-merge check on the current branch or a GitHub PR and returns go or no-go, risk by area, likely bug types pinned to file and line, and the skill to run on each hotspot, in about a second.
---

# YOLO or no YOLO?

Decision models read the diff and answer fixed reviewer questions with probabilities. The check returns:

- **Verdict:** YOLO · merge it, YOLO after a skim, NO YOLO · read it line by line, or NO YOLO · do not merge, with a probability for each.
- **Risk by area:** auth, payments, data and migrations, API contract, concurrency, infra and CI, dependencies, UI. Each has a 0 to 1 score and the top file.
- **Hotspots:** likely bug type per hunk (missing authz, injection, race, null handling, unsafe migration and others) with `file:lines` and the skill to run.
- **Tests needed:** probability that the change needs tests the diff does not have.

## Run it

Current branch against its base (working tree included):

```bash
npx -y yolo-merge           # base = merge-base with origin/HEAD or main
npx -y yolo-merge main --json
```

A public GitHub PR (needs `gh`):

```bash
npx -y yolo-merge owner/repo#123
```

Local diffs go to a decision model on OpenRouter with the user's own `OPENROUTER_API_KEY`. If the key is missing, tell the user to create one at https://openrouter.ai/keys and set `OPENROUTER_API_KEY`.

## Show the result

Always show the terminal panel to the user as it printed, inside a code block, so they see the verdict, the risk bars and the hotspots. Then add one line with what you will do next.

## Act on it

1. **YOLO · merge it:** say so. No further review is needed from this check.
2. **YOLO after a skim:** read the top-scored area's file once, then continue.
3. **NO YOLO:** for each hotspot in order, run its skill on its `file:lines` (`/security-review` for missing authz, injection and secret leak; `/code-review` for the rest; a migration review for unsafe migration). Read only those lines first. Report what you confirmed and what was a false alarm.
4. **Tests needed ≥ 0.6** and no test file in the diff: propose the missing test.
5. **Test it:** follow `references/qe-playbook.md`. First route the change with `references/routing.md` (frontend only, backend only, full flow, config, tests only or docs only) and load that playbook. When a scenario needs a running build, pick where it runs with `references/environment.md`. The verdict sets the depth: existing tests for YOLO, scenarios per hotspot for NO YOLO, and a failing repro test first for do not merge. Map each change to the behaviors it can alter, pick the scenarios, and run it: code scenarios with the repo's own tests, screen scenarios with the user's test runner CLI or your own browser or computer use tools. Every pass and every bug needs a machine check and saved evidence. Print the QE panel with bugs found and coverage by behavior, then say whether the results change the verdict.

Treat each probability as a pointer for where to look. Confirm a hotspot by reading the code before you call it a bug, and run it before you call it safe.
