# Prove what an area lists

`adopt prove` copies the project, runs the tests there as they are, then breaks the cited code in one small way at a time.
A requirement is `verified` when a test **that it cites** fails for every break. Another test that fails doesn't count:
the next person would not know that it matters here.

## Choose the command

Each break costs one run of the command after `--`, and a requirement gets up to 8 of them. So give the fastest one that
still runs the area's tests:

| Tests run by | Command |
|---|---|
| Vitest, Jest, node, RSpec, PHPUnit | `npx vitest run "{tests}"`, `npm test -- "{tests}"` |
| pytest | `.venv/bin/python -m pytest -q "{tests}"`, for Django with `--no-migrations` |
| `manage.py`, Go | `python manage.py test "{tests}"`, `go test "{tests}"` |
| cargo, Maven, Gradle, sbt, dotnet, swift | No `{tests}`, since they take no files. Name the tests: `cargo test --no-fail-fast cart` |

Leave `{tests}` as it is. It stands for the files that a requirement cites (packages for Go, modules for `manage.py`), so a
test file that is broken holds up only its own requirements.

- **Time:** a run ends after 100 seconds unless `--budget` gives it more. Give a slow suite `--budget 1800` and run it in
  the background. What is finished is saved, `adopt check` shows it, and the next run goes on with the rest.
- **The copy** has your files and `node_modules`, but no other folder that Git ignores, no `.env` and no variable whose
  name looks secret. `--keep-env NAME` passes one on. Build output that the tests need is made by the command itself, as in
  `sh -c 'make ui && go test ./...'`.
- **A database** the tests use is the same one as always: point them at a throwaway one.
- **Names:** keep the runner's usual report on, since nicodeen reads in it which test failed.
- **Several suites** need a run each: name the requirements with `--req`.

## Read what it says

> REQ-CART-01 Put a product in the cart: partly-proven, its tests noticed 6 of 8 mistakes (23 possible)

| Below it | So |
|---|---|
| ``cart.ts:9 `cart.set(id, count);` -> nothing: no test that ran fails`` | If the sentence is about this line, look in the other test files for one that notices it, and write one if there is none. If it is not, cite less. If the break does no harm, accept it |
| `only “holds ten” fails, and the proof does not cite it` | Cite that test too, if it is about this behavior |
| `a test fails that the output doesn't name` | Its report hides the names, or something fell over before any test ran. The output is below |
| `was not tried: no ready-made mistake fits these lines` | Say what to break with a `Break`: SQL, templates, settings and one name in a list need one |
| ``The break `old` -> `new` was not tried: it doesn't compile``, `…: the tests don't load with it`, `…: it stops the whole run` | Correct your `Break` |
| `the run ends there` | The command stops at the first failure. Give it the option to go on, or leave out `--bail` and `-x` |
| `passes with cart.test.ts broken, so it doesn't run it` | Give the command that runs that file |
| `the code or the sentence changed` | [Read what changed](keep-it-true.md#settle-what-check-lists) first |
| `The time was up` | Run it again with the budget it names |

8 breaks are a sample. They begin with what costs most: a permission nobody asks for, a filter that is gone, a password
kept as typed. Where being wrong costs money, data or access, try more with `--each 30`. `1 of 1` proves little: add a
`Break` for what else could go wrong there, such as `"/signin"` -> `"/signup"`.

## Write the missing tests

Run the whole suite once before the first and keep what fails: later you have to tell those from what a new test upset.

Begin with the lines that would hurt. A test for an adopted area expects what the code does today, so one that fails at
once is a find: list it under Odd behavior, with what you expected, before you change the test. Name each new test in the
entry's `Proof` and run `adopt prove` again; nothing has to be recorded for that.

## Accept a gap

Some breaks change nothing that anyone could see, such as `<` for `<=` where both sides give the same, or a line that
sets what is set already. That one is dead code: tell the user. Copy the line into the entry as it was printed, and say
why:

```markdown
- Gap: `if (left < 0) {` -> `if (left <= 0) {`: nothing left and none taken look the same
```

`adopt check` keeps showing it. “Hard to test” is no reason: leave that one partly proven, which is the truth.

## What the states mean

| State | Because | Next |
|---|---|---|
| `pending` | It has an entry but no record, or its entry cites other code now | `adopt record` |
| `unproven` | It names no test, its tests have not met broken code or a changed `Break` yet, or they noticed no break | Name or write one, then `adopt prove` |
| `partly-proven` | Its tests notice some breaks and miss the listed ones, or a place was not tried | See above |
| `verified` | Its tests failed for every break that was tried, but for the gaps you accepted | Nothing |
| `failing` | Its tests fail on the code as it is | [Debug](../../debug/SKILL.md) |
| `stale` | Its code, its tests or its sentence changed since | [Read what changed](keep-it-true.md#settle-what-check-lists) |
