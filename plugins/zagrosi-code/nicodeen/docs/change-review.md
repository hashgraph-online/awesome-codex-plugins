# Review a change without a plan

To trace callers, review a diff or pull request, or reproduce a finding, follow the
[review guide](https://zagrosi-code-nicodeen.docs7.io/review). The [review skill](../skills/review/SKILL.md)
does the same on request and returns one page; [other hosts](provider-workflows.md) load it by path. This page
holds the limits and the performance check. Set `helper` to the absolute path of the installed
`scripts/zagrosi_skills.py`.

## Limits

- Local review compares the working tree with HEAD, including untracked files Git doesn't ignore. With `--base` it
  starts where the branch left that one, so what others merged since is left out. `--pr` reads the chosen remote's
  base and pull ref into a disposable repository and compares the same way.
  For a server other than GitHub, compare two local revisions.
- A review holds at most 128 MiB and 50,000 files of code and changes, and a check after `--` as much of the whole
  project. Each answer stays under 30,000 characters, as hosts cut longer ones. `not_shown` names each file
  that no part holds, in the last part where the first has no room: files that a tool writes or that only moved,
  `.env` files, submodules, links out of the project, files without text and those over 500,000 characters. Check
  them, and unresolved items, by hand.
- Static matches are leads: follow re-exports, and check dynamic imports and runtime uses yourself. Success
  means the report was produced. Its excerpts can hold private code.
- A check after `--` runs on two temporary copies without Git metadata or ignored dependencies, each with
  [its own code](#application-performance). They are **not a sandbox**, so run only commands you trust. Reading a remote
  PR never runs one.

## Reproduce a finding

In the [first task](../examples/first-task/README.md#worked-review), removing the string guard lets another
object run its own method. A narrow check separates that failure from the starter's whitespace bug:

```sh
python3 "$helper" review-diff -- python3 -m unittest discover -s tests -k test_non_string_methods_are_not_called
```

A pass before and a failure after is worth inspecting: read the assertion, its input and the cited line.

## Application performance

Write one workload that runs in both revisions and prints a JSON object with the **actual result**, or a digest
of it. The result must be identical on every run, so leave out times and sort unordered rows:

```json
{"workload":"page-100","result":{"rows":100,"total":527},"queries":2,"network_calls":1,"memory_bytes":9100000,"elapsed_ms":18}
```

```sh
python3 "$helper" performance --base main --runs 5 --max-queries 2 --max-network-calls 1 --max-slowdown-pct 15 -- python3 bench/page.py > ../page-cost.json
python3 "$helper" review-packet --planning-dir planning/page --performance-report ../page-cost.json
```

- Each counter limit is an absolute cap: 102 queries fail a cap of 2. `--max-memory-bytes` caps the highest
  `memory_bytes` that the changed version reports. `--max-slowdown-pct` compares the two medians, and without
  `elapsed_ms` the whole process is timed.
- A changed result or workload reads `mismatch` and blocks the comparison. Varying queries or calls, or a timing
  spread above 10% of a median, make that measurement inconclusive, which fails the comparison only when you set
  a limit for it.
- Each side runs 3 to 25 times in its own copy, with the packages that the project has installed, in alternating
  order. Reset fixtures inside the workload and avoid live services.
- Each side runs its own code, also where the command, `PATH` or another variable leads into the project, or
  `pip install -e` does. Only a package that lies deeper than the top folder and `src`, as `packages/a/src` does, is
  the same on both sides where it is installed without `-e`, or, in a Git worktree, from the main checkout.
- A run is refused when both sides would use the project's own code: where the command or a variable still leads there,
  as `~/shop` does, or to a program that Git ignores, such as a build (let the command build it); where Python starts
  there, is given a file from there or imports one; and with `python -I` or `-E`, which would hide that. Other ignored
  files that a command or variable names are shared, and the report says so.
- When a side was not seen to load any of its Python files that differ, the report says so: the command may not run
  them, or may have run the project's own. One is enough, even if another ran from the project unseen.
- Keep the JSON outside the project. A packet marks the report stale once the files differ from the candidate.

## Try a handoff locally

From a nicodeen checkout, run `python3 examples/release-handoff/consumer.py`. Two temporary clones share a local
remote. One drops an API field that the other starts to read; the example finds the owner's reservation, tests
both branches alone and together, and sends a request tied to the commit. It needs no account and deletes
everything at exit.
