---
name: agent-ready
description: Measure whether coding agents find the right code in this project, by replaying its past changes as searches, then fix what hides it and keep it fixed. Use when asked to make a codebase easy for agents to work in, AI-ready or AI-friendly, or when agents get lost, open the wrong files or read too much. Not for websites, for writing AGENTS.md alone or for finding one piece of code.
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

# Make a codebase easy for agents to work in

An agent finds code by searching for the words of a request and opening what comes up. Replay the project's own past
changes that way, and each fix is judged by the reading it saves instead of by taste.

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

## Measure

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty agent-ready --target-dir "{target_dir}"
```

It takes the last 300 commits that changed existing code, searches today's files for the words of each subject and opens
what comes up, until the lines the commit changed in one file show. No model, network or project code runs, and two runs
agree.

- Pass on its first line as it stands, then what held the searches up. A subject is easier to search for than what a
  user writes; `--issues` also asks GitHub for the titles of the issues behind the changes.
- Open three of the changes that failed: a subject such as "Add deprecation warning" says nothing of the place. Under
  30 changes, go by the reasons, not the share.
- Compare it only with this project's earlier number. Small libraries come out far higher than large applications.

Asked only to look, stop here. Asked only how a file would split, or only for the check, go straight to that part.

## Fix what the user picks

The list holds only fixes that saved reading in a replay, the most first. Show it and let the user pick: hiding files
and moving code are theirs to decide. If it is empty, say that no fix would have saved much. Save where you start, so
that the same changes are measured after each fix:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty agent-ready --keep --target-dir "{target_dir}"
```

Make each fix once, measure again, and take back what doesn't help unless the user wants it anyway.

1. **Files a tool wrote, or that come from elsewhere.** Put the report's line into `.ignore`: searches pass over the
   files, and nothing else changes. Read [generated files](references/generated-files.md) first.
2. **Files too big for one read.** `agent-ready --split FILE` groups the definitions that use one another. That is a
   draft: read the file, name each part after what it does, keep public names where callers expect them, and move the
   code with [Cleanup](../cleanup/SKILL.md), which proves that it behaves the same.

The rest of the report helps once an agent is in the right file, and doesn't move the number:

- **Instructions that lead nowhere, are too long or are missing.** Follow [Agent instructions](../agents-md/SKILL.md).
- **No word on what a file is for.** Where `where` can only list a file's definitions and you change it anyway, open it
  with one sentence in the words people ask with.

Leave vague file names, import cycles and equal names alone: in replays on fourteen projects they held up no search. Nor
did the big files that, by the report, a split would hardly have helped.

## Look a place up

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty where --target-dir "{target_dir}" overdue invoice reminder
```

It names the five places to open first, each with its line, what the file is for, why it came up, and the tests that are
about it, as their name, an import or the file itself shows. Where it names no test, there may still be one: search for
it. Give it words that names in the code would hold. The report's second line says how many past changes it finds, next
to plain search.

## Keep it so

1. Run `--keep` again. It only lowers what it holds. Commit `.nicodeen/agent-ready.json`.
2. `agent-ready --check` then fails when a file of code outgrows its kept size by more than 5%, a new one passes 40,000
   bytes, new generated files turn up in searches, a new file doesn't say what it is for in a language where at least 80%
   of ten or more files do, or clearly fewer of the kept changes are found. Tests have no limits, nor do the languages
   that it lists as not held.
3. Offer it for CI or as a finish check: [let a check hold it](references/keep.md).
4. When it fails, fix the cause. Only the user raises a number in the file, for code that has to grow.

## Finish

Say how many of the same changes were found before and are now, which fix did it, what the check holds and what you left
and why. The replay counts bytes of reading: promise no saving in tokens, time or solved tasks.
