# Tutorial

Teaches a reader to do something: run an analysis, use a method, apply a tool. Success is
measured by whether the reader can reproduce each step, not by novelty.

## Reporting guideline

No EQUATOR guideline applies to a tutorial as such. If the tutorial analyses a real
study's data, describe that study with its design guideline. Fetch the venue's tutorial
article requirements (some journals have a dedicated tutorial or "primer" type).

## Required structure

| Section | Contract |
|---|---|
| Learning objectives | 3-6 observable outcomes ("by the end you can fit X and check Y"). |
| Prerequisites | Knowledge, software with pinned versions, hardware, data download with a persistent identifier. |
| Worked steps | Numbered; each step has the command or code, the expected output, and why it matters. |
| Checks and common errors | What a correct intermediate result looks like; the usual mistakes and fixes. |
| Exercises (optional) | With solutions in a supplement. |
| Limitations and when not to use | Conditions where the method gives wrong answers. |
| Materials availability | Repository with a tagged release or archive DOI. |

## Research before writing

1. Get the code and data the tutorial uses. Run every code block in a clean
   environment and capture the real output; paste outputs from that run only.
2. Pin versions of every package (record `pip freeze`, `sessionInfo()`, or equivalent).
   Never write a version number from memory.
3. Check any API, flag or function the text names against the installed version's help
   (`--help`, `help()`). If a call fails, fix the tutorial, not the reported output.
4. Verify every citation for background claims (`E` IDs).

## Section contracts

```yaml
section: worked_step
purpose: "Reader runs the step and gets the shown output"
required_moves: [goal_of_step, code_or_command, expected_output_from_real_run, interpretation]
required_inputs: [executed_notebook_or_log]
forbidden: [code never executed, outputs edited by hand, deprecated calls without a note]
checks: [every_code_block_executed, versions_pinned]
```

## Checks

Rerun all code from a fresh environment (for notebooks: restart and run all) and diff
the outputs against the text. Then:

```bash
python3 scripts/section_budget.py manuscript.md --limits limits.json --json
python3 scripts/lint_manuscript.py manuscript.md --manifest manuscript_manifest.json
```
