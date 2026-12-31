"""Find the tables that a program keeps: those of Django's kind of models, and what its SQL leaves once all of it has run."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from pathlib import PurePosixPath
import re

from ..core import recognize_tests as _recognize_tests
from .way import Project, Way

CLASS = re.compile(r"^[ \t]*class\s+(?P<name>\w+)\s*\((?P<bases>[^)]*)\)\s*:", re.MULTILINE)
MODEL = re.compile(r"(?:^|\.)(?:models|db)\.Model$|^(?:TimeStampedModel|MPTTModel)$")
KEEPS = re.compile(r"^\s+\w+\s*(?::[^=\n]+)?=\s*models\.(?:\w+Field|ForeignKey)\(", re.MULTILINE)  # A column, whatever the class is made from.
KEPT_IN = re.compile(r"(?:^|/)\w*models?\w*(?:/|\.py$)")  # Where Django looks for them; types of an API can have the same names.
UNKEPT = re.compile(r"^\s+(?:abstract|proxy)\s*=\s*True\b|^\s+__tablename__\s*[:=]", re.MULTILINE)  # The last is listed by the name it gives.

_ID = r"(?:\"[^\"\n]+\"|`[^`\n]+`|\[[^\]\n]+\]|[\w$]+)"
_NAME = rf"{_ID}(?:\s*\.\s*{_ID}){{0,2}}"
STEP = re.compile(rf"\bcreate\s+(?:(?:unlogged|foreign|virtual|external)\s+)?table\s+(?:if\s+not\s+exists\s+)?(?P<made>{_NAME})\s*(?=\(|(?:as|using|like|on)\b)"
                  rf"|\bdrop\s+(?:foreign\s+)?table\s+(?:if\s+exists\s+)?(?P<dropped>[^;]*)"
                  rf"|\balter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?(?P<old>{_NAME})\s+rename\s+to\s+(?P<new>{_NAME})"
                  rf"|\brename\s+table\s+(?P<was>{_NAME})\s+to\s+(?P<now>{_NAME})", re.IGNORECASE)
# Where a file goes on with how to take back what it did, which stands in a comment; and files that hold nothing else.
DOWN = re.compile(r"^[ \t]*--[ \t]*(?:\+(?:goose|migrate)\s+down|migrate:down|down\s+migration|//\s*@undo|-*\s*create above / drop below)", re.IGNORECASE | re.MULTILINE)
UNDO = re.compile(r"(?:^|[/._-])(?:down|rollbacks?|revert|undo)(?=[/._-])|(?:^|/)U\d[\w.]*__", re.IGNORECASE)
# Folders that only sort the SQL of one database, also by the systems that can hold it.
SORTS = re.compile(r"migrat\w*|versions?|deploy|up|sql|ddl|schemas?|tables|init|[vV]?\d[\w.-]*|mysql|mariadb|pg|postgres\w*|sqlite\d?|mssql|sqlserver|oracle|cockroach\w*", re.IGNORECASE)
TEXT = re.compile(r"'[^'\n]*'")  # What a column says by default may itself read like SQL.
EMBEDDED = re.compile(r"\bcreate\s+table\b", re.IGNORECASE)
STEPPED = re.compile(r"\bop\.(?P<how>create|drop|rename)_table\(\s*[\"'](?P<name>\w+)[\"'](?:\s*,\s*[\"'](?P<new>\w+)[\"'])?")
MOVES = re.compile(r"(?:^|/)(?:migrat\w*|alembic)/")  # Folders of steps, each of which speaks of tables that others made.


def spellings(name: str) -> set[str]:
    """How a model and its table may write one name: `OrderItem` and `order_items`, `Category` and `categories`."""
    own = re.sub(r"[\W_]", "", name.rpartition(".")[2]).lower()
    return {own, *(own.removesuffix(end) + more for end, more in (("s", ""), ("es", ""), ("ies", "y")) if own.endswith(end) and len(own) > len(end) + 1)}


def models(project: Project) -> Iterator[Way]:
    """The classes that Django keeps a table for, also through other classes of the project."""
    classes = []
    places: dict[tuple[str, int], tuple[list[str], bool]] = {}  # What each class is made from and whether it is a model by itself.
    for name, text in project.sources.code.items():
        if name.endswith(".py"):
            for match in CLASS.finditer(text):
                bases = [base.strip() for base in match["bases"].split(",")]
                own = any(MODEL.search(base) for base in bases) or "models." in text and not match["name"].endswith("Mixin") and bool(KEEPS.search(project.sources.read(name).block(match.start())))
                classes.append((match["name"], bases, name, match.start(), own))
                places[name, project.sources.line(name, match.start("name"))] = bases, own
    kept = {name for name, _, _, _, own in classes if own}
    while more := {name for name, bases, _, _, _ in classes if name not in kept and any(base.rpartition(".")[2] in kept for base in bases)}:
        kept |= more

    def follows(base: str, file: str, steps: int = 5) -> bool:
        """Whether a class that this file takes from another one of the project is a model there."""
        place = project.sources.place(base, file) if steps else None
        above, own = places.get((place[0], project.sources.line(*place)), ([], False)) if place else ([], False)
        return own or any(follows(one, place[0], steps - 1) for one in above)

    for name, bases, file, at, own in classes:
        code = project.sources.read(file)
        named = [base for base in bases if base.rpartition(".")[2] in kept - {name}] if not own else []
        if (own or named and (KEPT_IN.search(file) or any(follows(base, file) for base in named))) and not UNKEPT.search(block := code.block(at)):
            yield Way("table", f"table {name}", file, code.line(at), block)


def _in_order(name: str) -> list[int | str]:
    """What sorts `V2__orders.sql` in front of `V10__drop.sql`."""
    return [int(part) if number % 2 else part for number, part in enumerate(re.split(r"(\d+)", name))]


def _database(file: str) -> str:
    """The folder whose database a file of SQL is about, without those that only sort such files."""
    parts = list(PurePosixPath(file).parts[:-1])
    while parts and SORTS.fullmatch(parts[-1]):
        parts.pop()
    return "/".join(parts)


def written(project: Project) -> Iterator[Way]:
    """The tables that SQL makes, in files of its own and in the strings of code."""
    made: dict[str, dict[str, Way]] = {}  # By name, then by the database it stands in.

    def home(name: str, database: str) -> str | None:
        """The database in which a table of this name stands already: this one, or one whose folder lies above or below."""
        return next((home for home in made.get(name.lower(), ()) if not home or not database or f"{home}/".startswith(f"{database}/") or f"{database}/".startswith(f"{home}/")), None)

    def take(name: str, database: str) -> Way | None:
        found = home(name, database)
        return made[name.lower()].pop(found) if found is not None else None

    sources = project.sources
    files = sorted((name for name in project.names if name.endswith(".sql") and not _recognize_tests.is_test_path(name) and not UNDO.search(name)), key=_in_order)
    inside = [name for name, text in sources.code.items() if not name.endswith((".sql", ".tsx", ".jsx", ".vue", ".svelte", ".astro")) and EMBEDDED.search(text) and not MOVES.search(name)]
    for name in [*files, *inside]:
        text, database = project.text(name), _database(name)
        if name in files:
            text = TEXT.sub(lambda match: " " * len(match[0]), text)
        down = DOWN.search(sources.text(name)) if name.endswith(".sql") else None
        for match in STEP.finditer(text, 0, down.start() if down else len(text)):
            own, new = _own(match["made"] or match["old"] or match["was"] or ""), _own(match["new"] or match["now"] or "")
            if name in inside and (not match["made"] or home(own, database) is not None):
                continue  # What code drops and makes again it still keeps.
            if match["made"]:
                take(own, database)
                way = Way("table", f"table {own}", name, text.count("\n", 0, match.start()) + 1, text[match.start():match.start() + 2000].partition(";")[0])
                made.setdefault(own.lower(), {})[database] = way
            elif new and (way := take(own, database)):
                new = new if "." in new or "." not in own else f"{own.rpartition('.')[0]}.{new}"
                made.setdefault(new.lower(), {})[database] = way._replace(name=f"table {new}")
            for one in re.split(r"\s*,\s*", match["dropped"] or ""):
                if named := re.match(_NAME, one):
                    take(_own(named[0]), database)
    yield from (way for there in made.values() for way in there.values())


def _own(name: str) -> str:
    """A table's name without its quotes and without the schema that every database begins with."""
    parts = [part.strip("\"`[]") for part in re.findall(_ID, name)]
    return ".".join(part for number, part in enumerate(parts) if number == len(parts) - 1 or part.lower() not in ("public", "dbo", "main"))


def tables(project: Project) -> Iterator[Way]:
    yield from models(project)
    yield from written(project)


def only_in_steps(project: Project, ways: list[Way]) -> list[str]:
    """The tables that all steps of Alembic leave and none of these ways in stands for."""
    left: Counter[str] = Counter()
    for name in project.names:
        if name.endswith(".py") and MOVES.search(name) and STEPPED.search(project.sources.text(name)):
            text = project.text(name)
            back = re.search(r"^def downgrade\b", text, re.MULTILINE)
            for step in STEPPED.finditer(text, 0, back.start() if back else len(text)):
                left[step["name"]] += 1 if step["how"] == "create" else -1
                left[step["new"] or ""] += step["how"] == "rename"
    listed = {spelling for way in ways if way.kind == "table" for spelling in spellings(way.label.removeprefix("table "))}
    return sorted(name for name, times in left.items() if name and times > 0 and not listed & spellings(name))


def without_doubles(ways: list[Way]) -> list[Way]:
    """These ways in, without the tables that SQL or a migration makes for a model that is listed already, each once however many steps name it."""
    ways = [way for way in ways if way.kind != "table" or not way.file.endswith(".py") or not MOVES.search(way.file)]  # Alembic's steps copy the models that they need.
    own = {id(way): way.name.removeprefix("table ") for way in ways if way.kind == "table"}
    sql = {id(way) for way in ways if way.kind == "table" and STEP.match(way.text)}
    steps = sql | {id(way) for way in ways if way.kind == "table" and MOVES.search(way.file)}
    listed = {spelling for number, name in own.items() if number not in steps for spelling in spellings(name)}
    times = Counter(name.rpartition(".")[2].lower() for number, name in own.items() if number in sql)
    first: dict[tuple[str, str], int] = {}
    for way in sorted((way for way in ways if id(way) in steps - sql), key=lambda way: _in_order(way.file)):
        first.setdefault((own[id(way)], _database(way.file)), id(way))
    return [way for way in ways if id(way) not in steps or (id(way) in sql or id(way) in first.values())
            and (not listed & spellings(own[id(way)]) or "." in own[id(way)] and times[own[id(way)].rpartition(".")[2].lower()] > 1)]
