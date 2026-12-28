# The direct loop

The direct path takes a change from its Spec export to the user's acceptance
without eval packages, Docker or Harbor: you implement, the CLI runs the
project's own tests and records what each test id came to, every THEN or AND
line of the export gets a result from those runs or from the user's
judgment, and the user accepts. Choosing it is the user's decision, asked in
the agent-spec skill's closing message.

Be plain with the user about what it is:

- The tests run on the user's machine, as the user, in the project folder.
  Nothing isolates them: no container, no sealed network. Only `PATH`,
  `HOME`, `LANG`, `LC_ALL`, `TMPDIR` and the variables the user allows
  reach them.
- Its acceptance is not an eval run. Its record says so in one sentence
  (`strength`).
- Only runs the CLI made count. Tests you ran yourself, and what you say
  about them, are no evidence.

Below, `edd` is this skill's launcher, as in [SKILL.md](../SKILL.md#the-cli).

## Starting

```sh
edd loop start <change> --direct --by <name> --ref <where they said so> \
  --runner 'unit=["python", "-m", "pytest", "-q", "--junitxml={report}"]' \
  [--runner 'NAME=[...]'] [--budget-runs N]
```

It needs the user's consent (`--by`, `--ref`), usually the same reply that
confirmed the rules, with the same ref. It also needs a readable Git work
tree and a current export. In a new folder, ask about local `git init` with
the Direct plan. Run it only with permission and outside any other Git work
tree. No staging or initial commit is needed. Preserve existing staged work.
A live eval loop (`eval_loop_live`) or direct loop (`direct_loop_live`)
prevents another start. The budget is 20 test runs unless `--budget-runs`
says otherwise.

The consent to start is also the go-ahead to implement. Once the loop
starts, write the tests and the code in the same turn; do not stop to ask
again. The next time you come back to the user is with the results, at
acceptance, or when something only the user can decide comes up.

A runner is a name and a JSON array of strings, the program first. No shell
runs it, so pipes, `&&` and `$VAR` do nothing. It holds `{report}` exactly
once: the CLI puts the path of a temporary file there, and the runner writes
a JUnit XML report to it. The test ids are appended to the array, each as
its own argument. A tool that cannot write JUnit XML to a path given on its
command line needs a small script in the project that runs it and writes
the report.

The result gives `must_show.start`, the view the user agreed to: the export,
the number of lines and requirements, the runners, the budget, the base line
when the change has one, and how many requirements are outside the Spec. Its
digest is recorded as `shown`. `lines` lists every line with its short id
and key.

Refusals (`DIRECT_LOOP_BLOCKED`): `loop_consent_missing` (user),
`runner_missing`, `runner_invalid`, `budget_invalid` (agent), the gaps of a
missing or drifted export (`handoff_missing`), `git_missing` (user, machine),
`eval_loop_live` and `direct_loop_live` (user).

## Lines

A line is a THEN or AND line of a scenario of the export. Its short id is
`REQ-x:S:N`: the Nth THEN or AND line of the Sth scenario of requirement
`REQ-x`, both counted from 1 in the order of the export. Its key is the
digest of its scenario, the one eval packages are bound with, plus `#N`, so
it stays the same while the scenario reads the same. `--bind`, `--lines`
and `--judge` take either one.

## Running tests

Run every test of the change in one run, and bind each test to its own
lines with `--bind LINE[,LINE]=TEST` (repeat it per test):

```sh
edd loop tests <change> --run unit \
  --bind REQ-x:1:1,REQ-x:1:2=tests/test_submit.py::test_failure_silent \
  --bind REQ-y:1:1=tests/test_submit.py::test_success_notifies \
  [--at-base] [--allow-env NAME]... [--timeout SECONDS]
```

A usual loop then takes two runs: one on the code before the change (the
new tests fail, so they are seen failing) and one after it (they pass).
Each run counts once against the budget, however many tests it runs. Do not
split tests into separate runs to bind them to different lines.

`--lines LINE[,LINE] -- TEST [TEST ...]` binds every test after `--` to
every line it names; it suits several tests that all hold the same lines,
and can be combined with `--bind` in the same run.

The CLI runs the runner with `{report}` filled in and the test ids
appended, in the project folder, for at most 900 seconds unless
`--timeout` says otherwise. The runner runs in a process group of its own:
on a timeout, an interrupt, or when the runner ends, the CLI stops every
process in it, so workers it started (pytest-xdist, vitest, npm scripts) do
not keep running. A line's tests are every test a run bound to it, for the
rest of the loop, except a test
id that no testcase of any readable report ever matched (a mistyped id):
it binds nothing and is listed under the line's `unmatched`. A test that
matched once stays bound; if it is renamed or removed later, the line is
`not_run` until the user judges it. A test id must not be empty or start
with `-`.

Each test id is matched to a testcase of the report:

1. exactly, as `CLASSNAME::NAME`, `CLASSNAME.NAME` or `FILE::NAME` (`FILE`
   is the testcase's `file`, else its testsuite's);
2. failing that, a pytest id `path/to/test_file.py::Class::test` matches the
   testcase whose `CLASSNAME.NAME` is the same path in dots without `.py`
   (`path.to.test_file.Class.test`);
3. failing that, `NAME` alone.

A testcase with a `failure` or `error` element is `failed`; several that
match are `failed` when one failed, else `passed` when one passed. No match,
or only `skipped` ones, is `not_run`, and the result warns. No readable
report makes every id `not_run` (`report_missing`). Run once and read the
warnings to see that your ids match.

Every run is appended to `.genesis/edd/<change>/direct/runs.jsonl`, outside
Git: the runner, its arguments (with `{report}` as written), the exit code,
the duration, the digest of the report, the code's digest (or, at the base,
the base commit and `from_project`: each path taken from the project, why
it was taken and the digest of what it held), each test id's result and the
lines. The result also gives the end of the runner's stdout and stderr.

- The CLI takes the code's digest before and after the run. A run during
  which the code changed counts for nothing but the budget
  (`discarded: "code_changed_during_run"`). Do not edit while tests run.
- `--at-base` runs the tests against the base's application code: in a
  temporary checkout of the change's base (`genesis.json` `adoption`, see
  the agent-spec skill), outside the project, removed afterwards, into which
  the CLI copies, from the project as it is now, the file of every test id
  that names one (the part before the first `::`) and every path given with
  `--keep PATH`: a file or folder the tests need, such as
  `tests/conftest.py` or a fixtures folder. A test id that names no file
  (`CLASSNAME.NAME`, `NAME`) brings no file: give its test file with
  `--keep`. Paths stay inside the project: none may be absolute, hold `..`,
  name `.git`, or lead out of the project through a symbolic link, and a
  folder's symbolic links are copied as written. A copy that fails is
  refused (`base_overlay_failed`) and not counted.
- A runner program given as a relative path with a folder in it
  (`.venv/bin/python`) is the base's when the checkout has it, else the
  project's (an ignored folder such as `.venv` is not in the checkout); the
  run records `program_from_project` then. If the project is installed into
  that environment in editable mode, the tests import the project's current
  code rather than the base's and pass there: that run shows nothing, it is
  not wrong.
- `--keep` takes any path inside the project, and nothing stops it from
  bringing application code into the base run, which then says little.
  `loop status` warns about every path base runs took beyond their test
  files (and the runner program, if it was the project's), and the
  acceptance view lists them under `taken_at_base`, so the user sees them.
  Keep only test helpers.
- It is refused when the change records no base (`base_missing`); `--keep`
  goes only with `--at-base`.

  So when a change was under way before EDD, run its tests once with
  `--at-base`. A test written for the change that fails on the base's code
  and passes now gives its lines test evidence without the user's judgment.
- `--allow-env NAME` passes one more variable. Pass it only with the user's
  consent.
- Every run counts against the budget: discarded runs, runs at the base, and
  a runner that could not start. When it is spent, runs are refused
  (`budget_spent`, owner user) until the user raises it:
  `edd loop budget <change> --direct --runs N --by <name> --ref <where>`.

Other refusals: `runner_unknown`, `tests_missing`, `test_id_invalid`,
`lines_missing`, `line_unknown`, `env_invalid`, `timeout_invalid`,
`keep_without_base`, `keep_invalid`, `keep_missing`, `base_overlay_failed`
(agent);
`export_changed` (user), when the current export is not the loop's.

## Evidence

`edd loop status <change> [--full]` gives every line on the code as it is
now, from the runs on the current code's digest:

- a bound test **failed** when any run on this code failed it: a later pass
  on the same code does not cancel it; **passed** when every run on this
  code that included it passed it; else **not_run**;
- a test was **seen failing** when a run at the base failed it, or a run on
  other code of this loop failed it before a run on the current code
  included it. A failure after the last run on this code does not count:
  run the test again on this code.

Each line is then:

| Class | When |
| --- | --- |
| `test_evidence` | Its tests pass on this code, and each was seen failing |
| `needs_judgment` | No test is bound to it, or its tests pass and one was never seen failing: the pass may say nothing of the change |
| `failing` | A bound test failed on this code |
| `not_run` | A bound test has no result on this code |

So a new test gives evidence when it fails before the implementation and
passes after it: write the test, run it, see it fail, then implement and run
it again. An existing test that already passed before the change shows that
behaviour still holds, and the user judges whether that is enough; `--at-base`
shows whether it failed at the base. Changing the code makes every line with
tests `not_run` until its tests run again.

Seen failing shows that a test can fail, not that the change made it pass:
the other code may differ from this one in the test itself. A test that
failed only while it was being written, before the application changed,
gives `test_evidence` all the same. The acceptance says so (`strength.note`);
tell the user which tests failed for a reason in the application.

By default `loop status` gives the counts, the lines that are not
`test_evidence` with why, the runs and the budget; `--full` lists every line
and run. It also gives:

- `outside_spec`: the requirements of the change the export left out
  (proposed, or held back by an open question), labelled "in the change but
  not in the spec, unchecked";
- `static_analysis`, when the export has impact entries or the change has a
  Map copy: the counts and paths only, labelled "static analysis, not run";
- `acceptance` and `accepted_outdated` once the code differs from the
  accepted code;
- `must_show`: the lines the user must judge, `outside_spec`, and
  `accepted_outdated`.

## Acceptance

Show the user `must_show` of `loop status`, the diff (whole for a small
change, else a summary and the files), and for each line to judge, what the
program does for it. One reply both judges those lines and accepts:

```sh
edd loop accept <change> --by <name> --ref <where they said so> \
  [--judge REQ-x:2:1=pass]...
```

Every line must be `test_evidence` or judged `pass`. It is refused
(`DIRECT_LOOP_BLOCKED`, with `must_show`) for a `failing` or `not_run` line
(`line_failing`, `line_not_run`, owner agent: run the tests on this code or
fix it), a `needs_judgment` line without a judgment (`line_unjudged`, owner
user), any `=fail` judgment (`line_judged_failing`, owner user), and an
export that changed (`export_changed`). Since the results are those of the
code as it is now, a change after the last runs refuses acceptance until the
tests run again.

It writes `.genesis/edd/<change>/direct-accepted.json`, committed with the
change: the export, the code's digest, commit and uncommitted files, each
line with its evidence (`test` or `judged`), its class when the user
accepted, its tests and seen-failing tests (a judged line that was `failing`
or `not_run` also records `overrode`, and the strength sentence counts
those), the runs used as evidence, the requirements outside the Spec, the digest of
the view the user accepted on (`shown`), who and where, the strength
sentence, and earlier acceptances. The eval path's `accepted.json` is never
written. The direct loop's state becomes `accepted`, and the result lists
the files still to commit (`uncommitted_code`, `uncommitted_records`):
committing is the user's call.

## Ending

- `edd loop decline <change> --by <name> --ref <where> [--reason <text>]`:
  the user says no; it ends the loop.
- `edd loop end <change> [--reason <text>] [--by <name> --ref <where>]`:
  ends the loop, as your call or, with `--by` and `--ref`, the user's.
- A new `spec export` or `spec import` ends a live direct loop on another
  export (`export_changed`), and `change abandon` ends it with the change.

A new direct loop starts with `loop start --direct` and the user's consent;
its runs start from nothing. While a direct loop is live, `eval confirm` and
the eval `loop start` are refused (`direct_loop_live`).

## Records

| Path | Holds | In Git |
| --- | --- | --- |
| `.genesis/edd/<change>/direct.json` | the current direct loop (`kind: "direct"`): export, start code, base, runners, consent, budget and its revisions, state, how it ended, and earlier direct loops | yes |
| `.genesis/edd/<change>/direct/` | `runs.jsonl`, every test run; its own `.gitignore` holds `*` | no |
| `.genesis/edd/<change>/direct-accepted.json` | the user's acceptance | yes |
| `.genesis/edd/<change>/decisions.jsonl` | each decision: `direct_start`, `direct_tests`, `direct_budget`, `direct_accept`, `direct_end`, `direct_decline` | no |

Loop commands go to the direct loop while it is live, when it is the
change's latest loop, or with `--direct`; `loop tests` also with `--run`.
Otherwise they go to the eval loop as before.

A requirement the user left to you (`spec confirm --delegated`) keeps
`shown_as: "agent's choice, authorised by the user"` on its lines in the
start view, `loop status`, the acceptance and its record. Show it so.

## Records changed by hand

The loop's `id` is the digest of its start record, with the budget it
started with; `runners_digest` that of its runners; each run's `id` that of
its other fields. A `direct.json` that does not match, or a budget that is
not the one it started with or the user's last revision, refuses runs,
acceptance and budget changes (`direct_record_changed`, owner user): the
user ends the loop and starts a new one. A line of `runs.jsonl` that is not
a run as the CLI records it (its id, its runner's argv with its test ids,
its report digest) counts for nothing but the budget, and `loop status`
lists it under `runs.broken`.

## Rules

- Never report a test result the CLI did not record, and never present a
  test you ran yourself as evidence.
- Never edit `direct.json`, `runs.jsonl` or `direct-accepted.json` by hand.
- Do not change a test to make it pass, or weaken one that failed. A test
  that is wrong is the user's call: tell them what is wrong and the
  evidence.
- Do not bind a test to a line it does not check to get `test_evidence`.
- Never pass `--allow-env`, `--judge`, `--by` or `--ref` without the user's
  own words.
