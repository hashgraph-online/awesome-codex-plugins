"""The shell reader's fourth layer: what sudo, env, xargs, find -exec, `sh -c`, pwsh and cmd /c run."""

from __future__ import annotations

import base64
import re
from collections.abc import Callable
from dataclasses import replace
from typing import ClassVar

from .shell_expansion import ShellExpansion
from .shell_state import Shell, State, Value
from .shell_words import GuardError

_ENV_ESCAPES = {"f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v", '"': '"', "#": "#", "$": "$", "'": "'",
                "\\": "\\"}


def _env_split(text: str, value: Callable[[str], str | None]) -> list[str | None]:
    """The words `env -S` splits text into, as GNU and BSD env do: with quotes and backslash escapes, `\\_` parting
    words, and `#` at a word's start or `\\c` ending the text. `${NAME}` takes the variable's `value`; a word built
    from one the guard doesn't know is None."""
    words: list[str] = []
    unknown: set[int] = set()  # The words an unknown `${NAME}` builds.
    single = double = False
    new = True  # The next character starts a word.
    index = 0
    while index < len(text):
        char, after = text[index], text[index + 1:index + 2]
        index += 1
        part: str | None = char
        if char == "'" and not double or char == '"' and not single:
            single, double, part = single != (char == "'"), double != (char == '"'), ""
        elif char in " \t\n\v\f\r" and not (single or double):
            new = True
            continue
        elif char == "#" and new:
            break
        elif char == "\\" and not (single and after not in ("\\", "'")):
            index += 1
            if after in ("_", "c") and not double:
                if after == "c":
                    break
                new = True
                continue
            if after not in _ENV_ESCAPES and after != "_":
                raise GuardError(f"env -S text holds an escape env rejects: \\{after}")
            part = " " if after == "_" else _ENV_ESCAPES[after]
        elif char == "$" and not single:
            if not (found := re.match(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", text[index:])):
                raise GuardError("env -S text expands more than ${NAME}")
            index += found.end()
            part = value(found[1])
        if new:
            words.append("")
            new = False
        if part is None:
            unknown.add(len(words) - 1)
        else:
            words[-1] += part
    else:
        if single or double:
            raise GuardError("env -S text leaves a quote open")
    return [None if position in unknown else word for position, word in enumerate(words)]


class ShellWrappers(ShellExpansion):
    """What a command that runs another one runs: sudo, env, xargs, find -exec, or a shell given text."""

    SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "mksh", "ash", "fish"})
    BARE_SHELLS = frozenset({"sh", "dash", "ash"})  # Shells that may read no `$'…'` quote, as dash doesn't.

    WRAPPERS: ClassVar[dict[str, set[str]]] = {  # Each wrapper's options that take a value.
        "sudo": {"-a", "-c", "-u", "-g", "-C", "-D", "-h", "-p", "-r", "-R", "-t", "-T", "-U", "--auth-type",
                 "--login-class", "--user", "--group", "--chdir", "--chroot", "--host", "--prompt", "--role",
                 "--type", "--close-from", "--command-timeout", "--other-user"},
        "doas": {"-a", "-u", "-C"}, "command": set(), "builtin": set(), "exec": {"-a"}, "nohup": set(),
        "env": {"-a", "-u", "-C", "-L", "-P", "-S", "-U", "--argv0", "--unset", "--chdir", "--split-string",
                "--env0-from"},
        "time": {"-f", "-o", "--format", "--output"}, "nice": {"-n", "--adjustment"},
        "ionice": {"-c", "-n", "-p", "-P", "-u", "--class", "--classdata", "--pid", "--pgid", "--uid"},
        "stdbuf": {"-i", "-o", "-e", "--input", "--output", "--error"},
        "timeout": {"-s", "-k", "--signal", "--kill-after"}, "caffeinate": {"-t", "-w"}, "chronic": set(),
        "unbuffer": set(), "busybox": set(), "setsid": set(),
        "npx": {"-c", "-C", "-p", "-w", "--call", "--package", "--prefix", "--workspace"},
        "bunx": {"-p", "--cwd", "--package"}, "pnpx": {"-C", "--dir", "--package"},
        "flock": {"-w", "-E", "-c", "--timeout", "--wait", "--conflict-exit-code", "--command"},
        "watch": {"-n", "-q", "--interval", "--equexit"},
        "xargs": {"-a", "-d", "-E", "-I", "-J", "-L", "-n", "-P", "-R", "-S", "-s", "--arg-file", "--delimiter",
                  "--max-args", "--max-procs", "--max-chars", "--process-slot-var"},
    }

    OPERAND_WRAPPERS: ClassVar[dict[str, int]] = {"timeout": 1, "flock": 1}  # Operands before the wrapped command: a duration, a lock file.
    # Options a value only joins.
    OPTIONAL_VALUES: ClassVar[dict[str, set[str]]] = {"xargs": {"-i", "-e", "-l"}, "watch": {"-d"}}
    FOLDER_WRAPPERS = frozenset({"sudo", "env", "npx", "pnpx"})  # Wrappers an option of which may move the folder.
    OPEN_WRAPPERS = frozenset({"npx", "pnpx", "bunx"})  # They read npm, pnpm or bun settings, which may take values.

    def _wrapped(self, shell: Shell, name: str, state: State) -> list[Shell]:
        """The command after a wrapper's options, with the folder `sudo -D` or `env -C` sets and the variables
        env and sudo set; after sudo or `env -i`, any variable may differ from the shell's. The folder is unknown
        where it may be another: after `sudo -i`, an npm workspace or an option only the shell knows. Where an
        npx, pnpx or bunx option may take the next word as its value, both readings count, neither surely."""
        options, operands, cwd, index = self.WRAPPERS[name], self.OPERAND_WRAPPERS.get(name, 0), shell.cwd, 1
        optional = self.OPTIONAL_VALUES.get(name, set())
        placeholder, split, environment = None, None, set(shell.environment)
        escaped = login = False  # sudo -s and -i, and doas -s, hand it to a shell; -i in the user's home.
        joined = name == "watch"  # It runs its words joined into shell text, unless -x; so does pnpx -c.
        starts: list[int] = []  # Where the command starts in the readings that take an open option as a flag.
        if name in ("sudo", "doas"):
            environment.add("*")
        while index < len(shell.argv) and split is None:
            text = shell.text(index)
            if text is None:  # An option only the shell knows may move the folder or clear the environment.
                cwd = None if name in self.FOLDER_WRAPPERS else cwd
                if name == "env":
                    environment.add("*")
                break
            if text == "--":
                index += 1
                break
            if name == "env" and text == "-":  # A lone dash clears the environment, as -i does.
                environment.add("*")
                index += 1
                continue
            if text.startswith("-") and len(text) > 1:
                index += 1
                after = index
                pairs: list[tuple[str, str | None]] = []
                if text.startswith("--"):
                    option, equals, attached = text.partition("=")
                    pairs.append((option, attached if equals else shell.text(index) if option in options else None))
                    index += 1 if option in options and not equals else 0
                for position in range(1, len(text)) if not text.startswith("--") else ():
                    option, rest = f"-{text[position]}", text[position + 1:]
                    if option in options or option in optional:  # It takes the rest of the word, or the next.
                        pairs.append((option, rest if rest or option in optional else shell.text(index)))
                        index += 0 if rest or option in optional else 1
                        break
                    pairs.append((option, None))
                if (name in self.OPEN_WRAPPERS and index == after and all(value is None for _, value in pairs)
                        and (word := shell.text(index)) is not None and not word.startswith("-")):
                    starts.append(index)  # The option may be a flag, or take this word as its value.
                    index += 1
                for option, value in pairs:
                    if name in ("sudo", "env") and option in ("-D", "--chdir", "-C"):
                        cwd = self.resolve(value, shell.cwd, follow=True) if value else None
                    if name == "sudo" and option in ("-R", "--chroot") and (value is None or (root := self.resolve(
                            value, shell.cwd, follow=True)) is None or self.path.dirname(root) != root):
                        raise GuardError("sudo --chroot runs the command under another root, which the guard does not "
                                         "follow")
                    if option in {"sudo": ("-s", "--shell", "-i", "--login"), "doas": ("-s",)}.get(name, ()):
                        escaped, login = True, login or option in ("-i", "--login")
                    if option in {"npx": ("-C", "-w", "--prefix", "--workspace", "--workspaces", "--ws"),
                                  "pnpx": ("-C", "-w", "--dir", "--workspace-root"), "bunx": ("--cwd",)}.get(name, ()):
                        cwd = None  # npm, pnpm or bun may run it in that folder, or in a workspace's.
                    if name == "xargs" and option in ("-I", "-J", "-i", "--replace"):
                        placeholder = value or "{}"
                    if name == "env" and option in ("-S", "--split-string"):  # env reads on, options included.
                        given = self._given(shell, state, environment)
                        words = [None] if value is None else [None if word is None else [Value(word)]
                                                               for word in _env_split(value, given)]
                        shell, index = replace(shell, argv=[shell.argv[0], *words, *shell.argv[index:]]), 1
                    if name == "env" and option in ("-u", "--unset", "-i", "--ignore-environment", "--env0-from"):
                        environment.add(value if option in ("-u", "--unset") and value else "*")
                    if option in {"flock": ("-c", "--command"), "npx": ("-c", "--call")}.get(name, ()):
                        split = self._shell_call(value, windows=self.nt and name == "npx")
                    if option in {"watch": ("-x", "--exec"), "pnpx": ("-c", "--shell-mode")}.get(name, ()):
                        joined = name == "pnpx"
                    if name == "command" and option in ("-v", "-V"):
                        return []  # It names the command, never runs it.
                continue
            if name in ("env", "sudo") and re.fullmatch(r"[A-Za-z_]\w*=.*", text, re.DOTALL):
                environment.add(text.partition("=")[0])
                index += 1
                continue
            if operands:
                operands -= 1
                index += 1
                continue
            break
        commands, cwd = [], None if login else cwd
        readings = [shell.argv[start:] for start in starts] + [(split or []) + shell.argv[index:]]
        for argv in readings:
            if escaped:  # The shell expands `$` and joins lines, which sudo leaves unescaped.
                argv = [None if words is None or any("$" in value.text or "\n" in value.text for value in words)
                        else words for words in argv] or [[Value("sh")]]
            while name == "env" and argv and (word := argv[0]) and len(word) == 1 and re.fullmatch(
                    r"[A-Za-z_]\w*=.*", word[0].text, re.DOTALL):
                environment.add(word[0].text.partition("=")[0])
                argv = argv[1:]
            if name == "xargs":
                argv = argv or [[Value("echo")]]
                fed = [Value("{}", feed=shell.feed or Shell([], [], None, shell.dialect))]
                argv = [_placed(values, placeholder, fed) for values in argv] if placeholder else [*argv, fed]
            if joined and argv:
                texts = Shell(argv, [], None, shell.dialect).texts(0)
                argv = self._shell_call(None if texts is None else " ".join(texts), windows=self.nt and name == "pnpx")
            if argv:
                commands.append(Shell(argv, [], cwd, shell.dialect, shell.feed, shell.stdin,
                                      environment=frozenset(environment),
                                      prefixed=shell.prefixed | (environment - shell.environment),
                                      pwd=shell.pwd if cwd == shell.cwd else (cwd,) if cwd else (),
                                      sure=len(readings) == 1))
        return commands

    def _given(self, shell: Shell, state: State, environment: set[str]) -> Callable[[str], str | None]:
        """A variable's one value in the environment env gets, before the options it has read so far, which BSD
        env applies at once, unset or clear it; None when it may be another."""
        child, touched = self._child(shell, state, "posix"), environment - shell.environment

        def value(name: str) -> str | None:
            found = None if "*" in touched or name in touched else self._variable(name, child, "posix")
            return found[0] if found and len(found) == 1 else None
        return value

    @staticmethod
    def _shell_call(text: str | None, *, windows: bool = False) -> list[list[Value] | None]:
        """The words that run shell text: sh's, or on Windows cmd's, which npm and pnpm use there."""
        script = None if text is None else [Value(text)]
        return [[Value("cmd")], [Value("/d")], [Value("/s")], [Value("/c")], script] if windows else [
            [Value("sh")], [Value("-c")], script]

    def _find_commands(self, shell: Shell) -> list[Shell]:
        """The commands `find -exec`, `-execdir`, `-ok` and `-okdir` run, with `{}` standing for what it finds.
        `-execdir` and `-okdir` run theirs in the folder of each file found, which stays unknown."""
        commands, index = [], 1
        while index < len(shell.argv):
            if (action := shell.text(index)) in ("-exec", "-execdir", "-ok", "-okdir"):
                end = index + 1
                while end < len(shell.argv) and shell.text(end) not in (";", "+"):
                    end += 1
                argv = [_placed(shell.argv[position], "{}", [Value("{}", feed=shell)])
                        for position in range(index + 1, end)]
                near = action in ("-execdir", "-okdir")
                if argv:
                    commands.append(Shell(argv, [], None if near else shell.cwd, shell.dialect, shell, shell.stdin,
                                          pwd=() if near else shell.pwd))
                index = end
            index += 1
        return commands

    def folder(self, shell: Shell) -> str | None:
        """The folder a command runs in, also where only its relative paths are unknown, as past a link on Windows."""
        return shell.cwd or (self.resolve(shell.pwd[0], None, follow=True) if shell.pwd else None)

    def _child(self, shell: Shell, state: State, dialect: str) -> State:
        """A new shell's state: the folder `shell` runs in and the variables the caller exports, with the values
        it gave them, the functions `export -f` passes, which only bash surely reads, and the parameters that
        stand for the files a lister finds. A value a prefix or wrapper sets stays unknown; after `env -i`, sudo or
        code the guard did not read, so does any variable the command sets no value to, and when bash first runs
        the file BASH_ENV names, everything. It names its folder as its caller did, by the PWD it inherits when
        that names the folder, or by the folder's path."""
        folder = self.folder(shell)
        inherited = None if "PWD" in shell.prefixed else (
            self._variable("PWD", state, "posix") if shell.dialect == "posix" else self._exported("PWD", state))
        child = State(folder, exported=set(shell.environment),
                      pwd=() if inherited is None else self._names(folder, [*shell.pwd, *inherited]),
                      ansi_c=shell.program not in self.BARE_SHELLS)
        for name in shell.environment - {"*"}:
            if name.startswith("function "):
                if dialect == "posix" and (bodies := state.functions.get(f"posix {name[9:]}")):
                    child.functions[f"posix {name[9:]}"] = bodies if shell.program == "bash" else (*bodies, [])
                continue
            value = None if name in shell.prefixed else self._exported(name, state)
            child.variables[name if dialect == "posix" else "env:" + name.lower()] = value
        child.opaque = "*" in shell.environment
        if shell.program in self.SHELLS:
            child.variables.update(self._positional(shell))
        found = child.variables.get("BASH_ENV", [self.env.get("BASH_ENV") or ""])
        if shell.program == "bash" and (child.opaque or found is None or any(found)):
            child.obscure()
        return child

    def _positional(self, shell: Shell) -> dict[str, list[str]]:
        """The parameters `sh -c SCRIPT NAME ARG…` sets to each file a lister finds: `$0` for NAME, `$1` on for
        the arguments, one for each that find -exec or xargs fills with them, and when that one comes last, since
        `+` and xargs hand on several, every later one and `$@` and `$*` once they hold only such files."""
        found = _shell_operands(shell)
        if found is None or "c" not in found[1]:
            return {}
        arguments = shell.argv[found[0] + 1:]  # $0 and on, after the script.
        bound: dict[str, list[str]] = {}
        for number, values in enumerate(arguments[:10]):
            feed = values[0].feed if values and len(values) == 1 else None
            if feed is not None and self.lister(feed):
                last = number == len(arguments) - 1
                names = [*map(str, range(number, 10 if last else number + 1)), *(("@", "*") if last and number < 2
                                                                                   else ())]
                bound.update(dict.fromkeys(names, [self._sentinel(feed)]))
        return bound

    def _interpreted(self, shell: Shell) -> tuple[str, list[str]]:
        """The dialect and text of the shell text a shell runs, once for each way shells may print it; none when
        there is none to read."""
        name = shell.program
        if name in self.SHELLS:
            return "posix", self._shell_scripts(shell)
        dialect, text = ("pwsh", self._pwsh_script(shell)) if name in ("pwsh", "powershell") else (
            ("cmd", self._cmd_script(shell)) if name == "cmd" else ("posix", None))
        return dialect, [] if text is None else [text]

    @staticmethod
    def _shell_scripts(shell: Shell) -> list[str]:
        """The text `sh -c` runs, its first operand whatever options come between, or the script a shell reads
        from stdin, given no operand or `-s`: a here-document, or `cat` of one or `echo` or `printf` of known
        words piped into it, once for each way shells print those. None when there is none to read."""
        if (found := _shell_operands(shell)) is None:
            return []
        (index, flags), feed = found, shell.feed
        if "c" in flags:
            text = shell.text(index)
        elif index < len(shell.argv) and "s" not in flags:
            return []  # A script file stays unread.
        elif shell.stdin:
            text = shell.stdin[0].text if len(shell.stdin) == 1 else None
        elif feed is None or (words := feed.texts()) is None:
            return []
        elif feed.program in ("echo", "printf"):
            from .shell_printf import echo_output, printf_output

            return echo_output(words) if feed.program == "echo" else [printf_output(words)]
        elif feed.program == "cat" and not words and feed.stdin and len(feed.stdin) == 1:
            text = feed.stdin[0].text
        else:
            return []
        return [] if text is None else [text]

    @staticmethod
    def _pwsh_script(shell: Shell) -> str | None:
        texts, index = shell.texts(), 1
        if texts is None:
            return None
        if shell.program in ("invoke-expression", "iex"):
            return " ".join(text for text in texts if text.lower() != "-command")
        while index <= len(texts):
            lowered = texts[index - 1].lower()
            rest = texts[index:]
            if re.fullmatch(r"[-/](c|co|com|comm|comma|comman|command)", lowered):
                script = " ".join(rest)
                if script == "-" and shell.stdin and len(shell.stdin) == 1:
                    return shell.stdin[0].text
                return script
            if re.fullmatch(r"[-/](e|ec|en|enc|enco|encod|encode|encoded|encodedc\w*)", lowered):
                try:
                    return base64.b64decode(rest[0]).decode("utf-16-le") if rest else None
                except (ValueError, UnicodeDecodeError) as exc:
                    raise GuardError(f"an encoded PowerShell command does not decode: {exc}") from exc
            if re.fullmatch(r"[-/](f|fi|fil|file)", lowered):
                return None  # A script file stays unread.
            if lowered.startswith(("-", "/")):
                index += 2 if re.fullmatch(r"[-/](ex\w*|ep|w\w*|wd|configurationname|version|v|inputformat|"
                                           r"outputformat|of|if|settingsfile|custompipename)", lowered) else 1
                continue
            return " ".join(texts[index - 1:])
        return None

    @staticmethod
    def _cmd_script(shell: Shell) -> str | None:
        texts = shell.texts()
        if texts is None:
            return None
        if shell.dialect == "posix":  # Git Bash hands `//c` on as `/c`, since it takes `/c` for a drive.
            texts = [text[1:] if re.fullmatch(r"//[^/]+", text) else text for text in texts]
        for index, text in enumerate(texts):
            if text.lower() in ("/c", "/k", "/r"):
                rest = texts[index + 1:]
                # cmd strips the quotes around a lone argument; other quoted parts stay one word each.
                return rest[0] if len(rest) == 1 else " ".join(f'"{part}"' if " " in part else part for part in rest)
        return None


def _shell_operands(shell: Shell) -> tuple[int, str] | None:
    """Where a shell's operands start, after its options, which `--` or a lone `-` ends, and the letters of the
    options it sets: `c` makes the first operand the script it runs, and `s` reads it from stdin before operands.
    None when an option is a value only the shell knows."""
    index, flags = 1, ""
    while index < len(shell.argv):
        text = shell.text(index)
        if text is None:
            return None
        if text in ("--", "-"):
            return index + 1, flags
        if not text.startswith(("-", "+")) or text == "+":
            break
        letters = "" if text.startswith("--") else text[1:]
        flags += letters if text.startswith("-") else ""
        index += 2 if text in ("--rcfile", "--init-file") else 1 + sum(letter in "oO" for letter in letters)
    return index, flags


def _placed(values: list[Value] | None, placeholder: str, fed: list[Value]) -> list[Value] | None:
    """An argument once `find -exec` or `xargs -I` puts each input in for the placeholder: the input, when the
    placeholder starts it and no `..` leaves it, or else a value only running it knows. The text behind it stays, as in
    `{}/build`."""
    texts = [value.text for value in values] if values else []
    if not any(placeholder in text for text in texts):
        return values
    if all(text.startswith(placeholder) and ".." not in re.split(r"[\\/]", text) for text in texts):
        return [replace(value, text=value.text + text.removeprefix(placeholder)) for text in texts for value in fed]
    return None
