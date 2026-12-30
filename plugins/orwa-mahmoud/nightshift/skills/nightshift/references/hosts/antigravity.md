# Start on Antigravity

Arm the Antigravity watchman. Record the Antigravity conversation id in `.shift-session` (host line
`antigravity`); the shell carries the same id in `ANTIGRAVITY_CONVERSATION_ID`. Revival resumes it with
`agy --conversation <id> -p`, and the fallback is a fresh `agy -p` whose handover is the punch list.

The plugin's hooks run on `PreToolUse` (the hardhat, including `ask_question`, which reads its own
`toolDeny` entry), `PostToolUse` (the pulse), `Stop` (the clock-out gate) and `PreInvocation` (the
owner's typed `/nightshift:plan-exit` or `/nightshift:start` closes the plan room), and on
`SessionStart`, which only says when the core is not installed. A tool's result
hands the model no context on Antigravity, so the pulse's notices do not reach you mid-turn: read
`$SHIFT/inbox/` when an item starts. Antigravity reports no token use to its hooks, so receipts show usage
as unavailable.

A headless revival answers no permission prompt. Allow the commands the shift needs in Antigravity's
own settings before the night; Nightshift never adds a bypass flag.

Antigravity's sandbox hides the folder that holds the Nightshift core from the commands it runs, so an `ns`
command there says the core cannot be read. Run the same command again with `BypassSandbox`; there is nothing
to install.
