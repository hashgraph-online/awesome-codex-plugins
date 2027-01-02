---
name: waste
description: Show where the tokens of past Codex chats went and what to change. Use when the user asks where their tokens or usage went.
---

The `norepeat` program comes with this plugin. It is not on the path: run it from the shell by its full path, `bin/norepeat` (`bin\norepeat.exe` on Windows) in the plugin's folder, which is three levels above this file.

Run this once and don't open any log files yourself:

    norepeat scan --codex --top 5

Then tell the user, in a few plain sentences:

1. What cost the most, from the list under "what that costs at the API's list prices". Say that these are API prices, and that a ChatGPT plan is not billed this way.
2. If there is a line that says compacting at another size would have cost less: both sizes, about how much less, and the setting named under it. Say that it is an estimate, and that a summary leaves things out. A new chat for each new task saves more, because every turn sends the whole chat again.
3. If images took a large share: every image Codex looks at is sent again on each later turn, so fewer or smaller ones cost less.
4. Connectors that cost tokens in every chat but were called rarely or never. Name each with its tokens and calls, and say they can be switched off in Codex's settings.
5. If few skills were ever used: that unused skills and plugins also sit in every chat and can be removed.
6. If there is a line about repeated output inside Codex's script tool: that is output Codex got twice and that this plugin can't remove there.

Rules:

- The percentages under "where the input went" are shares of all input tokens and not of the cost, because reading the chat again is billed at a lower rate than new text.
- Give only numbers from the output. Don't promise a saving.
- Don't switch off, remove or change anything unless the user asks.
