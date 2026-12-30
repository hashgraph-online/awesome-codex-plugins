---
name: fix
description: Solve recorded issues with a fix agent and an independent check agent, up to a pull request. Use when the user asks to fix an issue from the Found Issues list, to work through the list, or to correct a note, email or other text with the same two checks.
---

Use the `found-issues` command as the start of the session wrote it. If it wrote none, run `../../bin/found-issues` from the folder of this skill, or `found-issues.exe` there in PowerShell.

**An issue from the list.** Run `found-issues fix start ID`. The answer names an agent, its model and a text. Start that agent with exactly that text, wait for it, and run the command in the last line of the answer. Go on like this: each answer says what comes next, up to `fix ship`. Don't solve, check or judge it yourself in between, and don't add to the text. If the host refuses a model, leave the model out and tell the user. If a step is refused and its answer names no other way, stop there and tell the user. Never open or merge a pull request for it by hand: that skips the check.

- Issues in the same file go together: `fix start ID ID ID`. Two pull requests for one file get in each other's way. So do several small text issues. Other bugs go one by one.
- "Fix the list": show the user what you would take first and in which order, then work through it one after the other. Leave out what waits for an answer.
- An issue that is not in the list yet: record it first.
- `fix` shows what is on its way, `fix stop ID` gives up.

**At the end** tell the user in a few plain sentences what was wrong, what is different now, and the address of the pull request. If it waits for them, say why. Of the remarks of the agents name only those that could change their decision. If an answer asks you to show the change first, do that and wait for a yes. Record what the agents also noticed, if it is real and new, with `log --wait`: it is not fixed before the user asks for it.

**A note, an email, or a file outside a project.** No list and no command. Start `found-issues:fixer` with the text, what seems wrong and where newer facts could be. Give its proposal, with the text before and after, to `found-issues:checker`. Then show the user the text before and after, and ask. That they wanted a correction is not that yes: they have not seen this one. After their yes, keep a copy of the old file and change it. Never send, publish or save a message or a shared document: give the user the corrected text.
