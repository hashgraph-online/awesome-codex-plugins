# Differential check

Cleanup must keep behavior, and the suite shows only what it asserts. `differential-check` runs the same probes
on the base and on the change and compares their results. A match is evidence for those inputs and nothing more.

## Declare probes

Write `{planning_dir}/differential-probes.json` before the integration capture, since receipts bind it when the
plan sits inside the target. Probe public results callers rely on, deterministic and fast.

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

- **Command probe** (`argv`): literal argv in any language, never a shell. `stdin` and `files`, written into the
  copy first, are optional. Exit code, stdout and stderr are compared.
- **Python callable probe** (`callable`, `module:function`): the function must come from the target, not an
  installed package. Its return value or exception and its stdout are compared; iterators are read up to 1,000
  items. Inputs come from `examples`, a `corpus` JSON list beside the probes file, or else `count` values (20 by
  default, at most 100) generated from type hints and `seed`. `python` names the interpreter.
- `normalize` takes `paths`, `timestamps` and `addresses`, and `replace` adds
  `[regular expression, replacement]` pairs. `timeout` overrides `--timeout`, 120 seconds per run by default.
- Values JSON lacks use tags: `{"$tuple": […]}`, `$set`, `$frozenset`, `$bytes` (hex), `$float` (`"nan"`,
  `"inf"`) and `$dict` (key-value pairs).

## Run

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" differential-check --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

This runs nothing: it lists every probe in `runs` and returns `next_command`, with `--approve` and the probes'
digest. Check the list, then run it. Edited probes need a new approval, and probes over 256 KiB with their
inputs are refused.

The base is the merge base of HEAD with `--base`, by default the default branch. Name the commit before the
cleanup when the branch holds earlier work. Both sides run in copies without `.git`, caches or variables named
like secrets, unless `--keep-env NAME` keeps one; ignored files are the same in both. Each probe runs twice on
the base, which must agree with itself, then once on the change.

| Refusal | Cause |
|---|---|
| `differential-base-needed` | The default branch holds commits made since the work started; it names the `--base` to use |
| `differential-no-change` | Nothing changed, so there is nothing to prove |
| `differential-hidden-index-state` | Clear the assume-unchanged or skip-worktree flags it names |

## Read the result

The record is `implementation/verification/differential.json`, with secrets redacted.

- `equivalent`: every probe matched on its inputs.
- `differential-diverged`: each divergence gives a reproducer and both results. Restore the old behavior. An
  intended change isn't cleanup: split it out, and ask the user before you change the probe. To end the section
  blocked instead, run `next_command` as the argv of `implement-verify --section "{section}" -- …` and cite that
  failed receipt with `implement-progress --stage blocked`.
- `differential-probe-error`: a probe proved nothing. Base runs disagreed (add a normalization, or stop
  depending on files earlier runs leave), or it timed out, printed over 1 MiB, couldn't start, lacks type hints
  (give examples) or names a callable outside the copy.

## Final gate

With probes declared, final `postflight --phase implement` adds `differential-equivalence`. It fails on a
divergence or probe error, and on a record that is missing (`differential-missing`), stale
(`differential-stale`), edited (`differential-record-invalid`) or without its probes file
(`differential-probes-missing`). Run the check after the integration capture and after any later source change.
Deleting both files removes the gate, so reviewers should look for that.

It doesn't compare files a probe writes, network calls or speed. Direct and state-first runs don't add the gate.
