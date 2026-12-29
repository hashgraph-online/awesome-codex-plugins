"""What one file sets, reads and installs, where another one may give it a value or take one from it."""

from __future__ import annotations

import bisect
import functools
import itertools
import json
import posixpath
import re
from collections import defaultdict
from collections.abc import Iterator

from . import beside_manifests as _beside
from . import command_lines as _lines
from . import named_registries as _registries

JOINED = _lines.JOINED
IMAGE = re.compile(r"(?i)(?:docker|container)file(?:[-.][^/]*)?$")
MADE = re.compile(r"(?i)(?:makefile|justfile|\.mk)$")
ARGUMENTS = ("args", "build_args", "build_arg", "buildArgs")  # What the arguments of an image are called where somebody has it built.
TABLE = re.compile(r"(?m)^[ \t]*\[(?:[\w-]+\.)*args\]([^\[]*)")  # The same as a table in TOML.
ARGUMENT = re.compile(rf"""(?:--build-arg[= \t{JOINED}]+["']?|\bargs\.)(\w+)""")  # One on a command line.
MORE = re.compile(rf"""(?<=\s)\*[\w-]+|--build-arg(?![= \t{JOINED}]+["']?\w)""")  # What stands in YAML for a part from another place, and arguments that a file or a program names.
# A name that a file leaves to others, although it has a value for it: an argument of an image, `?=` of make, or a test whether it is set.
LEFT = re.compile(r"""\bARG[ \t]+(\w+)|(?<![\w.$-])(\w+)[ \t]*\?=|-[zn][ \t]+["']?\$\{?(\w+)|\b(?:ifn?def|defined)[ \t]+(\w+)""")
# A line that gives a variable a value and does nothing else, and one that begins a branch, a loop, a function or a list.
PLAIN = re.compile(r"""(?:(?:export|readonly|set|setenv|ENV)[ \t]+)?["']?\$?(?:env:)?([\w.-]+)["']?(?:=(?:"[^"]*"|'[^']*'|[^\s"';&|]*)|[ \t]*(?::=|:[ \t]|[ \t]=[ \t]).*)[ \t]*;?""")
OPENS = re.compile(r"[ \t]*(?:if|ifn?eq|ifn?def|for|while|until|case|function|define)\b|.*[({][ \t]*$")
NEXT = re.compile(rf"""(?<![ \t{JOINED},{{])[ \t{JOINED},{{]+(?:--?[\w-]+[= \t]+)?["']?[A-Za-z_][\w.-]*["']?[ \t]*(?:=(?!=)|:[ \t])""")  # Where the next name is set on a line.
_FLAT = r"[^()\n]*"
_DEEP = rf"{_FLAT}(?:\({_FLAT}(?:\({_FLAT}(?:\({_FLAT}\){_FLAT})*\){_FLAT})*\){_FLAT})*"  # With up to three pairs of brackets inside each other, as in `print(json.load(open("a.json")))`.
READS = re.compile(rf"(?:(?<!\$)\$+|<)\(({_DEEP})|`([^`\n]*)`|(?<!<)<[ \t]*([^\s<>(;|&]+)")  # What a command in the words of another one reads.
KEEPS = re.compile(r"(?i)\bget-content\b|\bfor[ \t]+/f\b|^\s*(?:function\s+)?[\w-]+\s*\(\)")  # Where all is about the value: in PowerShell, in a batch file and in a function.
WRITES = re.compile(r"GITHUB_(?:ENV|OUTPUT)|BASH_ENV|set-(?:env|output)|setvariable|exportVariable|setOutput")  # By this, a workflow goes on with a value.
ASIDE = ("cache_dependency_path", "changes", "exclude", "exists", "files", "filters", "key", "paths", "paths_ignore", "restore_keys", "sparse_checkout")  # Below these, a workflow only lists paths.
# In YAML, keys below which others are variables, or with an anchor, by which the block can stand in such a place. A variable has no keys below it, but for those that say its value and more about it.
SHARED = re.compile(r"""(?i)[\s"'-]*(?:[\w.-]*(?:env|var|arg|param|subst)[\w.-]*["']?:(?=\s|$)|[\w.-]+["']?:\s+&)""")
KEY, KEYS = re.compile(r"""(?<![\w$:.-])([\w.-]+)["']?(?::(?=\s|$)|\s+=)"""), re.compile(r"""(?i)[\s"']*(?!value|default|description|type|options|expand)[^\s-][^:]*:(?:\s|$)""")
TEMPLATE = re.compile(r"\.(?:jinja2?|j2|tpl|tmpl)$")
TAKES = re.compile(r"""(?:(?:^|[;&|({"'`\x1f]|\b(?:then|do|else|if|RUN)[ \t]|[\w"]:[ \t]|-[ \t])[ \t]*\.|(?:^|[\s;&|({"'`-])(?:source|call|import|s?include))[ \t]+[^;|&\n\x1f]*$""")
DATA = re.compile(r"(?i)\.(?:ya?ml|json5?|toml|cfg|ini|xml|csv|tf|hcl)$")  # Files whose keys are no variables, but where one shares them.
SHARES = re.compile(r"""\b(?:include|local|template|extends|env[_-]?file)["']?:[ \t]*["']?/?$""")  # Where a file with values shares them.
TRIPLE = re.compile(r"""(?m)(^[ \t]*[rRuU]?)?(\"{3}|'{3})(?s:.*?)\2""")  # A text in a Python program that goes over several lines.
BEGINS = re.compile(r"^\s*(?:(?:async\s+)?def\b|class\b|\)).*:$|#|<<")  # The last line before the text for people of a function, a class or a script.
COPIES = re.compile(r"[ \t]*(?:COPY|ADD)\b")  # A line of an image that only names a file.
PARTS = re.compile(r";|&&|\|\|")
HANDS = re.compile(rf"\bxargs\b|\|[ \t{JOINED}]*$")  # What stands before a command that gets its words from there.
MAKING = re.compile(r"\b(?:g?make|MAKE|just|task)\b([^\n;&|]*)")  # What make is told, whose variables count for more than those in its file.
SEVERAL = re.compile(r"""\w<<["']?(\w+)""")  # Where a value for GitHub begins that goes on up to this word.
LOOP = re.compile(r"\b(?:read|mapfile|readarray)\b[^\n;]{0,300}")  # Where variables get what stands in a file, line by line.
BARE = re.compile(r"(?m)(=[ \t]*)([A-Za-z_]\w*)(?=[ \t]*$)")  # The name of a variable as a bake file writes it.
NEAR, BODY = 1000, 4000  # How many signs around a command may belong to it, and how many lie between the two ends of a loop, or on a line that is taken apart.


def _untold(match: re.Match[str]) -> str:
    """Such a text, but only its lines where it tells people what a file, a script in it, a class or a function is for: there it stands alone, first of all or behind a comment."""
    before = match.string[max(0, match.start() - NEAR):match.start()].rstrip().rpartition("\n")[2]
    return "\n" * match[0].count("\n") if match[1] is not None and (not before or BEGINS.search(before)) else match[0]


class File:
    """What a file sets, runs and installs."""

    def __init__(self, name: str, text: str) -> None:
        self.name, self.scripts = name, list[str]()
        if posixpath.basename(name) == "package.json":
            try:
                scripts = json.loads(text)["scripts"]
                self.scripts, text = [f" ({script})" for script in scripts], "\n".join(" ".join(str(line).split()) for line in scripts.values())
            except (ValueError, LookupError, TypeError, AttributeError, RecursionError):
                text = ""
        elif name.endswith(".hcl"):
            text = BARE.sub(r"\1${\2}", text)
        text = TRIPLE.sub(_untold, text).replace("%~dp0", "")  # The folder of a batch file, as others say `./`.
        self.commands = _beside.Commands(text, name.endswith((".yml", ".yaml")))
        self.text = self.commands.text
        self.value, self.rows, self.uses, self.read, self.sources, self.own = map(functools.cache, (self._value, self._rows, self._uses, self._read, self._sources, self._own))

    @property
    def variables(self) -> _beside.Variables:
        return self.commands.variables

    @functools.cached_property
    def words(self) -> dict[str, int]:
        """The words of this file, each with the first of its lines in which it stands."""
        found = {}
        for at, line in enumerate(self.variables.lines):
            for word in re.findall(r"\w+", line):
                found.setdefault(word, at)
        return found

    def place(self, line: int) -> str:
        return f"{self.name}{self.scripts[line - 1] if self.scripts else f':{line}'}"

    @functools.cached_property
    def ends(self) -> list[int]:
        """Where the lines of the file end."""
        return [match.start() for match in re.finditer(rf"[\n{JOINED}]", self.text)]

    def line(self, at: int) -> int:
        """The number of the line in which a sign of the text stands."""
        return 1 + bisect.bisect_left(self.ends, at)

    def begin(self, at: int) -> int:
        """Where the line begins in which a sign of the text stands."""
        return 1 + self.text.rfind("\n", 0, at)

    def at(self, start: int) -> int:
        """The place of that line among those with something in them."""
        return bisect.bisect_left(self.variables.numbers, self.line(self.begin(start)))

    @functools.cached_property
    def stops(self) -> list[int]:
        """Where the commands of the file end."""
        return [*(match.start() for match in re.finditer(r"[\n;|&)]", self.text)), len(self.text)]

    def stop(self, at: int) -> int:
        """Where the command ends in which a sign of the text stands."""
        return self.stops[bisect.bisect_left(self.stops, at)]

    def _value(self, at: int) -> list[tuple[int, str]]:
        """The line that sets a variable and those that its value goes on in, each with its number."""
        lines, numbers = self.variables.lines, self.variables.numbers
        if several := SEVERAL.search(lines[at]):
            below = itertools.takewhile(lambda index: several[1] not in lines[index], range(at + 1, min(len(lines), at + _beside.LONGEST)))
            return [(numbers[index], lines[index]) for index in (at, *below)]
        return [(numbers[index], line) for index, line in self.variables.value(at)]

    def said(self, at: int) -> str:
        return " ".join(line for _, line in self.value(at))

    def _rows(self, name: str) -> list[tuple[int, str]]:
        """What this file sets a variable to, line by line, each with its number."""
        return [row for at in self.variables.setting.get(name, ()) for row in self.row(name, at)]

    def row(self, name: str, at: int) -> Iterator[tuple[int, str]]:
        """The same for one of its places, without the name and without what the line sets behind it, unless that is very long. `ARG TOOLS` gives no value."""
        (number, line), *below = self.value(at)
        if len(line) > BODY:
            yield from self.value(at)
            return
        word = r"(?<![\w.-])" + re.escape(name).replace("_", r"[\W_]") + r"(?![\w-])"
        places = [match.end() for match in re.finditer(word + r"""["']?[ \t]*(?:[:?+]?=(?!=)|:|in[ \t])""", line)] or [match.end() for match in [re.search(word, line)] if match] or [0]
        rows = [(number + line.count(JOINED, 0, place), line[place:match.start() if (match := NEXT.search(line, place)) and place else len(line)]) for place in places]
        yield from ((number, said) for number, row in (*rows, *below) if (said := " ".join(row.split()).strip(" \"'`,;\\{}[]()")))

    def last(self, name: str) -> set[str]:
        """What the last line that sets a variable gives it; nothing in a file with data, where each of them can count."""
        places = [] if DATA.search(self.name) else self.variables.setting.get(name, [])
        return {text for at in places[-1:] for _, text in self.row(name, at)}

    def _uses(self, name: str) -> set[str]:
        """The variables by which this file sets one."""
        return set(self.variables.used("\n".join(map(self.said, self.variables.setting.get(name, ()))))) - {name}

    def below(self, *keys: str) -> set[int]:
        """The numbers of the lines that belong to some keys."""
        return {number for key in keys for at in self.variables.setting.get(key, ()) for number, _ in self.value(at)}

    @functools.cached_property
    def aside(self) -> set[int]:
        """The numbers of the lines that only list paths."""
        return self.below(*ASIDE) if self.commands.yaml else set()

    @functools.cached_property
    def handed(self) -> set[str]:
        """The names with whose values a workflow goes on that runs this file: the outputs of an action, and what it writes for the steps behind it."""
        found, outputs = set[str](), self.below("outputs")
        for at, line in enumerate(self.variables.lines):
            if self.variables.numbers[at] in outputs:
                found |= self.keys.get(at, set())
            if WRITES.search(line):  # Code opens that file first and writes later, and a script can write several lines at once.
                found |= not _registries.PROGRAM.search(self.name) and self.keys.get(at) or self.variables.setting.keys()
        return found

    def shares(self, name: str) -> bool:
        """Whether another file may have a variable from this one, which may have it from others itself."""
        return name in self.shared or name not in self.variables.setting

    @functools.cached_property
    def shared(self) -> set[str]:
        """The names that this file sets for others too. In YAML, a key such as `version` is none, but for one below `env` and the like that has a value."""
        if not (self.commands.yaml or TEMPLATE.search(self.name)):
            return {*self.variables.setting}
        found, above = set[str](), [(-1, False)]
        for at, (line, below) in enumerate(itertools.pairwise([*self.variables.lines, ""])):
            while above[-1][0] >= _key(line):
                above.pop()
            shared = above[-1][1]
            block = _beside.NAME.fullmatch(line) and _key(below) > _key(line) and KEYS.match(below)
            mere = {re.sub(r"\W", "_", key) for key in (*re.findall(r"\$(\w+):", line), *(() if shared and not block else KEY.findall(line)))}.difference(re.findall(r"(\w+)=", line))  # `$env:PATH` sets no `env`.
            found |= self.keys.get(at, set()) - mere
            above.append((_key(line), shared or SHARED.match(line) is not None))
        return found

    def _own(self, name: str) -> bool:
        """Whether the first that this file says about a variable is a plain value for it, above all branches, loops and functions, so that one from around never counts."""
        at = self.words.get(name, len(self.variables.lines))
        if at >= self.head or self.commands.yaml or name in self.left:
            return False
        plain, itself = PLAIN.fullmatch(self.variables.lines[at]), re.compile(rf"\b{re.escape(name)}\b")
        return plain is not None and plain[1] == name and not any(itself.search(said) for _, said in self.row(name, at))

    @functools.cached_property
    def left(self) -> set[str]:
        """The names that this file leaves to others, although it may have a value for them."""
        return self.commands.given | {name for names in LEFT.findall(self.text) for name in names}

    @functools.cached_property
    def head(self) -> int:
        """The first line that begins a branch, a loop, a function or a list."""
        return next((at for at, line in enumerate(self.variables.lines) if OPENS.match(line)), len(self.variables.lines))

    def plain(self, name: str) -> int:
        """The number of the single line that gives a variable its value, in YAML one for the whole file; nothing where there is no such line."""
        places, lines = self.variables.setting.get(name, ()), self.variables.lines
        if len(places) != 1 or len(self.value(places[0])) > 1 or not PLAIN.fullmatch(lines[places[0]].strip()):
            return 0
        above = next((line for line in reversed(lines[:places[0]]) if _deep(line) < _deep(lines[places[0]])), "") if self.commands.yaml else "env:"
        return self.variables.numbers[places[0]] if re.fullmatch(r"(?:env|variables):[ \t]*", above) else 0

    def _read(self, at: int) -> str:
        """The words of the commands by whose output a line sets a variable."""
        line = self.variables.lines[at]
        if KEEPS.search(line) or SEVERAL.search(line):
            return self.said(at)
        return "\n".join(map("".join, READS.findall(self.said(at)))) if re.search(r"\$\(|[`<]", line) else ""

    @functools.cached_property
    def keys(self) -> dict[int, set[str]]:
        """By line, the variables that it sets."""
        found = defaultdict(set)
        for name, places in self.variables.setting.items():
            for at in places:
                found[at].add(name)
        return found

    @functools.cached_property
    def loops(self) -> dict[str, dict[int, None]]:
        """By variable, where the lines begin on which a loop reads it."""
        found = defaultdict(dict)
        for match in LOOP.finditer(self.text):
            for name in re.findall(r"\w+", match[0]):
                found[name][self.begin(match.start())] = None
        return found

    def _sources(self, name: str) -> list[str]:
        """The words by which this file reads the value of a variable: in a command, or in a loop, at whose end can stand a `<`."""
        found = [self.read(at) for at in self.variables.setting.get(name, ())]
        for at in self.loops.get(name, ()):
            found += self.text[at:at + NEAR].partition("\n")[0], *(part[2] for part in READS.findall(self.text[at:at + BODY]))
        return list(dict.fromkeys(filter(None, found)))

    @functools.cached_property
    def by(self) -> dict[str, list[tuple[_beside.Install, int]]]:
        """The variables by which the commands of this file install, each with those and their lines."""
        found = defaultdict(list)
        for one in self.commands.installs:
            ahead = self.around(one)[0]
            for word, line in (*((word, line) for word, line, _ in one.words), *one.lists, *([(ahead, self.line(one.said.start()))] if HANDS.search(ahead) else ())):
                for name in self.variables.used(word):
                    found[name].append((one, line))
        return found

    def around(self, one: _beside.Install) -> tuple[str, str]:
        """What stands before a command in its line, and the command itself up to where it ends. What it reads can have a `;` in it."""
        start = one.said.start()
        behind = self.text[start:start + NEAR].partition("\n")[0]
        stop = PARTS.search(READS.sub(lambda match: " " * len(match[0]), behind))
        return PARTS.split(self.text[max(self.begin(start), start - NEAR):start])[-1], behind[:stop.start()] if stop else behind

    def reads(self) -> Iterator[tuple[_beside.Install, int, str]]:
        """The commands that install what they read, each with its line and the words that say where."""
        for one in self.commands.installs:
            text, start, (ahead, behind) = self.text, one.said.start(), self.around(one)
            found = [*READS.finditer(behind)]
            line = one.words[0][1] if one.words else self.line(start)
            if one.said["own"] or one.said["one"] or one.said["adds"]:  # Behind the package stand words for the program that it brings.
                ends = [(place, place + len(text[place:place + NEAR].split(maxsplit=1)[0])) for _, _, place in one.words]
                yield from ((one, line, "".join(match.groups(""))) for match in found if any(begins <= start + match.start() < end for begins, end in ends))
                continue
            yield from ((one, line, "".join(match.groups(""))) for match in found)
            if HANDS.search(ahead) or "_" in self.by:
                yield one, line, ahead

    @functools.cached_property
    def arguments(self) -> set[str]:
        """What somebody who has an image built can say to it."""
        return {name for line in re.findall(r"(?m)^[ \t]*ARG\b(.*)", self.text) for name in re.findall(r"(?:^|\s)(\w+)", line)}

    @functools.cached_property
    def building(self) -> tuple[set[str], bool]:
        """The arguments that this file gives to the images that it has built, and whether it may give them others too."""
        said = " ".join((*TABLE.findall(self.text), *(self.said(at) for key in ARGUMENTS for at in self.variables.setting.get(key, ()))))
        return {*ARGUMENT.findall(self.text), *re.findall(r"\w+", said)}, MORE.search(f"{said} {self.text if 'build-arg' in self.text else ''}") is not None

    @functools.cached_property
    def making(self) -> set[str]:
        """The variables that this file sets on a command line of make."""
        return {name for said in MAKING.findall(self.text) for name in re.findall(r"(\w+)=", said)}

    @functools.cached_property
    def listed(self) -> dict[int, tuple[list[tuple[int, str]], list[tuple[int, str]]]]:
        """In YAML, by each line of a command, the items in which it stands and those beside it that go on with it, as `args` does with `command`, each with its line."""
        found = {}
        for key, more in (("command", "args"), ("entrypoint", "command")) if self.commands.yaml else ():
            for at in self.variables.setting.get(key, ()):
                deep, items = _key(self.variables.lines[at]), self.items(at)
                beside = next((self.items(one) for one in self.step(at) if more in self.keys.get(one, ()) and _key(self.variables.lines[one]) == deep), [])
                found |= {number: (beside, []) for number, _ in beside} | {number: (items, beside) for number in (self.variables.numbers[at], *(number for number, _ in items))}
        return found

    def items(self, at: int) -> list[tuple[int, str]]:
        """What a list in YAML holds, line by line, or what stands behind its key."""
        (number, line), *rows = self.value(at)
        said = line.partition(":")[2].strip()
        return [(number, said)] if said[:1] not in ("", "|", ">") else [row for row in rows if rows[0][1][0] == "[" or row[1].startswith("- ")] if not said else []

    def behind(self, line: int) -> list[tuple[int, str]]:
        """The words that a program gets from the other lines of such a list."""
        items, beside = self.listed.get(line, ((), ()))
        return [*(row for row in items if row[0] > line), *beside]

    def step(self, at: int) -> Iterator[int]:
        """The lines of the item or the map in YAML that one belongs to, such as the step that uses an action."""
        lines = self.variables.lines
        deep, first, last = _key(lines[at]), at, at + 1
        while first > max(0, at - _beside.LONGEST) and not (lines[first].lstrip().startswith("- ") and _key(lines[first]) == deep) and _key(lines[first - 1]) >= deep:
            first -= 1
        while last < min(len(lines), at + _beside.LONGEST) and (_key(lines[last]) > deep or _key(lines[last]) == deep and not lines[last].lstrip().startswith("- ")):
            last += 1
        return iter(range(first, last))


def _deep(line: str) -> int:
    return len(line) - len(line.lstrip())


def _key(line: str) -> int:
    """How far in the key of a line stands, behind the dash of an item."""
    return len(line) - len(line.lstrip("- \t"))
