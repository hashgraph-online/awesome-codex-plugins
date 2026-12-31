"""nicodeen's hooks by name: the host event each answers, its matchers and time limit, and the kinds they come in."""

from __future__ import annotations

# Hook: the host event, its Claude Code matcher, its Codex matcher (a regular expression), timeout seconds.
HOOKS = {
    "permission": ("PermissionRequest", "Bash", "^Bash$", 30),
    "compact": ("SessionStart", "compact", "^compact$", 30),
    "scope": ("UserPromptSubmit", None, None, 30),
    "stop": ("Stop", None, None, 60),
    "guard": ("PreToolUse", "^(Bash|PowerShell|Read|Grep|Write|Edit|MultiEdit|NotebookEdit)$", "^(Bash|apply_patch)$",
              30),
    "brief": ("PostToolUse", "^(Read|Bash)$", "^(Bash|apply_patch)$", 30),
    "brief-reset": ("SessionStart", "compact", "compact", 30),
    "undo": ("UserPromptSubmit", None, None, 60),
    "undo-command": ("PreToolUse", "^(Bash|PowerShell)$", "^Bash$", 60),
    "check-start": ("UserPromptSubmit", None, None, 30),
    "check": ("Stop", None, None, 600),
}
CORE = ("permission", "compact", "scope")  # The context hooks but the optional Stop gate.
CONTEXT = (*CORE, "stop")  # Answered from a run's records; the others read the project.
BRIEFS = ("brief", "brief-reset")
UNDO = ("undo", "undo-command")
CHECKS = ("check-start", "check")
PROJECT = ("guard", *BRIEFS, *UNDO, *CHECKS)  # Hooks installed with a host and the project they read.
SETTINGS = {"claude": (".claude", "settings.json"), "codex": (".codex", "hooks.json")}
BRIEF_LIMIT = 4000  # About 1k tokens; both hosts cap injected context at 10,000 characters.
BRIEF_SESSION_LIMIT = 48000  # Characters of rule briefs one session gets by default.
INPUT_LIMIT = 4 * 1024 * 1024


class HookError(ValueError):
    def __init__(self, code: str, message: str, **details):
        super().__init__(message)
        self.code, self.details = code, details
