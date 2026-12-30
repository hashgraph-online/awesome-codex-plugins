"""What one session of a run gets: the rules it works under, the command that starts it, and what it is asked to do."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from contextlib import suppress
from pathlib import Path
import re
import shlex
from typing import Any

from .. import CLI_PATH
from ..checks import verification as _verification
from ..core import headless as _headless
from ..core import markdown_layout as _markdown_layout
from ..core import storage as _storage
from ..core import wording as _wording
from ..hooks import hook_entries as _hook_entries
from ..hooks import hook_table as _hook_table
from ..implement import debugging as _debugging
from ..install import hosts as _hosts
from ..plan import evidence as _evidence
from ..plan import sections as _sections
from ..project import projects as _projects
from ..undo import undo_pick as _undo_pick
from . import overnight_guard as _overnight_guard
from . import overnight_words as _words
from . import unattended as _unattended
from .overnight_units import Step

SETTINGS = "settings.json"
GUIDE = "skills/nicodeen/references/overnight.md"
HELPER = (f'python3 "{CLI_PATH}"', f"python3 {CLI_PATH}")  # As the skills spell it, and as it may be retyped.
GIT = ("git add", "git commit", "git mv", "git restore", "git revert", "git rm")
ALSO = {("go", "test"): ("build", "vet"), ("cargo", "test"): ("build", "check", "clippy", "fmt")}  # Which these tools do too.
_COMMAND = re.compile(r"^\W*Command:\s*`?(.+?)`?\s*$", re.M)  # In a section, under a test case.


def _under(path: Path) -> str:
    """An absolute path as Claude Code's rules for files spell it."""
    return "//" + path.as_posix().replace(":", "", 1).lstrip("/")


def rules(asked: Mapping[str, Any], root: Path, folder: Path, held: Iterable[Path]) -> dict[str, Any]:
    """Claude Code's settings for the sessions of a run, on top of the user's own, of which a refusal here outranks any
    permission. `held` are files and folders only the user changes, as other checkouts in this one are. The guard refuses the other
    commands that those settings allow."""
    allowed = [shlex.join(words) for _, words in map(_words.in_folder, asked["commands"] or asked["outside"])]
    hooks: dict[str, list[dict[str, Any]]] = {}
    for hook in ("guard", *_hook_table.UNDO):
        hooks.setdefault(_hook_table.HOOKS[hook][0], []).append(_hook_entries.render_group("claude", hook, root))
    return {
        "permissions": {
            "allow": ["Skill", *(f"Bash({command} *)" for command in (*HELPER, *GIT, *allowed))],
            "deny": ["mcp__*", *(f"Bash({command} *)" for command in _unattended.refused(asked["decisions"])),
                     *(f"Edit({_under(path)}{end})" for path in (*held, *_unattended.nested(root)) for end in ("", "/**"))]},
        "disableAllHooks": False, "hooks": hooks,
        **({"sandbox": {"enabled": True, "failIfUnavailable": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                        "excludedCommands": [f"{command} *" for command in allowed],
                        "filesystem": {"denyWrite": [str(folder)]}, "network": {"allowLocalBinding": True}}}
           if asked["sandbox"] else {})}


def let_out(root: Path) -> list[str]:
    """What the user's own settings leave out of Claude Code's sandbox: commands, and the sites that others reach from in it."""
    found: list[str] = []
    for path in (_hosts.claude_config_dir() / "settings.json", root / ".claude/settings.json", root / ".claude/settings.local.json"):
        sandbox = _inner(_storage.load_json(path) if path.is_file() else {}, "sandbox")
        found += [f"`{command}`" for command in sandbox.get("excludedCommands") or []]
        found += _inner(sandbox, "network").get("allowedDomains") or []
    return list(dict.fromkeys(found))


def _inner(settings: Any, name: str) -> dict[str, Any]:
    found = settings.get(name) if isinstance(settings, dict) else None
    return found if isinstance(found, dict) else {}


def command(asked: Mapping[str, Any], root: Path, folder: Path, dollars: float | None) -> list[str]:
    return _headless.command(asked["host"], root, settings=folder / SETTINGS, plugin=_storage.current_plugin_root(),
                             model=asked["model"], dollars=dollars, network=asked["network"])


def cap(asked: Mapping[str, Any], spent: float = 0) -> float | None:
    """What the next session may cost, now that so much of what the whole run may cost is spent."""
    caps = [most for most in (asked["session_usd"], asked["max_usd"] and asked["max_usd"] - spent) if most]
    return round(min(caps), 2) if caps and asked["host"] == "claude" else None


def _goal(asked: Mapping[str, Any], project: str, step: Step) -> str:
    if step.unit is None:
        return f"Take the next step of the project in {project}, and only that one"
    if asked["each"] == "section":
        return (f"Take unit {step.unit} of the project in {project} one step further, then stop: plan it if it has no plan yet, "
                "else build its next section, else finish it")
    return f"Build unit {step.unit} of the project in {project} until its ledger counts that unit as done, and no other unit"


def prompt(asked: Mapping[str, Any], step: Step, ends: str, notes: Iterable[str] = ()) -> str:
    """What a session is asked to do. How to work without anyone watching is in the skill, so that it can be read there."""
    plugin, claude = _storage.current_plugin_root(), asked["host"] == "claude"
    lines = [
        ("/nicodeen:nicodeen " if claude else f"Read {plugin / 'skills/nicodeen/SKILL.md'} and follow it. ")
        + f"{_goal(asked, asked['project'], step)}. Nobody watches this session: read {plugin / GUIDE} first, and work by it.",
        "",
        f"- The ledger's next step: {step.action.rstrip('.')}.",
        f"- The helper: {HELPER[0]}" + (". Write it and every other command out in full, and call Git from this folder: the host refuses "
                                       "a command with a shell variable, `$(…)` or `git -C` in it." if claude else ""),
        (f"- Besides commands that only look at files or move them, you may run the helper, {', '.join(f'`{command}`' for command in GIT)} "
         f"and what was approved, with any arguments: {_unattended.listed(asked['commands'])}. Anything else is refused."
         if asked["commands"] is not None else
         "- Commands run in a sandbox: they write only in this folder" + ("." if asked["network"] else ", and reach no network.")),
        ("- Commit each section once it is proven, on this branch." if claude else
         "- Git's own folder is read-only here, so you cannot commit; the run does it after you. End your last message with a line "
         "`Commit: ` and the message for it, as this repository words them."),
        f"- The run ends at {ends}.",
        *(f"- {note}" for note in notes)]
    return "\n".join(lines) + "\n"


def shown(asked: Mapping[str, Any], root: Path, folder: Path) -> str:
    """The very command the first session starts with, as the user can read it."""
    return (f"cd {shlex.quote(str(root))} && {_wording.pretty_command(command(asked, root, folder, cap(asked)))} "
            f"< {shlex.quote(str(_unattended.session_folder(folder, 1) / _headless.PROMPT))}")


def commands(root: Path, project: Path, decisions: Mapping[str, str]) -> tuple[list[list[str]], list[list[str]]]:
    """What the project and its plans run to check and build it, each as the words it always starts with; and what else they
    name, which waits for the user to add it."""
    named = _evidence.repository_commands(root, _evidence.evidence_files(root), re.compile(""))
    planned = []
    for unit in _projects.read_manifest(project, []).splits:
        progress = _sections.check_section_progress(project / unit)
        target = _debugging.recorded_target(project / unit) or root  # Where its checks start.
        planned.append((progress.get("project_config", {}).get("test_command") or "", target))
        for name in progress.get("sections", []):
            path = project / unit / "sections" / f"{name}.md"
            page = _markdown_layout.visible_markdown(_storage.read_text(path)) if path.is_file() else ""
            planned += [(line, target) for line in _COMMAND.findall(page)]
    found: list[list[str]] = []
    others: list[list[str]] = []
    beside = _unattended.nested(root)
    for text, target in (*((text, root) for text in named), *planned):
        with suppress(ValueError):  # A line for a shell: the user can allow what it runs.
            folder, words = _words.in_folder(_words.words(text))
            words = _verification.declared_command(shlex.join(words) if folder else text)[1]  # Without the variables it sets.
            stem = _stem(words)
            if words[0] in ("TODO", "TBD"):  # A plan that is being written.
                continue
            parts = _overnight_guard.runs(root, stem, target / folder, beside)
            if folder and (known := _undo_pick.inside(root, folder, target)):  # As the checkout calls it, seen from its top.
                folder = "" if known == "." else known
            unsafe = (words[0].startswith("-") or not _unattended.inside(root, folder, beside)  # The first is no command.
                      or any(away or _waits(part, reads, decisions) for part, reads, away in parts))
            if unsafe or text in named and not any(map(_checks, stem)):
                others.append(_words.placed(folder, words))
                continue
            for command in (stem, *([*stem[:-1], more] for more in ALSO.get(tuple(stem), ())),
                            *([[stem[0], stem[2]]] if stem[1:] == ["run", "test"] else [])):
                found.append(_words.placed(folder, command))
    return _shortest(found), _shortest(others)


def _shortest(commands: list[list[str]]) -> list[list[str]]:
    """Each once, without those that another one covers."""
    return [command for index, command in enumerate(commands) if command not in commands[:index]
            and not any(other != command and command[:len(other)] == other for other in commands)]


def _waits(command: list[str], reads: list[str], decisions: Mapping[str, str]) -> bool:
    """Whether a command of a plan publishes something or throws data away, so that the user has to name it: by what it does, by its name,
    or by what stands behind the words that make it a check, as in `make test deploy`."""
    from ..guard.guard_data import emptied

    stem = _stem(command)
    return bool(decisions["data"] != "decide" and emptied(command, reads) or not _unattended.covers(stem, command, decisions, reads)
                or any(_unattended.unsafe(word, decisions) for word in _unattended.plain(stem)))


def _checks(word: str) -> bool:
    return word in ("--test", "--check", "--lint") if word.startswith("-") else bool(_unattended.CHECKS.search(word))


def _stem(argv: list[str]) -> list[str]:
    """A check up to the word that makes it one, such as `node --test` for `node --test test/cart.test.js`: files, filters and
    options follow it. A line without such a word stands for itself, since a session may add any arguments to it. So does one with
    `find`, which names what it runs among them."""
    for index, word in enumerate(() if _unattended.finds(argv) else argv):
        if _checks(word) and (not index or argv[index - 1] == "-m" or not argv[index - 1].startswith("-")):
            return argv[:index + 1]
    return argv
