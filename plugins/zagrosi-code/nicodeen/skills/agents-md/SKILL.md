---
name: agents-md
description: Write, check or shorten AGENTS.md, CLAUDE.md, a README or docs so they match the code, and make a correction stick as a lesson, rule or hook. Use when asked to create or improve agent instructions, fix outdated docs, remember a rule, or stop an agent repeating a mistake. Not for lessons from a nicodeen build; Implement records those.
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

# Write and check AGENTS.md, CLAUDE.md and docs

Agents read these files in every session. Each line takes attention from the task, and a wrong one sends every session
the wrong way. Keep what an agent can't see in the code, and nothing else.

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

## Check what is there

1. **Look up every path, command, link, line and name** in the agent files, READMEs and docs:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty doc-check --target-dir "{target_dir}"
   ```

   Give file names to check only those. For each finding, read the code: correct the page if the code moved on, and
   tell the user if the page is right and the code is wrong. A missing name may belong to another program.
2. **Run the commands** the agent files give for building, testing and checking, unless one deploys, publishes or
   changes data. A command that fails is worse than none.
3. **Read for what no tool sees:** rules that contradict each other, rules the code breaks in several places, advice
   any good engineer follows anyway, summaries of what the code shows, and long reference text that a link could hold.
4. **Report first when asked to check,** as line, problem and new text. Asked to fix, correct what is wrong, and list
   every rule of the user's you would cut or change for them to decide.

## Write or shorten

- **Worth a line:** exact commands with their flags, what to run before finishing, a structure that surprises,
  conventions that differ from the usual, traps with the reason, and what must never be touched.
- **For a new file,** `codebase-evidence --target-dir "{target_dir}"` finds the commands. Ask what agents have got wrong
  here. Start with those answers and the commands you ran, in under 40 lines. Never fill it with a description of the
  code: such files cost time in every session and don't help.
- **One source for every tool:** rules go in `AGENTS.md`, and `CLAUDE.md` holds `@AGENTS.md` plus what only Claude Code
  needs. Rules for one folder go in an `AGENTS.md` there; Codex reads it only when
  started in that folder.
- Put what matters most first, one rule to a line, in words that can be checked: "Run `npm test` before you finish",
  not "test properly". Stay under 200 lines.
- Run `doc-check` again on what you wrote.

## Make a correction stick

When the user says "remember", "always" or "never again", or corrects the same thing twice, put the rule in the
strongest place that fits:

| The rule | Where it holds |
|---|---|
| A machine can check it, such as passing tests or no push to main | [Guardrails](../guardrails/SKILL.md) or a finish check. Else a lint rule or test in the project, shown failing on the old mistake |
| It matters for certain files or one kind of work | A lesson, which nicodeen loads only when work touches them |
| Every session needs it and nothing can check it | One line in `AGENTS.md` |

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" lessons add --target-dir "{target_dir}" --title "Dates are stored in UTC" --text "Local times broke the March invoices. Use utc_now()." --paths "billing/**" --applies-when "storing or comparing a date" --retire-when "the database converts them"
```

Add `--id utc-dates --level MUST` when plan review and Finish must rule on it. The command refuses a lesson that
says the same as another, holds a secret or leaves a block open, and lists close ones under `near`; edit that one
instead. Write the rule as what to do, with the reason. Show the user the words and the place. Install a hook only
when they say yes.

## Finish

Say what was wrong, what changed, what is now held by a check instead of a sentence, and which findings you left and
why. For docs that go with a code change, check them in the same change.
