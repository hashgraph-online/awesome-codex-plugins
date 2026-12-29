# Global Sources — Local/Global Reading Convention

Plugin runtime asset. Loaded by skills (`init`, `plan`, `document`, `review`)
**only when** MCP results indicate a project declares global
sources. Mirrors the CLI contract `local-overrides-source.rule` /
`source-mounts.spec.md` shipped with the `archcore` CLI.

## When this applies

A project MAY declare **global sources** (org-wide standards, a
platform/monorepo-root `.archcore/`) in `.archcore/settings.json` `globals[]`.
A global source is a read policy: the MCP read tools surface its documents
alongside local ones, each annotated with source fields. A global source is
another project. Every project that declares it reads the same documents.

**This file is opt-in by data.** If no result in a tool response carries
`source_kind: "global"`, the project has no
globals in play — ignore everything below and behave exactly as you would
without globals. No badge, no extra section, no behavioral change. Most projects
have no globals; the default path must stay unchanged for them.

## Detecting a global document

Read the source fields the MCP tools return — never infer authority from the
path or title (`local-overrides-source.rule`):

| Field | Local | Global |
|---|---|---|
| `source_kind` | `"local"` | `"global"` |
| `source_id` | `"local"` | the source id (e.g. `"company"`) |
| `source_root` | absent | the absolute root of the source project (CLI 0.15.0+) |

`list_documents` and `get_document` always carry `source_kind` and `source_id`.
Detect a global document by `source_kind` only. The top-level `source` of a
response names the project of the call, not its rows: a search from this
project answers `"local"` even when every row is global. An older CLI also sends
`global` and `read_only`; ignore both fields. `search_documents`
carries `source_kind` and `source_id` on a current CLI; an older CLI may omit them — when absent, treat
every result as local (the safe no-op default).

A current CLI (v0.8.0+) wraps `search_documents` output in an envelope:
`{"results": [...], "coverage": {...}}`. An older CLI returns a bare array.
Read whichever shape arrives — the result rows are identical in both.

## Searching across sources

`search_documents` and `list_documents` cover local and global documents
together. Every feature below is opt-in by data, like the rest of this file:
use it when the response shows it; an older CLI simply never shows it.

- **`coverage` is proof of what was searched.** It maps each source id to its
  scanned document count, e.g. `{"local": 102, "org": 42}`. An empty `results`
  next to a `coverage` that names a global source is a verified absence of a
  document holding every query word across every listed corpus — never read it as "the globals were skipped".
- **Word matching.** A current CLI matches every whitespace-separated word of
  `content`, in any order and at any distance ("plugin compatibility" matches
  "Plugin / CLI Compatibility"). An older CLI matches the exact substring.
  Query with the important words, not with a literal sentence.
- **Retry ladder for an empty result**, when `coverage` names a global source:
  first read `near_misses` when the response carries it — each row names a
  document that holds at least half the words and, in `missing`, the words it lacks;
  then broaden to fewer or more general words; then `match: "any"`; then scope
  with `source: "global"` (or a declared source id) to probe the global corpus
  alone. After the ladder, report a true absence honestly.
- **Vocabulary map.** On a current CLI the SessionStart context carries a
  `GLOBALS` block naming each mounted source with its document counts and
  top-level directories. Use those directory names as query vocabulary for
  org-wide topics the local corpus does not cover.
- **`hits` and `index` lead a search response.** A current CLI puts `hits`
  (matches per source, before the `limit` cut) and `index` (path, title, and
  `source_id` of the rows on the page) before `results`. Read them first: they
  name every source that matched, even when the rows that follow do not reach
  you. The response byte budget can cut `index` below the `limit` (observed on
  CLI 0.8.6). Only `hits` counts every match. An older CLI sends neither; then
  reason from `results` alone.
- **`by_source` in `list_documents`.** A current CLI reports the full filtered
  count per source and keeps every source represented on the first page.
  Compare `by_source` with the page to see what a truncation dropped, and pass
  `source` to scope a listing.

## Large or partial results

A host can refuse a large tool result, or store it and show only its first
bytes. A global row often ranks after the local rows, so a partial view can
hide every global match.

- IF the host returns an error that names a size or token limit, THEN run the
  call again with a smaller `limit`, or with `mode: "snippets"`. Do not answer
  from the error text.
- IF the host shows only the start of a result, THEN treat that view as
  incomplete. Read `hits` and `index` at its start, then read each document
  they name with `get_document`, or open the stored result.
- IF `hits` or `coverage` names a global source, THEN read at least one row of
  that source before you answer.
- IF `truncated` is `true`, THEN `results` holds fewer rows than `index`. Fetch a
  missing row with `get_document`, or narrow the query.
- IF the sum of `hits` exceeds the rows in `index`, THEN the page is not the full
  match set. Narrow the query, or scope it with `source`.
- IF a row carries `body_truncated: true`, THEN its `body` is a prefix. Call
  `get_document` for the rest, and always before `update_document`. Never write
  back a shortened body. This rule protects a local document and a global one alike.
- Use `mode: "full"` to read at most three documents you already identified.
  Use the default `snippets` mode to find candidates.

## Reading convention

- **A matching global is part of the answer.** Read it. Precedence decides which
  document wins a conflict; it does not make the global optional.

- **Local overrides global.** When the same topic is covered by both a local
  document and a global one, the local document is authoritative for this
  project; the global is the org-wide default it refines.
- **Same-slug pair** (e.g. a local `error-handling.rule.md` and a global one):
  the local is the effective rule; the global is background/context. Do not
  present the global as binding when a local one exists — note that the local
  overrides it.
- The tools surface **both** documents; precedence is a reading convention you
  apply, not a dedup the server performs. Do not drop the global silently.

## Write convention

A change to a global document changes the source project, and every project
that declares the source reads the change.

1. WHEN the user asks for a project-specific change on a topic a global covers, create or edit the **local** document (an override).
2. IF the request does not say whether the change is local or goes to the source, THEN ask the user before the write.
3. WHEN the user asks to change the global document itself, write it in its source project: pass the row's `source_root` as `project`, and the path relative to that root, starting with `.archcore/`.
4. IF a global row carries no `source_root`, THEN do not write the document; name its `source_id` and report that the CLI needs `archcore update` (0.15.0+); if the version does not change after `archcore update`, reinstall: `curl -fsSL https://archcore.ai/install.sh | bash` (Windows: `irm https://archcore.ai/install.ps1 | iex`).
5. Never pass a row path that starts with `../` to a write tool. The CLI refuses it and names the source.
6. Keep both endpoints of `add_relation` and `remove_relation` in one project. Never join a local document and a global one; a relation between two documents of a source is written with that source's `project`.
7. After a write to a source, read the `source` field of the response and name it in the report, for example `written to source "company" (shared by every project that declares it)`.
8. Follow `target-project.md` for the `project` argument, including its Old CLI checks.

## Presentation

- When you surface a global document to the user, mark it — e.g. append
  `[global · <source_id>]` to its line — so project-local knowledge
  is visibly distinct from org-wide defaults.
- When answering from a global while a local override exists, say so explicitly.
