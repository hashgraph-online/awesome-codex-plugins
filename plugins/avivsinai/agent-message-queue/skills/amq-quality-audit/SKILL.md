---
name: amq-quality-audit
version: 0.306.1 # x-release-please-version
description: "Audit delivered task diffs against lead verdicts when the AMQ model-quality audit gate is due. Use only when a host explicitly invokes this opt-in audit workflow."
metadata:
  short-description: Independent model-quality audit
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ quality audit

Check a deterministic sample of delivered work against the lead's first verdict. This skill runs a model only when the host invokes it. Do not install a timer, run on every board read, or add another metrics collector.

The auditor model must differ from the worker model. Skip any row whose worker model matches the auditor, post no event for it, and continue with the other selected rows. A model must not audit its own work. Report the skipped count to the host. Set `<auditor model>` to the auditor's own model ID exactly as the host reports it.

## 1. Check the gate

Run:

```sh
amq-board models --gate audit --auditor "<auditor model>"
```

- Exit `0`: continue.
- Exit `3`: the audit is not due. Stop without sampling or invoking a model. The gate requires at least 20 delivered tasks in its fixed weekly window and returns 3 after that window's sample is audited.
- Exit `2` with `unexpected arguments: models`: the installed `amq-board` predates `models --gate`. Stop.
- Any other exit: report the command error and stop.

## 2. Select or resume the sample

```sh
amq-board models --tasks --sample 25 --auditor "<auditor model>" --json > audit-sample.json
```

The JSON envelope has `{report, tasks, findings}`. Read the selected rows from `.tasks`.

Choose a sample from 20 through 30. The default is 25, capped at the number of valid rows. The board selects deterministically from the fixed window, targets 80% first-pass `pass` and 20% `fix` or `takeover`, and rotates through task sizes including an unknown-size group. It skips invalid rows, keeps escaped rows, and rejects duplicate task IDs. Fewer than 20 valid rows is an error.

Every selected row supplies `task`, `model`, `team`, `lead`, `size`, `repo`, `sha`, `delivered_at`, `first_verdict`, `rounds`, `final_verdict`, `escaped`, and `audited`. The fixed bounds make a rerun return the same sample. Skip a row whose `audited` field is true; do not read its diff or post another event. Resume only the unaudited rows in that same sample. Never start a second sample to work around a partial run.

## 3. Read the brief and change

Find the task card and its original request:

```sh
amq-board --task "$task" --json
amq read --id <original-request-message-id> --json
```

Use `amq trace <original-request-message-id> --follow --json` when the message is not in the auditor's mailbox. Read the original task brief before setting `in_brief`. Also read the lead verdict. Compare the change with the brief, repository contract, and X1..X8 definitions below.

Use the stamped repo and SHA, never current HEAD or the worktree. Run every Git command through this shell function. It uses the clean environment from `internal/workspace.StableGitEnvironment` and adds literal pathspecs for these read-only commands:

```sh
safe_git() {
  repo=$1
  shift
  env -i PATH="$PATH" HOME="${HOME:-}" LC_ALL=C \
    GIT_CONFIG_GLOBAL=/dev/null \
    GIT_CONFIG_NOSYSTEM=1 \
    GIT_ATTR_NOSYSTEM=1 \
    GIT_NO_LAZY_FETCH=1 \
    GIT_TERMINAL_PROMPT=0 \
    GIT_OPTIONAL_LOCKS=0 \
    GIT_LITERAL_PATHSPECS=1 \
    git -C "$repo" --no-pager \
      -c core.hooksPath=/dev/null \
      -c core.fsmonitor=false \
      -c log.showSignature=false \
      "$@"
}
```

Set a 10-second timeout through the host tool on every Git call. A timeout is `diff unavailable`. Do not evaluate JSON values as shell source.

Validate the SHA and repository before reading content:

```sh
[[ $sha =~ ^[0-9a-fA-F]{40}$ || $sha =~ ^[0-9a-fA-F]{64}$ ]] || exit 1
expected_root=$(cd -- "$repo" && pwd -P) || exit 1
actual_root=$(safe_git "$expected_root" rev-parse --show-toplevel) || exit 1
[[ $actual_root == "$expected_root" ]] || exit 1
safe_git "$expected_root" cat-file -e "$sha^{commit}" || exit 1
```

Treat each validation failure as `diff unavailable`; never search for another revision or a parent repository. Use the host system Git, not an executable inside the stamped repo.

List file statistics as NUL-separated records and do not print commit signatures:

```sh
safe_git "$expected_root" show --format= --numstat -z --no-renames \
  --end-of-options "$sha" --
```

From those records:

1. Drop binary rows, identified by `-` addition and deletion counts. Drop lockfiles and vendored paths.
2. Check the remaining paths with `safe_git "$expected_root" check-attr --source="$sha" linguist-generated linguist-vendored -- "${paths[@]}"`. Drop paths marked generated or vendored. Also follow additional generated-file markings in the repository contract.
3. Read each remaining file with `safe_git "$expected_root" show --no-color --no-ext-diff --no-textconv --no-renames --format= --end-of-options "$sha" -- "$path"`. These flags disable external diff commands and conversion filters. Git prints only a marker for binary files unless `--binary` is requested.
4. Add only whole file diffs to the review report. Stop adding a file when its full diff would exceed the shared 256 KiB budget. Never cut a file in the middle.
5. End the review report with one `NOT SHOWN: <path> +<additions>/-<deletions>` line for every file omitted by the budget or exclusion rules.

<!-- SHORTCUT: 256 KiB of whole-file diffs per task; a host with a larger context budget can raise it. -->
If the shown additions and deletions cover at most half of all reviewable source lines, use `diff too large`: do not judge the lead, set `agrees_with_lead` null, and include the NOT SHOWN list. Apply the same null result to `diff unavailable` and to changes with no reviewable source diff. Do not substitute partial review for these cases.

## 4. Post one event per task

Send one passive status message to the lead named in each audited row:

```sh
context=$(jq -n \
  --arg task "$task" \
  --argjson findings "$findings" \
  --argjson agrees "$agrees_with_lead" \
  '{event:"audited", task:$task, findings:$findings, agrees_with_lead:$agrees}')
amq send --to "$lead" --kind status --notify passive \
  --labels "task:$task" --context "$context" --body @audit-evidence.md
```

The exact context shape is:

```json
{
  "event": "audited",
  "task": "t-example",
  "findings": [
    {"sev": "high", "miss": "X6", "in_brief": true}
  ],
  "agrees_with_lead": false
}
```

- `findings` contains every confirmed miss in the audited change. `sev` is `high`, `med`, or `low`; `miss` is one of the codes below. Use an empty list when there are no misses.
- `in_brief` is true only when the original brief explicitly requested the missed thing. If the brief cannot be recovered, report only objective code or repository-contract misses, set `in_brief` false, and say `brief unavailable` in the body.
- `agrees_with_lead` compares the evidence with `first_verdict`: agree when the evidence supports pass, or when it confirms that fix/takeover was needed. Added findings do not imply disagreement when the lead already required a fix for the same defective change.
- For unavailable, too-large, or no-reviewable-source diffs, use `agrees_with_lead: null` and an empty findings list. Null stays out of agreement-rate denominators.
- An `escaped` task needs the same evidence check. Do not infer a miss from the flag alone.

Evidence must cite only `path:line` and a one-line reason for each finding. Never include diff text, quoted code lines, or an absolute repository path in the event body or owner question. The body may include verdicts, statistics, and the NOT SHOWN path-and-count list.

Miss types:

| Code | Meaning |
| --- | --- |
| X1 | Tests missing or weak |
| X2 | Edge or error path missed |
| X3 | A requirement in the brief ignored |
| X4 | Changed what was not asked |
| X5 | False completion claim |
| X6 | Security or guard gap |
| X7 | Quality-bar miss |
| X8 | Documentation not updated |

## 5. Report agreement

For each lead, divide agreeing audited tasks by all tasks with a boolean `agrees_with_lead`. Report the sample size, unavailable count, findings, and per-lead agreement to the host.

Send one owner question through `amq send --to user --kind question --labels quality-loop --context @decision.json` only when a lead's agreement is below 80%. Include the lead, rate, denominator, task IDs, and concise path-and-reason discrepancies, following the same privacy ban on diff text and repository paths. See [Decision for the owner](https://github.com/avivsinai/agent-message-queue/blob/main/skills/amq-cli/references/message-format.md#decision-for-the-owner) for the `decision.json` structure. A question with no fixed choices may omit it and prints the warning. Do not send an owner question at or above 80%, and do not count null agreements.
