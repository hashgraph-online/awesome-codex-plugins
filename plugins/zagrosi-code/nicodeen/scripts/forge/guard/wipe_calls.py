"""How the `wipe-data` rule reads one command: its words, options and here-documents, and what it does by a tool's table."""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Collection, Iterable, Iterator
from functools import lru_cache
from typing import NamedTuple

from .shell_state import Shell, named_program
from .wipe_tools import KEPT, Wipe

UNKNOWN = "$"  # Where a variable or a command fills in the rest.
SPELLED = r"(?:\"(?:\$\([^)]*\)|[^\"\\]|\\.)*+\"|'[^']*'|\$\([^)]*\)|`[^`]*`|\\.|[^\s\"'`\\;&|<>()])++"  # A word as a call spells it,
QUOTED = r"\"((?:\$\([^)]*\)|[^\"\\]|\\.)*+)\"|'([^']*)'|\\(.)"  # and the parts of one that lose their quotes.
VARIABLE = r"\$\{(\w++)(?::?[-=]([^{}]*+))?[^{}]*+\}|\$(?i:env:)?(\w+)"
NO_ADDRESS = r"(?:NAME|USER|PORT|PASS|PASSWORD|PWD?|ROLE|SCHEMA|TABLES?|PGDATABASE|_DATABASE|(?:^|_)DB)$"  # Variables by these names hold no address.
PRETENDS = r"-h|--?help|--dry-?run(?:=(?!none\b|false\b).*)?|--generate-cli-skeleton(?:=.*)?"
# Options whose next word is their value, which would otherwise read as part of the command.
VALUED = frozenset("""-n --namespace --context --cluster --kubeconfig --region --profile --project --output -o --config --schema --subscription --resource-group
    -g --account --org -e --env --env-file --stack -s --app -a --endpoint-url --workdir --cwd --filter -C --dir --server -f --file --url --db-url
    --database-url -u -H --host -c --connection --log-level --tlscacert --tlscert --tlskey""".split())


class Call(NamedTuple):
    """A command as this rule reads it. A word only the shell knows stands as the call spells it, `$` included."""
    words: list[str]
    cwd: str | None
    reads: list[str]
    sets: frozenset[str]  # The variables the call sets for it,
    unseen: frozenset[str]  # and those of them that its own words don't see yet: `A=1 echo $A` prints none.

    @property
    def tool(self) -> str:
        return tool_name(self.words[0])


def tool_name(word: str) -> str:
    """The program a command word runs, without what its installer adds, `python` for `python3.12`; "" for one only the shell knows."""
    name = named_program(word).removesuffix(".js").removesuffix(".ps1")
    return "" if UNKNOWN in name else name.rstrip("0123456789.") if name.startswith(("python", "php", "ruby")) else name


def read_call(shell: Shell, text: str) -> Call:
    """A command of the shell text `text`."""
    source, reads = shell, []
    while source is not None:  # A here-document, or the text that `echo` or a PowerShell string pipes to it.
        reads += [value.text for value in source.stdin or []]
        source = source.feed
        if source is not None and (source.program in ("echo", "printf", "print", "write-output") or " " in (source.text(0) or "")):
            reads += [read_word(source, text, index) for index in range(len(source.argv))]
    words = [read_word(shell, text, index) for index in range(len(shell.argv))]
    handed = {match[1] for word in words if (match := re.match(r"(?:-e|--env=)?(\w+)=", word))}  # As in `cross-env A=1` or `docker run -e A=1`.
    return Call(words, shell.cwd, reads, shell.environment | handed, shell.prefixed | handed)


def read_word(shell: Shell, text: str, index: int) -> str:
    """An argument's values, joined by commas as hosts and kinds may be; one only the shell knows as `text` spells it, without its quotes."""
    if values := shell.argv[index]:
        return UNKNOWN if values[0].feed else ",".join(value.text for value in values[:20])
    for at in (index + step for near in range(1, 9) for step in (-near, near)):  # It stands beside the nearest word whose place is known.
        if 0 <= at < len(shell.argv) and (values := shell.argv[at]) and values[0].span:
            spelled = _spelled(text)
            place = bisect_left(spelled, values[0].span[0], key=lambda word: word[0]) + index - at
            if 0 <= place < len(spelled) and re.search(r"[$`]", spelled[place][1]):
                return re.sub(QUOTED, lambda part: re.sub(r"\\([$`\"\\])", r"\1", part[1] or "") or part[2] or part[3] or "", spelled[place][1])
    return ((shell.heads[index] if index < len(shell.heads) else None) or "") + _likely(text)  # It stands in text inside other text.


@lru_cache(maxsize=4)
def _spelled(text: str) -> list[tuple[int, str]]:
    """Each word of a text with its place."""
    return [(match.start(), match[0]) for match in re.finditer(SPELLED, text)]


@lru_cache(maxsize=4)
def text_matches(pattern: str, text: str) -> list[str]:
    """What a pattern finds in the whole text of a call, which each of its commands asks."""
    return re.findall(pattern, text)


@lru_cache(maxsize=4)
def _likely(text: str) -> str:
    """The one variable in a text that may hold an address, or any where none may."""
    used = {match[0]: names_no_address(match[0]) for match in re.finditer(rf"{VARIABLE}|\$\(|`", text)}
    likely = [name for name in used if not used[name]] or list(used)[:1]
    return likely[0] if len(likely) == 1 else UNKNOWN


def names_no_address(word: str) -> bool:
    """Whether what only the shell knows of a word holds no address, by the names of its variables."""
    names = [match[1] or match[3] for match in re.finditer(VARIABLE, word)]
    return bool(names) and not re.search(r"\$\(|`", word) and all(re.search(NO_ADDRESS, name, re.IGNORECASE) for name in names)


def options_and_words(words: list[str], valued: Collection[str] = ()) -> Iterator[tuple[str, str]]:
    """Each option with its value, "" for one that is neither `valued` nor written with `=`, and each other word after an empty option.
    Many clients take `--hos` for `--host`."""
    option = ""
    for word in words[1:]:
        name, equals, value = word.partition("=")
        if name not in valued and re.match(r"--\w", name):
            name = min((long for long in valued if long.startswith(name)), default=name)
        if option:
            yield option, word
            option = ""
        elif not word.startswith("-"):
            yield "", word
        elif name in valued and not equals:
            option = name
        elif name in valued or word.startswith("--"):
            yield name, value
        elif at := next((at for at in range(1, len(word)) if f"-{word[at]}" in valued), 0):  # `-qtc SQL` and `-hHOST` hold several.
            option, value = f"-{word[at]}", word[at + 1:].removeprefix("=")
            if value:
                yield option, value
                option = ""
        else:
            yield name, value


def option_value(words: list[str], *names: str) -> str:
    """The value of the last of these options, the one that counts, "" without one."""
    return ([value for option, value in options_and_words(words, names) if option in names] or [""])[-1]


def find_action(rows: Iterable[Wipe], call: Call) -> str | None:
    """The words of the first of these that a tool runs, such as `terraform destroy`."""
    options = [word for word in call.words[1:] if word.startswith("-")]
    plain, value = [], False
    for word in call.words[1:]:
        if not value and not word.startswith("-"):
            plain.append(re.sub(r"\s", "\0", word))  # A quoted sentence stays one word.
        value = not value and word in VALUED
    if "help" in plain or any(re.fullmatch(PRETENDS, option) for option in options):
        return None
    if call.tool in ("kubectl", "oc") and "delete" in plain:  # It takes `pvc data`, `pvc/data`, `deploy,pvc` and `statefulset.apps/db`.
        if any(not word.startswith(("-", UNKNOWN)) and not before.startswith("-") for before, word in zip(
                call.words, call.words[1:call.words.index("delete")])):
            return None  # It belongs to another command, as in `auth can-i delete`.
        named = plain[plain.index("delete") + 1:]
        kinds = [re.split(r"[./]", item)[0] for at, word in enumerate(named) if not at or "/" in word for item in word.split(",")]
        plain = ["delete", *sorted(kinds, key=lambda kind: not re.fullmatch(KEPT, kind))]
    flags = {flag for option in options if not option.endswith("=false")
             for flag in (option.partition("=")[0], *(f"-{letter}" for letter in option[1:] if option[1] != "-"))}
    for wipe in rows:
        found = re.match(rf"(?:\S+ ){{0,2}}?({wipe.does})(?=[ ,]|\Z)", " ".join(plain))
        if found and (not wipe.options or any(re.fullmatch(wipe.options, flag) for flag in flags)):
            return f"{call.tool} {found[1]}"
    return None


def first_operand(words: list[str], valued: Collection[str], at: int = 1) -> int:
    """The position from `at` of the first word that is neither an option nor the value of one of these."""
    while at < len(words) and words[at].startswith("-"):
        at += 2 if words[at] in valued else 1
    return at
