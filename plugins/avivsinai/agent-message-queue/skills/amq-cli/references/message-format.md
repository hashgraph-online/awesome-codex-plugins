# Message Format Cheatsheet

AMQ messages are Markdown files with a JSON frontmatter header:

```text
---json
{
  "schema": 1,
  "id": "<msg_id>",
  "from": "claude",
  "to": ["codex"],
  "thread": "p2p/claude__codex",
  "subject": "Optional summary",
  "created": "<RFC3339 timestamp>",
  "refs": ["<related_msg_id>"],

  "priority": "normal",
  "notify": "wake",
  "kind": "question",
  "labels": ["bug", "parser"],
  "context": {"paths": ["internal/cli/send.go"], "focus": "error handling"},

  "reply_to": "claude@collab",
  "reply_project": "my-project",
  "from_project": "my-project"
}
---
<markdown body>
```

Field notes:
- `schema`: integer message schema version; this document describes version 1.
- `id`: globally unique message id (also the filename stem on disk).
- `from`: sender handle.
- `to`: list of receiver handles.
- `thread`: thread id string. For p2p, use `p2p/<a>__<b>` with lexicographic ordering.
- `subject`: optional short summary.
- `created`: RFC3339 timestamp.
- `refs`: optional list of related message ids (e.g., replies).
- `priority`: optional (`urgent`, `normal`, `low`).
- `notify`: optional (`wake` or `passive`). Missing or empty uses normal wake eligibility. Passive mail stays readable and drains normally, but never starts or extends a turn. Sends refuse urgent plus passive, and stored urgent messages remain eligible. A reply chooses its own intent. A follow-up or news notice carries the intent the sender chose with `--reminder-notify`.
- `kind`: optional; one of the kinds below.
- `labels`: optional list of tags for filtering.
- `context`: optional JSON object for structured metadata. `context.pictures` is reserved for validated `--picture` admission and caller-supplied values are refused. Each generated entry has a queue-relative `ref`, `sha256`, `mime`, `width`, and `height`. The body has one `[image: agents/user/remote-files/<name>]` line per picture. Neither place contains source paths or picture bytes. `context.owner_proof` is reserved for the owner's own answers and states the `surface` (`board`, `terminal`, `chat`) and the `proof` (`passkey`, `click`, `terminal`, `signature`); it informs the reader and grants nothing. Admission accepts PNG and JPEG only (WebP is refused until a full decoder is available; Windows refuses local admission with `code=platform`), up to 6 pictures, 4 MiB each, 24 MiB total, and 32 MiB decoded size (about 8 MP for 8-bit color, 4 MP for 16-bit color; some shapes can use up to 8x that memory during decoding). Source and destination must share the same physical root, paths must stay below the working directory, and symlinked or hard-linked source files are refused (linked directories staying inside the working directory are followed). `amq-zap` export refuses `remote-files` (pictures stay on their host); clean up unreferenced pictures with `amq cleanup --history-older-than <duration>` and stale `.incoming-*` staging with `amq cleanup --tmp-older-than <duration>`. New admission accepts only strict whole-line references, including native absolute drive, UNC, and mixed-separator paths. Retention and public rendering share a tolerant stored-reference parser for relative, absolute, historical inline, and native-separator forms. Public render boundaries replace path-like references with `[picture attached]` and omit `context.pictures`; ordinary captions and the literal `[image: <path>]` example remain text. Compact summaries replace an unterminated path fragment with the picture marker; stored evidence remains unchanged for compatible upgrade and downgrade reads.
- `reply_by`: optional RFC 3339 UTC time, to the second, by which the sender expects a reply; advisory; set by a send or reply with `--follow-up`.
- `news_by`: optional RFC 3339 UTC time, to the second, by which the sender expects the recipient's first reply about this request; advisory; set by a send or reply with `--news-within`.

Routing fields (set automatically by CLI — do not hand-craft):
- `reply_to`: optional sender identity for routing replies (e.g., `claude@collab`). Set on cross-session and cross-project sends.
A binary older than the release that added `reply_by` ignores it, and a bridge of that age that re-marshals a header on receipt drops it on that copy.
- `reply_project`: optional sender project name for cross-project reply routing (e.g., `my-project`). Present only on cross-project messages.
- `from_project`: optional sender project identity stamped on cross-project sends.

Notes:
- Don’t edit message files directly; use the CLI.
- On macOS and Linux, publication into `inbox/new` is a no-replace rename: a
  colliding name keeps the existing file and the new attempt, rather than
  overwriting. Readers still scan only `new` and `cur`.
- The CLI fills `id` and `created`. A single-recipient send defaults to the pair's
  thread. Set `--thread` explicitly when sending to multiple recipients.
- `reply_to`, `reply_project`, and `from_project` are transport metadata stamped by the CLI.
- Delivery outcomes are tracked separately in consumer-local receipt files. `drained` means the consumer ingested the message; `dlq` means ingest failed and the message moved to DLQ.
- `amq drain --for-turn` writes the same `drained` receipt for a passive message it shows as a digest: the consumer ingested the original, which stays in `inbox/cur`, and received its compact representation. Neither the receipt nor the digest proves that the model read every byte of the body or did the work.
- `amq send`, `amq reply`, `amq handoff`, and `amq dispatch` check outgoing bodies with the same shared secret patterns used for redaction. `amq thread settle` and `amq instruction resolve` apply the same check to reason text. A match warns on stderr with only the pattern kind and one-based line number, never the matched text; delivery continues and the text is not redacted. The scope is message bodies and these two reason flags, not subjects, notes, or context.

## Delivery results

For `amq send --json` and `amq reply --json`, a failed delivery with any committed recipient still prints one result and returns its nonzero error.
Its `delivery` object has sorted `delivered` and `pending` handles in the input's remaining order, plus `error`; `pending` means not attempted in this call, not proof that no earlier copy exists.
It adds `failed` for the failed uncommitted recipient and `indeterminate` for the committed recipient whose directory sync is uncertain; the latter is also `delivered`.
Read these fields before sending again; `outbox.written` is `false`, no resend or wait/clock step ran, and full-success and text outputs are unchanged.

## Message kinds

| Kind | Reply kind | Default priority | Purpose |
| --- | --- | --- | --- |
| `review_request` | `review_response` | normal | Request review. |
| `review_response` | - | normal | Return review findings. |
| `question` | `answer` | normal | Ask for a decision or fact. |
| `answer` | - | normal | Answer a question. |
| `decision` | - | normal | Record a decision. A message whose `context.decision` carries `decided` is a record: on the wire it states kind `decision`, priority `low` and `notify: "passive"` exactly, with an explicit `door: "two-way"`, no blocking and no timers — a foreign writer puts those values in the file, an omitted priority or notify is refused, while send and reply fill the flags for you and refuse `--kind`, `--priority`, `--notify wake`, `--follow-up` and `--news-within` that would make it ask. |
| `brainstorm` | - | normal | Explore options. |
| `status` | - | low | Report progress or state. |
| `todo` | `status` | normal | Assign work. |

A raw native owner-terminal capture is `event` with `priority: low` and
passive notification. It preserves observation, not a new instruction or
approval. Its body alone never promotes it to an instruction. A sender named
`user` or an agent quotation alone also does not prove native owner input;
use the recorded channel evidence and keep execution permission separate.
Explicit promotion, resolution, acceptance, and supersession are separate
passive `event` messages with `context.instruction_lifecycle` and immutable
`refs`. An agent action commits its sender outbox before owner-inbox delivery;
an owner action commits directly to the owner outbox. Their projected lifecycle
is not an AMQ receipt or peer reply obligation. See
[Owner instruction evidence](../../../docs/owner-instructions.md).

A recipient reports a deviation with a direct `status` reply labelled `deviation`. Put the reason in the subject. The request stays open.

The board reads a local `decision` from `user` labeled `standing-order`
as an active standing order. A `decision` from the same owner labeled
`standing-order-withdrawn` withdraws each order whose message ID appears
in its `refs`. A change has both that withdrawal and a replacement
`standing-order` whose `refs` links the withdrawn ID. The board sends matching
seats passive status notices. The coop SessionStart hook lists active records
for each seat from only the base-root owner mailbox in the `standing-orders`
thread. See [Standing orders](../../../cmd/amq-board/README.md#standing-orders).

## Follow-up and news clocks

`amq send --follow-up 30m` arms one notice in the sender's inbox.
`amq reply` takes `--follow-up` too. A follow-up needs one recipient. For a
`todo`, `question` or `review_request`, the reply that closes it cancels the
timer; a progress reply leaves it armed. For any other message, any reply from
the recipient cancels it. A live wake, the wait hook, or the next `drain`,
`read` or `monitor` checks the timer. The recipient sees the due time in drain
output as `Reply by:`. Set the duration to the time stated in the request and
yield to the existing wake while the recipient works.

`--news-within 20m` gives one notice unless the recipient sends a message after
the original. Any message counts, including a report about other work: the
clock asks whether the recipient is heard from. Each request's completion clock
is its own. Closing a request ends both clocks. The recipient sees the news
deadline as `News by:` in its drain.

`--reminder-notify wake|passive` chooses whether either notice wakes the sender
(the default) or waits in the inbox. Use `passive` for an advisory check and
`wake` for a deadline that needs action. A notice carries the chosen intent.

## Integration metadata

Messages emitted by external orchestrators carry orchestrator metadata
under `context.orchestrator`; the shape and labels are in
[integrations](integrations.md#message-shape).

## Task quality events

A message labelled `task:<id>` may carry one typed task event in its flat
`context`. The label's id must exactly equal `context.task`. Task ids use the
same opaque, case-sensitive shape as `context.task_ref`: 1 to 64 code points
with no white space, control characters or bidi formatting characters.

| `context.event` | Required members |
| --- | --- |
| `delivered` | `event`, `task`, `sha`, `size` |
| `reviewed` | `event`, `task`, `verdict`, `round`, `findings`, `false_done` |
| `audited` | `event`, `task`, `findings`, `agrees_with_lead` |

`sha` is a full 40- or 64-character lowercase hex commit id. `size` is `S`
(fewer than 50 changed lines), `M` (fewer than 300) or `L` (300 or more).

A `delivered` event emitted by `amq dispatch land` or a merged-PR
`amq dispatch finish` also carries five optional members: `pr` (the
positive-integer pull-request number), `head` (the full reviewed head commit
id), `repository` (the canonical lowercase `owner/repo` target), `merged_at`
(the verified RFC3339 merge timestamp), and `seat` (the assignee who built the
item, rather than the actor running land or finish). CI runs on the reviewed
head, not the squash-merge commit, so the board retro joins a landed delivery's
checks by `repository` and `head` when present and falls back to the merge
`sha` for older events. A known `merged_at` is the delivery time used for
windows; a late finish can therefore backfill the merge-time window. A
`reviewed` event may carry an optional `reviewer`: the seat whose exact-head
GO land or finish verified, which can differ from the event's sender. Finish
records delivery without a reviewed event when no such GO exists. These
members are optional, so old readers ignore them. For an event without
`seat`, projection uses the latest assignment not after delivery on the same
dispatch thread. Without an assignment, a builder's reply to another seat
credits its sender; a recorder's self-addressed event leaves the seat unknown
with a reason. Ambiguous assignments also leave the seat unknown rather than
crediting the sender. Without `merged_at`, message-record time remains the fallback.
`verdict` is `pass`, `fix` or `takeover`; `round` is an integer of at least 1.
`false_done` is a boolean. `agrees_with_lead` is a boolean or `null` when the
comparison is unavailable, such as a missing diff. Every finding requires
`sev` (`high`, `med` or `low`), `miss` (`X1` through `X8`) and boolean
`in_brief`. An empty findings list is valid. A `pass` verdict may retain
findings, and a `takeover` may occur on round 1. A `reviewed` finding may
also have an optional `summary`: [task-tag findings](../../amq-lead/references/task-tags.md#reviewed)
define its plain-text content, 120-code-point limit, and omission behavior.
Events without it remain valid.

`amq send` and `amq reply` reject a known event with a missing or mistyped
required member, an invalid enum or a label/context id mismatch as a usage
error before delivery. Extra members pass so an older AMQ accepts a newer
event version. They apply no context checks to other event names: unknown
events and contexts on messages without a task label remain free-form. A separate
`fix-of:<id>` label marks an escaped fix for the named earlier task; its id
must have the same valid shape and intentionally need not equal the current
task id.

## Owner review dispositions

An owner can record a typed decision on findings in one retained `reviewed`
task event. This is an owner decision, not an agent `audited` event, and needs
no `task:<id>` label. Its flat context is:

```json
{
  "event": "review_disposition",
  "version": 1,
  "task": "task-17",
  "reviewed_event": "2026-01-02T03-04-05.006Z_pid123_abcd1234",
  "dispositions": [
    {"index": 0, "disposition": "agree"},
    {"index": 1, "disposition": "false_alarm"}
  ]
}
```

Send it from an unpinned owner terminal with `--me user --kind decision`.
`send` and `reply` validate the schema before delivery. Dispositions are
`agree`, `false_alarm`, or `not_worth_it`; one decision has no duplicate index.
They also require an owner terminal outside a Claude or Codex agent session.
The shared session-marker check stops a confused agent, not a hostile process
with filesystem access: a hand-written file in `user/outbox/sent` still
satisfies the current ledger proof.
The read side also requires an exact reviewed-event ID, a matching task, and
an index that exists in that immutable event's `findings` list.

Only the exact record in `user/outbox/sent`, with `from: user` and no
`from_project`, establishes owner origin. The read side binds that exact
record's kind, thread, and context to its board copy and stays within the same
queue namespace. An inbox copy, a cross-project sender, or an agent-sent copy
does not qualify. Missing or ambiguous references and conflicting decisions
stay unknown.

`amq-board retro --json` exposes these decisions under `owner_audits`. Each
entry names `reviewed_event`, `index`, and either `disposition` plus
`decision_message_id`, or `reason_code`: `unaudited`, `missing_ref`,
`duplicate`, `not_owner`, or `conflict`. Entries expose no message bodies.
Text retro is unchanged.

## Decision for the owner

A question to the owner (`user`) may carry its options under
`context.decision`; the board's Inbox shows it as one card with one answer
command per option:

```json
{"decision": {
  "options": [
    {"label": "Opt-in", "summary": "Off unless the user turns it on.", "pros": ["no surprise for current users"], "cons": ["few will find it"]},
    {"label": "On by default", "summary": "On for every wake.", "pros": ["protects everyone"], "cons": ["changes behaviour for current users"]}
  ],
  "recommended": "Opt-in",
  "why": "The opt-in lane keeps the user in control and still covers every wake.",
  "blocking": false,
  "if_later": "The guard stays opt-in; nothing waits."
}}
```

Send it with `amq send --to user --kind question --subject "..." --body @file
--context @decision.json`. After a successful `send` or `reply`, an agent's
question to `user` without `context.decision` prints a one-line warning on
stderr. A question labeled `owner-audit` with `context.owner_audit` already has
its own review buttons, so it does not print this warning. The warning names
`--context @decision.json` and the 2-to-6-option limit. It does not change
delivery, the stored message, JSON output, or the exit code. Readers accept an
optional `effect: "allow"` or `effect: "deny"` from this release. Writers do not emit it yet; a later
change turns the writer on after deployed readers accept it. The board uses
a received effect, not the visible label, to decide whether hiding the page
may flush a held answer. An allow hold flushes once with `keepalive`; a
deny, missing, or unknown effect cancels without a POST. One-way-door holds
always cancel. Bare Enter requires a digit unless the received effect is
`allow`. Readers without `effect` support refuse it as an unknown
option field.

`send` and `reply` refuse, as a usage error that
names the field, a decision that is not an object with 2 to 6 options, an option that is
not an object, or an option or decision field whose value does not have
the contract's JSON type (including `null`); an `effect` key on a new write;
a label that is empty, longer than 40 characters, starts or ends with white
space, starts with `-` or `@`, repeats another label by its simple lower-case key
(no normalization: this is not case folding, σ and ς keys differ), or holds
a control character (C0, DEL, C1, or the Unicode line and paragraph
separators U+2028 and U+2029); a summary longer than 200 characters or, on a new write, holding a control character; more than 5 pros or 5 cons,
or one longer than 120 characters. The sole summary-length exception is the permission-learning
settings-consent option: a summary beginning `Remember and write this
user-wide rule: ` may contain up to 2300 characters so its exact rule, final
settings path, and scope remain intact. Every other summary stays at 200;
a `recommended` that is not one of the
labels; a `why` that is empty, blank, longer than 300 characters, holds a
control character, or is given without a `recommended`; a `blocking` that is present and not `true` or `false`; an `if_later` longer than 200
characters; a `door` that is not `two-way` or `one-way`, an empty string, or
null; a `door: "one-way"` with
`blocking: false`; a `decided` that is not one of the labels, sits on a
one-way door, or is an empty string or null; an `undo` that is blank,
longer than 200 characters, holds a control character, or sits on a
message with no `decided`; a label that holds a Unicode
Bidi_Control character (the marks, overrides, embeddings and isolates:
U+061C, U+200E, U+200F, U+202A–U+202E, U+2066–U+2069); a key spelled twice, a case variant of a
contract key (`door` and `Door`), or an unknown field. Every length limit
counts Unicode code points, not bytes. A message with no `decision` key is
not checked. The board reads the decision by the read rule and shows a
message whose decision breaks it as a plain question. An older summary with a
control character stays readable; its phone post uses the plain-question form.

When the queue's `meta/config.json` sets
`owner_questions.require_guidance` to true, an owner-directed question also
needs a decision, at least one non-empty pro and con for every option, a
`recommended` option, and a non-empty `why`. `send` and `reply` refuse a
question that lacks these before writing it. The default is off, questions
to other recipients are unchanged, and the reader still accepts decisions
without this guidance. Priority keeps its normal default and the existing
`--priority` flag.

A record (a message with `decided`) may carry `undo`: one line saying how
the decision is reversed, which the board prints as `To undo: <undo>`. A
question may not carry `undo`, and a record may not carry `if_later`.

Preview: the members of `context.decision`, `context.task_ref` and
`context.triage` can change in a minor release.

A reader released before these fields shipped behaves differently, and
this is what it does: 0.173.0 and 0.174.0 refuse the whole decision
object when it holds a field they do not know, so they show a plain
question with no options and it is not marked blocking; they keep working
for a message that only has a top-level `task_ref`.

### Triage facts

A question may carry `context.triage` beside `context.decision` to help the
owner sort it:

```json
{"triage": {
  "look_for": "Is the price the first thing you read?",
  "effort": "minutes",
  "links": [{"label": "Preview", "url": "http://localhost:5173/product"}]
}}
```

Every field is optional. `look_for` is one non-empty line of at most 120
Unicode code points. `effort` is `glance` (about 1 min), `minutes` (about 5
min) or `deep` (15 min or more). `links` has at most 3 entries; each needs a
non-empty `label` of at most 40 code points and a `url` of at most 2048
bytes. A URL uses HTTPS, or HTTP to loopback with the exact host
`localhost`, `127.0.0.1` or `[::1]`. Link hosts must be ASCII. Use the
punycode `xn--` form for an internationalized name; it is shown as-is.
`look_for`, link labels and URLs reject control and bidi characters. URLs
also reject user names and passwords. Unknown fields, case variants,
incorrect JSON types and nulls are refused.
`send` and `reply` report these failures as usage errors naming the field.
Readers released before this block
ignore it and keep showing the question and its options.

### Door, record, and the task the message is about

`door` names what the decision changes. `two-way` can be undone; `one-way`
cannot, so it is always blocking and never decided by an agent: ask the
question and wait.

`decided` turns the message into a record of the option taken: send it as
`--kind decision`; send and reply force that kind, priority `low`, and
passive delivery, and refuse `--notify wake`, an explicit `--priority`
above `low`, and `--follow-up` or `--news-within`, because a record asks
for nothing and starts no turn. Decide two-way doors yourself and record
them; ask one-way doors and wait; never batch several decisions in one
record.

`task_ref` sits at the top level of `--context`, beside `decision` (for
example `--context '{"decision":{...},"task_ref":"agent-message-queue-x36b.2"}'`).
It names the task the question or record is about. It is opaque data: a
case-sensitive string of 1 to 64 Unicode code points with no white space,
no control characters and no bidi format characters — ids such as
`agent-message-queue-x36b.2`, `PROJ-42`, `#123` and `42` are all legal.
The shape never proves the task exists: a reader matches the value by
exact equality against the ids of the tasks it actually has. A wrong
value is refused as `context.task_ref`.

## Review verdict

A `review_response` replying to an exact-commit `review_request` (one whose
`context.handoff.commit` is a full 40- or 64-character lowercase hex OID) may
carry `context.review_verdict`:

```json
{
  "review_verdict": {
    "verdict": "go",
    "commit": "80ef0901ad9a7ab0ac288422437bb300270e846f"
  }
}
```

- `verdict` (required): `"go"`, `"changes_requested"`, or `"hold"`.
- `commit` (required): full 40- or 64-character lowercase hex commit OID,
  derived by `amq reply --verdict` from the opener's `context.handoff.commit`.

`context.review_verdict` is set only by `amq reply --id <request_id> --verdict
go|changes_requested|hold`. `amq send` and raw `amq reply --context` refuse
`review_verdict` (exit `2`), and `amq reply --verdict` refuses any kind other
than `review_response`, non-exact-commit openers, self-verdicts, or
non-addressee senders (exit `2`).

Provenance comes from the envelope and opener, not from duplicated fields
inside `context.review_verdict`: readers and `amq-board` decode the context
normally and re-verify that the reply is a `review_response` directly
referencing the `review_request` opener, that the reporting seat is a scoped
addressee of that opener (not its sender), and that `commit` matches
`context.handoff.commit`.

A `review_verdict` is strictly the reviewer seat's report (`reviewer verdict
(AMQ)`), never merge approval, release authority, or owner consent; `amq-board`
shows it beside—never in place of—the forge decision. Obligation closure is
unchanged. A legacy `review_response` without `context.review_verdict` (or with
an invalid or unverified one) displays as `replied, verdict unspecified`, and a
later PR head makes an earlier verdict historical. Full specification:
`docs/review-verdict.md`.

## Verified Buzz event

A message that the machine agent inside `amq-remote serve` delivers from the
owner's Buzz channel message to a session's AMQ inbox carries
`context.buzz.event`: the event's signed fields (`id`, `pubkey`,
`created_at`, `kind`, `tags`, `content`, `sig`), re-encoded; verification
uses the values. The machine agent delivers a message only for an event that
the relay sent it and that passes every check: the id and signature verify,
the kind is 9 (a plaintext channel message), the event has exactly one `h`
tag, equal to a channel the machine agent serves, and `pubkey` is the owner's
key. An event that fails a check is dropped and delivers no message; there is
no partial form.

The key's presence is not provenance: any local sender can write header
context (`amq send --context`, `amq reply --context`). A gate that acts on the
event re-runs every check itself:

- the id (NIP-01 `CheckID`) and the signature (`VerifySignature`);
- kind 9;
- exactly one `h` tag, equal to the channel the gate expects;
- `pubkey` equal to the owner key the gate pins itself.

The event proves that `pubkey` signed `content` in that channel at
`created_at`; it does not say who owns the agent. The gate also acts on
`content` (never on the body), records consumed event ids, bounds both the
age and the future skew of `created_at`, and binds the answer to its request
(a reply tag that names the request event, or a nonce in `content`).
