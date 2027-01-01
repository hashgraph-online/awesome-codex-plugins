---
name: saver
description: TokenOps saver mode for Codex, like Low Power Mode for your limit. Run when the user types $tokenops:saver with on, off, status, set, trim, cap or mcp, or asks to turn TokenOps saver mode on or off or to set a spend cap.
---

Run the TokenOps CLI once, with what the user typed after the command: `on`, `off`, `status` (the
default), `cap <dollars> [session|day|week|<N>h] [now] [project] [model <name>]`,
`cap +<dollars>` (go on after a cap was reached), `cap off [number]`, `trim <tokens>`, `set <saver> on|off|ab`, `mcp`
(which MCP servers the `mcp` saver switched off and would switch off; changes nothing) or
`mcp restore <name>|all`.
Replace `status` below with it.

SKILL_DIR is the absolute folder that holds this SKILL.md. Write it out in full, with forward
slashes, so the command works from any folder and outside the sandbox:

- Windows (PowerShell): `SKILL_DIR/../../bin/tokenops.cmd saver status`
  (only if the path has a space: `& "SKILL_DIR/../../bin/tokenops.cmd" saver status`)
- macOS and Linux: `python3 "SKILL_DIR/../../scripts/tokenops_cli.py" saver status`

Do not look for other paths or try other commands. On Windows the launcher finds a real
`python.exe`, since Codex's sandbox cannot start the Microsoft Store `python` alias. If it says
Python is missing, tell the user to install Python 3.9 or newer.

Every choice but `status` and `mcp` saves TokenOps' settings in ~/.tokenops/codex, which Codex's sandbox
cannot write, so run it with escalated permissions (outside the sandbox) on the first try, with the
justification "TokenOps saves saver mode in ~/.tokenops/codex" (for `mcp restore`:
"TokenOps turns MCP servers back on in ~/.codex/config.toml"). Run `status` and `mcp` in the sandbox; if one
fails with a sandbox or permission error, run it again at once with escalated permissions.

Show the output to the user exactly as printed. Do not add anything else.
