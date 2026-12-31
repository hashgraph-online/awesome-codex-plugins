"""What can bring packages into a project beside its manifests. None of it is looked up, so the places that a change touches are named.

Only what surely names no package is passed over, such as `npm ci`, `pip install -r requirements.txt` and `npx` with a program that
the project has. A file that cannot be taken apart counts as a whole: a report may name one place too many, but never leaves one out.
What a variable stands for is looked up in its own file here. Where no line there sets it in a way that is known, all lines count.
`passed_values` follows what other files give to a command.
"""

from __future__ import annotations

import bisect
import configparser
import contextlib
import functools
import json
import posixpath
import re
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping
from typing import Any, NamedTuple

from ..core import storage as _storage
from . import command_lines as _lines
from . import one_project as _one
from . import package_files as _files
from . import package_locks as _locks
from . import package_rows as _rows
from . import setup_scripts as _scripts

Sign = tuple[str, str]  # The ecosystem, empty where it can be any, and what is installed.
Part = tuple[str, str, str]  # A sign, and the place in the file that says so.
SCRIPT = re.compile(r"(?ms)^# /// script\s*$.*?^# ///\s*$")  # What a single Python file asks for, which `uv run` and `pipx run` install.
EXTENSIONS = "packageExtensions"  # What pnpm and yarn add to the dependencies of other packages.
TABLES = {"package.json": "", "pnpm-workspace.yaml": "", ".yarnrc.yml": "", "pyproject.toml": "", "tox.toml": "tox", "hatch.toml": "hatch"}  # With the tool that such a file is all about.
LISTS = {"requires", "dependencies", "test-requires"}  # What the tables of build tools and their plugins call a list of packages; tox says `deps`.
MAPS = {"requires-extra", "extra-build-dependencies"}  # Tables in which each entry is such a list: those of flit and of uv.

JOINED = _lines.JOINED
# The commands that fetch what they name. A space stands for all that may lie between two words, and between a manager and what it is to do lie its options.
_REST = r"(?: [-$]\S+(?: [^\s$-]\S*)?)*?"
_NPM = rf"(?:npm|pnpm|yarn|bun){_REST}(?: workspace \S+)?"
_OWN = rf"npx|bunx|bun x|npm{_REST} (?:exec|x)"  # Runs a program that the project has, or fetches it.
_ONE = rf"pnpx|uvx|(?:pnpm|yarn){_REST} dlx|{_NPM} (?:create|init)|pipx run|uv{_REST} tool run"  # Fetches the program that it runs.
_ADDS = rf"uv{_REST} run"  # Fetches what its options add to the project's own packages.
_ALL = "|".join((rf"{_NPM} (?:global )?(?:install|i|add)", rf"pip[\d.]*{_REST} (?:install|download|wheel)", rf"uv{_REST} (?:add|pip install|tool install)", "pipx (?:install|inject)",
                 rf"(?:poetry|pdm){_REST} (?:self )?add", rf"pipenv{_REST} install"))
COMMAND = re.compile(rf"(?<![\w.@-])(?:(?P<own>{_OWN})|(?P<one>{_ONE})|(?P<adds>{_ADDS})|{_ALL})(?P<words> [^\n;&|#)]*|(?=[\n;&|)]|\Z))".replace(" ", rf"[ \t{JOINED}]+"))
OF_NPM = {"npm", "npx", "pnpm", "pnpx", "yarn", "bun", "bunx"}
NAMING = {"-p": OF_NPM, "--package": OF_NPM, "--from": {"uv", "uvx"}, "--spec": {"pipx"}}  # Options that name the package to run a program from, with the tools that know them.
ALSO = {"-w": {"uv", "uvx"}, "--with": {"uv", "uvx"}, "--with-executables-from": {"uv"}, "--preinstall": {"pipx"}}  # Options that add a package.
REGISTRIES = {"-i", "--index", "--index-url", "--extra-index-url", "--default-index", "--registry", "--pypi-mirror", "--proxy"}  # `named_registries` tells of these.
# Options that others follow with a value which is no package, as their own help lists them. Behind one of these, only an address is something to install.
VALUED = {
    "npm": {*"""-C -F -c --backend --before --cache --cache-dir --cache-folder --call --child-concurrency --config --cpu --cwd --dir --filter --filter-prod --globalconfig --include
        --install-strategy --libc --linker --location --lockfile-dir --loglevel --modules-dir --modules-folder --mutex --network-concurrency --network-timeout --omit --os --otp --prefix
        --python --reporter --save-prefix --scope --script-shell --store-dir --tag --userconfig --virtual-store-dir --workspace""".split()},
    "pypi": {*"""-C -E -G -L -P -b -c -e -f -k -m -p -r -t --abi --all-releases --allow-insecure-host --bounds --branch --build-constraint --build-constraints --cache-dir --categories --cert
        --client-cert --color --config-file --config-setting --config-settings --config-settings-package --constraint --constraints --directory --editable --env-file --exclude-newer
        --exclude-newer-package --excludes --exists-action --extra --extra-pip-args --extras --find-links --fork-strategy --group --implementation --index-strategy --keyring-provider
        --link-mode --lockfile --log --marker --markers --no-binary --no-binary-package --no-build-isolation-package --no-build-package --no-editable-package --no-extra --no-group
        --no-install-package --no-sources-package --only-binary --only-final --only-group --overrides --package --pip-args --platform --prefix --prerelease --progress-bar --project
        --python --python-platform --python-version --refresh-package --reinstall-package --report --requirement --requirements --requirements-from-script --resolution --resume-retries
        --retries --rev --root --root-user-action --script --skip --source --src --suffix --tag --target --timeout --torch-backend --trusted-host --upgrade-group --upgrade-package
        --upgrade-strategy --uploaded-prior-to --use-deprecated --use-feature --with-editable --with-requirements""".split()}}
OWN_VALUED = {"npm": {"-w"}, "npx": {"-w"}, "pip": {"-d", "-w"}}  # Others mean something else by these.
LISTED = re.compile(rf"""[ \t{JOINED}](-[rc]|--requirements?|--constraints?|--with-requirements)[= \t{JOINED}]*(?=\S)""")  # What stands before a file with packages to install,
PLACED = re.compile(r"(?:\$\([^()\n]*\)|[^\s()])*")  # and how that can look: `"$(dirname "$0")/tools.txt"`.
WORD = re.compile(r"(?=.*[A-Za-z])@?[A-Za-z0-9].*|\$+(?!\{?0\b)[\w{(@*].*")  # What can be a package, or a variable that stands for one, which the name of the script never does.
FILE = re.compile(r"\.(?:txt|in|toml|lock|cfg|json|whl|tgz|gz|zip)$")
# Or an alias in YAML, whose anchor stands elsewhere, a list in PowerShell, or what a justfile asks the environment for. `$1` and `$@` are the words of a call.
VARIABLE = re.compile(r"""(?:(?<!\$)\$+\{?(?:env:)?|(?<=[ \[])\*(?=\w)|\A@(?!.*/)|\benv\w*\([ \t]*["']?)(\w+|[@*])""")
SETS = re.compile("|".join((
    r"""(?<![\w.$-])(?<!\$[{(])\$?([A-Za-z_][\w.-]*)["']?(?:[ \t]*(?:[:?+]?=(?!=)|:)|[ \t]+in[ \t])""", r"\$\{(\w+):?=",  # `TOOLS=ruff`, `TOOLS: ruff`, `for TOOL in ruff` and `${TOOLS:=ruff}`.
    r'\bENV[ \t]+(\w+)[ \t]|\b(?:ARG|variable)[ \t]+"?(\w+)',  # Lines of an image, of which `ARG TOOLS` says that whoever builds it gives the value, and of a bake file.
    r"""\b(?:exportVariable|setOutput|SetEnvironmentVariable|(?:put|set)env)\([ \t]*["']?(\w+)["']?[ \t,]|\[["'](\w+)["']\][ \t]*=(?!=)""",  # What code calls for that, and `os.environ["TOOLS"] = "ruff"`.
    r"\b(?:setenv|set[ \t]+-\w*x\w*)[ \t]+(\w+)|\b(?:setvariable[ \t]+variable|set-(?:env|output)[ \t]+name)=(\w+)",  # Other shells, and what a script prints for Azure or GitHub to read.
    r"""\bfor[ \t]+(?:/\w+[ \t]+)*(?:"[^"\n]*"[ \t]+)?\$\{(\w+)\}[ \t]+in\b|(?<![\w$-])([A-Za-z_][\w-]*)<<\w""",  # A loop of a batch file, a value of several lines for GitHub, `TOOLS<<EOF`,
    r"(?:^|[;&\x1f])[ \t]*(?:function[ \t]+)?([\w-]+)[ \t]*\(\)")))  # and a function, whose output `$(tools)` stands for.
ITEM, VALUE = re.compile(r"""(?i)[ \t]*(?:- +)?(?:name|key):[ \t]+["']?(\w+)["']?[ \t]*$"""), re.compile(r"(?i)[ \t]*value:")  # A variable in a list: its name, and its value in the line below.
# In YAML, blocks whose keys name jobs, services and the like, which are no variables, and such a key.
THINGS, NAME = re.compile(r"""[ \t]*["']?(?:commands|executors|jobs|services|tasks|workflows)["']?:[ \t]*"""), re.compile(r"""[ \t]*["']?[\w.-]+["']?:[ \t]*(?:&[\w-]+[ \t]*)?""")
QUOTED = re.compile(r"""(?<!\\)"(?:[^"\\]|\\.)*"|(?<![A-Za-z])'[^']*'""")  # An apostrophe inside a word is no quote.
LONGEST = 200  # Lines of the longest value that is taken apart.
# What stands for a value in workflows and justfiles, for CircleCI, for GitLab, in batch files, for tox, and for make and Azure.
EXPRESSION = re.compile(r"\$?\{\{((?:[^{}\n]|\{\w*\})*)\}\}|<<[ \t]*([A-Za-z]\w*\.[\w.-]+)[ \t]*>>|\$\[\[[ \t]*([\w.-]+)[^\]\n]*\]\]"
                        r"|%([A-Za-z_]\w+)%|!([A-Za-z_]\w+)!|%%([A-Za-z])\b|%~?([1-9])(?![\w%])|(?<=[ \t\"])%(\*)|(?<!\$)\{env:(\w+)[^{}\n]*\}|\$\(([\w.-]+)\)")
# The words of a call, as one variable: `@` for a script, and `@install` for a function of that name. What stands for one of them or for all, and where PowerShell names them.
WORDS, CALLED = "@", re.compile(r"[1-9@*]|OPTARG|args")
SPOKEN = re.compile(rf"\$(\{{?)((?:{CALLED.pattern})(?!\w))|(?i:\b(?:param|function[ \t]+[\w-]+)[ \t]*\(((?:[^()]|\([^()]{{0,200}}\)){{0,999}})\))")
# Where a function begins, also one of make or a label of a batch file, and how many signs one may have.
FUNCTION, BODY = re.compile(r"(?m)(?:^([ \t]*)|[;&\x1f][ \t]*|\bRUN[ \t]+)(?:(?:function|define)[ \t]+([\w-]+)|([\w-]+)[ \t]*\(\)|:([\w-]+)[ \t]*$)"), 4000
REFERENCE = re.compile(r"(?<![\w.'-])([A-Za-z_][\w-]*)((?:\.[\w-]+)+)")  # `matrix.tool` in such an expression.
GIVES = {"inputs", "outputs", "parameters"}  # What another file may give there: whoever uses an action or a workflow, or the one that is used.
ELSEWHERE = {"github", "job", "runner", "secrets", "strategy", "vars"}  # What no line of a workflow sets, but for the inputs in `github.event`.
GIVEN = re.compile(r"0|HOME|HOSTNAME|PATH|PWD|RANDOM|TMPDIR|USER|(?:GITHUB|RUNNER)_\w+")  # What a shell or a workflow has by itself.
PRINTED = re.compile(r"\b(?:echo|printf)[ \t][^\n;&|]*")  # What a script only prints.
TITLES = re.compile(rf"(?m)^[ \t]*(?:- +)?(?:name|description):.*$|{PRINTED.pattern}")  # Texts for people in a workflow too.
BINS = re.compile(r'(?m)"bin": \{([^{}]*)\}|^  bin:\n((?:    .*\n?)+)')
PROGRAM = re.compile(r"""(?m)(?:^|,)[ \t]*"?([\w.@/-]+)"?:""")


def may(file: str) -> bool:
    """Whether a file can hold such a part."""
    return (file.endswith(".py") or _files.commands(file)) and not _files.lockfile(file) and not {*_files.FIXTURES, "node_modules"} & set(file.split("/"))


def programs(project: _one.Project) -> set[str]:
    """The programs that the npm packages of a project bring: those on the disk, and those that its lockfiles list, which the ones of pnpm and yarn 1 do not."""
    found: set[str] = set()
    for folder in project.folders:
        with contextlib.suppress(OSError):
            found.update(path.name for path in _storage.entries(project.root / folder / "node_modules" / ".bin"))
    for lock in project.locks:
        with contextlib.suppress(OSError, ValueError):
            text = _locks.decoded(project.data(lock.file, _locks.LARGEST)) if lock.ecosystem == "npm" else ""
            found.update(name for tables in BINS.findall(text) for name in PROGRAM.findall("".join(tables)))
    return found


def brings(project: _one.Project, file: str, ours: Callable[[str], bool]) -> dict[Sign, str]:
    """What a file installs by itself, each with the place in it that says so. `ours` knows the programs that the project has, which `npx` takes from there, and the lists that are read."""
    try:
        text = _locks.decoded(project.data(file, _locks.LARGEST))
    except (OSError, ValueError):
        return {}  # It is not there, or it is no text.
    found: dict[Sign, str] = {}
    try:
        for ecosystem, what, place in _parts(file, text, ours) if text.strip() else ():
            found.setdefault((ecosystem, what), place)
    except (ValueError, LookupError, RecursionError, AttributeError, TypeError, configparser.Error):
        found["", _rows.mark(text)] = ""
    return found


def _parts(file: str, text: str, ours: Callable[[str], bool]) -> Iterator[Part]:
    name = posixpath.basename(file)
    data = _files.parsed(name, text) if name in TABLES or name == ".pre-commit-config.yaml" else {}
    if name in TABLES:
        yield from (("npm", json.dumps(table[EXTENSIONS], sort_keys=True), f" ({EXTENSIONS})") for table in (data, data.get("pnpm")) if isinstance(table, dict) and table.get(EXTENSIONS))
        yield from _listed({TABLES[name]: data} if TABLES[name] else data.get("tool") or {}, "" if TABLES[name] else " [tool.%s]")
    elif name == "tox.ini":
        yield from _tox(text)
    elif name == ".pre-commit-config.yaml":
        yield from _hooks(data["repos"])
    elif name == "noxfile.py" and "install" in text:
        yield "pypi", _scripts.sign(text), ""
    if name.endswith(".py"):
        yield from (("pypi", line.strip(), "") for part in SCRIPT.findall(text) for line in part.splitlines())
    elif name == "package.json":
        for script, line in (data.get("scripts") or {}).items():
            yield from ((ecosystem, word, f" ({script})") for ecosystem, word, _ in _commands(str(line), ours))
    elif name.endswith(".ipynb"):
        yield from ((ecosystem, word, "") for ecosystem, word, _ in _commands(_code(json.loads(text)), ours))
    else:
        yield from ((ecosystem, word, f":{line}") for ecosystem, word, line in _commands(text, ours, name.endswith((".yml", ".yaml"))))


def _asked(item: object) -> Iterator[Sign]:
    """The packages in an entry of a list that is written like the words behind `pip install`."""
    yield from (sign[:2] for sign in _commands(f"pip install {item}", lambda _: False))


def _listed(tools: dict[str, object], place: str) -> Iterator[Part]:
    """What the tables of tools ask for, without what the reader of the manifests knows."""
    waiting = [(tool, tool, table, LISTS | {"deps"} if tool == "tox" else LISTS) for tool, table in tools.items()]
    while waiting:
        tool, name, table, keys = waiting.pop()
        here = place % tool if place else ""
        if name == "legacy_tox_ini":
            yield from ((*part[:2], here) for part in _tox(str(table)))
        elif isinstance(table, dict) and name != "envs":
            waiting += [(tool, key, value, {key} if name in MAPS else keys) for key, value in table.items()]
        elif isinstance(table, (list, str)) and name in keys:
            yield from ((*sign, here) for item in ([table] if isinstance(table, str) else table) for sign in _asked(item))


def _tox(text: str) -> Iterator[Part]:
    """What the environments of a tox.ini ask for, which may begin with the name of the environment that it is for: `django42: Django>=4.2`."""
    settings = configparser.RawConfigParser(strict=False, allow_no_value=True)
    settings.read_string(text)
    for section in settings.sections():
        for line in "\n".join(settings.get(section, key, fallback="") or "" for key in ("deps", "requires")).splitlines():
            yield from ((*sign, f" [{section}]") for sign in _asked(line))


def _hooks(repos: list[dict[str, Any]]) -> Iterator[Part]:
    """Where the hooks of pre-commit come from, and what is installed beside them."""
    for repo in repos:
        if repo["repo"] not in ("local", "meta"):
            yield "", f"{repo['repo']} {repo.get('rev')}", ""
        yield from (("", str(item), "") for hook in repo.get("hooks") or () for item in hook.get("additional_dependencies") or ())


def _code(notebook: dict[str, Any]) -> str:
    """The code of a notebook. Before format 4, its cells lie in sheets."""
    cells = [cell for sheet in notebook.get("worksheets") or [notebook] for cell in sheet.get("cells") or () if cell.get("cell_type") == "code"]
    return "\n".join("".join(cell.get("source") or cell.get("input") or "") for cell in cells)


def _commands(text: str, ours: Callable[[str], bool], yaml: bool = False) -> Iterator[tuple[str, str, int]]:
    """What commands fetch: packages, addresses, and variables that may stand for one, each with its ecosystem and its line."""
    commands = Commands(text, yaml)
    for one in commands.installs:
        for word, line, _ in one.words:
            if not (one.said["own"] and ours(word)):
                yield one.ecosystem, " ".join((word, *(commands.variables.signs(word) if VARIABLE.search(word) else ()))), line
        for file, line in one.lists:
            if not ("://" in file or ours(file)):
                yield one.ecosystem, " ".join(("-r", file, *commands.variables.signs(file))), line


class Install(NamedTuple):
    """A command that fetches packages, the words in it that name some, each with its line and its place in the text, and the files in which it finds others, each with its line, without those that are read as manifests."""

    ecosystem: str
    said: re.Match[str]
    words: list[tuple[str, int, int]]
    lists: list[tuple[str, int]]


class Commands:
    """The commands in a text, made plain."""

    def __init__(self, text: str, yaml: bool = False) -> None:
        self.names: dict[str, list[str]] = {}  # For each expression, as a variable, the names that lines of the file may set for it,
        self.wrote: dict[str, str] = {}  # and how it stands in the file.
        self.given: set[str] = set()  # The names that another file may give a value to, whatever a line here says.
        self.functions: dict[str, str] = {}  # What stands in each function,
        self.parameters: dict[str, set[str]] = defaultdict(set)  # and the names that a script or a function has for the words of a call.
        self.yaml, self.text = yaml, self._apart(EXPRESSION.sub(self._short, _lines.plain(text, yaml)))

    def _short(self, match: re.Match[str]) -> str:
        """An expression as a variable, with the names that lines of its file may set: `tool` for `${{ matrix.tool.name }}` as well as for `${{ steps.pick.outputs.tool }}`."""
        said = next(filter(None, match.groups()), "").strip(" \t.-") or "_"  # In a task file, `{{.TOOL}}` is one.
        word, parts = said if said == "*" else re.sub(r"\W", "_", said), [(context, path.split(".")[1:]) for context, path in REFERENCE.findall(said) if match.lastindex in (1, 2, 3)]
        names = [(re.sub(r"\W", "_", path[0 if context == "matrix" else -1]), {context, *path[:-1]}) for context, path in parts if context not in ELSEWHERE or "inputs" in path]
        self.names[word], self.wrote[word] = [name for name, _ in names] if parts else [word], match[0]
        self.given.update(name for name, places in names if GIVES & places)
        return f"${{{word}}}"

    def _apart(self, text: str) -> str:
        """The text with a variable for the words of each function: `${1_install}` for `$1` in `install`."""
        waiting, around = [*_functions(text)][::-1], []
        self.functions = {name: text[begin:end] for name, begin, end in waiting}

        def apart(match: re.Match[str]) -> str:
            while waiting and waiting[-1][1] <= match.start():
                around.append(waiting.pop())
            while around and around[-1][2] <= match.start():
                around.pop()
            name = around[-1][0] if around else ""
            if match[2] is None:
                self.parameters[f"{WORDS}{name}"].update(re.findall(r"\$(\w+)", match[3]))
            if match[2] is None or not name:
                return match[0]
            word = re.sub(r"\W", "_", f"{match[2]}_{name}")
            self.names[word], self.wrote[word] = [f"{WORDS}{name}"], f"${match[2]}"
            return f"${{{word}{'' if match[1] else '}'}"

        return SPOKEN.sub(apart, text)

    @functools.cached_property
    def variables(self) -> Variables:
        return Variables(self.text, self.names, self.functions, self.parameters)

    @functools.cached_property
    def installs(self) -> list[Install]:
        """The commands that fetch packages. A place in the text that they are found in is the same one in the file."""
        text = (TITLES if self.yaml else PRINTED).sub(lambda match: re.sub(f"[^{JOINED}]", " ", match[0]), self.text)
        text = re.sub(r"""["'`][ \t]*[,\]]""", lambda match: ";".ljust(len(match[0])), text)  # In a list of commands, one ends with its quotes.
        ends, found = [match.start() for match in re.finditer(rf"[\n{JOINED}]", text)], []
        for match in COMMAND.finditer(text):
            tool = re.split("[^a-z]", match[0], maxsplit=1)[0]
            ecosystem = "npm" if tool in OF_NPM else "pypi"
            words = [(word, 1 + bisect.bisect_left(ends, place), place) for word, place in _named(match, tool, VALUED[ecosystem] | OWN_VALUED.get(tool, set()))
                     if "://" in word or WORD.fullmatch(word) and not FILE.search(word) and (ecosystem == "npm" or "/" not in word)]
            whole = ecosystem == "pypi" and not (match["own"] or match["one"] or match["adds"])  # Behind the name of a program, `-c` is an option of that one.
            places = [match.start("words") + said.end() for said in LISTED.finditer(match["words"]) if whole or said[1] == "--with-requirements"]
            lists = [(file, 1 + bisect.bisect_left(ends, place)) for place in places if not _files.manifest(file := re.sub("[\"']", "", next(PLACED.finditer(text, place))[0]))]
            found.append(Install(ecosystem, match, words, lists))
        return found


class Variables:
    """What the variables in the commands of a file stand for, as far as this file says so."""

    def __init__(self, text: str, names: Mapping[str, list[str]], functions: Mapping[str, str], parameters: Mapping[str, set[str]]) -> None:
        self.lines, self.numbers, number = list[str](), list[int](), 1  # Lines with something in them, and which of the file they are.
        self.names, self.functions, self.parameters = names, functions, parameters
        for line in text.split("\n"):
            if line.strip():
                self.lines.append(line)
                self.numbers.append(number)
            number += 1 + line.count(JOINED)
        self.all, self.known = _rows.mark("\n".join(self.lines)), dict[str, str]()

    @functools.cached_property
    def setting(self) -> dict[str, list[int]]:
        """By variable, the lines that set it."""
        found, blocks = defaultdict[str, list[int]](list), list[list[int]]()  # For each block of things around a line, how deep it stands, and how deep its keys.
        for at, line in enumerate(self.lines):
            for call in (*([WORDS] if " -- " in line and "set -- " in line else ()), *(f"{WORDS}{function}" for function in self.calls(line))):
                for name in (call, *self.parameters.get(call, ())):
                    found[name].append(at)
            deep = len(line) - len(line.lstrip())
            while blocks and deep <= blocks[-1][0]:
                blocks.pop()
            if blocks and not blocks[-1][1]:
                blocks[-1][1] = deep
            if blocks and deep == blocks[-1][1] and NAME.fullmatch(line):
                continue
            if THINGS.fullmatch(line):
                blocks.append([deep, 0])
            for name in {re.sub(r"\W", "_", "".join(groups)) for groups in SETS.findall(line)}:
                found[name].append(at)
            if at and VALUE.match(line) and (item := ITEM.match(self.lines[at - 1])):
                found[item[1]].append(at)
        return found

    def calls(self, line: str) -> set[str]:
        """The functions of this file that a line names, but for the one that begins there."""
        named = self.functions.keys() & set(re.findall(r"[\w-]+", line)) if self.functions else set()
        return named - {"".join(names) for _, *names in FUNCTION.findall(line)} if named else named

    def used(self, words: str) -> Iterator[str]:
        """The names that the variables in some words have where they are set. Of a matrix that a workflow works out first, no line sets the single ones."""
        for word in VARIABLE.findall(words):
            yield from (WORDS if CALLED.fullmatch(name) and name not in self.setting else name for name in self.names.get(word, [word]))
            yield from (name for name in ("matrix", "include") if "matrix_" in word and any("$" in self.lines[at] for at in self.setting.get(name, ())))

    def signs(self, words: str) -> Iterator[str]:
        """For each variable in some words, a sign of the lines that set it and of the variables in those. Where none does in a way that is known here, the whole file counts, but for the words of a call."""
        for name in self.used(words):
            if name not in self.known:
                self.known[name] = ""  # For one that leads back to itself.
                said = "\n".join(line for at in self.setting.get(name, ()) for _, line in self.value(at))
                self.known[name] = _rows.mark("\n".join((said, *self.signs(said)))) if said else "" if name.startswith(WORDS) or GIVEN.fullmatch(name) else self.all
            yield self.known[name]

    def value(self, at: int) -> Iterator[tuple[int, str]]:
        """The line that sets a variable, with those indented below it and all up to where its brackets and quotes close, each with its number."""
        column, left = len(self.lines[at]) - len(self.lines[at].lstrip("- \t")), ""
        for end in range(at, len(self.lines)):
            rest = self.lines[end].strip()
            if end > at and not left and self.lines[end].index(rest) < column + (not rest.startswith("- ")):  # YAML may write the items of a list right below its key.
                return
            if end == at + LONGEST:
                yield end, self.all
                return
            yield end, rest
            left = _left(left + rest)


def _functions(text: str) -> Iterator[tuple[str, int, int]]:
    """The functions of a script and where each begins and ends: at the bracket that closes it, or as far as one may go."""
    for match in FUNCTION.finditer(text):
        line = text[match.start():match.start() + BODY].partition("\n")[0]
        ends = match.start() + len(line) if line.rstrip().endswith("}") else text.find(f"\n{match[1] or ''}}}", match.end(), match.end() + BODY)
        yield match[2] or match[3] or match[4], match.start(), ends if ends > 0 else match.end() + BODY


def _left(text: str) -> str:
    """What a text opens and does not close: brackets, and a quote behind which nothing else counts."""
    quote = None
    if '"' in text or "'" in text:
        text = QUOTED.sub("", text)
        if quote := re.search(r"""(?<![A-Za-z])'|(?<!\\)\"""", text):
            text = text[:quote.start()]
    return "(" * (sum(map(text.count, "([{")) - sum(map(text.count, ")]}"))) + (quote[0] if quote else "")


def _named(match: re.Match[str], tool: str, valued: set[str]) -> Iterator[tuple[str, int]]:
    """The words of a command that can be a package or an address, each with where it stands: all, or only the one that it runs and those that options add."""
    words = re.split(r"\s\d?>", match["words"], maxsplit=1)[0]
    if match["own"] and re.search(r"\s--no(?:-install)?(?:\s|$)", words):
        return  # `npx --no` fetches nothing.
    before, named = "", False
    for part in re.finditer(r"\S+", words):
        word, option = re.sub(r"""["'`\\]|\$\{\w+:?[-+=](?=["']?-)""", "", part[0]), before  # `${PYTHON:+--python "$PYTHON"}` is an option too.
        before = ""
        if word.startswith("-"):
            before, given, word = word.partition("=")
            if not given or tool not in NAMING.get(before, ALSO.get(before, ())):
                before = "" if given else before
                continue
            option, before = before, ""
        if tool in NAMING.get(option, ()):
            named = True
        elif tool not in ALSO.get(option, ()):
            if option in REGISTRIES or option in valued and "://" not in word:
                continue
            if match["own"] or match["one"] or match["adds"]:  # The program that it runs, behind which stand the arguments of that one.
                if not named and not match["adds"]:
                    yield word, match.start("words") + part.start()
                return
        yield word, match.start("words") + part.start()
