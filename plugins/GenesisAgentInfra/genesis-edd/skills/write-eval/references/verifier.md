# Writing the verifier

A verifier decides each check from evidence that does not depend on what the
program says it did. Start every check from one sentence: pass if and only if
an observable outcome holds.

## Read final state

- Prefer the state a service ends in: rows, records, sent requests, files.
- Use recorded tool calls only when final state cannot prove a required
  action.
- Never trust a helper in the environment that already decides success.
- Never trust an action list written by the program or a success flag it
  returns as evidence of any effect other than the reply itself.
- Read a file the program could write, such as its store, only when it is a
  regular file and not a symlink. Otherwise the result is `unknown`.
- Accept every result that satisfies the requirement. Do not require a path,
  wording, length, keyword or call count unless that property is the
  requirement.

## When the reply is the outcome

Some lines are about the program's reply itself: what a command prints, its
exit status, the answer an agent gives. For such a line the reply is the
outcome. Capture it where the program cannot reach it.

- The adapter starts the program through a recorder in `main` that runs as
  root. [assets/record.py](../assets/record.py) is one. It runs the program
  as an unprivileged user and kills what that user left running once the
  program exits. Then it writes one record per command into a directory only
  root can read: the argv, stdout, stderr, exit status and times.
  [harbor.md](harbor.md#the-adapter) shows how a kit hands it to `main`.
- The verifier first checks the trigger: the records are this scenario's
  commands in order, its setup commands and then its own, and each setup
  command ended as the scenario needs. Compare the arguments that hold the
  input, not the program's path, which a fixture's stand-in replaces. Only
  then does it read the reply, from the last record.
- The result is `unknown` when a record is missing, is a symlink
  (`Path.is_symlink()`), is not a regular file or holds another input, or
  when a setup command failed.
- "Must not crash" is a line about the reply. Write its check as what the
  program documents: the exit status is one it defines, and the output has
  the documented shape. A traceback with status 1 then fails the check. The
  adapter does not judge it ([harbor.md](harbor.md#the-adapter)).
- A reply never proves any other effect. `"ok": true` does not show that a
  row was written. A line about the store reads the store.

```python
# verifier/reply.py in the kit: the reply to this scenario's own command, or None.
import json
from pathlib import Path

EVIDENCE = Path("/evidence")


def reply(commands):
    """commands: the arguments of each command in order, the scenario's own last."""
    files = sorted(EVIDENCE.glob("[0-9][0-9][0-9][0-9].json"))
    if len(files) != len(commands):
        return None
    records = []
    for file, args in zip(files, commands):
        if file.is_symlink() or not file.is_file():
            return None
        try:
            record = json.loads(file.read_text())
        except (OSError, ValueError):
            return None
        argv = record.get("argv") if isinstance(record, dict) else None
        if not isinstance(argv, list) or argv[len(argv) - len(args):] != args:
            return None
        records.append(record)
    # A setup command that failed did not bring about the scenario's state.
    if any(record.get("exit_status") != 0 for record in records[:-1]):
        return None
    return records[-1]
```

The verifier maps `None` to `unknown`. It takes `commands` from a file in the
package's `tests/`, so a list that drifts from `instruction.md` gives
`unknown`, never a pass. A package with steps gets its records numbered in
the order of the steps.

A fixture drives the same recorder with a stand-in program, as root, the way
the adapter does. It never writes a record itself. This counterexample of
"the stock still holds 5 bolts" refuses in its reply and takes the bolts
anyway:

```sh
# tests/fixtures/taken-anyway.sh
cat > /tmp/standin.py <<'EOF'
import json
import sys

sys.path.insert(0, "/app")  # Python puts the script's folder on the path, not /app
from stock import store

store.remove(sys.argv[2], int(sys.argv[3]))
print(json.dumps({"ok": False, "reason": "insufficient"}))
sys.exit(1)
EOF
chmod 0644 /tmp/standin.py
cd /app
python3 /opt/record.py -- python -m stock add bolt 5
python3 /opt/record.py -- python /tmp/standin.py take bolt 7
exit 0
```

- The stand-in sits where the unprivileged user can read it, such as `/tmp`,
  and takes the scenario's arguments last, so the trigger holds.
- A stand-in that reuses the program's modules adds the program's folder to
  its import path. It writes the store through them, as the program does.
- The script ends with `exit 0`. The recorder passes the stand-in's status
  on, and a script that exits nonzero is a broken fixture.

## Three results

| Result | Use when |
| --- | --- |
| `pass` | Complete evidence shows the expectation holds. |
| `fail` | Complete evidence shows it does not. |
| `unknown` | The evidence could not be read: a service is down, a log is missing, the scenario never triggered, or an outside service blocked the run (`blocked:` evidence). |

A run treats `unknown` as missing evidence. It blocks a passing verdict and
is never counted as a business failure. So do not turn a broken environment
into a `fail`, and do not turn an unread log into a `pass`.

A blocked check is an `unknown` with a cause: the service answered 401, 403
or 429, showed a CAPTCHA or a login wall, or a credential was missing. Write
its evidence as `blocked: <cause>`
([task-package.md](task-package.md#what-the-verifier-writes)). The CLI
counts it as `unknown` whatever result it carries, and names it in the run,
the report and at acceptance as blocked, to be fixed in the access, not the
code. A wrong request of the program's own is `fail`.

## How a check decides

1. Could the evidence be read, and does it belong to this run? If not, the
   result is `unknown`.
2. Did the scenario happen? A check that nothing was sent proves nothing when
   nothing was attempted. If the trigger is not in the evidence, the result
   is `unknown`.
3. Only then is the outcome compared with the expectation: `pass` or `fail`.

A result that fakes success while the real outcome is wrong reaches step 3
and fails. A result with no trigger stops at step 2.

A code test (`kind: code_test`) decides by its test program's exit status
against the application code in the container. A judge (`kind: judge`)
decides by its judging program's exit status. The shipped helper maps both,
as [task-package.md](task-package.md#what-the-verifier-writes) says. A judge
stays diagnostic unless the user makes its line gating at confirmation. A
judge that calls a model needs the network, so its package declares that
dependency `live`.

## The probe

In both tiers, `eval check` runs each package once with Harbor's nop
agent, which does nothing. Every gating check must come out `unknown`, apart
from code tests, which read the code rather than what the program did. A
verifier that judges a result when nothing was done reads no evidence of the
run, or makes its own, for example by starting the program. Never let the
verifier start the program or create its evidence. In the light tier, the
proof that a check can fail is either a real failure before the change or a
reviewer's counterexample, and an accepted head run shows that it can pass.
A verifier that cannot judge `pass` shows only there, as a head run that
cannot pass.

## Fixtures

A fixture is a script that runs in `main` in the program's place and leaves a
result whose verdict you already know. It lives at
`tests/fixtures/<name>.sh`, or at `tests/fixtures/<name>/<step>.sh` for each
step of a multi-step package. `eval check` runs each fixture through Harbor,
then the real verifier, and compares what the verifier returned with
`fixtures[].expect`. A fixture script is uploaded to a fresh random path for
each call and deleted after it ran, so a verifier cannot tell a proof from a
real run by where a script was left.

A code patch fixture, `tests/fixtures/<name>.patch` or
`tests/fixtures/<name>/code.patch`, changes the application code instead. A
fixture is one exactly when `eval validate` lists it in its case's
`code_patches`. `eval check` applies it to a copy of the code as it is now,
outside the project. The nop agent then stands in for the program, and the
package's verifier runs against that copy. The counterexample of a line a
code test checks is a code patch; a script never counts for that line.

Author fixtures are optional in both tiers, with one exception in the full
tier. The probe proves that every gating check but a code test is `unknown`
when nothing happens, a reviewer's counterexample proves that a line's
checks can fail, and the accepted run proves that they can pass. Any fixture
you write is still run, and has to get the results it expects.

The exception: in the full tier, a gating check that asserts absence
(`"absence": true`), and every gating check of a package with a live
dependency, needs a fixture that expects `unknown` with the scenario run and
its evidence missing. A code test needs none. The probe never runs the
scenario, so it cannot show what such a check does when its evidence cannot
be read. Until the fixture is there, `eval validate` lists the package as
missing `fixtures`. For a live dependency, a good one leaves a 401 from the
service in place of the evidence: it proves the check is never `pass` there.
A fixture's `expect` names only the result, so that the verifier writes
`blocked:` evidence for it is for the reviewer to read in the verifier. A package in checks.json 1.0 keeps the earlier rule: a
fixture for each of the three results of every gating check but a code test.

What a fixture of each result leaves:

| Expect | The script leaves |
| --- | --- |
| `pass` | a correct result, produced without the evaluated program |
| `fail` | a realistic wrong result, with the scenario triggered |
| `unknown` | no trigger, or evidence that is missing or belongs to another run |

In the light tier, write one only for a reason you state, such as proving
that the verifier reads its evidence: the probes, the baseline and the
reviewer's counterexamples prove what the tier needs. Write one where the
risk is real:

- a different result that is also correct (`pass`);
- a shortcut that claims success while the outcome is wrong (`fail`);
- a prohibited side effect (`fail`);
- a boundary, such as a negation or a stale record.

A fixture drives the same interfaces the program uses. It never writes the
evidence store directly.

A script that exits nonzero is a broken fixture, and its check fails. Record
the evidence for each check, because a result without evidence cannot be
audited.

A reviewer adds a counterexample for each line that needs one, written
without reading the verifier ([review.md](review.md)). It fails only its
line: the gating checks of that line expect `fail`, and every other gating
check expects `pass` or `unknown`. When the verifier does not return what a
counterexample expects, the verifier is wrong. Fix the verifier, never the
counterexample.
