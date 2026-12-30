"""The shell reader's fifth layer: where cd, pushd and their like lead, and which variables builtins set."""

from __future__ import annotations

import os
import re

from .shell_globs import CANDIDATES, shell_glob
from .shell_state import NOWHERE, Place, Shell, State
from .shell_words import NAME, GuardError
from .shell_wrappers import ShellWrappers

_STACK_COMMANDS = frozenset({"pushd", "popd", "dirs", "push-location", "pop-location"})
_LOCATION_SWITCHES = frozenset({"-path", "-literalpath", "-lp", "-pspath", "-passthru"})  # PowerShell's, read.
# POSIX builtins that set or unset the variables they name, and the ones they always set.
_SETTERS = {"read": (), "unset": (), "mapfile": ("MAPFILE",), "readarray": ("MAPFILE",),
            "getopts": ("OPTARG", "OPTIND"), "vared": ()}
# A virtual environment's activate script, per dialect, and the variables it sets: PATH, its own and the prompt's.
_ACTIVATE_SCRIPTS = {"posix": ("activate",), "pwsh": ("activate.ps1",), "cmd": ("activate.bat", "activate")}
_VENV_VARIABLES = ("PATH", "VIRTUAL_ENV", "VIRTUAL_ENV_PROMPT", "PYTHONHOME", "PS1", "PROMPT", "_OLD_VIRTUAL_PATH",
                   "_OLD_VIRTUAL_PYTHONHOME", "_OLD_VIRTUAL_PS1", "_OLD_VIRTUAL_PROMPT")


def _reorders(shell: Shell) -> bool:
    """Whether pushd, popd, dirs or a PowerShell location command does more than save, restore or list folders or
    change to one: it has an option or `+N` the guard does not read."""
    words = [shell.text(index) for index in range(1, len(shell.argv))]
    if shell.dialect == "pwsh":
        return any(word is not None and word.startswith("-") and word.lower() not in _LOCATION_SWITCHES
                   for word in words)
    return shell.dialect == "posix" and any(word is not None and word[:1] in ("-", "+") for word in words)


def _unfollowed(shell: Shell) -> str | None:
    """Why the guard cannot follow a POSIX builtin: a trap or mapfile's callback runs commands at points it cannot
    see, and alias, enable and disable change what later command names run."""
    name, texts = shell.program, shell.texts()
    if name == "trap":
        index = 0
        while texts and index < len(texts) and re.fullmatch(r"-[lpP]+", texts[index]):
            index += 1
        rest = None if texts is None else texts[index + (texts[index:index + 1] == ["--"]):]
        if rest is None or (len(rest) > 1 and rest[0] not in ("", "-") and not rest[0].isdigit()):
            return "it sets a trap, whose commands run at points the guard cannot follow"
    elif name in ("mapfile", "readarray") and any(text.startswith("-") and "C" in text for text in texts or []):
        return f"{name} -C runs a callback at points the guard cannot follow"
    elif name in ("alias", "enable", "disable") and (texts is None or any(
            "=" in text if name == "alias" else not text.startswith("-") for text in texts)):
        return f"{name} changes what later command names run, which the guard does not follow"
    return None


def _set_names(shell: Shell) -> list[str]:
    """The variables a POSIX builtin that sets or unsets them by name changes: the names among its words and the
    ones it always sets, or the target of printf's or print's -v. A word only the shell knows may name any."""
    name, texts = shell.program or "", shell.texts()
    if name in ("printf", "print"):
        for index in range(1, len(shell.argv)):
            text = shell.text(index)
            if text is None or text == "--" or not text.startswith("-"):
                break
            if "v" in text[1:]:  # -v NAME, -vNAME, or a cluster such as print's -rv NAME.
                target = text[text.index("v") + 1:] or shell.text(index + 1)
                if target is None:
                    raise GuardError(f"{name} -v sets a variable whose name only the shell knows")
                return [target] if NAME.fullmatch(target) else []
        return []
    if texts is None:
        raise GuardError(f"{name} sets a variable whose name only the shell knows")
    return [text for text in texts if NAME.fullmatch(text)] + list(_SETTERS[name])


class ShellEffects(ShellWrappers):
    """What a command changes for the commands after it: the folder, the saved folders and variables."""

    def effects(self, shell: Shell, state: State, chained: bool) -> None:
        """What a command changes for the commands after it: the folder, the folders pushd saved and variables.
        `chained` when `&&` follows it. A command whose name only the shell knows, a sourced file, a PowerShell
        script and a batch file may change anything, so they obscure the state, except a virtual environment's
        activate script, which sets only PATH and its own variables."""
        name, texts = shell.program, shell.texts() or []
        if name in ("builtin", "command") and shell.dialect == "posix":
            for inner in self._wrapped(shell, name, state):  # They run their command in this shell.
                self.effects(inner, state, chained)
        elif shell.argv and (name is None or name in ("source", ".")
                             or shell.dialect == "pwsh" and name.endswith(".ps1")
                             or shell.dialect == "cmd" and (name == "call" or name.endswith((".bat", ".cmd")))):
            if self._activates(shell):
                for variable in _VENV_VARIABLES:
                    state.variables[variable if shell.dialect == "posix" else "env:" + variable.lower()] = None
                    state.exported.add(variable)
            else:
                state.obscure()
        elif shell.dialect == "posix" and (reason := _unfollowed(shell)):
            raise GuardError(reason)
        elif ((name in _STACK_COMMANDS or shell.dialect == "pwsh" and name in ("cd", "chdir", "set-location", "sl"))
              and _reorders(shell)):
            state.stack = []  # +N and -N rotate or drop saved folders, -c clears them and -StackName picks a stack;
            if name != "dirs" and not (shell.dialect == "posix" and "-n" in texts):  # -n leaves the folder.
                self._moved(shell, state, NOWHERE)
        elif name in ("pushd", "push-location") and len(shell.argv) == 1:
            if shell.dialect == "posix":  # Alone, pushd swaps the folder with the newest saved one.
                saved = state.stack[-1] if state.stack else NOWHERE
                state.stack = [*state.stack[:-1], state.place] if state.stack else state.stack
                self._moved(shell, state, saved)
            elif shell.dialect == "pwsh":  # Push-Location saves the folder and stays; cmd's pushd lists them.
                state.stack.append(state.place)
        elif name in ("cd", "chdir", "pushd", "set-location", "sl", "push-location"):
            if name in ("pushd", "push-location"):
                state.stack.append(state.place)
            self._moved(shell, state, self._directory(shell, state, chained))
        elif name in ("popd", "pop-location"):
            self._moved(shell, state, state.stack.pop() if state.stack else NOWHERE)
        elif shell.dialect == "posix" and name in (*_SETTERS, "printf", "print"):
            for variable in _set_names(shell):
                state.variables[variable] = None
                if name != "unset":
                    self._inherited(variable, state)
            if name == "unset" and "-v" not in texts:  # Without -v, unset may remove a function of the name.
                for text in texts:
                    if (key := f"posix {text}") in state.functions:
                        state.functions[key] = ([],) if "-f" in texts else (*state.functions[key], [])
        elif shell.dialect == "cmd" and name == "set" and texts and "=" in texts[0]:
            key, _, value = texts[0].partition("=")
            state.variables[key] = [value]
            state.exported.add(key)
        elif shell.dialect == "posix" and name in ("for", "select") and len(shell.argv) > 1:
            variable = shell.text(1)
            if variable and NAME.fullmatch(variable):
                state.variables[variable] = self._loop_values(shell, state)
                self._inherited(variable, state)

    def _activates(self, shell: Shell) -> bool:
        """Whether a sourced, dot-sourced or called script is a virtual environment's activate script: one the
        command names by a path, in a `bin` or `Scripts` folder whose parent holds `pyvenv.cfg`."""
        text = shell.text(1) if shell.program in ("source", ".", "call") else shell.text(0)
        if not text or not re.search(r"[\\/]" if self.nt else "/", text):
            return False  # A bare name may be found on PATH.
        path = self.resolve(text, shell.cwd)
        if path is None or self.remote(path):
            return False
        folder = self.path.dirname(path)
        return (self.path.basename(path).lower() in _ACTIVATE_SCRIPTS[shell.dialect]
                and self.path.basename(folder).lower() in ("bin", "scripts")
                and os.path.isfile(self.path.join(self.path.dirname(folder), "pyvenv.cfg")))

    def _loop_values(self, shell: Shell, state: State) -> list[str] | None:
        """The values `for NAME in …` steps through; `for NAME` alone steps through "$@". A lister's output alone
        sets NAME to each file it finds."""
        if len(shell.argv) == 2:
            found = state.variables.get("@")
            return found if found and found[0] in self._fed else None
        if shell.text(2) != "in":
            return None
        listed = shell.argv[3] if len(shell.argv) == 4 else None
        if listed and (feed := listed[0].feed) is not None and all(value.feed is feed for value in listed):
            return [self._sentinel(feed)] if self.lister(feed) else None
        values: list[str] = []
        for index in range(3, len(shell.argv)):
            found = shell.argv[index]
            if found is None or any(value.feed is not None for value in found):
                return None
            for value in found:
                if value.pattern and state.cwd:
                    values.extend(sorted(shell_glob(value.pattern, state.cwd)) or [value.text])
                else:
                    values.append(value.text)
        return values[:CANDIDATES] if len(values) <= CANDIDATES else None

    def _moved(self, shell: Shell, state: State, place: Place) -> None:
        """Enter `place`. The shell's PWD then names it again, and a POSIX shell sets OLDPWD to the name it gave
        the folder it left, unless the script set PWD itself, which shells read differently."""
        if shell.dialect == "pwsh":
            state.variables.pop("pwsh:pwd", None)
        elif shell.dialect == "posix":
            left = list(state.pwd) if state.cwd and state.pwd and "PWD" not in state.variables else None
            state.variables.pop("PWD", None)
            state.variables["OLDPWD"] = left if place[0] else None
            self._inherited("OLDPWD", state)
        state.move(place)

    def _directory(self, shell: Shell, state: State, chained: bool) -> Place:
        """Where a cd goes, and the names the shell may then give the folder. cd folds `..` against the folder's
        name before links resolve, unless -P sends it along the physical path, which a POSIX shell also takes
        after `set -P` or zsh's CHASE_LINKS, and bash and zsh where the folded one fails, as after a name that is
        no folder. On Windows that path folds `..` before links, as Windows and Cygwin do, or after them, as zsh's
        CHASE_LINKS and WSL's bash do. A folder the ways reach differently is unknown. So is one that does not
        exist or cannot be entered, since the commands after a failed cd still run, unless `&&` follows. So are
        `-`, the last folder, zsh's `+N` and `cd old new`, which read the saved folders or the path, an option the
        guard does not read, and a name CDPATH may find elsewhere."""
        operands: list[str | None] = []
        physical = False
        for index in range(1, len(shell.argv)):
            text = shell.text(index)
            lowered = (text or "").lower()
            if shell.dialect == "posix" and text is not None and re.fullmatch(r"-[LPe@]+|--", text):
                physical = re.findall("[LP]", text)[-1] == "P" if re.search("[LP]", text) else physical
            elif not (shell.dialect == "pwsh" and lowered in _LOCATION_SWITCHES
                      or shell.dialect == "cmd" and lowered == "/d"):
                operands.append(text)
        if not operands:
            if shell.dialect == "cmd":
                return state.place
            operands = [self._home(state)]
        text = operands[0]
        if (len(operands) > 1 or text is None or text[:1] in ("-", "+") or shell.dialect == "cmd" and text[:1] == "/"
                or shell.dialect == "posix" and self._searched(text, state)):
            return NOWHERE
        entered: list[tuple[str, str]] = []  # Each folder it may enter, with the name the shell then gives it.
        sure = True  # Each way surely enters its folder.
        if physical or shell.dialect == "posix":
            path = self.absolute(text, state.cwd)
            if path is None:
                return NOWHERE
            folder = self.resolve(path, None, follow=True) or path
            entered.append((folder, folder))
            if self.nt and shell.dialect == "posix" and not self.remote(path):
                entered.append((chased := self._chased(path), chased))
            sure = self.remote(folder) or self._enterable(path)
        if not physical:
            bases = [None] if self.absolute(text, None) else state.pwd
            if not bases:
                return NOWHERE  # The folder's name is unknown, so where `..` climbs is too.
            for base in bases:
                path = self.absolute(text, base)
                if path is None:
                    return NOWHERE
                name = self.path.normpath(path)
                folder = self.resolve(name, None, follow=True) or name
                entered.append((folder, name))
                sure = sure and (self.remote(folder) or self._enterable(name)
                                 and (shell.dialect != "posix" or self._climbs(path)))
        # A cd that may fail leaves the folder unknown, unless the commands after it run only once it succeeds,
        # as when an earlier command makes the folder.
        if not sure and not chained or len({self.key(folder) for folder, _ in entered}) != 1:
            return NOWHERE
        return entered[0][0], tuple(sorted({self._canonical(name) for _, name in entered}))

    def _searched(self, text: str, state: State) -> bool:
        """Whether cd may find a relative name through CDPATH, or zsh's cdpath, rather than in the folder."""
        if text.startswith("/") or text in (".", "..") or text.startswith(("./", "../")):
            return False
        for name in ("CDPATH", "cdpath"):
            found = (self._plain(state.variables[name]) if name in state.variables else None if state.opaque
                     else [self.env.get(name.upper() if self.nt else name) or ""])
            if found is None or any(found):
                return True
        return False
