---
name: write-tests
description: Write tests that catch real bugs, and find what the tests you have miss. Mutation testing makes small mistakes in a copy of the code and lists the lines where no test notices; then the missing unit, integration or regression tests are written in the project's own style, and each is shown to fail when its code breaks. Use when asked to write, add, generate or improve tests, raise test coverage, find untested code, or judge whether tests are any good. Not for a test that fails (debug), a change still to be built (nicodeen) or trying an app as a user (user-testing).
license: MIT
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
---

# Write tests that catch mistakes

A test earns its place by failing when the code is wrong. Find what could break unnoticed, test that, and prove it.

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before changing files and, unless it
reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md).

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

## 1. Find the gaps

Read two good tests near the code: new ones use the same framework, folders, names and helpers. Then see what the
tests miss:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" test-gaps --target-dir "{target_dir}" --file src/cart.py --pretty -- python3 -m pytest tests/test_cart.py
```

It copies the project, makes one small mistake at a time and runs the tests on each. Repeat `--file` for more files, or
give lines, such as `src/cart.py:40-80`. Without it, the run takes what changed since the branch began, which needs Git. After `--`, name
only the tests that cover this code, because every mistake runs them once, and add `--budget 300` when lines are left
over. The project itself is never changed.

| It says | So |
|---|---|
| `No test notices when` | A gap: that line can break and every test still passes. `without “requireAdmin”` means that nobody notices when that is left out |
| `No test loads` | Nothing tests this file yet, or the tests load an installed copy of it |
| The tests fail before anything is changed | Get them to pass in a copy first; the message names what a copy leaves out |
| `Not tried to the end` | Each file has its reason. Where it can't make mistakes, break a line by hand, watch, and put it back |
| The unchanged tests failed or were stopped on a later run | The output shows where: mend that test, or run again when the computer is less busy |

With no tests at all, choose the framework the project's language is known for, ask if several fit, and start with step 2.

## 2. Choose what to test

Start where being wrong costs most: money, lost data, who may see what. Then what other code relies on, then what people
see when something fails. Skip code that has nothing to get wrong.

**Take the expected result from outside the code:** its documentation, types, callers, the issue or the user. A test
copied from the code agrees with its mistakes. When only the code says what should happen, ask, or name the test as what
it does today.

## 3. Write them

- One behavior each, and a name that says it: “refuses a negative price”.
- Call what the code's users call, not its private parts.
- Use the real parts. Replace only the network, the clock, chance and paid services, and never the thing under test.
- Try none, one and many; just under, at and over a limit; odd text; the same call twice; a failure halfway through.
- Check the exact result. “It returns something” and a snapshot nobody reads prove nothing.
- No sleeping, no fixed order, nothing left behind for the next test.

**Never weaken a test or bend the code to get a pass.** When a test is right and fails, it has found a bug. Keep it, show
the user, and fix the code with [Debug](../debug/SKILL.md) if they agree.

## 4. Prove them

Run step 1's command again. A new test counts once its line has left the list. Judge what is still there: write a test, or
say in a few words why none is needed, such as a log line or a limit where both sides give the same answer. If nothing
needs the line, offer to remove it. Don't chase a number.

Then run the whole suite, and the new tests three times: one that fails now and then is worse than none.

## 5. Report

Lead with what can no longer break unnoticed, in the user's words. Give the mistakes noticed before and after, such as “11
of 20, now 19 of 20”, then the bugs the tests found, and what stays untested and why.
