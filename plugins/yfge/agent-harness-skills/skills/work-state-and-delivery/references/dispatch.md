# Route the next tasks across models

Use this mode with an approved [batch](batch.md) when a host can select among multiple models. The script computes assignments offline. It sends no prompts, starts no workers and reserves no actual capacity. A single coordinator must enforce the host limits and record each start before delegating. A task owner remains accountable even if the chosen model changes.

## Freeze the routing rules

List only models actually available to the host and approved for the data and tools in each task. Use separate labels for capabilities and data clearance. Keep private inputs on authorized systems. When the user fixes a model, restrict its pool to that model. Record the precise version behind each alias. Size each `cap` as the maximum charge for a whole attempt including context, output, retries within the call and review. Enforce this ceiling at the host. Use the same nonnegative integer units across the batch. If a cost cannot be bounded, pause that task.

The following standalone example uses synthetic models and no outside calls. Run it from the skill directory.

```sh
tools="$PWD/scripts"
scratch=$(mktemp -d) && cd "$scratch" || exit 1
cat > plan.json <<'JSON'
{"base":"source-A","goal":"Review export","limit":3,"deadline":"2099-01-01T00:00:00Z",
 "tasks":[{"id":"trace","goal":"Inspect private trace","checks":["replay"],"owner":"one","writes":[],"depends":[]},
          {"id":"guide","goal":"Check public examples","checks":["examples"],"owner":"two","writes":[],"depends":[]}]}
JSON
plan=$(python3 "$tools/batch.py" init plan.json run) || exit 1
echo '{}' > heads.json
cat > policy.json <<JSON
{"plan":"$plan","budget":7,"merge":null,
 "models":{"small":{"provides":["read"],"cap":2},"local":{"provides":["read","private"],"cap":5}},
 "tasks":{"guide":{"needs":["read"],"pool":["small","local"]},
          "trace":{"needs":["read","private"],"pool":["local"]}}}
JSON
policy_pin=$(shasum -a 256 policy.json | cut -d' ' -f1)
cat > live.json <<JSON
{"policy":"$policy_pin","tip":"$plan","expires":"2099-01-01T00:00:00Z","slots":{"small":2,"local":1},"usage":[]}
JSON
live_pin=$(shasum -a 256 live.json | cut -d' ' -f1)
python3 "$tools/dispatch.py" run policy.json live.json --base source-A --heads heads.json \
  --policy-sha256 "$policy_pin" --live-sha256 "$live_pin"
```

Expect `trace` on `local` and `guide` on `small` with zero unallocated units. In a real run, use digests retained separately by the policy owner and metering system. The local example computes them only to illustrate the file format. A digest protects against a changed file. It does not authenticate its author or grant permission.

## Refresh before dispatch

1. Verify the plan digest, actual base, every completed head and evidence file. The policy binds the plan digest and covers every task. Keep `merge` null for ordinary handoff. A separately authorized [fast-forward](merge.md) reserves its charge up front.
2. Get a short-lived `live` snapshot from the coordinator. Supply the approved digest as `policy`, the independent latest journal `tip`, expiry with a time zone and currently free slots **after** existing assignments. Report unavailable models as zero. Include one `usage` row per accepted start in journal order, including rejected and blocked attempts. For example `{"task":"guide","seq":1,"model":"small","units":2}`. Use the start event's task sequence. Include review charges before settlement. Use `null` for pending amounts. Pending and active work reserve the full cap.
3. The planner uses the current independent wave. Tasks with fewer viable options come first. It prefers a different eligible model after a failed attempt, then the lowest cap and declared pool order. This is a greedy choice. A skipped task may become eligible after a capacity change. Replan after any change in the journal, service health, budget, permissions or availability. Never silently widen the pool.
4. Under the coordinator lock or equivalent serialization, confirm the live snapshot, record `start` with the expected tip, reserve funds and capacity, and invoke the assigned model through the authorized host. Give it only the scoped inputs, checks, limits and stop rules. Retain the actual model and cost receipt. Reconcile an interrupted start before retrying. A later fallback needs a new attempt and fresh evidence.

Exit 0 covers valid assignments, waiting and handoff. Dispatch only named assignments. Exit 1 holds work, including stale proof or insufficient capacity. Exit 2 refuses invalid or expired inputs. Treat `remaining` as unallocated units after proposed reservations. The host must reject concurrent consumption of the same allowance.
