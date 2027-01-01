---
name: send-diagnostics
description: Diagnostics for the TokenOps maintainers, reviewed before anything is sent. Run only when the user types $tokenops:send-diagnostics, with start, stop, review, send or discard.
---

Run the TokenOps CLI once, with what the user typed after the command: `start <days>d`, `stop`,
`review`, `send`, `discard` or `status` (the default). Replace `status` below with it.

SKILL_DIR is the absolute folder that holds this SKILL.md. Write it out in full, with forward
slashes, so the command works from any folder and outside the sandbox:

- Windows (PowerShell): `SKILL_DIR/../../bin/tokenops.cmd send-diagnostics status`
  (only if the path has a space: `& "SKILL_DIR/../../bin/tokenops.cmd" send-diagnostics status`)
- macOS and Linux: `python3 "SKILL_DIR/../../scripts/tokenops_cli.py" send-diagnostics status`

Do not look for other paths or try other commands. On Windows the launcher finds a real
`python.exe`, since Codex's sandbox cannot start the Microsoft Store `python` alias. If it says
Python is missing, tell the user to install Python 3.9 or newer.

It reads your Codex logs and saves its state in ~/.tokenops/codex, which Codex's sandbox cannot
write, so run it with escalated permissions (outside the sandbox) on the first try, with the
justification "TokenOps reads your Codex session logs; it sends only with send".

Show the output to the user exactly as printed, in a code block, and add nothing else. Run `send` only
when the user's own message is this command with the word `send`. Never suggest it, never run it after
`review` on your own, and never read or open the files it names.
