# Path-scoped rules

nicodeen reads the rules a repository already keeps, selects those that cover the files a change touches, and
asks plan review and Finish for one verdict per binding rule. It never edits a rule source. Its own files, in
`.nicodeen/rules/`, come from project, for each [decision](../skills/project/references/architecture-rules.md) a
brief settles, and from [adopt](../skills/adopt/SKILL.md), for each adopted area and confirmed line of structure.
Paths are relative to the target folder, usually the repository root.

## Where rules come from

**Lessons.** An entry in the [lessons store](lessons.md) binds when rule lines sit directly under its title,
before any blank line or other text:

```markdown
## Retry jobs must be idempotent
id: retry-idempotent
level: MUST NOT
paths: jobs/**, !jobs/legacy/**
applies_when: changing jobs/ or the retry queue
retire_when: the queue deduplicates deliveries itself
```

| Line | Value |
|---|---|
| `id` | Up to 64 letters, digits, `.`, `_` or `-`, unique across the store |
| `level` | `MUST`, `MUST NOT`, `SHOULD` or `SHOULD NOT`. An entry without `level` is advice, and a `level` without an `id` fails the `lessons` gate |
| `paths` | Comma-separated globs; `!` excludes |
| `superseded_by` | What replaced the entry, which then no longer governs |

**ADRs.** The `*.md` files directly in `docs/adr/`, `doc/adr/` and `docs/decisions/`, except README, index and
template files (`template.md`, `adr-template.md`, `decision-template.md` and their variants). An ADR governs
when it has no status, or one that names accepted, active, approved or adopted and none of superseded,
deprecated, rejected, withdrawn, obsolete, abandoned, retired, proposed or draft. A status that names both
kinds, or neither, warns and doesn't govern. The status is a front-matter `status:`, a `Status:` line before the
first `##` heading, or the first paragraph of a `## Status` section.

A governing ADR is one `MUST` rule. `paths:` in its front matter scopes it. Its id is `ADR-` and the file name's
leading digits (`0007-use-postgresql.md` gives `ADR-0007`), or the whole name when it has none or shares them.
Its text is the title and up to 500 characters of `## Decision` or `## Decision Outcome`.

**Rule files.** Each `*.md` file in `.actual/rules/` and `.nicodeen/rules/`:

```markdown
---
metadata:
  scope:
    root: services/billing
    paths:
      - 'src/**'
      - '!src/legacy/**'
  actual:
    status: active
---
### Rules

- **R-BIL-001** MUST: Charge through the ledger service only.
- **R-BIL-002** SHOULD NOT: Log card numbers.
```

`root` defaults to the target folder. `paths` are globs from `root`, not from the target; without them, the rule
covers the whole root. `status` works as an ADR's. Rules are the `- **ID** LEVEL: statement` items under
`### Rules`. Indent a statement's wrapped lines: text at the margin ends the rule and is dropped without a
warning. The header is simple YAML: mappings, lists, quoted or plain values and comments. Quote a path that
starts with `!`.

When rules share an id, the first of `.actual/rules`, ADRs, `.nicodeen/rules` and lessons keeps it. Anything
nicodeen can't read is skipped with a warning: a link, a file over 256 KiB or not UTF-8, a header it can't
parse, a bad root or path, or an item under `### Rules` that is no rule.

## Globs

Only `*` and `?` are wildcards, within one path segment and case-sensitive. A whole `**` segment matches any
number of segments. A pattern without wildcards covers everything under it: `src/jobs` covers
`src/jobs/retry.py`. A trailing `/` is refused.

## Selecting rules

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules select --target-dir . --touched src/jobs/retry.py --words "retry queue"
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules select --planning-dir "{planning_dir}" --stage plan
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules select --planning-dir "{planning_dir}" --stage finish
```

- `--touched` names a file, and repeats. A folder selects every rule that could match a file under it, unless an
  exclude covers the folder, as `!src`, `!src/**` or `!**/*` cover `src`.
- `--stage plan` adds every section's owned files. `--stage finish` adds the change since implement setup, or
  since the base `integrity-scan --base` saved: both sides of renames and untracked files count, but not earlier
  edits, work merged from the default branch, changes inside submodules, lessons or the plan's files. Without a
  readable change, Finish uses the owned files and warns.
- A scoped rule matches when one of its paths covers a touched file and no `!` path does.
- An unscoped rule, such as an ADR without `paths:`, matches when two of its title words, or its only one, are
  among the words of the touched paths, `--words` and section titles. Short and common words don't count.
- Binding rules come first, then path matches before title matches, and deeper paths first. `--limit` (1 to 50,
  or `all`; 8 by default) caps the list, and the rest are under `omitted`. Advisory lessons also share the
  [lessons budget](lessons.md#loading-a-bounded-part); binding ones always stay.

Selection runs no model and no network. `--pretty` before `rules` prints one line per rule. Refusals are
`rules-path-outside`, `rules-bad-limit`, `rules-no-plan`, `rules-bad-config` and `rules-bad-arguments`. The
opt-in [rule briefs](../skills/nicodeen/references/hooks.md#rule-briefs) run this selection for each file an
agent reads.

## Checking verdicts

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules check --planning-dir "{planning_dir}" --stage plan --verdicts "{planning_dir}/implementation/code_review/rule-verdicts.json"
```

`rules check` selects again, so repeat the `--touched`, `--words` and `--limit` of `rules select`. The file
holds exactly `{"verdicts": [...]}`, with string fields `id`, `verdict`, `evidence` and an optional `ruling`.
Keep it outside the target or among the plan's records, since its quotes are checked against the change. Each
selected MUST or MUST NOT rule takes one verdict:

| Verdict | Evidence |
|---|---|
| `followed` | At least 8 characters quoted from one line: of the plan at plan stage, or of the change's added or removed lines at Finish. Repeating the rule doesn't count |
| `not_applicable` | The reason, in at least 8 characters |
| `conflicting`, `requires_decision` | Blocked until `ruling` names a `DEC-*` [decision-log](../skills/nicodeen/references/elicitation.md#log) row that links a declared requirement, names the rule id, is decided by `user` and quotes the user's words |

At Finish, which never edits the plan, that row goes in `implementation/code_review/rule-decisions.md`.

| Status | Meaning |
|---|---|
| `no_rules` | `no rules apply`, or `no MUST rules apply; N advisory` |
| `blocked` | A given verdict failed: its quote or reason doesn't hold, or a conflict lacks the user's ruling. `problems` says why. Exits 1 |
| `not_checked` | A verdict is missing, or `unchecked` lists a MUST rule past `--limit`. Exits 1 |
| `ruled` | The user settled every blocking verdict |
| `conforming` | Every binding rule was checked |

`ignored` lists verdicts for rules not selected. Refusals are `rules-bad-verdicts` (the file's place, size,
JSON, keys or a repeated id), `rules-unknown-rule` and `rules-bad-rulings`. `--stage finish` records the result
in `implementation/code_review/rules.json`, or refuses with `rules-write-failed`; the plan stage records
nothing.

## The rules gate

The final implement postflight's `rules` gate selects again and checks the recorded verdicts against the change
as it now reads.

- It fails without a record while a MUST rule applies, on a quoted line edited away, on verdicts for another
  base, and with `rules-bad-record` on a record it can't read. `next_action` says to run
  `rules check --stage finish`.
- It fails closed on what may hide a rule: a skipped file or folder, a malformed rule item, and a repeated id, a
  lesson's included. `unread` lists each one, and `next_action` says to tell the user which file to fix. Other
  lesson warnings never block it.
- A lesson written after the check waits for the next run, while a new rule file or ADR governs at once.
- When no MUST rule governs, it passes as `no rules apply`. A run older than the gate passes with a `pre-gate:`
  warning.

The postflight lists the gate's warnings under `warnings`. Learn never edits an ADR or rule file: when the user
accepts a replacement, it retires the lesson or marks it `superseded_by:` and names each file the user should
update.

## Limits

- Write headings with `#`. A heading underlined with `=` or `-` ends the text above it but names nothing, so an
  ADR with an underlined `Status` governs, even a superseded one.
- Code blocks and HTML comments never hold a rule or status. A comment runs from `<!--` to the next `-->`, even
  inside a paragraph, so put such an opener in backticks. One that never closes hides the rest of the file and
  fails the gate in a rule file or ADR.
- An exclude that covers a folder only in several ways, such as `!**/*/*` for `src`, still selects the rule:
  name files instead.
