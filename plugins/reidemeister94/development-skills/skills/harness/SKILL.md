---
name: harness
description: "Use when the user asks to show, turn on, or turn off the development harness: brainstorming, plans with approval, staff-review, and align-docs."
argument-hint: "[status | on | off] [--project]"
user-invocable: true
disable-model-invocation: true
---

# Harness

The harness is the process part of the [development loop](../../shared/development-loop.md): `brainstorming` first, a plan with approval and its files, the required `staff-review`, and `align-docs` at the end.
With the harness off, keep project rules, design principles, the `data-modeling` check and verification active.
The agent still asks the business questions that no source settles.

The setting is one line, `harness=on` or `harness=off`, in `.agents/development-skills.conf`:

- In the home folder, `~/.agents/development-skills.conf`, it applies to every session of this user.
- At the root of a repository it applies to that project, for everyone who works on it, and it wins over the user file.
- With no file, the harness is on. A file with any other content also gives on.

## Steps

1. Run the [setting reader](../../hooks/harness-setting) with the current folder. It prints the value and the file that decided it.
2. With no argument or `status`, report the value and the deciding file in plain words.
3. With `on` or `off`, write that one line to the user file, or to the project file with `--project`. Create `.agents/` when it is missing.
4. Run the reader again and report the result. When a project file overrides the user file you just wrote, say so.
   The change applies from the next session, or after `/clear` in Claude Code.
5. A project file is part of the repository: remind the user to commit it so the team shares it.
