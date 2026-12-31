# Your first nicodeen task

A small, runnable task for either host. Python 3.11+ is the only dependency.
Copy this directory outside the nicodeen checkout, then open the copy in your host.
The starter has one failing case: surrounding whitespace is not removed.

Run the baseline from the copied directory:

```bash
python3 -m unittest discover -s tests
```

Tell Claude Code or Codex:

```text
Use nicodeen to implement @requirements.md in this repository. Keep it lean and finish verification.
```

nicodeen should inspect the baseline, produce one compact reviewed section, repair
the function, preserve its public contract, and capture successful verification.
The supplied tests pass when done; `normalize(' Ada  Lovelace ')` returns
`'Ada  Lovelace'`. No dependency or framework is needed.

Lean runs skip sealed acceptance tests and the mutation gate. To reproduce the
[standard run](../../README.md#how-it-works), start from a fresh copy
outside any existing Git repository. With your Git identity configured, commit
the starter before requesting the change. This gives the checks a baseline.

```bash
git init
git add labels.py requirements.md tests/test_labels.py
git commit -m "test: capture the original label behaviour"
```

Then ask for standard depth:

```text
Use nicodeen to implement @requirements.md in this repository. Use standard depth with sealed acceptance tests, and finish verification through the mutation gate and the proof map.
```

To resume, say “Use nicodeen to carry on where we left off, and verify the remaining
work.” You can switch between Codex and Claude Code in this same copy;
the plan and records are ordinary files. Changed code or contracts require fresh
verification. Missing coverage is addressed before claiming completion.

For direct inspection, stay in the copied project directory and use its
absolute path as `target_dir`. Resolve absolute `plugin_root` from the loaded
nicodeen skill's enclosing plugin directory containing `scripts/zagrosi_skills.py`;
use the absolute `planning_dir` reported by the run. Before implementation setup
saves the target, `status` uses the working directory.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" status --path "{planning_dir}" --pretty
python3 "{plugin_root}/scripts/zagrosi_skills.py" next-section --planning-dir "{planning_dir}" --target-dir "{target_dir}" --pretty
```

Readable output keeps blockers and the next command visible. A saved section and
a blocked next section are reported separately; continue from that recovery action.
Current integration evidence can be reused; changed inputs require a fresh check.

To add reviews from other models, ask for “independent Codex and Claude reviews, one
writer” ([setup](https://zagrosi-code-nicodeen.docs7.io/models)). Reviews share one packet
and leave one writer in control. Missing provider access remains explicit and does not
count as completed review.

To tidy your own repository afterwards, say “Use nicodeen to clean up `src/billing`
without changing what it does”. Start with one coherent module.

If nicodeen is unavailable, restart the host after installing the plugin. If Python
is unavailable, install Python 3.11+; on Windows use `python` or `py -3`. A failed
admission/check should show the failing requirement and recovery action; repair
that cause and continue instead of discarding the plan.

## Worked review

The starter fails `test_surrounding_whitespace_only` because it returns the input
unchanged. Calling `value.strip()` and translating `AttributeError` into the
expected `TypeError` looks plausible, but accepts a non-string object with its
own `strip()` method. In this constructed example, that patch passes the original
three tests. REQ-002 forbids calling that method at all.

`test_non_string_methods_are_not_called` records those calls and requires the
exact error with no calls. Changing only the return to `value.strip()` passes
all four tests. Try `unittest.mock.Mock(spec=str)` to see what they miss. It
passes the starter's `isinstance` check and records a call to `strip()`.

Check the actual type with `issubclass(type(value), str)` and preserve the
public error. Use `str.strip(value)` for strings, including subclasses that
override `strip`. Add a regression test for the mock's empty call log and one
for a genuine string subclass, then rerun the suite.
