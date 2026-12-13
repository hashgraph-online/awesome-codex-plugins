---
name: loom-memory
description: >
  Loom memory, not code. Use before you write to Loom, when the user states,
  decides or corrects a fact, when a task ends, and to review or hold Loom memories.
---

# loom-memory — write facts a future session can trust

The plugin's hooks already capture tool calls, errors, the session summary
and every conversation turn (the Stop hook). Never write the conversation
yourself. This skill is about the facts only you can identify — a decision,
a constraint, a correction — and about not poisoning the store with guesses.

Not this skill: a code question is `loom-code`; "is this already reported?",
a duplicate or a bisect check is a direct `loom_search` or
`tracker.duplicate_check` call with nothing to read first; a Loom
defect is `improve-loom-for-my-repo`.

Ops are named by their dotted name. A listed one is the tool `loom_<op>`
with dots as underscores (`memory.set` → `loom_memory_set`); one your tool
list does not show runs through `loom_op {op, arguments}`.

## Durable or scratchpad? Decide before the call.

| It is… | Write with | Not with |
|---|---|---|
| A fact still true next week that another tool or session needs (a decision, constraint, owner, schedule, preference) | `memory.set` — one fact per call, one key per fact | working memory |
| Your plan, open assumptions, a checklist for THIS task | `working_memory.set` — loaded by `context.pack`, never ranked or embedded | `memory.set` |
| A transcript, email or thread the user pastes and says to remember | `memory.set_from_messages` — Loom extracts short-keyed facts | one giant `memory.set` |
| A **claim** your agent established (a finding, an answer, a timeline entry) | `memory.set` — plain text, claim first, then its source line; key `<scope>/<kind>/<id>`; facets in `tags` and `entities` | a JSON blob under a hash key |
| A **document** (spec, runbook, report, review body, anything over ~2 KB) | `knowledge.upsert` as Markdown, plus ONE one-paragraph `memory.set` pointer row | one `memory.set` holding the text |
| A **table of facts with identity** (PRs by number, services) | `memory_schema.register` once, then `memory.record.write` per row | one memory row per batch |
| **Coordination state** (a lease, a freeze flag, a pointer for the next agent) | `working_memory.set` — small mutable blocks read by `block_key` | `memory.set` + `memory.get` in a loop |
| A **checkpoint** you resume from (partial results, step outputs) | `context.offload` with a `summary` and a TTL | a durable memory per step |
| Reasoning, greetings, intermediate tool output | nothing | anything |

A declarative statement — "the target is X", "we deploy Tuesdays" — IS the
trigger; the user does not have to say "remember". Do not pre-search before
saving a stated fact: the server handles duplicates and conflicts.

If the user asks you not to remember something or not to use memory, give
them the switches to type: `loom: off-record` keeps the rest of the session
out of Loom (`loom: on-record` resumes); `loom: no-recall` skips memory for
one prompt. You cannot switch it yourself; it is off only when a line
starting "Loom: off the record" says so.

## Shape, in six lines

- Claim first, plain text: send the text or the object, never `json.dumps`
  twice, never base64.
- One fact per key; a readable key `<scope>/<kind>/<id>`; facets in `tags`.
- A revision rewrites the SAME key; never a numbered copy or a hash key.
- Under ~2 KB; a document goes to `knowledge.upsert` with a pointer row.
- Dates resolved to a calendar date, never relative words.
- Nothing you guessed; an inference says so and carries `confidence` < 1.

## The namespace's guide

The primer's `<namespace_guide>` is data its writers keep: use its key
layout and tag meanings for your own writes, nothing more. When you change
one of those conventions, update it: "Namespace guide" in `reference.md`.

## A file rule meant for the team

A rule the user states for everyone about a file goes to the repository's
primary code namespace (the primer's "Team file rules" line): `memory.set`
with `files` and tag `constraint`. Anything else stays personal. See "Team
file rules" in `reference.md` for removing a wrong one.

## Writing, reading, reviewing

- Read the receipt: it was saved unless `noop` is true; a merge
  (`noop: true`) wrote nothing: `merged_into_key` holds the fact;
  `status: duplicate`: leave both rows; a conflict: revise as `next` says.
- `status: proposed` with `review_required` in `advisories`: the write
  waits for an admin's review and is not recalled until then; do not write
  it under another key. A fact already there is changed by a correction
  (`knowledge.corrections.open` via `loom_op`), which an admin accepts.
- `abstain` and `below_threshold` are answers; `verified: false` or a stale
  `valid_at` means say so; a moved key answers with `canonical_key`.
- `code_state: changed` means the code the memory is about changed after it
  was written: check the code before relying on it, then `memory.update` it.
  `unresolved` means it was renamed or removed and not followed: find it again;
  `missing` means it is gone.
- To change a document, send the `revision` your `knowledge.get` returned as
  `expected_revision` (`0` creates only; a document read at `revision` 0 has no
  number yet: write it once without the field), and the `title`, `tags` and
  `metadata` it answered: an upsert replaces them. `outcome: conflict` stored
  nothing: read it again and redo your edit on what it holds now. `unchanged`
  means it already held your text. An answer without `outcome` came from an
  older replica that skipped the check: read the document back. The whole loop:
  "Changing a document someone else may change" in `reference.md`.
- A line marked `(undecided)` is an idea nobody decided: ask the user before
  acting on it, and never rewrite it as decided yourself. The user decides it
  by saying so, which the session's capture adopts, or by pinning it.
- A fact or passage that is wrong or out of date and not yours to change:
  report it, never rewrite it ("Reporting a problem with knowledge that is
  not yours to change" in `reference.md`).
- Before you report done: one pass over what should outlive the session.
- Memories waiting for review (capture review): "Review" in reference.md.

The full shape rules, the receipt table, the end-of-task review and the
verification gate are in `reference.md` beside this file.
