---
name: intake-status
description: Say what became of an item brought in by /mycelium:import, by its external reference - landed as the purpose or as an opportunity, chosen, in work, released, closed, parked or killed. Read-only; prints one JSON object (mycelium.intake-status/v1) that another tool can read. Writes nothing.
metadata:
  framework_dependency: "mycelium"
  framework_dependency_note: "This skill is designed to run within the Mycelium framework (https://github.com/haabe/mycelium). Standalone use will skip the canvas state, theory gates, and harness behavior the skill assumes. Install: /plugin install mycelium@haabe-mycelium."
---

# Intake status: what became of an imported item

A tool that hands work to Mycelium through `/mycelium:import` gives it a stable id
(`external_ref.id`, for example `productsense:t-0007`). This skill answers, for that id, where the
work is now. It reads the project and writes nothing.

## Run it

For one reference:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/intake_status.py" --id "<external_ref.id>"
```

For every imported item in the project:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/intake_status.py" --list
```

The script takes the project folder from `--project-dir`, else from the folder it is run in. It
needs Python and PyYAML and nothing else, so a tool can run it directly without an agent.

**Show the JSON it prints, unchanged,** then say in one or two plain sentences what it means.

**If the script is not there** (some runtimes copy the skills without the scripts), or it exits 2
with an `error`: say exactly that, show the message, and stop. **Do not work the state out by reading
the files yourself.** Another tool reads this answer, so it has to come from the one implementation;
an answer worked out by hand that differs from the script's would not be noticed.

## What it prints

```json
{
  "schema": "mycelium.intake-status/v1",
  "as_of": "2026-12-09",
  "external_ref": "productsense:t-0007",
  "imported_on": "2026-12-09",
  "source_tool": {"name": "productsense", "version": "0.3.1"},
  "state": "in_work",
  "since": null,
  "attached_to": "opp-014",
  "descendants": [
    {"id": "l3-opp-014", "scale": "L3", "state": "active", "last_decision": "start_experiment"}
  ]
}
```

With `--list` the object holds `schema`, `as_of` and `items`, one such answer per reference.

| `state` | Means |
|---|---|
| `not_found` | The project was read, and no record carries that reference |
| `purpose_not_yet_stated` | It landed as the project's purpose; no decision is recorded on it yet |
| `purpose_stated` | It landed as the purpose, and the purpose diamond has recorded `state_purpose` |
| `placed` | It landed as an opportunity; no opportunity diamond has it as its target |
| `chosen` | An opportunity diamond has it as its target, and no diamond below it is open |
| `in_work` | At least one diamond below it is open |
| `released` | A delivery diamond below it has recorded `release` |
| `closed` | Diamonds were opened below it, none is open now, and at least one recorded `close` |
| `parked`, `killed`, `archived` | The purpose diamond itself, in Mycelium's own word; `since` holds the date when one is recorded |
| `discarded`, `closed`, `resolved`, `addressed` | The opportunity itself, in its own `status` |

**Which state is returned when the diamonds below disagree.** One `state` is returned, chosen in this
order:

1. The record's own ending or pause, if it has one. A killed purpose is `killed` even with a diamond
   still open below it; a discarded opportunity is `discarded`.
2. Otherwise the most advanced thing below it: `released`, then `in_work`, then `closed`, then
   `chosen`, then `placed` (an opportunity) or the purpose state.

**`descendants` always lists every diamond below the record**, with its id, scale, state
(`active`, `blocked`, `parked`, `killed`, `archived`, `retargeted`, `completed`) and its last recorded
decision. A caller that wants a different reading has what it needs there. Two cases worth knowing:

- An opportunity that was an opportunity diamond's target and was then replaced by another reads
  `placed` again; the solution diamond that worked it is in `descendants` as `retargeted`.
- A parked solution diamond under an open opportunity, with nothing else open, reads `chosen`, with
  that diamond listed as `parked`.

For a purpose, every diamond in the project is below it, so `released` means something in this
product was released; `descendants` says which. A purpose answer also carries `reviews` (how many
`review` decisions the purpose diamond has recorded) and `purpose_changed`, which is `unknown`:
nothing in Mycelium records yet whether a review changed the purpose.

**Not reported, on purpose:** confidence numbers, gate states, and anything about why.

## Exit codes, for a tool that runs the script

| Exit | Means |
|---|---|
| 0 | Answered. `not_found` is an answer |
| 2 | Could not answer: the folder is not a Mycelium project, a file does not parse, PyYAML is missing, or two records carry the same reference. The JSON holds `error.message` and no `state` |

A caller must not read exit 2 as "not imported".

## Theory Citations
- Downe: Good Services (principle 10, no dead ends: a handoff between tools has an answer on the other side)
