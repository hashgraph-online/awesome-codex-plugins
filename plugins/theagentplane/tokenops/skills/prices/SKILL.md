---
name: prices
description: How old TokenOps' model prices are, and refresh them. Run when the user types $tokenops:prices with status, refresh, auto on or auto off.
---

Run the TokenOps CLI once, with what the user asked (`status`, `refresh`, `auto on` or `auto off`;
default `status`). Replace `status` below with it.

SKILL_DIR is the absolute folder that holds this SKILL.md. Write it out in full, with forward
slashes, so the command works from any folder and outside the sandbox:

- Windows (PowerShell): `SKILL_DIR/../../bin/tokenops.cmd prices status`
  (only if the path has a space: `& "SKILL_DIR/../../bin/tokenops.cmd" prices status`)
- macOS and Linux: `python3 "SKILL_DIR/../../scripts/tokenops_cli.py" prices status`

Do not look for other paths or try other commands. On Windows the launcher finds a real
`python.exe`, since Codex's sandbox cannot start the Microsoft Store `python` alias. If it says
Python is missing, tell the user to install Python 3.9 or newer.

It fetches prices and saves them in ~/.tokenops/codex, which Codex's sandbox cannot write, so run
it with escalated permissions (outside the sandbox) on the first try, with the justification
"TokenOps saves model prices and settings in ~/.tokenops".

Show the output to the user exactly as printed. Do not add anything else.
