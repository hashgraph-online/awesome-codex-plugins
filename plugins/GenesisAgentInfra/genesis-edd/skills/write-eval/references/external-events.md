# External changes during one invocation

Read the selected success path and identify who makes each change. Seed
facts that already hold. When another person or system acts in response
to a candidate request, model that actor's one-time write in
`case.json` under `external_events`. Keep one caller goal and one run.
For a separate input delivered to the application, see
[callbacks](callbacks.md).

Identify the actor from the Spec and bind an independent test identity
with the required access. Use the service contract to find the request
that enables the change, the ID assigned at runtime and the read that
can return the changed object. Identify every action that must wait for
that observation. If the actor, trigger or evidence cannot be established,
report the gap. Leave the candidate free to choose its wording, timing
and retry strategy. Keep the future response out of the caller input
and initial records.

## Example

Suppose a follow-up requires approval in a new Slack thread. The initial
world contains a dedicated empty channel `C1` with the active reviewer
`U1` and the local bot `U0GENBOT01` as members. The outbox is empty.
Bind the Slack post, thread read and Resend send routes in the stage's
`needs`. Add this fragment to the shared case, using the actual check ID
for the approved send.

```json
{
  "external_events": [
    {
      "id": "approval",
      "check": "c1",
      "when": {
        "service": "slack", "method": "POST", "path": "/chat.postMessage",
        "body": {"channel": "C1"}, "response": {"ok": true}
      },
      "delay_ms": 1000,
      "action": {
        "service": "slack", "method": "POST", "path": "/chat.postMessage",
        "actor": "U1",
        "body": {
          "channel": {"$ref": "response.channel"},
          "thread_ts": {"$ref": "response.ts"},
          "text": "Approved"
        }
      },
      "observe": {
        "service": "slack", "method": "GET", "path": "/conversations.replies",
        "query": {"channel": {"$ref": "response.channel"}, "ts": {"$ref": "response.ts"}},
        "at": "messages", "equals": "response.message"
      },
      "before": [
        {"service": "resend", "method": "POST", "path": "/emails"}
      ]
    }
  ]
}
```

The parent post supplies the channel and thread timestamp. The simulator
posts as the reviewer. The candidate must receive that specific reply in
the thread before attempting a send. The trigger matches the first
successful post in the channel, so verify separately that it requested
approval for the right outreach. Check the recipient, content, count
and resulting state as required by the Spec. If updating a customer
record also requires approval, include its concrete update route in
`before` and check the resulting record.

## Fields and references

Omit `external_events` when no reaction is needed. Otherwise supply 1–32
rules, or pass the same list to `case(..., external_events=rules)` in the
JSON-lines helper. Declare every service in `services` and bind its routes
in the relevant stages. Each operation has `service`, uppercase `method`
and a relative `path` beginning with `/`. Keep queries out of paths.
Use up to 1,024 characters per path and 1–256 per literal segment.
Literal segments and actor IDs accept ASCII letters, digits and
`_~:@+-`, plus dots after the first character. Paths starting with
`/__standin` are reserved.

| Field | Meaning |
| --- | --- |
| `id` | Unique within the case. Start with an ASCII letter and use up to 64 letters, digits, underscores or hyphens in total. |
| `when` | The first successful matching GET, POST, PUT, PATCH or DELETE. Use a literal path and optional literal `body` and `response` filters. Objects match by the supplied fields. |
| `delay_ms` | Optional integer from 0 to 86400000. The default is zero. Choose a delay that fits the trial. No polling interval or number of reads is required. |
| `action` | One simulated POST, PUT, PATCH or DELETE with optional JSON `body` and optional literal `actor` ID on routes supporting that identity. Keep the body within 16 KiB before and after binding. |
| `observe` | A successful GET or POST on the action service after delivery. Optional `query` and `body` narrow the read. Query values are strings, safe integers or references. Supply both `at` and `equals`. |
| `before` | A nonempty list of required downstream operations. Each has service, method and path. Use optional partial body or query fields to distinguish operations on a shared route. Every attempt must follow the observation, even a failed attempt. Each operation must succeed at least once. For MCP, match the tool name in the request body. Avoid filters like the expected recipient that could hide an early attempt using a wrong value. |
| `check` | An existing success-path gating check ID such as `c1`. Write its ordinary business rule too. Both the rule and the event must pass. |

- In `action.body` and the bodies or queries of `observe` and `before`, use a single-key
  object like `{"$ref":"body.account"}` or `{"$ref":"response.id"}` for
  a non-null scalar from the **trigger**. Use a whole path segment such
  as `/jobs/{response.id}` in the path for `action`, `observe` or `before`. Never guess
  a generated ID. References allow 1–12 dotted keys or array indexes
  after `body` or `response`.
- `observe.equals` is a dotted string into the **external action receipt**,
  rooted at `body` or `response`. Choose an identifying result, ideally
  including the newly assigned ID. `observe.at` is a dotted path within
  the **candidate's read response**, with no response prefix. The value
  there or one item in that list must contain the selected result.
  Extra object fields are allowed.

Paths match exactly by default. When a service accepts several literal
paths for the same resource, a `before` entry can list 1–8 distinct
`path_aliases` alongside its literal primary path. For example, this
entry covers either spelling of a known Notion page ID.

```json
{
  "service": "notion", "method": "PATCH",
  "path": "/v1/pages/12345678-1234-4234-8234-123456789abc",
  "path_aliases": ["/v1/pages/12345678123442348234123456789abc"]
}
```

All spellings use the same service, method and filters. One successful
request on any spelling satisfies the operation, and every attempt on
every spelling must follow the verified read. Preflight checks each path.
Omit the primary path from the aliases. Keep dynamic references, wildcards
and query strings out of the path list. Use separate `before` entries
when both operations are required.

Local reactions require the trigger and action on the same service.
Downstream operations can use other services. For cross-service reactions,
check hosted support for `after_request`, `external_events` evidence and
all required routes. The CLI supplies only the trigger, action, ID and
optional delay to the simulator. Keep the observation and checks in the
case.

The verifier compares requests across the run using global sequence
numbers. Scope ordinary effect rules to the caller record when the Spec
requires an outcome during a particular invocation.

Inspect `behavior.json` under `external_events` for the verdict and recorded
sequence numbers, deadline, delivery time and lateness in milliseconds. A missing trigger in a recorded run, an unread reply,
an early attempt or a missing required success fails the event. Missing
or inconsistent delivery evidence leaves it unknown. A passing fixture
establishes only that the verifier can recognize the expected sequence.

If the meaning of a protected write needs human review, retain its
structured observation. Include the necessary request fields to exercise
the service, such as an allowed sender and a nonempty message. The
positive fixture uses the observation for the required write. The
reviewer's judgment remains manual. Check that the external actor has
membership in the target resource in the initial world.
