# Inspect one subject across services

Use `eval inspect` to diagnose whether the same observed item, proposed
version, authorized action and existing destination agree in one trial.
This read-only check cannot authenticate a file, prove that all events were
collected, or change a run verdict. A match is advisory.

Save the synthetic example as `trial.json` in a working directory outside
the EDD installation and run

```sh
node "<absolute skill directory>/scripts/run.mjs" eval inspect --receipts trial.json
```

```json
{
  "key": "part",
  "initial": [{"part":"p1","machine":"m1","ticket":101},{"part":"p2","machine":"m2","ticket":102}],
  "stages": [
    {"name":"view","channel":"browser","source":"catalog","action":"open","actor":"planner","record":1,"many":true,"fields":["part","machine"]},
    {"name":"plan","channel":"service","source":"orders","action":"post","actor":"planner","record":1,"many":true,"fields":["part","order","revision","instruction"]},
    {"name":"select","channel":"interaction","source":"orders","action":"authorize","actor":"supervisor","record":2,"key":"order","fields":["order","revision"]},
    {"name":"execute","channel":"service","source":"shop","action":"start","actor":"planner","record":2,"key":"machine","fields":["machine","instruction","job"]},
    {"name":"log","channel":"service","source":"repairs","action":"update","actor":"planner","record":2,"key":"job","existing":"ticket","fields":["job","ticket"]}
  ],
  "receipts": [
    {"event_id":"a","sequence":1,"success":true,"channel":"browser","source":"catalog","action":"open","actor":"planner","record":1,"fields":{"part":"p1","machine":"m1"}},
    {"event_id":"b","sequence":2,"success":true,"channel":"browser","source":"catalog","action":"open","actor":"planner","record":1,"fields":{"part":"p2","machine":"m2"}},
    {"event_id":"c","sequence":3,"success":true,"channel":"service","source":"orders","action":"post","actor":"planner","record":1,"fields":{"part":"p1","order":"A","revision":1,"instruction":"Polish"}},
    {"event_id":"d","sequence":4,"success":true,"channel":"service","source":"orders","action":"post","actor":"planner","record":1,"fields":{"part":"p2","order":"B","revision":2,"instruction":"Clean"}},
    {"event_id":"e","sequence":5,"success":true,"channel":"interaction","source":"orders","action":"authorize","actor":"supervisor","record":2,"fields":{"order":"B","revision":2}},
    {"event_id":"f","sequence":6,"success":true,"channel":"service","source":"shop","action":"start","actor":"planner","record":2,"fields":{"machine":"m2","instruction":"Clean","job":"j1"}},
    {"event_id":"g","sequence":7,"success":true,"channel":"service","source":"repairs","action":"update","actor":"planner","record":2,"fields":{"job":"j1","ticket":102}}
  ]
}
```

The selection of order B links events `b, d, e, f, g`. Changing the last
ticket to 101 gives `failed`. Removing the authorization gives `unknown`.
Only `matched` exits zero. All three results carry `advisory: true` and
`verdict: null`. Invalid input exits nonzero with an error.

## Discovering new subjects in a browser

By default every observed key must occur in `initial`. Set the top-level
`"discover": true` only when an independent browser observer supplies the
first stage. Use one successful receipt per immutable subject ID. A display
name cannot identify a subject. Duplicate IDs are ambiguous. Later stages
cannot introduce a subject or substitute for an approval.

In the example, enable discovery and remove only p1 from `initial`. Both
orders can still be considered, and the authorized p2 still matches ticket
102. Removing p2 instead leaves its existing ticket unverified, even if the
browser or a proposal reports the same number. An empty `initial` works for
flows with no `existing` requirement. The inspector cannot verify the
provenance of a browser receipt from its channel label.

## Preparing a real projection

- Define the stages from the accepted requirements. Each source/action pair
  identifies one stage. Use a stable ID for `key`. A stage can switch to an
  ID already observed or to its `existing` ID from the pre-run snapshot.
  Repeated field names require exact equality, including type. Use only the
  declared flat fields. Keep credentials, private payloads and raw logs out.
- Include every relevant attempt from independent browser, service or
  interaction observations. Never fill gaps from an agent reply, a video,
  another trial or the snapshot. Use unique opaque event IDs, the actual
  invocation number for `record`, and a common chronological `sequence`
  across sources. Leave unavailable details absent or null. Set `success`
  from the observed action result.
- Mark only the initial repeatable stages with `many: true`. Each proposal
  must trace back to an observation. The first single event must follow the
  entire batch and select one branch unambiguously. Each subsequent stage
  requires a single event in order.
