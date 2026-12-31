# Build measurements

`build-report` shows what nicodeen measured while a plan was built. It reads the plan and the observations you
name. It runs no check, contacts no provider and never searches your chat history.

```sh
python3 scripts/zagrosi_skills.py build-report --planning-dir plans/import
python3 scripts/zagrosi_skills.py build-report --planning-dir plans/import --section section-01-parse
python3 scripts/zagrosi_skills.py build-report --planning-dir plans/import --group pr-42-verified.json
```

`--group` limits the report to a [verified section group](section-groups.md) of the same committed plan, without
integration, with a row per pull request. Repeat it for more groups. A PR row counts only checks and usage bound
to that PR; `section_history` covers its sections' local work.

## Checks and time

Each captured command counts once, even for both a section and integration, and running it again counts again.
Failed and timed-out checks count as work.

| Field | Meaning |
|---|---|
| `repeated_checks`, `repeated_commands` | Runs after the first of the same argument list, and those commands |
| `check_seconds` | The sum of check durations |
| `check_wall_span_seconds` | From the first start to the last finish, gaps included |

Compatibility pairs, state-first checks and Direct records count too. A total is `null` when something is
missing, such as an interrupted capture, an older receipt or a manual result; the `observed_` fields then give
what the evidence shows.

## Attribute reviews and context

Name the section, or `integration`, for each file. `pr:42` charges a whole session to a PR that a group names.

```sh
python3 scripts/zagrosi_skills.py build-report --planning-dir plans/import \
  --usage section-01-parse writer.jsonl \
  --review section-01-parse provider-review.json
```

It reads nicodeen's `provider-review` JSON, Codex execution or rollout JSONL, Claude JSON or stream JSONL with a
session ID, and Claude Code transcripts. Copies of a session count once, and one session can't be charged to two
sections. `input_tokens` includes cached tokens for every provider. Totals are tokens processed over all
requests, not the peak context. Contradictory or incomplete data leaves a total unknown, and the report never
shows conversation text.

## Usage lines

`status` and Finish add `usage`, one line per stage and delegated role; `next-section` does for state-first
plans and Direct records.

```text
plan: 812,430 in (91% cached), 12,040 out, 38m 12s, claude-opus-5-5
section-01-parse: 1,204,118 in (94% cached), 20,512 out, 41m 03s, claude-opus-5-5
section-01-parse reviewer: 96,211 in (72% cached), 3,804 out, 2m 40s, claude-sonnet-5-5
section-02-store (open): 230,960 in (88% cached), 4,102 out, 9m 15s, claude-opus-5-5
```

Input includes cached tokens. Stages follow the plan's records: `plan`, then each section from the end of the
stage before it, then `finish`; parallel sections share a line named `a + b`, and a Direct record has one
`direct` stage.

The figures come from this machine's Claude Code and Codex transcripts. Each plan command (`plan-setup`,
`implement-setup`, `implement-progress`, `implement-verify`, `implement-record-section`, `direct` and the
implement postflight) links its session to the plan in `nicodeen-usage.json` in the Git common directory, or in
`implementation/verification/usage/` when `.git` can't be written. Links are never committed, and lines never
show session IDs, paths or text.

| Line | Meaning |
|---|---|
| `unavailable` | No session is linked, as without Git, or no transcript covers a closed stage |
| `no usage recorded yet` | An open stage without requests |
| `partial` | A link failed, or a transcript is missing or unreadable |

Other work a linked session does during a stage counts toward it. Count provider reviews with `--review`.
Detached runs have no usage lines.

### Budgets

`.nicodeen/config.json` in the target can set a token budget per section for each depth:

```json
{"budgets": {"lean": {"section_tokens": 2000000}, "standard": {"section_tokens": 4000000}}}
```

A section's tokens are its input, cached included, plus output, for the writer and its agents. Going over warns
in `status`, at Finish and when the section is recorded, and never stops work. State-first plans use the `lean`
budget, and Direct records none. Unless Git ignores `.nicodeen/`, changing the file after `implement-verify`
stales that receipt.
