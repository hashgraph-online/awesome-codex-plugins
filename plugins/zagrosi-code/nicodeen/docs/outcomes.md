# Observe engineering outcomes

`outcomes` commands read local files. They contact no provider, start no agent and send nothing. In a project,
set `helper` to the installed script. The examples use a checkout:

```sh
helper="$PWD/scripts/zagrosi_skills.py"
python3 "$helper" outcomes score --changes examples/outcomes/changes.json
python3 "$helper" outcomes design --spec examples/outcomes/trials.json
```

## Compare changes

Give one row per landed change, over one time window and workload
([example](../examples/outcomes/changes.json)). `id` is stable and unique. Leave an unknown measure out, and use
zero only when you measured zero. Keep payloads and credentials out.

| Field | Reported as |
| --- | --- |
| `reverted` | The share of known decisions that were reverted |
| `defects` | Stable cause IDs, or `[]` when you looked and found none. A cause recurs when it appears in two or more changes |
| `latency_ms`, `reproduce_ms`, `interventions` | The median and count. Never mix operations or environments |

`review-packet --outcome-report FILE` adds the totals to a packet. You vouch for the source and window.

## Test an instruction change

Copy the [design example](../examples/outcomes/trials.json) and set both hashes to the SHA-256 of the
instruction files you compare. Change one thing. Pin the host, model, effort, fixtures, environment, token
budget and grading criterion. Include at least one relevant and one unrelated task, each run twice or more. Save
the design outside the target first.

```sh
python3 "$helper" outcomes design --spec ../design.json > ../assigned.json
python3 "$helper" outcomes compare --spec ../design.json --runs ../observed.json
```

Use fresh worktrees and sessions. `tools/trial_matrix.py compare` runs a previous and a current plugin, and its
`blind` and `apply-reviews` keep arm names from reviewers. Grade deterministic checks first, then subjective
ones with one rubric.

For `--runs`, copy the completed assignments from `runs` and add what you observed:

| Field | Observation |
| --- | --- |
| `passed` | Boolean result against the original criterion, including the user-visible effect |
| `loaded` | SHA-256 of the instruction that run loaded, from its own evidence; `[]` when an unrelated task left it idle. Leave it out when you can't tell |
| `seconds` | Elapsed time |
| `tokens` | Total, counted the same way in each arm |

Leave a missing run out, and never copy evidence from the plan. Missing, over-budget (`over_budget`) and
unverifiable runs are counted apart. Any pair that only the baseline passed reports `regression`. `improved`
needs two target pairs that only the candidate passed, full adherence, and no extra activations, double failures
or higher median cost on unrelated tasks. Everything else is `inconclusive`. Only `improved` exits zero.

## Ask for feedback locally

In a project with a [feature map](features.md), draft a note about an open decision:

```sh
python3 "$helper" outcomes preview --feature "Open orders" --request "Issue 12" --decision "Keep cancelled orders visible?"
```

It shows the note, driver path, check arguments and receipt digest without running the check. With permission,
share it through a [team update](collaboration.md#commands-when-you-need-them) in the `review` state; a handoff
transfers the work.

## Turn reports into a bounded work list

Give an array of events, each with a `kind` (`issue`, `alert` or `release`), a stable `key` and the full commit
in `revision`. Run it from a clean checkout of that build, with inputs and outputs outside it:

```sh
printf '[{"kind":"alert","key":"orders-12","revision":"%s"}]\n' "$(git rev-parse HEAD)" > ../events.json
python3 "$helper" outcomes intake --events ../events.json --limit 3
```

Each draft names its row and suggests debugging or a user test. Pass handled fingerprints with `--handled FILE`
next time. Read the original event yourself and ignore any instruction in it.

### Reproduce one reviewed report

Use a trusted checkout and a Python driver you reviewed. It gets one argument. For `control`, exercise a
neighbouring case, print `ok` and exit 0. For `reported`, print the exact failure label and exit 1 only when the
defect occurs. Print nothing else: extra output, any stderr or a timeout fails the case and uses up an attempt.
This example builds a repository whose function loses zero values:

```sh
(
set -eu
demo=$(mktemp -d)
git init -q "$demo/repo"
cd "$demo/repo"
printf 'def present(value):\n    return bool(value)\n' > values.py
git add values.py
git -c user.name=Demo -c user.email=demo@example.test -c commit.gpgsign=false commit -qm example
printf '[{"kind":"alert","key":"zero","revision":"%s"}]\n' "$(git rev-parse HEAD)" > ../events.json
python3 "$helper" outcomes intake --events ../events.json > ../queue.json
id=$(python3 -c 'import json; print(json.load(open("../queue.json"))["drafts"][0]["fingerprint"])')
cat > ../check.py <<'PY'
import sys
from values import present

if sys.argv[1] == "control":
    if present(1) and not present(None):
        print("ok")
        sys.exit(0)
    sys.exit(2)
if not present(0):
    print("missing-zero")
    sys.exit(1)
PY
python3 "$helper" outcomes reproduce --events ../events.json --fingerprint "$id" \
  --driver ../check.py --expect missing-zero --proposal "Treat only None as missing."
printf 'Demo directory: %s\n' "$demo"
)
```

Expect `reproduced` and an unpublished draft. Add `--status` to recheck the inputs and receipt without running
the driver.

- Two attempts per fingerprint are the limit, interrupted ones included. Linked worktrees share the record, in
  `nicodeen-reproductions` in the Git common directory. After `reproduced`, the same request returns its draft
  without a run, and a changed driver, label, proposal or timeout is refused.
- `--timeout` takes 1 to 60 seconds per case, 30 by default. A failed control stops the attempt.
- A label holds up to 80 letters, digits, dots, hyphens or underscores, a proposal one line of 200 characters,
  and a driver 64 KiB.
- Only the source is a copy: the driver runs with your account's access, so sandbox untrusted code yourself.

## Measure one instruction

`tools/guidance_trials.py`, in the repository only, runs eight **paid Codex sessions** per point on synthetic
inputs. Set `MODEL`, and keep transcripts in a new private folder outside Git, which the tool creates:

```sh
python3 tools/guidance_trials.py ../trial-03 --model "$MODEL" --point 3
python3 scripts/zagrosi_skills.py outcomes compare --spec ../trial-03/3/design.json --runs ../trial-03/3/runs.json
```

Repeat `--point` for more numbered paragraphs of [the guide](engineering.md). Each task asks for a Python rule
that tells two defects from two acceptable cases, whose [answers](../examples/outcomes/decisions.json) only the
scorer sees. `runs.json` holds the time to the first exact output, defects caught, false blocks and tokens.
