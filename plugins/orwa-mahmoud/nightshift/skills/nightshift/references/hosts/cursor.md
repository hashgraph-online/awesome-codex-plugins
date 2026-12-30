# Start on Cursor

Arm the Cursor watchman, never the Claude or Codex one. Record the Cursor conversation id in
`.shift-session` (host line `cursor`); that id is the origin IDE tab. Revival mints or resumes a
CLI worker in `.shift-worker` and never passes the IDE id to `agent --resume`.

The CLI runs the installed plugin's hooks. In print mode (`agent -p`) it runs the ones around tools and the
session's end, and neither the stop hook nor the prompt hook: the end of the session clocks out when no item is still open work, and the watchman ends any other once its session is gone or idle. A project
`.cursor/hooks.json` is not required. One that points at Nightshift's hook scripts runs each
of those hooks twice; remove that file. Setup does not write it. Cursor also loads a
Nightshift copy installed for Claude Code. When both copies fire for one event, one copy
does the work. The other gives the same reply when that reply refuses a tool call or a
stop, and prints nothing when the reply only adds words. A Claude Code copy alone in
Cursor still guards the shift.

Cursor runs no hook for its question tool (the Questions card), so the `AskQuestion` entry in
`toolDeny` is the owner's answer with nothing to enforce it. While it denies questions, never open the
question tool during a shift: park the decision in the parking lot and keep working.

The plan room closes on the owner's typed `/nightshift:plan-exit` or `/nightshift:start` as the first
word of a message: `beforeSubmitPrompt` carries the typed text in `prompt` and removes the marker.
`ns plan-exit` in a terminal is the other exit, and the only one in print mode.
