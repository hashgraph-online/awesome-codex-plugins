# Choosing models for delegated work

Ask "Use a fast model to locate callers, our strongest reviewer for risky changes and one writer for the
section. Show me what actually ran." The writer stays in the current session. For each delegation, `route-model`
picks a tier and checks it against the models you allow. It starts no agent and grants no permission to send
data.

Map tiers and roles to your host's model IDs in a policy file such as `choices.json`, and pass it explicitly;
nicodeen never looks for one.

```json
{
  "preference": "balanced",
  "tiers": {
    "fast": {"model": "quick"},
    "economy": {"model": "inexpensive"},
    "mid": {"model": "regular"},
    "capable": {"model": "strong"}
  },
  "roles": {
    "test-author": {"model": "independent"}
  }
}
```

Set `plugin_root` to nicodeen's folder, then try:

```bash
python3 "$plugin_root/scripts/zagrosi_skills.py" route-model --policy choices.json --role lookup --preference speed --pretty
python3 "$plugin_root/scripts/zagrosi_skills.py" route-model --policy choices.json --role section-review --risk high --preference cost --pretty
python3 "$plugin_root/scripts/zagrosi_skills.py" route-model --policy choices.json --role section-review --model exact --available-model exact --pretty
python3 "$plugin_root/scripts/zagrosi_skills.py" route-model --policy choices.json --role lookup --model missing --available-model quick --pretty
```

They select `quick`, `strong` and `exact`; the fourth stops with an unavailable-model error. Repeat
`--available-model` for every ID your host lists. Without a list, the host still has to confirm the model.

## How the choice is made

`--complexity` is the breadth of reasoning and `--risk` the cost of a mistake. Both default to `low`. Use
`medium` for several interacting paths or callers, and `high` for system-wide reasoning or possible data loss.

| Situation | Default choice |
|---|---|
| `writer` | The session's model |
| High risk or complexity, `whole-review`, `debug`, `test-author`, an approved retry | Capable |
| `section-review` or medium risk | Mid or higher |
| Medium complexity with a `balanced` preference | Mid |
| Bounded `lookup` or `research` | Fast |
| `user-test` | The session's model, unless risk, complexity or preference changes it |

- Use `whole-review` for a one-section plan's review.
- `quality` picks the capable tier. For low-risk lookups, research and user tests, `speed` picks fast, and
  `cost` economy if you mapped it, else fast.
- `--model` wins over a role in the policy, which wins over the tier. `--preference` overrides the policy's.
- The provider defaults to `host`. Without a mapping, the
  [host tiers](../skills/nicodeen/references/providers.md#model-tiers) apply.

## Record a result

After the delegation runs, repeat the same arguments with `--outcome succeeded` or `--outcome failed`, and only
what the host reported. This records a failure and previews an approved retry:

```bash
python3 "$plugin_root/scripts/zagrosi_skills.py" route-model --policy choices.json --role lookup --task callers --outcome failed --observed-model quick --seconds 8 --input-tokens 200 --output-tokens 10 --estimated-cost-usd 0.002 --output first.json
python3 "$plugin_root/scripts/zagrosi_skills.py" route-model --policy choices.json --role lookup --task callers --retry-of first.json --allow-escalation --pretty
```

- A failure exits nonzero and saves the trace. Give each attempt its own path.
- One retry per task, on the capable tier unless you chose a model. Replacing an explicit model needs a new
  `--model`.
- Sending a retry leaves a `.nicodeen-retry-<attempt ID>` marker beside the first trace, which uses the retry up
  even if it fails. Keep both files together, in a writable folder.
- The trace keeps the selected and reported IDs apart, and a mismatch stops the task. Use `--cost-usd` for a
  real charge. Missing counts stay unknown.

## Send a read-only packet across providers

Prepare only material you may send to that provider, as the
[packet guidance](../skills/nicodeen/references/providers.md#packet-and-execution) describes, and set
`REVIEW_MODEL` to its exact ID:

```bash
python3 "$plugin_root/scripts/zagrosi_skills.py" route-model --role whole-review --provider gemini --model "$REVIEW_MODEL" --allow-provider gemini --input packet.md --output change-review.json
```

Without `--input` this only previews the route. Even a preview needs a matching `--allow-provider`, and that
provider's CLI or key, also when a policy pairs a tier or role with a `provider` and `model`. For `lookup` or
`research`, put the question and evidence in the packet; the result's `answer` counts toward
[build measurements](build-measurements.md) only through `--usage`. No recipient can edit the project.
