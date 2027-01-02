---
name: explain-code
description: Explain a codebase, a file, a pull request or an AI-written change in plain words, with every claim tied to a line that is checked to exist. Use when asked how something works, what a change does or why it was made, for a tour of a project, or to test the user's own understanding. Not for finding bugs in a change; the review skill does that.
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

# Explain code in plain words

This skill changes no files. A reader can't tell a confident guess from something you read, so show which is which.

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` first and, unless it reports
`unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md), reading only.

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

## Find the answer

1. **Settle what and for whom.** A change, a project, or one question such as "how does sign-in work?". Judge from the
   request how much code the reader wants to see. Ask only if you can't.
2. **Gather the ground.** For a change, this shows the changed lines, the riskiest files first, and what calls them:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-diff --target-dir "{target_dir}" --base main
   ```

   Run its `next_command` for the next part. For a pull request, add `--pr NUMBER --remote origin`. For a project, run `codebase-evidence --target-dir
   "{target_dir}"`, then read the README, the entry points and the configuration. For a question,
   `where --target-dir "{target_dir}" WORDS` names the places to open first and tests about them.
3. **Follow one real path from end to end:** what starts it, each step, and what it leaves behind, such as a saved row,
   a reply or a message. Read the code at each step; a function's name is no proof of what it does. Where it is cheap
   and safe, run it and look.
4. **Look for the reason** in the commit, the pull request, the issue, an ADR, or `why FILE:LINE` for work nicodeen
   built. If nobody wrote it down, say "probably" and what makes you think so.

## Say it

Answer in the first sentence, then go through the path in the order it happens. Stay within a page; offer more on the
part the reader asks about.

- **A change:** what is different for someone using it, how it works now, what it touches that its title doesn't say,
  what no test covers, and where a mistake would hurt most.
- **A project:** what it is for, how to run it, the five to seven parts and what each one owns, one request followed
  through them, where the usual changes go, and the traps.
- **A question:** the answer, the lines that show it, and the exception that matters.

Put a place after each claim, as `src/orders.py:42`, with the name that stands there. For someone who doesn't code,
tell it without names from the code and list the places at the end. Draw a small diagram only when three or more parts
talk to each other. Say what you did not read.

## Check it

Save the text outside the repository and hold it against the code:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty doc-check "{explanation_file}" --target-dir "{target_dir}"
```

It finds files, lines, commands and names that aren't there, and lines that moved. Read the code again for each one
instead of deleting the reference. It can't tell whether a line says what you claim, so open the lines behind the
claims the reader will act on, and drop what they don't show. Only then send the explanation.

## Make sure it sticks

When the reader has to own the code, or asks to be tested, put three questions to them, one at a time, about what
follows from the code rather than what things are called: "a worker dies halfway through; what does the customer see?"
Let them answer first. Then show the line that settles it, and explain again only what they missed. Someone who tries
first remembers more than someone who reads along.

If you found a bug on the way, name it at the end with its line. Offer [Debug](../debug/SKILL.md) or
[Review](../review/SKILL.md) and change nothing. Write the explanation into the project's docs only when asked, then
follow [Agent instructions](../agents-md/SKILL.md) so it stays true.
