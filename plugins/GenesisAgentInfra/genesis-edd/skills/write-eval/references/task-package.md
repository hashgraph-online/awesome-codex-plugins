# Eval task package

The kit is shared by every package of the project; a package tests the
change.

```text
.genesis/edd/
├── harness/                    the kit, reused by every change
│   ├── harness.json            {"agent": "module:Class", "model": optional, "standin_image": "name@sha256:..."}
│   ├── PROJECT.md              how the program starts and what it writes where (eval plan)
│   ├── <adapter>.py            starts the evaluated program for Harbor
│   ├── standins/<svc>.json     one stand-in config per outside service
│   ├── environment/            Dockerfile, standin.py and record.py copies, seed data
│   └── verifier/               shared verifier code of older packages
└── <change>/
    ├── briefs/                 worker-<n>.md and review-<n>.md per group, written by eval plan
    ├── review/<n>.json         one reviewer's answers per group; review.json combines them
    └── evals/<case>/           a package; the journey package is evals/journey
        ├── task.toml           Harbor configuration
        ├── instruction.md      exact input for the program
        ├── Task.md             notes for a human reader (eval plan)
        ├── parts/<n>.json      the journey's parts, one per worker group
        ├── environment/        docker-compose.yaml; standins/<svc>.json seed data
        ├── steps/<step>/       multi-step only: instruction.md and tests/ per step
        └── tests/
            ├── checks.json     scenarios, checks, rules, fixtures
            ├── test.sh         verifier entry point
            ├── fixtures/       NAME.sh, NAME.patch, or NAME/STEP.sh
            ├── code/, judges/  code tests and judging programs, when used
            ├── genesis.sh, checks.py, shared/   copies eval sync writes; never edit
```

In `docker-compose.yaml`, `${GENESIS_EDD_HARNESS}` is the kit and
`${GENESIS_EDD_REPO}` the project root. Put a file in the kit when a second
package or change would repeat it; keep one package's input, expectations
and seed data in the package.

## The journey package

`eval new <change> --journey` writes it. `checks.json` 1.2:

```json
{
  "schema_version": "1.2",
  "status": "confirmed",
  "spec_ref": { "id": "report-notifications", "sha256": "sha256:<handoff id>", "scenario_sha256": "sha256:..." },
  "journey": [
    { "requirement": "REQ-submit", "name": "提交报告", "manual": [] },
    { "requirement": "REQ-notify", "name": "通知审批人", "manual": [] }
  ],
  "out_of_scope": [
    { "requirement": "REQ-submit", "name": "提交失败", "reason": "branch" }
  ],
  "happened": [ { "service": "reports", "method": "POST", "path": "/reports" } ],
  "dependencies": [ { "name": "notify-api", "mode": "simulated", "stand_in": "standin.py with the kit's notify config" } ],
  "checks": [
    { "id": "c1", "intent": "REQ-submit", "then": "报告状态为已提交", "expect": "报告状态为已提交", "role": "gating", "evidence": "reports",
      "rule": { "type": "state", "service": "reports", "collection": "reports", "key": "r-1", "where": { "status": "submitted" } } },
    { "id": "c2", "intent": "REQ-notify", "then": "审批人收到一条通知", "expect": "审批人收到一条通知", "role": "gating", "evidence": "notify",
      "rule": { "type": "effect", "service": "notify", "method": "POST", "path": "/messages", "where": { "body.to": "u-approver" }, "count": 1 } }
  ],
  "fixtures": [
    { "name": "journey", "origin": "author", "note": "generated from the rules", "expect": { "c1": "pass", "c2": "pass" } }
  ]
}
```

- `journey`: each requirement's success scenario, in the order the user
  walks them. With the Spec's markers, `eval new` puts there the scenarios
  marked `PATH success` or not marked, in Spec order; without them it lists
  every scenario and the lead moves the rest.
- `out_of_scope`: every other scenario, `reason` `"branch"` (the only
  reason). Together the two lists name every scenario of the frozen Spec
  exactly once. An out-of-scope scenario is not a gap.
- `checks[].evidence`: where the line's result shows, a service id or
  `reply`, from the line's `EVIDENCE`; `reply <path> ...` also gives
  `reply_fields`, the paths of the program's JSON reply a `reply` rule may
  read. A line marked `human` is manual instead. `eval plan` copies the services' library configs into the kit by
  it, and gives each group's worker those services.
- A gating check cites the requirement of a journey scenario in `intent`,
  and a THEN or AND line of that scenario in `then`. Delete the checks of a
  scenario you move to `out_of_scope`.
- `journey[].manual`: the lines of that scenario no program can judge, as
  `scenario.manual` below.
- `rule` or `recipe`, and `happened`: [checks.md](checks.md) gives the
  rule types, the matcher, recipes, when a rule is `unknown`, and the near
  misses `checks.py` generates. Workers write rules into
  `parts/<n>.json` ([checks.md](checks.md#parts-files)), and `eval sync`
  merges them into `checks.json`.
- One author fixture that walks the whole journey and expects `pass` for
  every check: `eval sync` generates it from the rules,
  `tests/fixtures/journey.sh`, unless the package has one of its own. A line
  whose every gating check has a rule needs no reviewer's counterexample:
  the near misses generated from that fixture's evidence prove it can fail.
- Seed data: `environment/standins/<svc>.json`, in the kit config's format,
  merged after it (collections replace by name, routes tried first);
  `eval sync` writes it from the parts.
- A goal that takes several turns uses steps (below).

`eval plan` writes `tests/test.sh`:

```sh
here=$(dirname "$0")
. "$here/genesis.sh"
python3 "$here/checks.py" --checks "$here/checks.json" --evidence /evidence --rows "$GENESIS_ROWS" --out "$GENESIS_OUT"
finish
```

Add a `judge` line before `finish` for a line whose meaning needs judgment.

### The positive fixture

`tests/fixtures/<name>.sh` runs in `main` in the program's place. It does
what the program would: it calls the stand-ins at `$<SVC>_URL` with
`$<SVC>_TOKEN` (a recipe's `request` in the generated one), and starts the
recorder for a reply
([verifier.md](verifier.md#when-the-reply-is-the-outcome)). It never writes
`/evidence`. It ends with `exit 0`; a nonzero exit is a broken fixture.

## Multi-step packages

- each turn is a `[[steps]]` entry with a `name` in `task.toml`, in order;
- each step has `steps/<name>/instruction.md` and `steps/<name>/tests/test.sh`;
- every check names its step in `at`, and only that step's verifier output
  counts for it;
- a fixture has one script per step, `tests/fixtures/<fixture>/<step>.sh`.

## PROJECT.md and Task.md

`eval plan` writes both from the kit and `checks.json` while each is
missing, a template, or starts with the line `<!-- written by eval plan:
... -->`; remove that line to keep an edit.
`PROJECT.md` says how the program starts, each dependency and its stand-in,
which records prove an effect, and known traps. The reviewer reads it, so it
never says how a check judges: no expected value, comparison or which check
reads what. `Task.md` says how the journey is triggered, what is simulated,
choices the Spec does not state (heading "Choices made here", shown to the
user) and what is not covered: the branches and the manual lines with their
reasons.

## Older packages: one scenario each

A package written without `--journey` names one `scenario` instead of
`journey`:

```json
"scenario": { "requirement": "REQ-complaint-reply", "name": "回复投诉",
  "manual": [ { "then": "回复的语气礼貌", "reason": "语气没有程序能判断" } ] },
"checks": [
  { "id": "j1", "intent": "REQ-complaint-reply", "then": "回复的语气礼貌", "expect": "回复的语气礼貌",
    "role": "diagnostic", "kind": "judge", "program": "judges/tone.py", "timeout_sec": 120 }
]
```

Its checks may be decided by the kit's `verifier/` code instead of rules;
`shared` lists the modules it uses. 1.1 packages stay valid. A 1.0 package
(checks without `then`) is refused by `eval confirm` and `loop start`
(`then_unbound`) until upgraded to 1.1.

## Fields

| Field | Values | Meaning |
| --- | --- | --- |
| `schema_version` | `1.2`, `1.1`, `1.0` | `--journey` writes `1.2` |
| `status` | `draft`, `confirmed` | `draft` holds an expectation the Spec does not state (`case_draft`, the user's) |
| `spec_ref` | `id`, `sha256`, optional `draft`, `scenario_sha256` | The export or draft the package is bound to |
| `journey`, `out_of_scope` | see above | 1.2 journey package, in place of `scenario` |
| `scenario` | `requirement`, `name`, `manual` | One scenario per package |
| `happened` | list of matchers and `{"reply": true}` items | The scenario happened when each has a match ([checks.md](checks.md)) |
| `shared` | list of `verifier/` paths | Older packages: the kit modules copied into `tests/shared/` |
| `dependencies[]` | `name`, `mode`, `stand_in`, `note`, `access` | Each outside dependency: `live`, `frozen` or `simulated`. A live one needs `access` ([environment.md](environment.md#how-a-live-dependency-is-reached)) and takes the full tier |
| `checks[].id` | `c1` … | The verifier reports under this id |
| `checks[].intent` | requirement id | A gating check cites its scenario's requirement |
| `checks[].then` | one THEN or AND line | Copied from the Spec; whitespace runs fold to one space |
| `checks[].then_group` | 2 to 4 lines | Gating lines that can only fail together; the user decides |
| `checks[].expect` | one sentence | Starts as the `then` text; never stricter or broader. A different text is shown to the user (`expect_differs`) |
| `checks[].role` | `gating`, `diagnostic` | Only gating checks decide; a diagnostic one covers no line |
| `checks[].rule` | object | How `checks.py` decides ([checks.md](checks.md)) |
| `checks[].recipe` | `op`, `args` | An operation of the kit config that `eval sync` turns into `rule` ([checks.md](checks.md#recipes)) |
| `checks[].evidence` | service id, `reply` | Where the line's result shows, from the Spec's `EVIDENCE` |
| `checks[].reply_fields` | dotted paths | With `reply`: the only `stdout.json` paths its rule may read, beside `exit_status` and `signal` |
| `checks[].kind` | `verifier`, `code_test`, `judge` | Default `verifier`. A judge stays diagnostic unless the user makes its line gating (`--judge-gating`) |
| `checks[].command`, `program`, `timeout_sec` | path, path, seconds | A code test under `tests/code/`, a judge under `tests/judges/`; default 300 s |
| `checks[].absence` | `true` | The check passes because something is not found |
| `checks[].at` | step name | Multi-step only |
| `fixtures[]` | `name`, `origin` (`author`, `review`, `self-review`), `note`, `then`, `kind`, `patch`, `expect` | `expect` maps check ids to `pass`, `fail` or `unknown` |

`eval validate` works out readiness; no field marks a package runnable.

## Coverage

- Every THEN or AND line of a covered scenario has a gating check whose
  `then` is that line, or is manual (`then_uncovered` otherwise). Not both,
  in a package (`case_invalid`) or across packages (`then_conflict`).
- Every accepted requirement needs a gating check unless every scenario of
  it is out of scope or every line is manual.
- A check that something must not happen still needs the scenario to have
  happened. No input, no execution and no log are not a pass.

## What the verifier writes

`tests/test.sh` writes `/logs/verifier/check-results.json` and
`reward.json` through `genesis.sh`:

- `gate ID RESULT EVIDENCE` (gating), `note ID RESULT EVIDENCE` (diagnostic);
  `RESULT` is `pass`, `fail` or `unknown`.
- `gate_code`, `note_code ID PROGRAM [SECONDS]` run a code test, `judge ID
  PROGRAM [SECONDS]` a judge: exit 0 is `pass`, 1 to 123 `fail`, anything
  else `unknown`.
- `finish` writes both files; `reward` is 1 only when every gating check
  passed. A check recorded twice is `unknown`.
- A check an outside service blocked (401, 403, 429, a CAPTCHA, a login wall,
  a missing credential) has evidence starting `blocked:` and the cause, and
  counts as `unknown`.

## Package identity

Runs and proofs record digests of the package with the kit; `Task.md`,
`PROJECT.md` and editor files are left out.

- `run_digest`: everything but fixtures. Results compare only within one.
  A loop holds it.
- `proof_digest`: what `eval check` proofs rest on; leaves out `spec_ref` and
  the adapter, so editing the adapter or re-binding keeps proofs.
- `check_digest`: what the package checks. A verdict is kept while it holds.
