# Inputs driven by observed events

A service accepting a request and the harness delivering an inbound event
are separate capabilities. Use the case brief's `adapter_events` list. Never
invent a receipt, load a production credential, or prefill a decision.

## Slack message buttons

For a sealed, JSON-lines kit with `slack / block_actions` enabled, bind an
earlier stage to `{"service":"slack","route":"POST /chat.postMessage","evidence":"requests"}`.
In a later caller JSON line, place the following object where the application's
public callback entry accepts an object with `raw_body` and `headers`.

```json
{"$event":{"service":"slack","name":"block_actions","channel":"C01","actor":"U01","contains":["Dune","Library"],"action_id":"renew"}}
```

Use the actual synthetic channel, actor, visible text and button action ID.
The prior message must be uniquely identifiable. Optional `team` and
`block_id` further specify the interaction. Never include a button value,
timestamp, raw payload or secret. Use one callback per input. Its stage uses
`"record":2,"event":{"service":"slack","name":"block_actions"}` with the
actual invocation number plus the normal covers and needs. If the program
queues work, supply the documented worker input next in this same journey.

The interaction means a simulated user clicked a button. Check what the
application did using accepted operations and the target's actual state.
Use numbered effect or no_effect rules for intermediate writes. A positive
fixture exercises the verifier only. Check the actual callback input digest
and service receipts after the candidate runs.

## Setting up a reusable kit

Only for an editable evaluation harness, copy `assets/slack_events.py` and
`assets/service_relay.py` unchanged beside its Harbor adapter. In setup call
`self.slack_url = await start_slack_relay(environment)` from `slack_events`
and configure the candidate's Slack Web API base to that URL, including the
returned /api prefix exactly once. Reserve numeric uid 65533 for this
transport, separate from the candidate. No external Slack connection is used.

In the adapter, call `text = await resolve_input(environment, text, test_secret, self.logs_dir, n)`
from the same module immediately before passing JSON input number n to
record.py. Pass the same isolated genesis-test- signing secret used by the
application. Preserve the returned UTF-8 text byte for byte. The relay only
observes the sealed service's own responses. Edits and deletes invalidate
the earlier card. Missing or ambiguous matches stop execution. The trusted
adapter stores only expanded callback inputs in callbacks.jsonl. Keep those
synthetic records private, with the other run evidence.

Declare `"stdin_mode":"lines","event_drivers":[{"service":"slack","name":"block_actions"}]`
in harness.json only after wiring both calls. No live endpoints, secrets,
or user approvals are supported. With a frozen adapter that lacks the driver,
report the missing event. Do not edit the application to simulate it.

## Comparing a message and its downstream request

When the Spec requires the exact selected content once on a dedicated route,
add an optional `handoff` to the event stage. Select a concrete path and a
caller record whose needs include that operation. For example the following
relates a button click to a later mail request.

```json
{"required":true,"record":3,"service":"mail","method":"POST","path":"/send",
 "where":{"body.to":"reader"},"equals":{"body.text":"blocks.0.text.text"}}
```

Set `required` to true only for a required exact transfer on a dedicated
route. A real run adds `handoff.<callback record>` to its gating checks.
This check uses the adapter log and verifier receipts from the same attempt.
It checks the recorded callback bytes against the adapter's generated input. A
positive verifier fixture or an empty probe has no such input and cannot
prove this check. No extra fixture or case is necessary.

A wrong request, duplicate successful write or missing successful write
in a complete ledger fails the gate. Missing or contradictory evidence
about the trigger leaves it unknown. Both stop the run from passing.
Omitting `required` keeps the comparison observational. Keep `where`
and `equals` disjoint. Use a nonempty literal recipient identifier in
`where` and map request fields to nonblank approved message text in
`equals`. Do not use this gate for multiple valid deliveries on one route.

The observation requires exactly one HTTP 2xx on this method and path in the
journey, within that invocation, after the callback. It checks literal
recipient fields and compares the selected message fields with the request
body. Use this only if that uniqueness is required. Add ordinary business
checks for protocol acceptance and resulting state, including later changes.
The observer checks the recorded event against the actual selected button.
Signature validation belongs to the receiving application. The CLI returns
interactions with each trial. A missing or conflicting observation keeps a
passing set of automated checks from reporting business success. For a
matched handoff, behavior.json includes the request sequence when known
and `fields_sha256`. To recompute the digest, encode just the mapped and
literal fields as a flat object keyed by body paths, using Python
`json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`
and UTF-8. Verify against the corresponding trial and service receipt.

## Matching hosted requests to caller inputs

A remote service and the VM may have different clocks. For an HTTP service
that needs per-invocation evidence, the adapter can call
`await start_service_relay(environment, service_name)` from `slack_events`
once in setup, then give the returned API base to the program. The Slack
helper already does this. Use only sealed service names and send every
request for that service through its relay. It serializes requests and
records method, path, status and VM dispatch and response times without
headers or bodies. The verifier matches that stream one-to-one with service
records. A discrepancy makes the ledger unavailable. In behavior.json,
`dispatched_at` and `time` are the VM timestamps and `provider_time` is the
service timestamp. Scope a write by dispatch. An observed handoff needs
both dispatch and response inside its target invocation. Keep nonempty
literal target criteria under `where`. Use `receipts` to retain specific
body fields for independent review. A handoff alone keeps them private.

### Unselected controls

A matched callback proves only the selected interaction. The verifier can
report `possible_crossed_controls` when two active messages appear to exchange
the selected action's value relative to their other buttons. This advisory
counts affected controls without exporting their values. It creates no clicks
and never changes a score. Independent button values, edits and missing peers
may leave a swap undetectable. A lack of warnings cannot certify unclicked
buttons or their private bindings.
