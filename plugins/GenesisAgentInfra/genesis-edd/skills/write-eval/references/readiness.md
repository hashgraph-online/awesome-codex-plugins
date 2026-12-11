# What makes a package ready, and the tiers

The conditions the CLI checks before a package can run, the two tiers, a
new project, and the limits of this release. [SKILL.md](../SKILL.md) gives
the main path; [commands.md](commands.md) the commands and gaps.

## What must exist and hold

For every scenario of the export:

- There is a package whose `tests/checks.json` names the scenario's
  requirement and name, bound (`spec_ref`) to the current export.
- Every THEN or AND line has a gating check whose `then` is that line, across
  the packages of the scenario, or is listed in `scenario.manual` with the
  reason. Never both.
- Every accepted requirement has a gating check in some package, unless all
  its lines are left to the user.
- A gating check cites its scenario's requirement as `intent`. Its `expect`
  says what this scenario must show, never stricter or broader than its line.
- `status` is `confirmed` when every expectation only restates the Spec.
  `draft` holds an expectation the Spec does not state, which is the user's
  to settle in the Spec.
- `dependencies` lists every external dependency with its mode, `live`,
  `frozen` or `simulated`, and the `stand_in` that replaces a frozen or
  simulated one. A missing `stand_in` causes a warning. A live one says how
  it is reached in `access`, and the user confirms it (`external_access`).
- The package is sealed, or declares the `live` dependency that needs the
  network.
- `instruction.md`, or each step's instruction, is the exact input the
  program receives.
- The environment builds `main`, through `environment/Dockerfile` or a
  `build` in the compose file, and exposes no expected result to the program.
- `tests/test.sh` is written and reads independent evidence.
- `tests/genesis.sh` and `tests/shared/` equal the shipped helper and the
  kit's `verifier/`, or the modules of it that `shared` in `checks.json`
  lists.
- The kit's `harness.json`, or the package's own, names the adapter.
- The last `eval check` proved the package as it is now:
  - **both tiers:** the probe left every gating check `unknown`, other than
    code tests, and every fixture written got its expected results;
  - **full tier, also:** every line a program checks has a reviewer's
    counterexample, and each gating check that asserts absence
    (`"absence": true`) or belongs to a package with a live dependency has
    a fixture that leaves it `unknown` with the scenario run and its
    evidence missing;
  - **checks.json 1.0:** every gating check, other than a code test, has a
    fixture for each of `pass`, `fail` and `unknown`, and every line has a
    reviewer's counterexample.
- The project's `.dockerignore` has a `.genesis` line, and no `.gitignore`
  rule hides a file that must be committed. `eval new` and `eval validate`
  warn about that.

Notes, not conditions: a `Task.md` for every package that declares a
dependency (`eval validate` names its headings when one is missing), and a
`PROJECT.md` in the kit.

## Tiers

The CLI works out one tier for the whole change, and `eval validate` gives it
as `tier: { eligible, reasons, readiness }`. A change is eligible for the
light tier only when all of these hold:

- it has packages, none declares a live dependency, and no model is named;
- every package is sealed;
- no adapter module the kit can scan imports a model SDK or a general HTTP
  client, and no package names an adapter module outside the kit;
- this machine's runs show no package, as it is now, that passed and failed
  on the same code, reported model use, or lost its records. In looking for
  a check that passed and failed on the same code, a judge check the user
  made gating counts like any gating check.

`reasons` names each condition the change misses. `readiness` is the tier
whose rules decide which packages are ready. The user may confirm the full
tier for an eligible change. The light tier is refused for one that is not
(`tier_light_unfit`). Hints that a result may depend on a model or an
outside service are reported as `variability_signals` and decide nothing:
SDKs in dependency manifests; `*_API_KEY` names; `*_TOKEN`, `*_SECRET` and
`*_PASSWORD` names (`credential`, but not a stand-in database's password
such as `POSTGRES_PASSWORD`); cookie and browser state names such as
`storageState` or `cookies.json` (`browser_state`); model API hosts; and the
hosts of common services such as slack.com or notion.com
(`service_host`). Each is named once, with the packages and the kit or
manifest files that hold it.

In the light tier, the proof that a line's checks can fail is asked for when
the user confirms (`line_unproven`). It is either the line's real failure at
the baseline, or a reviewer's counterexample. In the full tier the
counterexamples, and the triggered `unknown` fixtures above, are asked for
before a package is ready. Author fixtures are optional in both tiers; the
accepted run proves that a check can pass. In the light tier, write one only
for a reason you state, such as proving that the verifier reads its
evidence, and go in this order: the probes, the baseline, then a reviewer's
counterexamples only for the lines the baseline did not prove able to fail
(`eval review` lists them in `reviewer_brief.lines`). A line whose
judge check the user makes gating needs such a proof in either tier.
[review.md](review.md) gives the exact conditions.

## New project

In a project with no implementation, packages connect to an entry skeleton:
an entry point that starts and does nothing of the business, and a
`.dockerignore` with its `.genesis` line. The baseline runs on that skeleton,
so every expected baseline result is `fail`. `pass` and `any` are refused,
`unknown` is no mismatch, and a skeleton that already passes a check gives
`baseline_mismatch`. Nothing failed there for a real reason, so every line
needs a reviewer's counterexample. That can be proved only once its package
is connected.

In any project, application code written after `spec new` makes the baseline
run on other code than `spec new` recorded, and `eval review` lists that for
the user (`code_changed_before_baseline`). Here that is the skeleton. In an
existing project it is often the `.dockerignore` line alone, since the file
decides what enters the image. Add that line, and only that line, before
`spec new` when the packages build from the project root. Any other exclusion
changes every Docker build of the project and is the user's call. Added
later, tell the user before the baseline.

## Limits of this release

- Checks are decided by programs in the package: the verifier, code tests,
  and judges once the user makes a judge's line gating. A change whose every
  line is manual cannot pass a run.
- Packages use Harbor's shared verifier mode.
- Sealing is read from the package's files. The adapter runs on the host,
  outside the sealed network. The light tier rules out adapters that import a
  model SDK or an HTTP client and ends a loop when an attempt of one of its
  head runs or trials reports model use. It cannot see an adapter that sends
  requests another way.
- The CLI cannot tell that a `checks.json` changed from `draft` to
  `confirmed` within one export, or that an expectation is faithful to its
  line. The review and the user's confirmation cover those.
