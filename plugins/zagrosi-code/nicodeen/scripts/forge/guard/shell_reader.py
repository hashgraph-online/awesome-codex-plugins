"""Every simple command a tool call runs, nested ones included, with the values its words can take: `ShellReader`.

The reader is a chain of classes, one per file, each using only what the ones below it offer: `shell_paths`, `shell_targets`,
`shell_expansion`, `shell_wrappers`, `shell_effects` and this one, which walks the script. Reading is best effort:
interpreters, scripts and output only running a command would produce stay unknown."""

from __future__ import annotations

import os
import re
from collections.abc import Generator, Iterable, Iterator
from functools import cached_property
from itertools import dropwhile

from .shell_effects import ShellEffects
from .shell_parse import parse
from .shell_scopes import Scope, Scopes, list_end, script_slice, stands_alone, unsure
from .shell_state import Shell, State
from .shell_words import NAME, NESTING_LIMIT, Command, Group, GuardError, Pipeline, Word, read_assignment

LOOP_PASSES = 4  # Passes of a loop body past the first before the guard stops following its state.


def _value(command: Command) -> bool:
    """Whether a PowerShell command is a script block or hash table alone, a value it prints without running."""
    return (command.dialect == "pwsh" and not command.called and not command.redirects and len(command.words) == 1
            and [kind for kind, _ in command.words[0].parts] == ["block"])


def _pwsh_function(command: Command) -> tuple[str, list] | None:
    """The name and body a PowerShell `function NAME { … }` or `filter NAME { … }` declares."""
    if command.dialect != "pwsh" or len(command.words) < 3:
        return None
    keyword, name, body = command.words[0].plain(), command.words[1].plain(), command.words[-1].parts
    if (keyword or "").lower() not in ("function", "filter") or not name or len(body) != 1 or body[0][0] != "block":
        return None
    return name.rpartition(":")[2].lower(), body[0][1]  # A scope such as `global:` is not part of the name.


def _piped_read(pipeline: list) -> str | None:
    """The variable `… | while read NAME` sets to each line the command before it prints: NAME, or REPLY without
    one. None for any other pipeline, or a read that splits the line or reads elsewhere."""
    if not isinstance(pipeline, Pipeline) or len(pipeline) < 2 or pipeline.keywords[-1:] != ("while",):
        return None
    command = pipeline[-1]
    if not isinstance(command, Command) or command.redirects or command.stdin:
        return None
    texts = [word.plain() for word in dropwhile(read_assignment, command.words)]
    if texts[:1] != ["read"] or None in texts:
        return None
    names, index = [], 1
    while index < len(texts):
        text = texts[index] or ""
        if re.fullmatch(r"-[rse]*d", text):  # -d takes the delimiter that ends a line.
            index += 1
        elif not re.fullmatch(r"-[rse]+", text):
            if text.startswith("-"):
                return None  # Such as -u, which reads another file, or -a and -n, which split the line.
            names.append(text)
        index += 1
    return None if len(names) > 1 or not all(map(NAME.fullmatch, names)) else names[0] if names else "REPLY"


class ShellReader(ShellEffects):
    """One host event's shell command or path, read with paths in the host's flavor and the environment as it
    is now: every simple command it runs, nested ones included, with the values its words can take."""

    @cached_property
    def commands(self) -> list[Shell]:
        """Every simple command the shell call runs, read in each dialect the host may use, each marked with the
        reading it belongs to."""
        command = self.data.get("command")
        if isinstance(command, list) and command and all(isinstance(word, str) for word in command):
            argv = [Word([("lit", word)]) for word in command]
            readings: Iterable[tuple[str, list]] = [("posix", [[Command(argv, [], "posix")]])]
        elif isinstance(command, str):
            readings = ((dialect, parse(command, dialect, 0, spans=True)) for dialect in self.dialects)
        else:
            raise GuardError("tool_input.command is not a string or a list of strings")
        found = []
        for dialect, script in readings:
            for shell in self.walk(script, State(self.cwd, pwd=self.pwd)):
                shell.reading = dialect
                found.append(shell)
        return found

    @property
    def dialects(self) -> tuple[str, ...]:
        """The shells a command string may run in: Claude Code's Bash tool runs Git Bash on Windows; another host's
        may run PowerShell."""
        return (("pwsh",) if self.tool == "PowerShell" else ("posix", "pwsh") if self.nt and self.host != "claude"
                else ("posix",))

    @property
    def command_text(self) -> str:
        command = self.data.get("command")
        return " ".join(command) if isinstance(command, list) else str(command)

    def walk(self, script: list, state: State, depth: int = 0) -> Iterator[Shell]:
        """Every simple command in order, nested ones included, with the folder and variables it sees; `state` ends
        as the script leaves it. What a command that may not run or may fail changes, after `&&` or `||`, in a
        compound command's body or in text no parser read, leaves only what both outcomes agree on; a list run in
        the background, or by `coproc`, changes nothing. Each command learns the pipelines `&&` makes it wait for:
        those joined to it by `&&` alone, with no keyword between, back to the start of its list or the pipeline
        after a `||`, each of one command whose status shows it ran and succeeded."""
        if depth > NESTING_LIMIT:
            raise GuardError(f"commands nest deeper than {NESTING_LIMIT} levels")
        scopes, current, before = Scopes(), state, None  # `before`: the operator before this pipeline.
        start = succeeded = current  # The state its list started from, and where the list stands so far.
        failed: State | None = current  # None while nothing in the list can fail.
        chain: frozenset[object] = frozenset()  # The steps the next pipeline needs, if `&&` joins it to this one.
        for index, pipeline in enumerate(script):
            operator, keywords, certain = ((pipeline.operator, pipeline.keywords, pipeline.certain)
                                           if isinstance(pipeline, Pipeline) else (None, (), True))
            member = before in ("&&", "||")  # It runs only once the pipeline before it succeeds, or fails.
            if member:
                current = (succeeded if before == "&&" else failed or succeeded).copy()
            for position, keyword in enumerate(keywords):
                current, closed = scopes.enter(keyword, current, (index, position))
                if closed is not None and closed.kind == "loop":
                    current = yield from self._repeat(script, closed, current, depth)
                    for name in filter(None, map(_piped_read, script_slice(script, closed.start, closed.body))):
                        current.variables[name] = None  # A pipeline's loop ran in a subshell, or read failed.
                elif closed is not None:
                    current.functions[f"posix {closed.name}"] = (script_slice(script, closed.start, closed.stop),)
            if (function := scopes.unopened()) is not None:  # `name() ( … )`: a subshell is its body.
                scopes.pop()
                if not pipeline or not isinstance(pipeline[0], Group):
                    raise GuardError("it declares a function whose body is not { … } or ( … )")
                current.functions[f"posix {function.name}"] = ([Pipeline(pipeline[:1])],)
            if not member:
                start = current.copy()
            prior = current.copy()
            coprocess = isinstance(pipeline, Pipeline) and pipeline.coprocess  # It runs in a subshell of its own.
            sure = (not member and certain and not coprocess and function is None
                    and all(scope.kind == "{" for scope in scopes) and list_end(script, index) != "&")
            needs = chain if before == "&&" and not keywords and certain else frozenset()
            step = object() if stands_alone(pipeline, before) else None
            chain = needs | {step} if step else needs
            for shell in self._pipeline(pipeline, current.copy() if coprocess else current, depth, step):
                shell.sure &= sure
                shell.needs |= needs
                yield shell
            if not certain:
                current = start.join(current)
            if isinstance(pipeline, Pipeline) and pipeline.negated:  # `!` swaps its outcomes, so take both.
                current = prior.join(current)
            # A cd `&&` follows is taken to succeed, but one into a missing folder may fail and stay put.
            missing = (operator == "&&" and current.cwd not in (None, prior.cwd) and not self.remote(current.cwd)
                       and not os.path.isdir(current.cwd))
            fails = None if step and self._succeeds(pipeline[0], current) else prior.join(current) if missing else current
            if before == "&&":
                succeeded, failed = current, failed.join(fails) if failed and fails else failed or fails
            elif before == "||":
                succeeded, failed = succeeded.join(current), fails
            else:
                succeeded, failed = current, fails
            if operator not in ("&&", "||"):  # The list ends.
                current = (start if operator == "&" else succeeded if failed in (None, succeeded)
                           else succeeded.join(failed))
            before = operator
        state.adopt(current)

    def _succeeds(self, command: Command, state: State) -> bool:
        """Whether a POSIX command that left `state` can't have failed: it entered a folder that is there, or only set
        variables, to values that run nothing."""
        if command.dialect != "posix" or command.redirects or not command.words:
            return False
        if command.words[0].plain() == "cd" and "posix cd" not in state.functions:
            return state.cwd is not None and self._enterable(state.cwd)
        return all(read_assignment(word) and all(kind in ("lit", "raw", "var", "uvar") for kind, _ in word.parts)
                   for word in command.words)

    def _repeat(self, script: list, loop: Scope, stopped: State, depth: int) -> Generator[Shell, None, State]:
        """A loop's condition and body may run again from where its body ended: walk them again from each state an
        earlier pass could leave, until a pass adds none, and return the states the loop may stop in."""
        restart, end = loop.restart, loop.end
        if restart is None or end is None:
            return stopped
        condition, body = script_slice(script, loop.start, loop.body), script_slice(script, loop.body, loop.stop)
        for _ in range(LOOP_PASSES):
            widened = restart.join(end)
            if widened == restart:
                return stopped
            restart, tested = widened, widened.copy()
            yield from unsure(self.walk(condition, tested, depth + 1))
            end = tested.copy()
            yield from unsure(self.walk(body, end, depth + 1))
            stopped = stopped.join(tested, end)
        raise GuardError(f"a loop changes its folder or variables on more than {LOOP_PASSES + 1} passes")

    def _call(self, shell: Shell, state: State, depth: int) -> Iterator[Shell]:
        """A command that names a function runs its body in this shell, leaving `state` where a body it may run
        ends; one whose name only the shell knows may run any function, or none."""
        prefix, values = f"{shell.dialect} ", shell.argv[0] if shell.argv else None
        if values is None:
            names = [name for name in state.functions if name.startswith(prefix)]
            bodies = [body for name in names for body in state.functions[name]] + [[]] if names else []
        else:
            names = [prefix + (value.text.lower() if shell.dialect == "pwsh" else value.text) for value in values]
            bodies = ([body for name in names for body in state.functions.get(name, ([],))]
                      if any(name in state.functions for name in names) else [])
        ends = []
        for body in bodies:
            ran = state.copy()
            ran.locals = {}
            shells = self.walk(body, ran, depth + 1)
            yield from shells if len(bodies) == 1 else unsure(shells)
            for name, before in ran.locals.items():  # The variable that the function's own hid is seen again.
                now = ran.variables.pop(name, None)
                if before[1:] and now != before[0]:  # On the ways that declare none, the function may have set it.
                    before = (None,)
                ran.variables |= {name: value for value in before[:1]}
            ran.locals = state.locals
            ends.append(ran)
        if ends:
            state.adopt(ends[0].join(*ends[1:]))

    def _pipeline(self, pipeline: list, state: State, depth: int, step: object | None = None) -> Iterator[Shell]:
        """The commands of one pipeline, changing `state`, its one command marked with `step`. In a longer pipeline
        each command runs in a subshell, but zsh runs the last in the shell itself, so what that one changes may
        last."""
        feed, member = None, state
        chained = isinstance(pipeline, Pipeline) and pipeline.chained
        for position, item in enumerate(pipeline):
            member = state if len(pipeline) == 1 else state.copy()
            if isinstance(item, Group):
                yield from self.walk(item.body, member.copy(), depth + 1)
                feed = None
                continue
            each = self._each_item(item, feed, member)
            for nested in item.scripts():
                inner = member.copy()
                inner.variables.update(each)
                yield from unsure(self.walk(nested, inner, depth + 1))
                if item.dialect == "pwsh":  # Its blocks and subexpressions run in this scope, when they run at all.
                    member.adopt(member.join(inner))
            if (function := _pwsh_function(item)) is not None:
                member.functions[f"pwsh {function[0]}"] = (function[1],)
            # A lone `$_` or `(Get-ChildItem …)` hands its items down the pipe; read it before the command runs.
            lone = item.dialect == "pwsh" and len(item.words) == 1
            handed = self._handed(item.words[0], member, "pwsh") if lone else None
            if (shell := self.expand(item, member, feed)) is None:
                continue
            shell.step = step
            yield shell
            yield from self.unwrap(shell, depth + 1, member)
            if not _value(item):
                self.effects(shell, member, chained and position == len(pipeline) - 1)
            if member.functions:
                yield from self._call(shell, member, depth)
            if member.opaque:  # Any command may be a function code the guard did not read defined.
                member.obscure()
            feed = handed[0].feed if handed else shell
        if member is not state:
            state.adopt(state.join(member))
        if (name := _piped_read(pipeline)) and feed is not None and feed.feed is not None and self.lister(feed.feed):
            state.variables[name] = [self._sentinel(feed.feed)]  # Each line the lister prints, in the loop's body.

    def unwrap(self, shell: Shell, depth: int, state: State) -> Iterator[Shell]:
        """The commands a wrapper, shell or interpreter of shell text runs, which rules judge like any other.
        `state` is the calling shell's: eval and Invoke-Expression run in it, and a new shell gets the variables it
        exports. Shell text arrives walked, its nested commands included."""
        name = shell.program
        walked = name not in self.WRAPPERS and name != "find"
        if name in self.WRAPPERS:
            inner = self._wrapped(shell, name, state)
        elif name == "find":
            inner = self._find_commands(shell)
        elif name in ("eval", "invoke-expression", "iex"):
            inner = self._evaluated(shell, depth, state)
        else:
            dialect, texts = self._interpreted(shell)
            inner = self._script(shell, texts, dialect, depth, state)
        if inner:
            if depth > NESTING_LIMIT:  # Shell text checks its depth as it parses; wrappers count here.
                raise GuardError(f"commands nest deeper than {NESTING_LIMIT} levels")
            shell.wrapper = True
        for command in inner:
            command.sure &= shell.sure and name not in ("find", "xargs")  # They may run it on nothing.
            command.by = command.by or shell
            yield command
            if not walked and (command.cwd is not None or command.argv):
                yield from self.unwrap(command, depth + 1, state)

    def _evaluated(self, shell: Shell, depth: int, state: State) -> list[Shell]:
        """What eval or Invoke-Expression runs in the calling shell, changing `state`. Prefix assignments last
        while it runs, exported, with values the guard leaves unknown; text it cannot read may change anything."""
        texts = shell.texts()
        posix = shell.program == "eval"
        text = (None if texts is None else " ".join(texts)) if posix else self._pwsh_script(shell)
        if text is None:
            state.obscure()
            return []
        for name in shell.prefixed:
            state.variables[name] = None
        state.exported = state.exported | shell.prefixed
        return list(self.walk(parse(text, "posix" if posix else "pwsh", depth, ansi_c=state.ansi_c), state, depth))

    def _script(self, shell: Shell, texts: list[str], dialect: str, depth: int, state: State) -> list[Shell]:
        """The commands of shell text a new shell runs, from the state `_child` gives it; of each text when shells
        may print what it reads in more than one way, none of them sure to run."""
        commands: list[Shell] = []
        for text in texts:
            child = self._child(shell, state, dialect)
            commands += self.walk(parse(text, dialect, depth, ansi_c=child.ansi_c), child, depth)
        for command in commands if len(texts) > 1 else []:
            command.sure = False
        return commands
