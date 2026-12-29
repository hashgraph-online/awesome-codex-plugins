# Check the changed packages

Mutation testing changes a small piece of production code in a copy and checks whether a test notices. To see which
lines your tests miss, without a plan or a tool to install, use
[`test-gaps`](https://zagrosi-code-nicodeen.docs7.io/write-tests). This page is about the scored gate of a build; for a
first run, follow the [verification guide](https://zagrosi-code-nicodeen.docs7.io/verification). Agents run the
gate in the [sealed tests Finish order](../skills/implement/references/sealed-tests.md#finish-order).

## Before implementation

Plan and implementation preflight return `mutation_plan`. `scope: inventory` means no planned paths were found,
so its packages are only candidates. Check the files you mean to change, new ones included:

```bash
python3 "$plugin_root/scripts/zagrosi_skills.py" mutation-plan \
  --target-dir "$project" --file web/src/fee.ts --file api/price.py
```

This runs nothing. Read each package's entry, since a successful inspection can still list missing tools.

- **Python** uses the built-in mutator.
- **TypeScript** uses the nearest package's Vitest, with a Stryker core and Vitest runner that fit it and your
  Node version. Install the project's dependencies if Vitest is missing.
- When Stryker is missing or doesn't fit, ask for approval of a temporary npm download before work starts, or
  agree on a project command. Never add tools to the project for this check.

## At Finish

The gate needs a plan whose sealed tests are revealed. It mutates changed lines outside tests, in a copy of the
target, and runs your passing test command on each mutant:

```bash
python3 "$plugin_root/scripts/zagrosi_skills.py" mutation-gate \
  --target-dir "$project" --planning-dir "$plan" -- python3 -m pytest
```

For a TypeScript-only project, supply its own command, such as `npm test`. In a mixed one, supply the Python
command: Vitest runs through Stryker by itself.

- `--estimate` before `--` runs your tests once to project the Python time. With TypeScript changed, it only
  lists packages and runs nothing.
- `--allow-download` before `--`, after approval, installs the latest compatible `@stryker-mutator/core` and
  `@stryker-mutator/vitest-runner` in a disposable folder, without lifecycle scripts or project changes. npm may
  keep them in its cache.
- The copy holds no virtual environment, so run Python through the target's interpreter, such as
  `.venv/bin/python -m pytest`. It drops variables named like secrets unless `--keep-env NAME` passes one, and those
  that tell uv, Hatch, tox or Cargo to install or build elsewhere.
- Leave checks of source bytes, such as hash or manifest tests, out of the command.
- Use only trusted code: tests, Vitest configuration and plugins run with your permissions.

The change counts from the seal's base plus work merged in from the default branch (`origin/HEAD`, else
`origin/main` or `origin/master`). Files with a generator header, such as `@generated` or
`Code generated ... DO NOT EDIT`, are listed as `generated` and skipped, an edited one only if its base version
already had the header.

### What it mutates

Python operators, constants, conditions and returns first, then whole statements: it drops a call whose result
goes unused, deletes an assignment, `del`, `raise`, `break`, `await` or `yield`, empties a `for` loop's
iterable, and swaps two statements when one may fail and the other records lasting state. Logging calls,
`return`, `continue`, `assert`, imports and docstrings get no statement mutant. At most 100 mutants run.

### Wrong versions

To test a mistake no operator writes, make it in a copy of one changed file, on lines the change touches. From
the target folder, save `diff -u FILE COPY`, naming FILE with `/`, as
`{planning_dir}/implementation/verification/wrong-versions/NAME.diff`, with nothing else in that folder. Up to
20 run beside the built-in mutants as `H001` onward, with origin `hand-written`. They never lift built-in
mutants below the threshold. Run the gate again after you edit the folder.

### Your own tool

For other languages, custom Stryker options or after `mutation-untested`, pass the project's command and its
`--report`: Stryker JSON, PIT `mutations.xml` or a `cosmic-ray dump`. It replaces the built-in run and refuses
wrong versions. A run stopped at `--timeout` is refused as `mutation-tool-timeout`. A whole `{changed_files}` or
`{changed_ranges}` argument becomes one argument per file or range, and joins with commas inside a longer one;
`NICODEEN_CHANGED_FILES` and `NICODEEN_CHANGED_RANGES` list them one per line.

## Read the results

Each package and the whole run must meet the sealed threshold from five scored mutants up; smaller samples read
`unscored`. `unmutated` lists TypeScript files without a scored mutant, such as type-only changes, and leaves
the gate `untested`. It also lists files in other languages, which stop blocking a run without TypeScript once
one mutant scores: review those yourself. `uncovered` lists files whose every mutant has `NoCoverage`, and
blocks it. A tool failure or timeout leaves no fresh receipt.

Check survivors even when the score passes. Take a charge above ten units:

```ts
export const fee = (rate: number) => rate > 10 ? rate * 2 : 0
```

Tests at `fee(9)` and `fee(11)` miss the change from `>` to `>=`. Add `expect(fee(10)).toBe(0)` to the ordinary
tests, never to the sealed ones, and run the gate again.
