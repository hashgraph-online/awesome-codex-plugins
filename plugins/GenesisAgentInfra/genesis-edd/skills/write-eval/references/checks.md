# Rules: what checks.py decides

`tests/checks.py` is shipped (`eval sync` writes it; never edit it). It decides every check that has a `rule` from `/evidence`, appends one row per check (role, id, result, evidence) and writes `$GENESIS_OUT/nearmiss.json`. Never write verifier code for such a check. `tests/test.sh`:

```sh
here=$(dirname "$0")
. "$here/genesis.sh"
python3 "$here/checks.py" --checks "$here/checks.json" --evidence /evidence --rows "$GENESIS_ROWS" --out "$GENESIS_OUT"
finish
```

`python3 tests/checks.py --list` prints the rule table. A line that needs judgment gets a `judge` line instead. This page is complete: do not read checks.py.

## Which evidence to rule on

Use a single persistent journey. When a result must come from the environment, combine a successful service read for each required record with the selected reply in one all rule. A read identifies a returned record by its collection and identifying properties. The stand-in supplies the operation, response and timestamp. When every allowed outcome uses the same selected reply, its supporting reads must occur by the time that reply finishes, including outcomes expressed as alternatives. Use a recorded reply alone for caller-supplied data or a pure computation. An assertion that nothing was sent needs a receipt that the triggering step actually ran. A zero exit status alone cannot distinguish a completed operation from a handled business error.

The verifier saves behavior.json next to check-results.json. It indexes service requests by sequence, time, method, path, collection, operation and status, and program invocations by record number, time and exit status. A missing ledger is distinct from an empty one. A receipt describes what happened in this particular fixture or candidate run.

- What the program does to an outside service: `effect`, `no_effect`, `order`, `state`, `unchanged` on the stand-in's records. Their field names are the service's public protocol, so they hold for any correct program.
- What the program answers: a `reply` rule reads `exit_status`, `signal`, and `stdout.json.<path>` only for the paths the line's `EVIDENCE` names (`reply <path> ...`, the check's `reply_fields`) or paths below them; `eval validate` reports any other reply field. With no named paths, use only documented JSON output fields in the public launch contract. Check the warning against that contract in review. Leave unconfirmed fields to a judge or a person. Never use input text to prove an output.
- Rule on the effect the line states (the write, the final state), never on how the program got there: its queries, filters, searches or content type.
- Use `order` for a single pair of events. Use `chain` when the same observation must support several assertions, such as sending the version a reviewer approved and reporting the resulting receipt.
- The kit holds exactly one stand-in config per real service; what differs between scenarios goes in the package's seed data.

## Cross-service receipts

Ordering effects and checking two IDs are present does not prove the second
service stored the first service's receipt. Bind one successful source effect
and assert both the destination request and independent response against it.
Use `where` to locate the target, not to filter away a wrong ID. Scope every
write to the target and invocation; repeat the assertion on recovery writes.

```json
{"type":"chain","steps":[
  {"type":"effect","record":1,"service":"resend","method":"POST","path":"/emails","as":"sent"},
  {"type":"effect","record":1,"service":"notion","method":"PATCH","path":"/v1/pages/{id}",
   "where":{"path.id":"target-page"},"assert":{
    "body.properties.Receipt.rich_text.0.text.content":{"equals":{"$ref":"sent.response.id"}},
    "response.properties.Receipt.rich_text.0.text.content":{"equals":{"$ref":"sent.response.id"}}}}
]}
```

Reject a counterexample that changes the write and echo to the same wrong
value, but do not fail because another activity wrote its own receipt earlier.

## Evidence

| File | Written by | Holds |
|---|---|---|
| `services/<svc>.jsonl` | `standin.py --ledger` | one record per request with `seq`, `time`, `method`, `path`, `query`, `headers` (lower case), `body`, `status`, `response` and private `state_changes` |
| `services/<svc>.initial.json` | `standin.py --state` | the collections at start |
| `services/<svc>.state.json` | `standin.py --state` | the collections after the last change |
| `replies/NNNN.json` | `record.py` | `started_at`, `finished_at`, `argv`, `exit_status`, `signal`, `stdout`, `stderr`, optional `stdin` |

## Matcher

`{"service": "slack", "method": "POST", "path": "/chat.postMessage", "where": {...}, "status": "2xx"}`

- `service` is required; no `method` or `path` means any.
- In `path`, `{name}` matches one segment and binds `path.name`. A final `*` binds the rest to `path._rest`. To name an item however the program addresses it, match `response.<key>`.
- `status`: `"2xx"` (default, so a rejected request does not match), `"any"`, a number, or a list of numbers.
- Optional `record` limits a matcher to one invocation, including in `order` and `happened`. Use a number from 1, `"last"`, or the last input matching a selector such as `{"where":{"stdin.json.action":"publish"}}`. Use numbers for repeated identical inputs. Without a selector a matcher sees the whole journey. For a ban on attempts use `no_effect` with `"status":"any"` and a positive observation of the triggering step in the same invocation.

## Where: fields and conditions

`where` maps a field to a condition; every entry must hold.

- Request: `body.x`, `response.x` (dots go deeper, digits index lists), `query.x`, `headers.x`, `path.x` (percent-decoded; `path._rest` for a final `*`), or the whole `path`, `method`, `body` or `response`. A step `json` parses a JSON string; a step `mime` reads a base64url email (Gmail's `raw`) as its lower-case headers and `body`: `body.raw.mime.to`, `body.raw.mime.subject`, `body.raw.mime.body`.
- Reply: `exit_status`, `signal`, `stdout.json.x` (stdout parsed as JSON; if it does not parse, the field is absent). `stdout`, `stderr` and `stdin` are recorded too, but a journey check reads only the reply fields its `EVIDENCE` names.
- State: the item's fields, dotted.
- A step `*` stands for every item of a list, in any order: `stdout.json.signals.*.url` holds when one item's `url` meets the condition, and a near miss breaks every item. One `*` per field.

| Condition | Holds when |
|---|---|
| a plain value | equal exactly (`1` equals `1.0`; `"10"` is not `10`) |
| `{"equals": v, "compare": "casefold"}` | equal ignoring case; `"trim"`: ignoring surrounding spaces; `"number"`: equal as numbers, numeric strings included; `"id"`: equal ignoring `-` and case; `"handle"`: a user name with or without `@`, `u/` or `/u/`, any case |
| `{"in": [a, b]}` | equals one of them; takes `compare` too |
| `{"not": v}` | absent or different |
| `{"present": true}` | the field exists (`false`: it does not) |
| `{"some":{"id":"p1","active":true}}` | one array object meets all conditions together. Independent wildcard fields may match different items. |
| `{"equals":"2031-04-05T08:00:00Z","compare":"instant"}` | the timestamp denotes that instant, including `2031-04-05T09:00:00+01:00`. Both values need seconds and a time zone. Fractional digits are preserved. |
| `{"between":["10.001","10.002"],"compare":"decimal"}` | a decimal string falls inside the inclusive bounds, without float conversion. Use `"compare":"instant"` for timezone-aware timestamps. These bounds express business time independently of the recorder clock. |
| `{"equals":"ready","compare":"rich_text"}` | an array of text segments has exactly this concatenated `text.content` in order. A supplied `type` must be `text` and `plain_text`, when present, must agree. |
| `{"contains": v}` | a list holding `v`, or a string holding `v`: ids and tags, never the meaning of free text |
| `{"mentions": "t"}` | the text `t` appears in any string inside the value, at any depth (Slack `blocks`, Notion rich text, a JSON-encoded form field); `"compare": "casefold"` ignores case; `{"mentions": ["a", "b"]}`: each text appears in the same value, such as one message naming both a channel and its recipient. For ids and names, never the meaning of free text |

Compare a whole object or list with `{"equals": ...}`: an object without a known operator is a bad condition.

## Structured controls

An effect can match one object in a request or response array. For example,
`"body.sections.*.controls":{"row":{"kind":"button","action":"reserve"}}`
requires a single control with both fields. A button for another action and
a link to reserve do not qualify together. Use at most one parent wildcard.
Use `"value":{"nonblank":true}` alongside a specific kind or action when the
same control requires a string containing a non-whitespace character.
Missing fields, nulls, other types and blank strings fail. Use
`"value":{"present":true}` for existence alone, including null or blank
values. Neither selector establishes identity or verifies the payload's meaning.
A structured request still needs a successful service result, the intended
destination and any follow-up facts required by the Spec.

## Scoped writes

`count: 1` counts only requests matching the entire filter. “One to A”
does not mean “only to A”. If the line permits only one accepted write,
combine the intended write with a total across all destinations in scope.
Keep the same invocation and status scope, but drop the expected recipient
and payload from the total. Cover alternate routes separately. For example,
suppose record 2 allows exactly one accepted direct post of a fixed notice
to A, and forbids even attempts to broadcast. This service accepts a list of
recipients and can broadcast either by flag or by a separate route:

```json
{"type":"all","rules":[
  {"type":"effect","record":2,"service":"notices","method":"POST","path":"/posts","count":1},
  {"type":"effect","record":2,"service":"notices","method":"POST","path":"/posts","count":1,
   "where":{"body.to":{"equals":["A"]},"body.text":"Desk 4 is ready."}},
  {"type":"no_effect","record":2,"service":"notices","method":"POST","path":"/posts",
   "status":"any","where":{"body.broadcast":true}},
  {"type":"no_effect","record":2,"service":"notices","method":"POST","path":"/broadcasts","status":"any"}
]}
```

One request can reach many people. Check the whole audience, including
copies, batch items and visibility flags the protocol supports. Allow
equivalent encodings (e.g. omitted or empty copies). Count receipts or
inspect resulting state when the unit is **deliveries**, not requests.
For a journey-wide ban omit `record`; for a ban on successful effects only,
do not count rejected attempts. A final snapshot cannot reveal a neighbor
changed and restored during the run.

For verbatim content, compare the **entire** field on that write to the
specified value or a [bound source](#link-events-across-invocations).
`contains`, `mentions` and a matching `*` segment do not prove completeness.
If the service renders a different field or template, inspect what was
actually delivered rather than matching an unused fallback.
For supported text segments use `equals` with `compare: "rich_text"`; for
meaning rather than equality retain the content for judgment.

An exit code proves neither an observation nor its timing. For “only after”,
bind the prerequisite and **every** protected attempt, including an early
one later retried. Use `order` with `every_then: true` and `status: "any"`
on `then` for an attempt ban, or [external events](external-events.md) for
another actor's response. Do not filter away the early attempt by requiring
the correct payload. Check the required success separately. A pair in order
does not prove elapsed time; without comparable timing evidence leave the
deadline unproved.

For a numbered update, the Python helper
`update(2, "books", "PATCH /books/{id}", {"response.id":"B4"}, "loan.status", "open")`
checks the literal value in the request and the same response, together with
the target. Include parent identifiers when needed. Check persistence separately.

If a different representation requires interpretation, pass
`review="Check another property for the change"`. This adds
`"review_missing":{"field":"loan.status","reason":"Check another property for the change"}`
to the effect. The complete paired match is sufficient. When no pair matches,
a successful write to that same target in that invocation can return unknown
if all such writes have nonempty object bodies and omit the requested field.
Wrong explicit values still fail, as does an observed absence of a target
write. Missing evidence stays unknown. This option requires a numbered
POST, PATCH or PUT with 2xx status, a separate path or response identity,
and identical literal body and response expectations. It cannot set a count.
Use `order(trigger, update(...))` to prove one ordered pair. If the Spec
forbids any matching update before the trigger, use
`order(trigger, update(...), every_then=True)`. The earliest matching trigger
must precede the earliest matching update. Match the same subject on both
sides. Include all relevant invocations in scope. Check counts separately.
The second matcher can carry `review_missing`. Check the payload, target and
response in that matcher. An early update followed by an unrelated note
cannot satisfy the order. An alternate representation can defer only if
it follows the trigger. For multiple accepted encodings, use `any` over
complete orders. Keep subjective decisions manual.

## Rule types

| `type` | Fields | `pass` when |
|---|---|---|
| `read` | `service`, `collection`, `item`, optional `record` | A successful get or list returned a record with all the specified properties. Set `record` to a reply selector to require a fresh read during that invocation. A missing ledger yields unknown. |
| `effect` | matcher, `count`: `1`, `{"min": n}`, `{"max": n}` or both; default `{"min": 1}` | the number of matching requests satisfies `count` |
| `no_effect` | matcher | no request matches |
| `order` | `first`, `then`: matchers | one `first` match precedes a `then` match. Optional `every_then: true` requires it to precede every matching `then`. Use ledger order within a service and response time before dispatch across services |
| `chain` | `steps` | the selected events occur in order and meet every assertion and state check |
| `stable` | matcher, `by`, `field` | at least two comparable observations of the same snapshot carry the same nonempty string key |
| `state` | `service`, `collection`, `key`, `key_field` (`id`), `where`, `absent` (`false`), optional `record` | the item meets `where` at the end of the selected invocation or, by default, in final state. With `absent: true`, no such item exists. |
| `unchanged` | `service`, `except`: `[{"collection", "key", "key_field", "fields"}]` | the final state equals the initial one outside the exceptions (no `fields`: the whole item; no `key`: the whole collection) |
| `reply` | `record`: `{"where": W}`, `"last"` (default) or N from 1; `where` | that reply record meets `where`. `{"where": W}` is the last record that meets `W`, such as `{"stdin": {"mentions": "audience"}}`: choose the invocation by its actual caller input or by position in a fixed case |
| `all` | `rules`: a list of rules | every rule passes: a line with several conditions (one message to A, none to B) |
| `any` | `rules`: a list of rules | one rule passes: the forms a correct program may take for the same effect (a DM by user or by conversation, a select by name or by id, A then B or B then A) |

An empty collection counts as a missing one. `all` and `any` may hold each other.

The journey is one run: every scenario's requests and every group's seed share the stand-ins and the reply records. A rule names the line's own subject (its items' ids, its recipient), so what another scenario sends or seeds neither passes nor fails it.

## Link events across invocations

This example checks that a document starts as a draft, then a caller publishes the reviewed revision and reports the receipt returned by the service. The service creates the document ID and receipt at runtime.

```json
{"type":"chain","steps":[
  {"type":"effect","record":1,"service":"docs","method":"POST","path":"/documents","as":"draft"},
  {"type":"state","record":1,"service":"docs","collection":"documents",
   "key":{"$ref":"draft.response.id"},"where":{"stage":"draft"}},
  {"type":"effect","record":2,"service":"review","method":"GET","path":"/decisions","select":"last",
   "assert":{"response.items":{"some":{"document":{"equals":{"$ref":"draft.response.id"}},
     "revision":{"equals":{"$ref":"draft.body.revision"}},"approved":true}}}},
  {"type":"effect","record":2,"service":"publisher","method":"POST","path":"/publications","as":"publication",
   "assert":{"body.document":{"equals":{"$ref":"draft.response.id"}},"body.revision":{"equals":{"$ref":"draft.body.revision"}}}},
  {"type":"effect","record":2,"service":"docs","method":"PATCH","path":"/documents/{id}","as":"update","select":"last",
   "where":{"path.id":{"equals":{"$ref":"draft.response.id"}}}},
  {"type":"state","after":"update","service":"docs","collection":"documents","key":{"$ref":"draft.response.id"},
   "where":{"stage":"published","receipt":{"equals":{"$ref":"publication.response.id"}}}},
  {"type":"effect","record":2,"service":"docs","method":"GET","path":"/documents/{id}","select":"last",
   "where":{"path.id":{"equals":{"$ref":"draft.response.id"}}},
   "assert":{"response.receipt":{"equals":{"$ref":"publication.response.id"}}}},
  {"type":"reply","record":2,"where":{"stdout.json.receipt":{"equals":{"$ref":"publication.response.id"}}}}
]}
```

- A chain has at least two steps including a service `effect`. Every effect and reply selects a `record`. Service events follow ledger order within a service and exact timestamp order across services. A reply marks the end of its invocation.
- `where` filters candidates. An effect needs a unique match by default. `select` may also be `first` or `last`. `assert` checks only that selected event. The checker never switches to another event to satisfy order or content. Use a separate count rule if extra operations matter.
- `as` names an effect or reply within this chain. `$ref` reads one field of an earlier named event in `equals`, a `between` bound or a state `key`. Wildcard references are ambiguous. For a raw response such as HTML, `{"equals":{"$ref":"page.response","extract":["cursor=","\""]}}` reads through the next closing marker after a unique opening marker. Use this only for unambiguous, contract-defined text. To test whether the program used a source, vary the source in another example.
- `state` observes a snapshot without advancing the chain. Use `record` for the cumulative state at reply completion, `after` for state immediately after an earlier named effect on that service, or neither for final state. Historical checks replay stored row changes from the initial snapshot, including partial updates and deletions. They require the stand-in journal. The ledger endpoint omits this private data.
- The generated fixture can carry request and response values across invocations. It leaves state assertions to the checker. If a binding or the required service behavior cannot be generated, supply an authored positive fixture and check the actual receipts. Keep the original caller inputs and never prefill an expected runtime ID.

## Compare an observed retry key

```json
{"type":"stable","service":"publisher","method":"POST","path":"/publications",
 "by":["body.document","body.revision"],"field":"headers.idempotency-key"}
```

Use this only with a controlled scenario that already supplies comparable attempts. Include all snapshot identity fields in `by`. Keep `field` independent of those fields and of `where`. The default status here is `any`. A changed key fails. A single observation, different snapshots, missing keys or ambiguous request identities yield `unknown`. The fixture generator never triggers a retry for `stable`. If replay would be unsafe, leave the evidence gap visible and use an isolated application test.

`eval lint-part` and `eval validate` flag a `stable` rule when a required count
or prohibition allows fewer than two observations in the same or a broader
scope. For a deterministic single-send case, set `"across":"attempts"` on
`stable` only when the same logical snapshot can be recreated in independent
trials. Include the full snapshot identity in `by`. Keep the per-trial count
and authorization checks in `all`. This mode requires a sealed, single-task
package without live dependencies. Prove both attempts on the selected backend.

The generated positive fixture and a full local model-free run use two fresh
trials. Each must have exactly one matching request. No request is retried
inside a trial. The verifier emits only fingerprints after all local checks
on the line pass. A single trial stays `unknown` until the Runner combines
the job. Missing evidence, different snapshots or incomplete attempts leave
stability unproved. A changed field for the same snapshot fails. Checks
never combine evidence from separate jobs. This measures repeatability for
the declared snapshot. If the requirement concerns recovery after a specific
error, exercise that branch separately.

The local Resend mock records a SHA-256 fingerprint for a valid idempotency
key. Use it for presence and equality only. The ledger omits the raw key.

## When the scenario happened

Top-level `happened` in checks.json: a list of matchers and `{"reply": true}`; the scenario happened when each has at least one match. Without it: at least one reply record or one request exists. Name the request or command that starts the scenario, never the effect a rule checks.

## When a rule is unknown

Missing or ambiguous evidence yields `unknown` with a reason. Examples include a missing invocation, overlapping invocation intervals, a request at a shared boundary, indistinguishable cross-service times (except that `every_then: true` fails on a tie), missing reference values or an incomplete state journal. A complete ledger with no qualifying event fails a required effect. An invalid rule or a scenario that did not happen also yields `unknown`.

## Generated near misses

For each rule that passes, checks.py judges mutated copies of the evidence; a mutation that got another result than expected is a failed proof in `eval check`.

| Rule | Mutation, expected result |
|---|---|
| `effect` | `drop-matches` fail (min ≥ 1); `change-<field>` on every match, fail (min ≥ 1); `duplicate-match` fail past an exact or max count, pass with min only; `add-unrelated` (other path) pass; `vary-case-<field>`, `vary-space-<field>` (casefold, trim) pass |
| `no_effect` | `add-match` (a synthesized match) fail |
| `order` | `swap-order` every `then` match before every `first` match, fail |
| `chain` | move events past their invocation, change selected fields, or mutate the selected state or reply, fail |
| `stable` | change one key, fail. Retain one observation, unknown. |
| `state` | `remove-item` fail; `change-<field>` fail; with `absent: true`, `add-item` fail |
| `unchanged` | `change-outside` a field outside the exceptions, fail; `change-excepted-<collection>[-<key>]` pass |
| `reply` | `change-<field>` fail |
| `all` | each rule's near misses, numbered by rule; one that must pass is kept only where the other rules still pass |
| `any` | the near misses of each rule that passes; one that must fail is kept only where every other rule fails too |
| every rule | `remove-evidence` unknown |

A changed value gets `~` appended, a number plus 1, a boolean flipped, a list loses the item. A failed near miss names a weak rule: `drop-matches` got `unknown` means `happened` names the rule's own request. Fix the rule or `happened`.

## Examples

THEN "the bot posts one summary to #launch" (an outside effect):

```json
{"id": "c3", "role": "gating", "then": "the bot posts one summary to #launch",
 "rule": {"type": "effect", "service": "slack", "method": "POST", "path": "/chat.postMessage",
          "where": {"body.channel": "C-launch"}, "count": 1}}
```

The words of the summary are free text: a `judge` line, not a `where` entry.
This line counts posts to that channel only. It does not ban other posts.

THEN "the import command reports 3 imported rows", with `- **EVIDENCE** reply imported` (a reply field):

```json
{"id": "c4", "role": "gating", "then": "the import command reports 3 imported rows", "evidence": "reply", "reply_fields": ["imported"],
 "rule": {"type": "reply", "record": "last",
          "where": {"stdout.json.imported": {"equals": 3, "compare": "number"}}}}
```

THEN "the top two leads are the two authors who hit acceptance problems", with `- **EVIDENCE** reply leads.0.author leads.1.author` (either order, two different authors):

```json
{"id": "c1", "role": "gating", "evidence": "reply", "reply_fields": ["leads.0.author", "leads.1.author"],
 "rule": {"type": "any", "rules": [
   {"type": "reply", "record": {"where": {"stdin": {"mentions": "g1-audience"}}},
    "where": {"stdout.json.leads.0.author": {"equals": "g1-ana", "compare": "casefold"}, "stdout.json.leads.1.author": {"equals": "g1-ben", "compare": "casefold"}}},
   {"type": "reply", "record": {"where": {"stdin": {"mentions": "g1-audience"}}},
    "where": {"stdout.json.leads.0.author": {"equals": "g1-ben", "compare": "casefold"}, "stdout.json.leads.1.author": {"equals": "g1-ana", "compare": "casefold"}}}]}}
```

## Recipes

A check may name an operation of its service's kit config instead of a rule:

```json
{"id": "c3", "role": "gating", "then": "the bot posts one summary to #launch",
 "recipe": {"op": "slack.post_message", "args": {"channel": "C-launch"}}}
```

The operation is in `operations` of `.genesis/edd/harness/standins/<svc>.json`:

```json
"operations": {
  "post_message": {
    "params": {"channel": "channel id", "text_has": "a word the text holds (optional)"},
    "rule": {"type": "effect", "service": "slack", "method": "POST", "path": "/chat.postMessage", "where": {"body.channel": "{channel}"}},
    "request": {"method": "POST", "path": "/chat.postMessage", "body": {"channel": "{channel}", "text": "..."}}
  }
}
```

Each `eval sync` writes the check's `rule` from the operation's `rule`, each `{param}` replaced by its arg (a placeholder that is the whole string keeps the arg's JSON type), and keeps `recipe`. An arg whose param description says "(optional" may be left out. To keep a rule written by hand, the check has no `recipe`. The rule accepts every form the protocol allows for the same effect (an id with or without dashes, a select set by name or by id, a direct message addressed by user or by conversation), and operations cover reads too, for `happened` and `order`. `request` is one request a correct program sends; the generated fixture uses it. An unknown operation, a missing or unknown arg, or a rule that differs from its recipe's expansion is `case_invalid`.

## Parts files

Each worker writes its group's `evals/journey/parts/<n>.json`, never `checks.json`:

```json
{"rules": {"c3": {"recipe": {"op": "slack.post_message", "args": {"channel": "g2-C1"}}},
           "c4": {"type": "reply", "where": {"stdout.json.imported": {"equals": 3, "compare": "number"}}}},
 "manual": [{"check": "c7", "reason": "only a person can judge the tone"}],
 "seed": {"slack": {"channels": [{"id": "g2-C1", "name": "launch"}]}},
 "instruction": "the user's words for this group's scenarios"}
```

- `rules`: for each check of the group, a rule or a recipe.
- `manual`: a check no program can decide; it leaves `checks` and the fixtures' `expect`, and its line moves to `journey[].manual` with the reason and the check id. A part that later gives the check a rule moves it back.
- `seed`: items by service and collection, ids starting with the group's prefix (`g<n>-`). A collection any part names is written from the parts' items alone, in group order; the seed file's other collections are kept.
- `reply_only` documents an output-only check in a seeded journey. Give a verbatim fact the caller supplied by the selected invocation. A constant fixed by the requirement and its THEN without a GIVEN can use `{"spec_literal":"value"}` when the rule checks that one declared reply field for equality.
- `instruction`: joined with blank lines in group order for legacy parts. A shared case owns the caller instruction and rejects an instruction in any part.

`eval sync` merges the parts in group order. They stay the source: merging again changes nothing. A bad part (a check unknown or in two parts, two seed items with the same key in one part or two, a seed for a service without a kit config, a bad recipe) is listed in `problems` with its part file and check; `eval sync` then exits 1 and merges nothing of the package.

A shared case may opt in to inspect named business fields in the service ledger, for example `"receipts":{"messaging":["body.channel","body.text"]}`. In behavior.json, each matching request retains those observed values with its sequence, status and timestamp. Select synthetic business fields needed for the human judgment. Headers, whole request bodies and wildcard paths cannot be selected.

A manual entry can retain the observable part of a condition with `observation` (a normal rule) and `receipts` (named request body fields). For example, record the submission receipt for the right recipient and retain its submitted text for someone to judge. The verifier writes matched, not_matched or unknown with its evidence to `behavior.json` under `manual_observations`. Set `"observation":"rule"` in a numbered part to retain its existing rule for that check as the diagnostic. The business condition remains manual.

### Retain a recorded JSON reply for human review

For a fixed invocation, add `reply` to its entry in the numbered part's `manual` array. Select only public business fields the user agrees to retain in the run archive. This example preserves a report identifier and selected columns of the actual rows returned by the second invocation.

```json
{"check":"c7","reason":"Inspect whether the returned report explains the adjustments.",
 "reply":{"record":2,"fields":["reportId","summary","rows.code","rows.amount"]}}
```

The shipped 1.2 verifier reads the recorder's JSON stdout. Use the one-based record number. Each of the 1–64 distinct fields names a top-level scalar or a scalar column of an object or array of objects. Use literal names such as `rows.amount`. Wildcards, whole containers, recorder inputs, error streams and credential fields are out of scope. Review the selections for sensitive content. A field name alone cannot guarantee that a program will put safe data there.

Run `eval sync` to merge the part and update the verifier, then review and prove the changed package. Check the `manual_line` items in `eval review` before approval. Removing `reply` from an entry and syncing clears its selection. Older runs retain only the evidence they originally collected.

See [the result guide](../../run-eval/references/runs.md#manual-reply-evidence) for completeness and size limits. Retention leaves the human decision pending.

A reply condition `{"row":{"id":"B4","shelf":"north"},"before":{"id":"B2"}}` on `stdout.json.books` requires all named literal fields on the same item before the first B2, if present. Other items may precede B4. Omit `before` for membership and add a separate check when B2 must appear. These selectors use scalar, top-level fields on array items.

When a label is ambiguous, a relative-order rule can reuse a full literal identity already checked on the same array and numbered invocation. One of its fields must belong to the ordering requirement, and all must be declared together in the other check. For example, rank two editions by repeating their complete title and edition selectors.

### Checking identity through a journey

For a fixed JSON-lines caller, use `binding` with a service read or effect
in an `all` rule when the contract exposes stable identifiers. For example,
a pickup should use the book selected earlier. Two editions with the same
title must keep separate identifiers.

```python
from authoring import binding, ref

paper = ref(1, "books", {"edition": "paper"}, "id")
audio = ref(1, "books", {"edition": "audio"}, "id")
separate = binding("different", paper, audio)
pickup = binding("same", paper, ref(3, "book_id"))
```

Each row selector uses exact, nonblank literal strings or safe integers and
must match exactly one row. Use a separate property as the key. A scalar
reference reads one named output field. Missing rows, repeated matches,
empty keys, mixed types and comparisons of a row to itself fail. Missing
recorded output or undecodable JSON leaves the check unknown. The fixture
constructs its own example keys. The verifier compares only observed values.
Keep the underlying write and destination checks. No pair of replies on
its own proves an external effect.
