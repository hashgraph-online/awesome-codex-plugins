# How a check decides

A journey package's checks are rules that the shipped `checks.py` decides
from `/evidence` ([checks.md](checks.md)). Older packages may decide in the
kit's `verifier/` code; the same principles hold.

## Three results

| Result | When |
| --- | --- |
| `pass` | Complete evidence shows the expectation holds. |
| `fail` | Complete evidence shows it does not. |
| `unknown` | Evidence is missing, or the scenario did not happen, or an outside service blocked the run (`blocked:` evidence). |

A run treats `unknown` as missing evidence, never as a business failure.
Never turn a broken environment into `fail` or an unread log into `pass`. A
check another allowed form of the result or an unrelated extra record makes
`unknown` is wrong. A blocked check (401, 403, 429, a CAPTCHA, a login wall,
a missing credential) is `unknown` with evidence `blocked: <cause>`; a wrong
request of the program's own is `fail`.

## The order

1. Can the evidence be read, and is it this run's? If not, `unknown`.
2. Did the scenario happen (`happened`)? If not, `unknown`: "nothing was
   sent" proves nothing when nothing was attempted.
3. Only then compare the outcome: `pass` or `fail`.

## Decide from structured, bound evidence

Find the record of the scenario's own object by the identifier the scenario
gave it, compared as the service compares it (`casefold` where it ignores
case). Read the field that says what happened: an action, status, count,
recipient. Other records beside it, such as a retry or a failed exploratory
request, do not change the verdict unless the line is about them.

| The line needs from text | Decide by |
| --- | --- |
| which action, status or classification happened | a structured field, never wording |
| that a field includes a literal fragment | `contains` in the specified field of the bound record, only when surrounding text is allowed |
| the exact content, recipient list or identity | compare the whole bound value, allowing only contract-defined equivalents; [check other destinations](checks.md#scoped-writes) when exclusivity matters |
| what the text means: it answers, it gives a reason | a `judge` line or manual judgment, never a rule or pattern |

When no structured field shows an outcome, the launch contract or the Spec
should make it observable; take it to the Spec owner.

## When the reply is the outcome

A line about what a command prints, its exit status or an agent's answer
reads the reply from the recorder ([assets/record.py](../assets/record.py)),
started by the adapter as root ([harbor.md](harbor.md#the-adapter)). Each
command leaves a record in `/evidence/replies/NNNN.json` that the program
cannot reach: `argv`, `stdin`, `stdout`, `stderr`, `exit_status`, `signal`.
A `reply` rule reads its structured fields; `happened` with
`{"reply": true}` requires one. A reply never proves another effect:
`"ok": true` does not show a row was written. Gate on the exit status only
when required. Use observed events for order, not completion of the process.

A fixture drives the same recorder with a stand-in program, as root, and
never writes a record itself:

```sh
# tests/fixtures/walk.sh
cat > /tmp/standin.py <<'EOF'
import json, sys
print(json.dumps({"ok": True, "taken": int(sys.argv[3])}))
EOF
chmod 0644 /tmp/standin.py
cd /app
python3 /opt/record.py --evidence /evidence/replies -- python -m stock add bolt 5
python3 /opt/record.py --evidence /evidence/replies -- python /tmp/standin.py take bolt 3
exit 0
```

The stand-in sits where the unprivileged user can read it and takes the
scenario's arguments last. The script ends with `exit 0`.

## Near misses

For a check with a `rule`, `checks.py` generates the near misses from the
positive fixture's evidence and `eval check` requires each to get what it
expects ([checks.md](checks.md)); write none by hand. A failed one
(`near_miss_failed`) means the rule is too loose (a mutation that should fail
passed) or too strict (one that should pass failed): fix the rule or the
seed data.

For a check without a rule, go through these before the first `eval check`
and write an author fixture for each that can happen:

| Near miss | Expect |
| --- | --- |
| same object, other action; right content in the wrong record | `fail` |
| stale version; empty result | `fail` or `unknown` |
| negated or rejected record; the effect twice where once is required; the program ignores the scenario's input | `fail` |
| an equivalent form (another case the service accepts, extra fields, other line breaks) | `pass` |
| unrelated extra activity beside the right record | the right record's verdict |

## The probe

`eval check` runs each package once with Harbor's nop agent, which does
nothing. Every gating check but a code test must come out `unknown`. A check
that judges anyway reads no evidence of the run or makes its own. Never let
a verifier start the program or create evidence.

## Fixtures

A fixture runs in `main` in the program's place and leaves a result whose
verdict is known: `tests/fixtures/<name>.sh`, or `<name>/<step>.sh` per
step. It drives the program's interfaces and never writes evidence; a
nonzero exit is a broken fixture.

| Expect | The script leaves |
| --- | --- |
| `pass` | a correct result, made without the program |
| `fail` | a realistic wrong result, with the scenario triggered |
| `unknown` | no trigger, or evidence missing or from another run |

A code patch fixture (`tests/fixtures/<name>.patch`) changes the code
instead; it is the only counterexample for a line a code test checks. In the
full tier, a gating check without a rule that asserts absence
(`"absence": true`), or of a package with a live dependency, needs a fixture
that runs the scenario, leaves the evidence missing and expects `unknown`; a
rule's generated near misses already cover that.
When a reviewer's counterexample does not get `fail`, fix the check, never
the counterexample.
