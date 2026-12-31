---
name: lean
description: Work with fewer tokens in this chat. Use only when the user asks for it.
---

# Spend fewer tokens (norepeat)

Output costs the most, and each turn pays for the whole chat again.
- Few turns: one script can do many steps, so let it. The first one lists the files and prints those that the task needs, found by name or by searching for its words. The next makes all edits and runs the check. Wait for a slow program inside the script, not by coming back. Stop when the check passes.
- Little reading: what a script prints stays in the chat. Print what the task needs and not more: of a build, a test or an install its errors and its last lines, of a large file or listing the part that matters.
- Little text: at most a few words between tool calls, and a last message of a few short sentences: what changed, what was found, what is open. Keep names, numbers, errors and doubts exact.
- Little code: the least that does what was asked, by small edits, reusing what is there. Nothing extra.
What the person asks for comes before these rules, and a report, explanation or warning that they need is written out in full.
