# QE playbook

Code review reads the change. This playbook decides what to test, writes it as a plan that a test runner CLI or this agent can run, and sets the proof every result must carry. Use it after the panel. The verdict sets how deep the testing goes.

Two results matter most: the bugs found, and a coverage map that shows which changed behaviors were proved and which were not.

Verdict names map to depth: yolo merge is "✓ YOLO · merge it", light review is "~ YOLO after a skim", deep review is "✗ NO YOLO · read it line by line", block is "✗ NO YOLO · do not merge".

## Proof

A result without proof does not count. Every scenario, pass or fail, has both:

1. **A machine check.** An assertion on something exact: a return value, an API response, a database row, page text, an error class, a clean console. A screenshot alone never decides a pass.
2. **Saved evidence.** For anything with a screen: a screenshot after every step, plus a video or trace of the whole run. For code with no screen: the command, its full output saved to a log file, and the assertion that ran. Store evidence under `.yolo-merge/runs/<short commit>/evidence/`.

Before you trust a pass, prove the check can fail: run it on the base snapshot, or against a known-bad value, and see it fail. A check that cannot fail proves nothing.

The expected result must come from a source: the spec or docs of the behavior, the base snapshot, a reference implementation, the pull request description, or an existing test. Write the source in the scenario. A failure against an expectation with no source is "needs confirmation", never a product defect. The test must run the real code. A test that copies the code under test proves nothing about it.

A bug counts as confirmed only with all of these: steps to reproduce, expected and actual result, the snapshot it failed on, the evidence file (video, trace or log) that shows the failing step, and a second run that fails the same way.

## Rules for every level

- **Test the exact snapshot.** Record the commit, and add "+ uncommitted changes" when the working tree is dirty. A pass counts only for that snapshot.
- **Never touch the user's work.** Do not switch branches, stash or reset. When a scenario needs the base snapshot, ask first, then use a separate worktree.
- **Use the project's own tools.** Find the test command and the e2e or integration setup the repo already uses (its README, contributing guide, CI config or package scripts). If a run fails on a missing build output, run the repo's build for that package once and rerun. Add no new test framework. If the repo has no test runner, test the changed function in isolation with the language's own runtime.
- **Local and isolated by default.** Run without asking only what stays on this machine: unit tests, and integration or e2e tests against a local app with local data. Ask first, naming the target, before anything that can change shared state or send data out: a database that is not a disposable local copy, a staging or shared service, cloud or CI state, payments, emails, messages, a cloud test runner or a tunnel.
- **Plan, then write.** The plan file under `.yolo-merge/` is the skill's own and needs no approval. Show the plan, then write test files only after the user agrees. Name new test files with a `yolo-merge` prefix in the folder where the repo's runner finds tests. List them in the plan, and at the end ask whether to keep them.
- **Rerun a failure once** when it involves timing, a browser, a network or a service. A deterministic unit failure needs no rerun. If a rerun passes, mark it unstable.
- **Sort every failure** into one class: product defect (the change is wrong), test defect (the test or its assertion is wrong), or environment (setup, data, network, missing service). Only a product defect counts against the merge.
- **Grade from evidence.** Judge each result from the saved evidence. If you wrote the change in this session, report the evidence, leave the verdict as it is, and ask for a fresh agent or a person to grade it.
- **Say what was real.** Every result carries one line on what ran for real and what was mocked or stubbed. A pass on mocked data proves only that the UI handles that data.
- **Name what you could not test.** A scenario that needs a service, a secret or data you do not have is "not tested", with the reason. It never counts as a pass.
- **Redact secrets.** Replace any key, token or password in evidence with its first four characters and "…".

## Step 0: route the change and pick the environment

Route the change with `references/routing.md`: path rules first, your own typed answers only for files the rules cannot settle, and the wider route whenever the two disagree. Then load the matching playbook:

| Route | Playbook |
|---|---|
| Frontend only | `references/playbook-frontend.md`: states, worst-case mock data, layout shift, a UI critique |
| Backend, contract or data only | `references/playbook-backend.md`: callers, contract diff, old clients, migrations, deploy order |
| Frontend plus backend | `references/playbook-full-flow.md`: both playbooks, then the seam and journey checks in that file |
| Config only | `references/playbook-backend.md` for the services the config reaches, plus every default and flag state |
| Test only | Run the new tests and prove each one can fail |
| Docs only | No test run. Say so in the QE panel, with the reason |

The verdict still sets the depth inside the playbook (Step 2). For "YOLO · merge it", run only the existing and new tests that cover the changed files.

Write the route and its reason into the plan file (`route`, `route_reason`) and print them first, so a reviewer can correct them before anything runs. When a scenario needs a running build, pick where it runs with `references/environment.md`. This machine is the default.

Before you call a difference a defect, read the history of those lines (blame, the pull request that added them, linked issues). Behavior that a past change chose on purpose is "needs confirmation" until the author answers.

## Step 1: map changes to behaviors

Before picking scenarios, list each changed hunk and the behaviors it can change for a user or a caller. Read past the hunk when the meaning lives elsewhere: a one-line import or config swap can change escaping, encoding, defaults or error types across a whole page. Each behavior gets at least one scenario, or "not tested" with a reason. This map is the coverage map.

A diff that adds or changes tests is a behavior too: run those tests first. A new test that fails on this snapshot is a product defect until proved otherwise.

## Step 2: pick the depth

Every level writes the plan file and prints the QE panel.

| Verdict | Test job |
|---|---|
| ✓ YOLO · merge it | Run the existing and new tests that cover the changed files |
| ~ YOLO after a skim | Same, plus one scenario per behavior in the map. For a library or backend change, call each changed public function or endpoint with typical input |
| ✗ NO YOLO · read it line by line | A scenario set for each hotspot that step 4 of the skill did not rule out (below), plus one scenario per remaining behavior |
| ✗ NO YOLO · do not merge | First write a test that reproduces the hotspot with the highest probability. It should fail on this snapshot. If it passes, treat that hotspot as disproved and move to the next. Then do the line-by-line set |

If a repo path rule forces NO YOLO and there is no hotspot, use the area scenarios for the areas that path touches. When "Tests needed" is 0.6 or higher at any verdict, add the missing tests to the plan.

## Step 3: use the strongest technique that fits

| Technique | Use it when | Proof |
|---|---|---|
| Differential run | A base snapshot or a reference implementation exists (the old version, a standard library, the upstream it mirrors) | Same inputs on both, every difference listed. A difference outside the behavior map is a finding |
| Property check | A changed function is pure | One invariant (round trip, idempotent, ordered, within bounds) over 100 or more generated inputs. A counterexample is a bug, shrunk to the smallest input |
| Shared state check | The change writes to an object, cache or module value that outlives one call | Call it with input A, then input B, on the same instance and in parallel. B must not see A's state |
| Rendered output | The change affects anything a user sees, including templates, escaping and encoding | A screen scenario that asserts on the rendered text or DOM, with a screenshot |
| Static absence check | The bug type is a code pattern (injection, secret, unsafe call) and the repo has a pattern scanner configured | The rule id and the clean result for the changed files |
| Mutation check | Time allows and the repo has a mutation tool configured | Mutate only changed lines. A mutant that survives marks a line no test guards |

## Scenarios by bug type

Make each scenario concrete: the input, the user or caller, and the expected result. Target the hotspot's `file:lines`.

| Bug type | Scenarios to test |
|---|---|
| missing authz check | Call the changed route or action as an anonymous user, with an expired or revoked token, as a user with the wrong role, and as the owner of a different record. Expect a refusal, no data in the response, and no change in stored state. Then call it as an allowed user and expect success |
| injection | Send hostile input to each changed parameter: SQL quotes and comment markers, HTML and script tags, template syntax, shell metacharacters, path traversal, very long strings. Expect no extra rows read or written, no command run, no file read outside the allowed folder, and output escaped where it is shown |
| race condition | Run the changed operation twice at the same time on the same record or instance. For a create, spend or dedupe: one success and a clean refusal or no-op. For two different updates: both kept, or one explicit conflict error. Never a silent lost update or state leaking from one call to the next |
| null handling | Send each changed field as missing, null, empty, whitespace, 0, false, an empty list and a nested null. Expect a clear error or a documented default |
| off by one | Test zero items, one item, the limit minus one, exactly the limit and one past it. Test the first and last page, a zero or negative page size, both ends of any range, and position or offset values in output |
| breaking API change | Send the request shape from before this branch. Expect it accepted, with every old field and type in the response or return value. For exported functions, config and message formats, call them the way old callers do. Expect the same error class as before for bad input. A versioned error is fine only when the caller sends a version |
| unsafe migration | Only on a disposable local database. First print the connection target and confirm it is local. Run up, check constraints and backfilled data, run down, then up again. Check row counts against what the migration intends. For a destructive change, check that the app code from before this branch still works on the new schema |
| swallowed error | Make the dependency fail (timeout, error response, empty result). Expect the caller to see a failure, or the documented fallback, and no partial state saved. A log line with a success result is a fail |
| performance regression | Run the changed path with 1x and 10x input. Expect time and query count to grow at most in proportion. Far more than ten times the queries for ten times the input is a fail |
| secret leak | Search the diff, logs, error responses, stack traces, URLs and query strings for keys, tokens, passwords and auth headers. Expect none |

For each changed area at 0.5 or higher with no hotspot, add one scenario:

| Area | Scenario |
|---|---|
| auth/permissions | The missing authz check set for the changed route |
| payments/billing | A zero, negative and foreign-currency amount, rounding on a split, a refund, and the same charge sent twice (expect one charge) |
| data/migrations | The unsafe migration set |
| API contract | The breaking API change set |
| concurrency | The race condition set and the shared state check |
| infra/config/CI | A dry run or config check of the changed file with the tool the repo uses. Ask first if it reaches cloud or CI state |
| dependencies | Check the lockfile for known vulnerabilities with the repo's package tool, then call each code path that uses the changed package |
| UI | The changed screen at phone width, the empty state, long text and keyboard-only use, each with a screenshot |

## The plan file

Write the scenarios to `.yolo-merge/runs/<short commit>/plan.json`. Every runner reads and updates it, so no result is lost between them. One entry per scenario:

```json
{
  "id": "S3",
  "route": "full flow",
  "route_reason": "frontend 1, backend 1, data 1",
  "behavior": "Admin users page refuses viewers",
  "area": "auth/permissions",
  "hotspot": "missing authz check",
  "target": "src/admin.js:10-13",
  "technique": "rendered output",
  "level": "e2e",
  "steps": ["Sign in as a viewer", "Open the admin users page"],
  "check": "Response is 403 and the page shows no user rows",
  "source": "Admin pages are admin-only, per the roles doc",
  "executor": "runner cli",
  "status": "planned",
  "class": null,
  "defect": null,
  "evidence": []
}
```

`level` is unit, integration, api or e2e. `status` is planned, passed, failed, unstable, blocked (the environment was not ready) or not tested. `class` is product defect, test defect, environment or needs confirmation when the status is failed. `source` says where the expected result comes from. `defect` groups scenarios that show the same bug (D1, D2). `executor` is repo tests, runner cli or agent. `evidence` lists the screenshot, video, trace and log paths. Ask the user once whether to commit the runs folder or ignore it in git.

## Running the plan

The plan file is the contract. Whoever runs a scenario writes its status and evidence back into the same entry. Each entry carries what the runner needs and nothing it has to guess:

- **Target:** the build or URL of this snapshot, and how to start it locally.
- **Preconditions:** accounts and roles, test data, feature flags. Name each one; never put a secret value in the plan.
- **Steps and check:** steps in user words, and one exact check per scenario.
- **Evidence required:** a screenshot per step and a video or trace for screen scenarios, the log for the rest.

Pick the runner per scenario, and never block on one that is missing:

1. **Code scenarios:** unit, integration and api scenarios run with the repo's own test command. Save the output to a log.
2. **Screen scenarios, test runner CLI:** if the user has a test runner CLI, hand it the plan file and read its results and evidence back.
3. **Screen scenarios, this agent:** otherwise drive the app yourself with the browser or computer use tools this session has. Take a screenshot after every step and record a video or trace when the tools allow.
4. **Nothing available:** mark the scenario "not tested" with the reason, and keep going with the rest.

If the runner works outside this machine, it sees code paths and hotspots. Ask first, naming it. If the app runs locally, it needs a tunnel to the local port: name the risk that the app becomes reachable from the internet, prefer a tunnel with access control, and close it when the run ends.

If a skill that the panel names for a hotspot is not available, review those lines by reading them, and test them with the scenarios above.

## Report

After the tests run, print the QE panel in a code block. Keep each line under 100 characters and shorten long paths from the left.

```
╭─ yolo-merge QE  <branch> @ <short commit> + uncommitted changes
│ ✗ 1 bug (3 scenarios) · 6 passed · 1 unstable · 0 test defect · 0 environment · 1 not tested
│
│ D1 missing authz check  src/admin.js:10-13
│   ✗ wrong role gets 200, expected 403      evidence/S3.webm
│   ✓ anonymous user gets 401                evidence/S2.png
│ race condition          src/cart.js:40-58
│   ~ double add passes on rerun             evidence/S5.log
│ unsafe migration        db/0042.sql:3-9
│   - not tested: no disposable database
│
│ Coverage           proved / behaviors
│ auth/permissions   ████████████░░░░  3/4
│ concurrency        ████████░░░░░░░░  1/2
│ data/migrations    ░░░░░░░░░░░░░░░░  0/1  not tested
╰─ verdict stands: NO YOLO · do not merge
```

Bugs count distinct defects. Scenario counts follow in brackets. For YOLO · merge it, the panel has the summary line, the coverage lines and the verdict line only. Coverage counts behaviors from step 1 with a passing or failing proved scenario. A behavior with risk and no proof is a gap: name it in the summary.

For each confirmed bug, print a bug card after the panel: title, `file:lines`, steps to reproduce, expected, actual, snapshot, evidence path, and a one-line fix direction.

Then say whether the results change the verdict:

- A product defect keeps or raises NO YOLO.
- The verdict can go down one step only when every planned scenario passed. Any unstable, not tested, test defect or environment result keeps it where it is.
- Results never lower a verdict below a repo path rule, and never give YOLO · merge it.

## Learn from results

Record what the tests teach in the repo rules file, with the evidence after `#`, and show the change as a diff before writing it:

```
- deep: src/admin/**            # QE product defect D1, a1b2c3d
- seen: race in src/cart/**     # disproved by QE, a1b2c3d
- ignore: race in src/cart/**   # disproved twice: a1b2c3d, e4f5a6b
- declined: e2e in docs/**      # user declined, 2026-12-18
```

A product defect strengthens the path rule for its file. The first disproof adds a `seen` line. A second disproof for the same bug type and path replaces it with an `ignore` rule. A `declined` rule stops that kind of scenario for that path.
