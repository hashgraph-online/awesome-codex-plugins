# Before an edit, and the checks after it

`workflow brief` says what a change will touch, and `workflow checks` runs several checks at once. What to say to your
agent is in the guides to [reviews](https://zagrosi-code-nicodeen.docs7.io/review#find-affected-callers) and
[proof](https://zagrosi-code-nicodeen.docs7.io/verification). To run them yourself, set `helper` to the absolute path of
the installed `scripts/zagrosi_skills.py` and work in a Git project. Without `--pretty` both print JSON.

## Look ahead

```sh
python3 "$helper" workflow brief --file src/orders.py --file web/cart.tsx --pretty
```

It reads the project as it is on disk, changes nothing and names the first few of each, or with `--all` every one:

- **Who uses them**: the files whose imports lead there in Python, JavaScript or TypeScript, with the line and the names
  they use. `uncertain` marks one that the import alone can't settle, such as a path that is completed as it runs.
- **What covers them**: tests and benchmarks that import a file or carry its name, and features on the
  [map](features.md).
- **Accepted examples**: the files beside them, the most imported first, as the main branch or `--base` had them when
  your branch left it.
- **What a rollout has to mind**, where a path speaks of sign-in, payments, the database, deployment or dependencies.
- **What others left**: [notes](https://zagrosi-code-nicodeen.docs7.io/resume#leave-a-handoff-note-when-there-is-no-plan)
  from the project's worktrees on this computer, first those that name a file, and whether their checks still hold;
  matching [lessons](lessons.md); and who reserved what on the [team board](collaboration.md), as this computer last saw it.
- **A depth** to build at. It is advice, and yours counts: lean, unless a path speaks of sign-in, payments or the
  database (deep), or more than four code files change or more than five may import them (standard).
- **What it could not cover**, such as another language or the imports in a notebook, a stub, a script without an ending
  or a `.vue` or `.html` file. Where it says “No file that was read imports it”, search for what starts the file.

## Run checks side by side

```sh
python3 "$helper" workflow checks --plan ../checks.json --jobs 4 --pretty
```

The plan lies outside the project, so that a change can't rewrite its own checks. Only `integration` is required:

```json
{"base": "main",
 "checks": [["npm", "run", "lint"], ["python3", "-m", "pytest", "tests/test_orders.py"]],
 "workloads": [{"files": ["src/order*.py"], "argv": ["python3", "bench/orders.py"],
                "budgets": {"queries": 3, "network_calls": 1, "memory_bytes": 16000000, "slowdown_pct": 10}}],
 "integration": ["python3", "-m", "pytest"]}
```

- **Checks** run at the same time, each in a copy of the project that can use its installed packages and has a Git
  repository of its own, with the same commits, branches, index and settings for files. It lacks remotes, hooks, what Git
  ignores, such as generated code, and what a partial clone left at its remote: give a check that needs them to
  `integration`. The copies are **not a sandbox**: run only commands you trust, and none that share a port or a database.
  Install the project (`pip install -e .`) before the checks, not in one: its copy is gone afterwards. A Git worktree
  needs a Python environment of its own: the main checkout's runs the main checkout's code.
- **Workloads** compare the project with `base` as [`performance`](change-review.md#application-performance) does, when
  one of their `files` differs from it: paths, folders or globs, where `*` stays within a folder and `**` spans any
  number. The others are skipped, and the report says so.
- **Integration** runs last, once and in the project itself, even when a check failed.

Every command starts in the project's top folder. The exit code is 1 unless everything passed, so also when a check says
that it ran no tests or had no files, a file changed meanwhile, `base` lacks a benchmark, or the project is over 128 MiB
or a sparse checkout, or holds a submodule or a link that leads out of it. A failed command is shown with the end of its
output, secrets in a known form masked, and a passed one with the number of tests that it says it skipped.

Checks run again every time, unless `"environment"` names what else they depend on, such as `"python 3.12, uv.lock of 23
December"`. Then a pass counts for an hour, or until the project, its commits, branches, index or settings for files, the
command, a program or file it names or an environment variable changes. None is kept for a shell, a version manager such
as pyenv, a command that hides an outside path in a longer word, a project with packages of its own, such as
`node_modules` or an active `.venv`, or where a command or variable, such as `PYTHONPATH`, leads to something in the
project that Git ignores. In a nicodeen build, `implement-verify` still captures the proof.
