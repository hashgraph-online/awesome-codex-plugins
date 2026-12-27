# Differential check

Cleanup must keep behavior. The existing suite shows only what it asserts;
`differential-check` runs the same declared probes on the base and on the change
and compares their results. A match is evidence for the inputs it exercised and
nothing more; the record says so and lists them.

## Declare probes

Write `{planning_dir}/differential-probes.json` before the integration capture:
when the planning folder sits inside the target, the probes file is one of the
sources receipts bind. Probe public results that callers rely on: CLI commands,
entrypoints, exported functions. Keep each probe deterministic and fast.

```json
{
  "version": 1,
  "python": [".venv/bin/python"],
  "probes": [
    {"id": "report", "argv": [".venv/bin/python", "-m", "shop.cli", "report", "orders.csv"],
     "stdin": "", "files": {"orders.csv": "id,total\n1,9.50\n"}, "normalize": ["paths", "timestamps"]},
    {"id": "discount", "callable": "shop.pricing:discount",
     "examples": [[100, true], {"args": [99], "kwargs": {"member": true}}]},
    {"id": "slug", "callable": "shop.text:slugify", "count": 40, "seed": 0}
  ]
}
```

- **Command probe** (`argv`, any language): literal argv, never a shell, plus
  optional `stdin` text and `files` (relative path to text) written into the copy
  first; a file may not replace one the copy already holds. Exit code, stdout and
  stderr are compared. A relative program path such as `.venv/bin/python` runs
  from the target when the change's copy lacks it, as in the mutation gate.
- **Python callable probe** (`callable`, `module:function`): called once per
  input in the copy's Python (`python`, default the interpreter running nicodeen).
  The module and the function's code must come from the copy: the standard
  library, installed packages and functions a module only imports are refused
  before anything is imported or called. The return value, or the exception type
  and message, and anything printed to stdout are compared. Iterators are read
  item by item, up to 1,000 items, with any exception they raise; an object whose
  repr shows an address is compared by its attributes, and is an error without
  any. Inputs come from `examples` (a list of arguments, or `args` and `kwargs`)
  and an optional `corpus`, a JSON list beside the probes file. With neither,
  nicodeen generates `count` inputs (default 20, at most 100) from the type hints of
  required parameters: `int`, `float`, `bool`, `str`, `bytes`, `None`, lists,
  tuples, dicts, sets, `Optional`, unions and `Literal`. Edge samples come first,
  then values from the fixed `seed`. Defaulted parameters keep their defaults.
  Inputs are generated on the base and reused on the change.
- `normalize` lists `paths` (copy and temporary folders become `<target>` and
  `<tmp>`), `timestamps` and `addresses` (`0x…`). `replace` adds
  `[regular expression, replacement]` pairs, such as durations. Per-probe
  `timeout` overrides `--timeout` (seconds per run, default 120).

Inputs, reproducers and generated values use tagged JSON: `{"$tuple": […]}`,
`$set`, `$frozenset`, `$bytes` (hex), `$float` (`"nan"`, `"inf"`) and `$dict`
(key-value pairs, for keys that are not strings).

## Run

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" differential-check --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

Plan text never runs unseen: this call only lists every probe in full (`runs`),
every example input included, and returns `next_command`, the same call with
`--approve` and the probes' digest. Check the list, then run `next_command`;
edited probes need a new approval. Probes over 256 KiB with their inputs, files
and corpora are refused, so the listing never leaves anything out.

The base is the merge base of HEAD with `--base`, by default the default branch
(`origin/HEAD`, `origin/main`, `origin/master`, then local `main` or `master`).
Name the commit before the cleanup when the branch holds earlier work. When
implement-setup recorded where the work started and the default branch already
holds commits made since, the default is refused (`differential-base-needed`)
with the `--base` to use. nicodeen makes two copies the way the mutation gate does:
secrets dropped from the environment unless kept with `--keep-env NAME`, `.git`
and caches left out. In the base copy every path the change touched, committed
or not, returns to the base commit; ignored files such as build outputs stay as
they are on both sides, and changed submodules are left out of the base.
Evidence statements under `.nicodeen/evidence/` or `.forge/evidence/` never count as a change, and
nothing changed means nothing to prove: `differential-no-change`. Files Git
skips reading (assume-unchanged or skip-worktree) are refused
(`differential-hidden-index-state`) until their flags are cleared. Each probe
runs twice on the base, which must agree with itself, then once on the change.

## Read the result

The record is `implementation/verification/differential.json`. Findings show
output with secrets redacted the way receipts redact them; comparison uses the
unredacted output.

- `equivalent`: every probe matched on its exercised inputs.
- `differential-diverged`: each divergence names the probe, the case and a
  reproducer (the argv, stdin and files, or the callable with its `args` and
  `kwargs`) with both results. Restore the old behavior. If the change is
  intended, it is not cleanup: split it out and ask the user before changing
  the probe. To end the section blocked instead, run `next_command` as the
  argv of `implement-verify --section "{section}" -- …` and cite that failed
  receipt with `implement-progress --stage blocked`.
- `differential-probe-error`: a probe proved nothing. Causes: base reruns that
  disagree (declare normalizations, or stop depending on files earlier runs
  leave), timeouts, output over 1 MiB, programs that cannot start, missing type
  hints (give examples) or callables from outside the copy.

## Final gate

Once probes are declared, final `postflight --phase implement` adds
`differential-equivalence`. It fails on a divergence or probe error, a missing
record (`differential-missing`), a stale one (`differential-stale`: probes,
the base's merge base or sources changed), an edited one
(`differential-record-invalid`), or a record whose probes file was deleted
(`differential-probes-missing`). Run the check after the integration capture and
again after any later source change. Deleting both the probes file and the
record removes the gate; reviews should notice either deletion.

Limits: results are compared, not files a probe writes, network calls, timing or
speed. Probes run in order in one copy per side. Like other receipts, the record
detects edits, not a rewrite with a fresh digest. Direct and state-first runs do
not add the gate.
