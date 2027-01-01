# Check event histories

Use this when the order of events matters, as in an updater that must retry after a failure and skip duplicate
checks after a success. `properties explore` drives your code through every short history of a small statechart.

From a nicodeen Git checkout on macOS or Linux, this [driver](../examples/properties/driver.py) calls the real
scheduled updater with a fake clock, release lookup and clients:

```sh
helper="$PWD/scripts/zagrosi_skills.py"
spec=examples/properties/schedule.json
python3 "$helper" properties explore --spec "$spec" --depth 2 --budget 40 --seed 7 -- python3 examples/properties/driver.py > ../schedule-run.json
python3 "$helper" properties status --report ../schedule-run.json --pretty
```

Expect 15 histories and 26 actions, with the statechart as a Mermaid `diagram`. The
[spec](../examples/properties/schedule.json) maps each action to `[next state, expected observation]`: `due`
moves Waiting to Done and returns `checked`, and another `due` returns `already_checked`.

## Restart a saved plan

The [resume driver](../examples/properties/resume.py) records a green checkpoint in a temporary project and lets
the helper exit. A new process must recover it and recommend review, or `revalidate` after the source changed.

```sh
python3 scripts/zagrosi_skills.py properties explore --spec examples/properties/resume.json \
  --depth 3 --budget 6 --seed 7 --timeout 120 -- python3 examples/properties/resume.py
```

`--depth 6 --budget 22 --timeout 360` includes the repair and the return to review. To see a counterexample,
change the expected `revalidate` to `review` in a copy: the shortest is `interrupt, edit, resume`.

## Try a browser history

With a local Playwright installation and Chromium, set `PW` to the absolute directory of its `cli.js`. The
[driver](../examples/properties/report.cjs) filters and clears the HTML report's search in fresh 390 and 1280
pixel contexts.

```sh
(
set -eu
helper="$PWD/scripts/zagrosi_skills.py"
demo=$(mktemp -d)
git init -q "$demo/report"
cp examples/properties/report.json examples/properties/report.cjs examples/properties/fixture.spec.cjs "$demo/report/"
cd "$demo/report"
NODE_PATH="$(dirname "$PW")" PLAYWRIGHT_HTML_OPEN=never node "$PW/cli.js" test --reporter html --workers 1
git add report.cjs report.json fixture.spec.cjs playwright-report/index.html
git -c user.name=Demo -c user.email=demo@example.test -c commit.gpgsign=false commit -qm fixture
python3 "$helper" properties explore --spec report.json --depth 2 --budget 12 --seed 7 \
  --timeout 120 -- node report.cjs "$PW"
)
```

Expect 12 histories and 21 actions.

## Use a project driver

Run from your Git root with `helper` set to the installed script. Name the property, initial state and
transitions in a JSON file and give `--spec` its repository-relative path. Labels start with a letter and hold
at most 48 letters, digits or underscores. A terminal state has an empty object. A spec holds at most 64 states
and 32 KiB.

```json
{
  "property": "single_delivery",
  "initial": "Ready",
  "states": {
    "Ready": {"send": ["Sent", "delivered"], "fail": ["Ready", "retry"]},
    "Sent": {"send": ["Sent", "duplicate"]}
  }
}
```

Your command after `--` reads one batch on standard input, such as
`{"property":"single_delivery","histories":[["send"],["send","send"]]}`. It resets the fixture for each history,
drives the real feature and prints one row of labels per history, such as
`[["delivered"],["delivered","duplicate"]]`. It exits zero even when a result looks wrong, and nonzero only for
its own errors.

| Option | Range | Default |
|---|---|---|
| `--depth`: actions per history | 1–16 | 3 |
| `--budget`: histories | 1–1,024 | 100 |
| `--seed`: order of actions | 32 unsigned bits | 0 |

A pass covers only histories up to that depth, shortest first. `incomplete` means the budget ran out. A mismatch
runs its shortest differing prefix once more: the same result is a `counterexample`, another one `inconclusive`.
All three exit nonzero. Replay a counterexample with the same driver:

```sh
python3 "$helper" properties replay --report ../schedule-run.json -- python3 examples/properties/driver.py
```

## Check a model separately

A `formal` object in the [spec](../examples/properties/schedule.json) can record a model: its tool, owner,
files, state mapping, bounds, assumptions and exclusions. Review it whenever the implementation changes.

```sh
python3 "$helper" properties formal --spec "$spec" -- python3 examples/properties/checker.py > ../schedule-model.json
```

`model_checked` covers the model under its assumptions, never the running code. Pass a `model_counterexample`
report to `properties replay` with the real driver: only the same discrepancy counts, and another result reads
`not_reproduced`.

With the default `project` adapter, your checker reads the spec on standard input, exits zero and prints an
object such as `{"property":"single_delivery","tool":"dispatch","version":"1.2","result":"checked"}`, whose tool
and property match the spec. For `counterexample`, it adds `history` and `observed` arrays; `inconclusive` is
the third result.

### Native tool output

The `lean` and `tlc` adapters read Lean 4 and TLC output. The
[delivery example](../examples/properties/delivery.py) checks at most one delivery under serial calls, not
crashes or concurrent writers. Run it from a checkout with Lean 4 and Java, and `TLA2TOOLS` set to the absolute
path of a trusted `tla2tools.jar`:

```sh
(
set -eu
helper="$PWD/scripts/zagrosi_skills.py"
demo=$(mktemp -d)
git init -q "$demo/project"
cp examples/properties/delivery.py examples/properties/lean.json examples/properties/tlc.json \
  examples/properties/Delivery.lean examples/properties/Delivery.tla examples/properties/Delivery.cfg "$demo/project/"
cd "$demo/project"
git add .
git -c user.name=Demo -c user.email=demo@example.test -c commit.gpgsign=false commit -qm fixture
python3 "$helper" properties explore --spec lean.json --depth 3 --seed 17 -- python3 delivery.py
python3 "$helper" properties formal --spec lean.json --adapter lean -- lean Delivery.lean > ../lean-report.json
python3 "$helper" properties formal --spec tlc.json --adapter tlc -- \
  java -cp "$TLA2TOOLS" tlc2.TLC -config Delivery.cfg Delivery.tla > ../tlc-report.json
python3 "$helper" properties status --report ../lean-report.json
python3 "$helper" properties status --report ../tlc-report.json
printf 'Example directory %s\n' "$demo"
)
```

Both formal commands return `model_checked`. Any nonzero exit, timeout or output the adapter doesn't know reads
`error`.

- **Lean** needs a release version and a top-level theorem without axioms; keep the last two output commands of
  [Delivery.lean](../examples/properties/Delivery.lean).
- **TLC** needs `INVARIANT single_delivery` on its own line of
  [the configuration](../examples/properties/Delivery.cfg), without block comments, a completed search and
  positive state counts for [the model](../examples/properties/Delivery.tla).

## Keep evidence current

Save reports outside the checkout. A change to HEAD or to any file Git doesn't ignore makes one stale, except
for `implementation/code_review/review-packet.md`. External binaries and services can change unseen, and a
digest shows edits, not who wrote the report.

`status` and [`review-packet --property-report`](review-packet.md) read a report without running anything.
Commands run in temporary copies without Git metadata or ignored dependencies, which are not a sandbox. A
repository holding a link or submodule that Git doesn't ignore is refused. A copy holds at most 50,000 files and
128 MiB, and output 1 MiB. `--timeout` defaults to 60 seconds and goes to 3,600.
