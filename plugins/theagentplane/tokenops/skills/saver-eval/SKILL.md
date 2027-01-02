---
name: saver-eval
description: What each TokenOps saver saved or cost in Codex. Run only when the user types $tokenops:saver-eval or asks what TokenOps savers saved or cost.
---

Run the TokenOps CLI once.

SKILL_DIR is the absolute folder that holds this SKILL.md. Write it out in full, with forward
slashes, so the command works from any folder and outside the sandbox:

- Windows (PowerShell): `SKILL_DIR/../../bin/tokenops.cmd saver-eval`
  (only if the path has a space: `& "SKILL_DIR/../../bin/tokenops.cmd" saver-eval`)
- macOS and Linux: `python3 "SKILL_DIR/../../scripts/tokenops_cli.py" saver-eval`

Do not look for other paths or try other commands. On Windows the launcher finds a real
`python.exe`, since Codex's sandbox cannot start the Microsoft Store `python` alias. If it says
Python is missing, tell the user to install Python 3.9 or newer.

If it fails with a sandbox or permission error, run the same command again at once with
escalated permissions (outside the sandbox), with the justification "TokenOps reads your Codex session logs".

Show the output to the user exactly as printed. Do not add or recompute numbers. If it names savers that
cost extra, ask the user whether to turn them off, and stop there. Only after the user says yes, run the
same command with `saver set <those savers> off` in place of `saver-eval`, with escalated permissions
on the first try (it saves settings in ~/.tokenops/codex), and show its output. If it names none, do not
suggest turning anything off.
