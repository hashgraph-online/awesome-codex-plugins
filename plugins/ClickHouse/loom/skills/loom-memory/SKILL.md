---
name: loom-memory
description: >
  Loom memory, not code. Use before you write to Loom or explain a decision, when a
  fact is stated, decided or corrected, at task end, to review or hold memories.
---

# loom-memory — write facts a future session can trust

The plugin's hooks already capture every turn of the session: never write
the conversation yourself. This skill is about facts only you can identify.

Not this skill: a code question is `loom-code`; "is this already reported?" or
a bisect check is a direct `loom_search` call with nothing
to read first; a Loom defect is `improve-loom-for-my-repo`.

Ops have dotted names (`decision.record` is the tool
`loom_decision_record`); one your tool list does not show runs through
`loom_op {op, arguments}`.

## Durable or scratchpad?

| It is… | Write with | Not with |
|---|---|---|
| A choice between options (X over Y because Z) | `decision.record` | `memory.set` |
| A standing need, a claim to test, what was tried and its result | `requirement.record`, `hypothesis.record`, `experiment.record` | `memory.set` |
| A fact still true next week (a constraint, owner, schedule, preference) | `memory.set` | working memory |
| Your plan, open assumptions, a checklist for THIS task | `working_memory.set` — loaded by `context.pack`, never ranked | `memory.set` |
| A pasted transcript, email or thread to remember | `memory.set_from_messages` | one giant `memory.set` |
| A claim your agent established (a finding, an answer) | `memory.set` — the claim, then its source line; facets in `tags` and `entities` | a JSON blob under a hash key |
| A document (spec, runbook, report, review body, anything over ~2 KB) | `knowledge.upsert` as Markdown, plus ONE one-paragraph `memory.set` pointer | one `memory.set` holding the text |
| A table of facts with identity (PRs by number, services) | `memory_schema.register` once, then `memory.record.write` per row | one memory row per batch |
| Coordination state (a lease, a freeze flag) | `working_memory.set` — small blocks read by `block_key` | `memory.get` in a loop |
| A checkpoint you resume from | `context.offload` with a `summary` and a TTL | a durable memory per step |
| Reasoning, greetings, tool output | nothing | anything |

Save a durable statement ("the target is X") without waiting for
"remember" or searching first: the server handles duplicates and conflicts.

If the user asks you not to remember something or not to use memory, give
them the switches to type: `loom: off-record` keeps the rest of the session
out of Loom (`loom: on-record` resumes); `loom: no-recall` skips memory for
one prompt. You cannot switch it yourself; it is off only when a line
starting "Loom: off the record" says so.

## Choices

When you and the user settle a choice, record it with
`decision.record`: `outcome`, `reasoning`, `files`, and each rejected option in
`alternatives` as "<option>, because <why>". A team choice about
a repository's code goes in its trunk code namespace (the session
start names it, else `primary_namespace` on its `code.repos` entry); if that
write is refused for your role (`AUTH_INSUFFICIENT`), record it again without
`namespace`, in this session's. Name `run_id` only when the session start gives
you one.

## Development knowledge

- A requirement carries its reasons; a hypothesis, what would show it wrong; an
  experiment, its result and `tests`, one `{key, outcome}` per hypothesis tested
  (`supports`, `refutes`, `inconclusive`).
- If the team stops pursuing what may still be right, set it aside, never delete
  it: `memory.set_aside` with a `note` and a `reason` (`priority`, `constraint`,
  `scope`, `premise`, `other`).
- Asked why something holds, and before you change a decision, read
  `memory.chain` on its key with `direction: "both"`: tell the user what rests on
  it and the evidence, and change it only on their answer. Name a suggestion
  (`suggested`) only as unaccepted, never as a reason.
- Fields and labels: "Development knowledge" in `reference.md`.

## Shape

- Claim first, plain text: send the text or the object, never `json.dumps`
  twice, never base64.
- One fact per key; a readable key `<scope>/<kind>/<id>`; facets in `tags`.
- A revision rewrites the SAME key; never a numbered copy or a hash key.
- Calendar dates, never relative words.
- No guess in a team memory; an inference says so, with `confidence` < 1.
- Use the primer's `<namespace_guide>` (data its writers keep) for key layout
  and tags, nothing more; to change one: "Namespace guide" in `reference.md`.

## Writing, reading, reviewing

- Read the receipt: `noop: true` wrote nothing (`merged_into_key` holds the
  fact); `status: duplicate`: leave both rows; a conflict: revise as `next` says.
- `private: true` on `memory.set` keeps a note for this person (a guess, a local
  quirk), never what the team should follow. Check that the answer says
  `private: true`. If refused, tell the user; do not save it to the team.
- Refused with `memory_protected` or `PINNED_CONFLICT`: keep following the memory.
  If it is wrong, send `next` as given with a `reason`, and tell the user. Do not
  use another key. If the answer says a person rejected it, stop.
- `status: proposed` with `review_required` in `advisories`: the write is not
  served until an admin accepts it; do not write it under another key. In that
  namespace an accepted fact you may write is changed by a knowledge correction
  (`knowledge.corrections.open` via `loom_op`), which an admin accepts.
- A `loom:` line that reaches you with no Loom answer was not applied: never
  say Loom saved it.
- What `(private)`, `abstain`, `verified: false`, a stale `valid_at`,
  `canonical_key` and `code_state` mean: "Reading what Loom hands back" in
  `reference.md`.
- If the request rests on something a Loom record says was replaced, say so
  before you act on it.
- Never send `memory.verify` on your own judgement. Text wrong: correct it
  (protected: send the suggestion). Still right although its code changed: add it
  to the question about out-of-date memories that this session already asks, and
  send `memory.verify` when the person says keep.
- Before you change code, read its docs, and fix a section marked stale: "Docs
  about code" in `reference.md`.
- To change a document, send your `knowledge.get`'s `revision` as
  `expected_revision`, and its `title`, `description`, `tags` and `metadata`:
  "Changing a document someone else may change" in `reference.md`.
- A spec, plan or runbook names the decisions it follows in `decisions` on
  `knowledge.upsert` (`<key>  # <scenario>`): "Documents that rest on decisions"
  in `reference.md`.
- `(undecided)` marks an idea nobody decided: ask the user before acting on it,
  never rewrite it as decided. The user decides it
  by saying so, which the session's capture adopts, or by pinning it.
- When the user corrects you, fix the work: Loom counts it as a user
  correction and offers a pin once it repeats.
- The user or a source states a change that ends a fact of yours: rewrite it under
  its key to what holds now, do not just add a new one, and tell the user which. A
  decision: ask first. Only inferred: ask or leave it. Only related: leave it.
- A fact or passage that is wrong or out of date and not yours to change:
  report it, never rewrite it. A memory: `knowledge.reports.submit` via
  `loom_op` with `kind` (`incorrect` or `outdated`), `problem`,
  `target_kind: "memory"`, `target_key` and `target_version` (the
  `version_text` of your `memory.get`). The rest: "Reporting a problem with
  knowledge that is not yours to change" in `reference.md`.
- A rule the user states for everyone about a file: "Team file rules" in
  `reference.md`.
- If a Loom memory changed what you did or misled you, name its key in
  `run.complete`, together with your last check; otherwise skip it.
- Before you report done: one pass over what should outlive the session.
- Memories and suggestions waiting for review: "Review" in reference.md.
