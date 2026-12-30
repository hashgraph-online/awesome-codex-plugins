---
name: aops-learn
description: Use when setting up AOPS in a repository, when a user repeats a follow-up such as checking a component or asking for more depth, or when the user finds a bug after review. Turn supported habits into approved project checks. Separate personal learning from GitHub sharing.
---

# Learn from follow-ups and missed defects

Work in the active checkout. Routed workers must never call AOPS. Follow the current task's permissions. The user's request takes priority over a saved preference.

## Start with the repository

Run `aops setup` in the project to inspect languages, lockfiles, checks, test frameworks and missing tools. Report any missing coverage. Show the user the exact checks before applying the preview digest. Use `aops setup --check` on changes. Do not install dependencies, run package scripts or change project policy without permission.

Use `aops learn list` to check whether learning is on. Keep it off unless the user enables it. Do not inspect chat archives or unrelated projects. With hooks installed, the CLI observes supported events itself. Do not count one event twice.

## When a user finds a bug after review

1. Find the incident and matching approval in `aops learn list`. If none exists, start one with `aops learn miss --path FILE`. Use `--review ID` only for the known approval. Add evidence with `aops learn miss --id ID --path FILE --difference input`. Choose the actual difference from `input`, `state`, `sequence`, `environment`, `timing`, `scope`, `assertion` or `unknown`.
2. Compare the user's exact actions, starting state and observed result with the reviewed change and assertions. Name the first difference that explains the escape. If the evidence cannot distinguish causes, say so. A file match alone cannot establish test coverage.
3. Write the smallest test that fails on the reported behavior. Use an existing project runner where possible. For a Python script, use a specific assertion message and run `aops learn red ID --test TEST --expect MESSAGE` before editing the implementation. For pytest add `--runner pytest`. Keep a setup error, unrelated failure or ambiguous result open.
4. Fix the underlying cause within scope. Run `aops learn green ID` against the same test. A changed test or unchanged source cannot demonstrate the fix. If the fix already exists, use a safe isolated reproduction. Never overwrite the user's work to recreate a failure.
5. Explain why the review missed it, what changed and which remaining cases the check cannot cover. Ask once whether to keep the verified check. Only on approval use `aops learn accept ID` for future matching changes or `--manual` for on demand. Use `aops learn reject ID` for a decline. Keep approval of a local rule separate from approval of the product change.

## When a habit repeats

Use the proposal from the host. Without hooks, record only actual relevant observations with `aops learn observe --after TRIGGER --action ACTION --event-id ID`. Use a stable opaque ID for each distinct task. Do not fabricate a second observation. Ask once when the CLI proposes a rule.

Prefer an existing narrow test over a prompt. Show the path and action before activation. Bind a script using `--path FILE --test TEST` or a browser check using `--path FILE --page PAGE`. For a custom deterministic check, inspect a one-check AOPS plan and pin its SHA-256. Never execute captured shell text. For explanation depth or review guidance use the approved short instruction in the current conversation. Do not start an extra model run. Reviewers stay read-only.

For a habit outside the built-in actions, use `--action instruction --name SLUG` or `--action check --name SLUG` with distinct real observations. Show the user the exact short instruction file or deterministic plan before pinning it. A private instruction will be sent to the active operator. Never include secrets or raw customer records.

Use `aops learn usage` when evaluating whether a rule helps. A failed check followed by a pass is a signal to inspect. Only use `aops learn feedback EVENT_ID --outcome useful`, `noisy` or `missed` for explicit user feedback. The report does not establish causality. Pause or replace an approved rule only with the user's direction.

## Sharing is separate

Offer a generic template once if other projects could use it. Show the exact preview from `aops learn share ID --repo OWNER/REPO`. Require a separate explicit yes for that content and destination before adding `--confirm DIGEST`. If delivery is uncertain, use `--reconcile`. Never retry a write on a timeout or include local prompts, tests, private paths, credentials, screenshots or client data.
