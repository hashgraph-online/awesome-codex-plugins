# Evaluate instruction changes

Use this offline comparison to decide whether extra guidance earns its place. It prepares assignments and scores observed outcomes. It never calls a model, runs submitted code, edits guidance or authorizes publishing.

## Freeze the question

Pick a representative task with an observable outcome. Add an unrelated control if guidance could trigger too broadly. Use the same clean base, model build, settings, tools and budget. Keep permissions and operational limits fixed for all three variants, including the minimal one.

- `full` carries the complete proposed instructions and skills.
- `domain` keeps only applicable domain knowledge and conventions.
- `minimal` retains the short entrypoint and mandatory guardrails.

Record immutable snapshot IDs for these variants and the application base. Pin the independent probe suite, inputs, pass criteria and model settings in the study record. Use each probe ID for one fixed behavioral check. Decide the smallest useful gain before seeing results. The default is three independent runs per task and arm. This is a screen for follow-up, not a statistical guarantee.

## Prepare assignments

Start in the skill directory. The example uses synthetic labels and writes into a fresh temporary directory. Run both blocks in the same shell.

```sh
tool="$PWD/scripts/skill_eval.py"
scratch=$(mktemp -d) && cd "$scratch" || exit 1
cat > spec.json <<'JSON'
{
  "base": "sample-1", "model": "fixed-1", "budget": "10000 tokens",
  "arms": {"full": "bundle-a", "domain": "bundle-b", "minimal": "bundle-c"},
  "min_gain_pp": 20,
  "tasks": {
    "sort": {"prompt": "Sort records by key while preserving ties.", "probes": ["sorted", "ties"]},
    "count": {"prompt": "Count the records.", "probes": ["count"], "control": true}
  }
}
JSON
digest=$(python3 "$tool" plan spec.json study)
```

Use a new directory for each plan. Store the printed SHA-256 digest separately before the first run. Keep `study/plan.json` private. It assigns random IDs to task and arm pairs. Give each isolated runner only its own prompt from `study/prompts/` and the matching work environment. Keep the other variants, answers, evaluation artifacts and history out of reach. Use a fresh session per ID and vary execution order.

## Gather evidence

Grade anonymous outputs with the fixed probes before revealing the variant. A separate reviewer can score subjective qualities with labels hidden and presentation order reversed. Record disagreements separately. Compare tool records against expected file reads, actual snapshots, policy boundaries and isolation. Mark missing traces, leakage, skipped instructions or blocked runs as unverified. Include failed assignments in the denominator. Avoid storing private transcripts.

Join the blinded grades to the run metadata only after grading. Each row in the results array needs the assigned `id`, observed `base`, `model`, `budget`, instruction `snapshot`, `audit`, a unique `evidence` pointer and a boolean for every named probe. Use `false` for a demonstrated failure. An absent check leaves the study incomplete. Only a reviewed record earns `"audit":"clean"`. The script checks consistency. A reviewer still needs to inspect the referenced artifacts. Optional numeric fields are `tokens`, `seconds`, `rework` (repair rounds) and `interventions` (human decisions). Use nonnegative integers except fractional seconds. The cost summary gives the observed count, median and range for each field. Missing values remain missing. Compare costs only for complete matched samples. Costs do not alter the quality decision.

This synthetic smoke test illustrates the input format. Keep its results separate from actual trials.

```sh
python3 - <<'PY' > synthetic.json
import json
with open('study/plan.json') as source:
    plan = json.load(source)
spec = plan['spec']
rows = []
for key, (task, arm) in plan['assignments'].items():
    rows.append(dict(id=key, base=spec['base'], model=spec['model'], budget=spec['budget'],
                     snapshot=spec['arms'][arm], audit='clean', evidence='synthetic-' + key,
                     probes={p: p != 'ties' or arm == 'full' for p in spec['tasks'][task]['probes']}))
print(json.dumps(rows))
PY
python3 "$tool" score study/plan.json synthetic.json --sha256 "$digest"
```

## Interpret the result

The primary metric is the median percentage of passing probes per task and arm. Probes have equal weight within a task. The sample yields a 50 percentage point advantage on sorting and equal control outcomes. Replace `synthetic.json` with the independent results array for a real study.

- Exit 0 (`gain`) requires the full arm to beat both smaller arms by at least `min_gain_pp` on each primary task, with its lowest score above their highest scores and no per-probe regression.
- Exit 1 reports `regression` when any probe passes less often under full guidance than under either comparison, including control probes. Overlap or insufficient gain gives `inconclusive`. Missing trials, mismatched conditions, incomplete probes or an unsuccessful audit give `incomplete` with affected IDs.
- Exit 2 means invalid data, duplicate assignments or evidence, a changed digest or a file error.

Report the plan digest, planned and received counts, gaps, per-arm medians and ranges, probe pass counts, regressions and limits. Inspect both comparisons before recommending retention, a narrower rule or another study. A tie cannot justify removing a policy. Repeated behavioral failures are candidates for a mechanical check demonstrated on a failing example and a valid control.
