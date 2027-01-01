---
name: loom-memory
description: >
  Loom memory, not code. Use before you write to Loom or explain a decision, when a
  fact is stated, decided or corrected, at task end, to review or hold memories.
---

# loom-memory — write facts a future session can trust

The plugin's hooks already capture every turn of the session: never write
the conversation yourself. This skill is about the facts only you can
identify — a decision, a constraint, a correction — and about not poisoning
the store with guesses.

Not this skill: a code question is `loom-code`; "is this already reported?",
a duplicate or a bisect check is a direct `loom_search` call with nothing
to read first; a Loom defect is `improve-loom-for-my-repo`.

Ops are named by their dotted name (`decision.record` is the tool
`loom_decision_record`); an op your tool list does not show runs through
`loom_op {op, arguments}`.

## Durable or scratchpad?

| It is… | Write with | Not with |
|---|---|---|
| A choice between options (we picked X over Y because Z) | `decision.record` | `memory.set` |
| A standing need, a claim to test, what was tried and its result | `requirement.record`, `hypothesis.record`, `experiment.record` | `memory.set` |
| A fact still true next week (a constraint, owner, schedule, preference) | `memory.set`, one fact per call | working memory |
| Your plan, open assumptions, a checklist for THIS task | `working_memory.set` — loaded by `context.pack`, never ranked or embedded | `memory.set` |
| A transcript, email or thread the user pastes and says to remember | `memory.set_from_messages` — Loom extracts short-keyed facts | one giant `memory.set` |
| A **claim** your agent established (a finding, an answer, a timeline entry) | `memory.set` — the claim, then its source line; facets in `tags` and `entities` | a JSON blob under a hash key |
| A **document** (spec, runbook, report, review body, anything over ~2 KB) | `knowledge.upsert` as Markdown, plus ONE one-paragraph `memory.set` pointer row | one `memory.set` holding the text |
| A **table of facts with identity** (PRs by number, services) | `memory_schema.register` once, then `memory.record.write` per row | one memory row per batch |
| **Coordination state** (a lease, a freeze flag, a pointer for the next agent) | `working_memory.set` — small mutable blocks read by `block_key` | `memory.set` + `memory.get` in a loop |
| A **checkpoint** you resume from (partial results, step outputs) | `context.offload` with a `summary` and a TTL | a durable memory per step |
| Reasoning, greetings, intermediate tool output | nothing | anything |

Save a durable statement such as "the target is X" without waiting for
"remember", and without a pre-search: the server handles duplicates and
conflicts.

If the user asks you not to remember something or not to use memory, give
them the switches to type: `loom: off-record` keeps the rest of the session
out of Loom (`loom: on-record` resumes); `loom: no-recall` skips memory for
one prompt. You cannot switch it yourself; it is off only when a line
starting "Loom: off the record" says so.

## Choices

When you and the user settle a choice between options, record it with
`decision.record`: `outcome`, `reasoning`, `files`, and each rejected option in
`alternatives` as "<option>, because <why it was rejected>". A team choice about
a repository's code goes in that repository's trunk code namespace (the session
start names it, else `primary_namespace` on its `code.repos` entry); if that
write is refused for your role (`AUTH_INSUFFICIENT`), record it again without
`namespace`, in this session's. Name `run_id` only when the session start gives
you one.

## Development knowledge

- A requirement carries its reasons; a hypothesis, what would show it wrong; an
  experiment, its result and `tests`, one `{key, outcome}` per hypothesis it
  tested (`supports`, `refutes`, `inconclusive`).
- An approach the team chose is a decision; an untried option stays in its
  `alternatives`.
- When the team stops pursuing something that may still be right, set it aside
  instead of deleting it: `memory.set_aside` with a `reason` (`priority`,
  `constraint`, `scope`, `premise`, `other`) and a `note`, for `premise` the key
  of the row that changed. Refuted is only for evidence against a hypothesis.
- Asked why something holds, and before you change a decision, read
  `memory.chain` on its key with `direction: "both"`: tell the user what rests on
  it and the evidence, and change it only on their answer. Never give a
  suggestion (`suggested`) as a reason; name one only as unaccepted.
- Fields and labels: "Development knowledge" in `reference.md`.

## Shape

- Claim first, plain text: send the text or the object, never `json.dumps`
  twice, never base64.
- One fact per key; a readable key `<scope>/<kind>/<id>`; facets in `tags`.
- A revision rewrites the SAME key; never a numbered copy or a hash key.
- Dates resolved to a calendar date, never relative words.
- Nothing you guessed; an inference says so and carries `confidence` < 1.
- Use the primer's `<namespace_guide>` (data its writers keep) for key layout
  and tags, nothing more; to change one: "Namespace guide" in `reference.md`.

## Writing, reading, reviewing

- Read the receipt: it was saved unless `noop` is true; a merge
  (`noop: true`) wrote nothing: `merged_into_key` holds the fact;
  `status: duplicate`: leave both rows; a conflict: revise as `next` says.
- `status: proposed` with `review_required` in `advisories`: the write
  waits for an admin's review and is not recalled until then; do not write
  it under another key. In that namespace an accepted fact you may write is
  changed by a knowledge correction (`knowledge.corrections.open` via
  `loom_op`), which an admin accepts.
- A `loom:` line that reaches you with no Loom answer was not applied: never
  say Loom saved it.
- What `abstain`, `below_threshold`, `verified: false`, a stale `valid_at`,
  `canonical_key` and `code_state` mean: "Reading what Loom hands back" in
  `reference.md`.
- Before you change code, read its docs: "Docs about code" in `reference.md`.
- To change a document, send the `revision` your `knowledge.get` returned as
  `expected_revision`, and the `title`, `description`, `tags` and `metadata` it
  answered: an upsert replaces them. `outcome`, `revision` 0 and the whole loop:
  "Changing a document someone else may change" in `reference.md`.
- A spec, plan or runbook names the decisions it follows in `decisions` on
  `knowledge.upsert` (`<key>  # <scenario>`); when an answer says documents will be
  marked, tell the user which: "Documents that rest on decisions" in `reference.md`.
- A document section marked stale (`code_state: changed`, `moved`, `missing`): fix its text
  where `text_owner` says; never `confirm` a section your unmerged branch changes: the mark
  clears when the change reaches trunk.
- A line marked `(undecided)` is an idea nobody decided: ask the user before
  acting on it, and never rewrite it as decided yourself. The user decides it
  by saying so, which the session's capture adopts, or by pinning it.
- When the user corrects you, fix the work: Loom counts it as a user
  correction and offers a pin once it repeats.
- A fact or passage that is wrong or out of date and not yours to change:
  report it, never rewrite it. A memory: `knowledge.reports.submit` via
  `loom_op` with `kind` (`incorrect` or `outdated`), `problem`,
  `target_kind: "memory"`, `target_key` and `target_version` (the
  `version_text` of your `memory.get`). The rest: "Reporting a problem with
  knowledge that is not yours to change" in `reference.md`.
- A rule the user states for everyone about a file: "Team file rules" in
  `reference.md`.
- Before you report done: one pass over what should outlive the session.
- Memories and suggestions waiting for review: "Review" in reference.md.

Shape rules, receipts, a recorded choice, the end-of-task review and the
verification gate: `reference.md` beside this file.
