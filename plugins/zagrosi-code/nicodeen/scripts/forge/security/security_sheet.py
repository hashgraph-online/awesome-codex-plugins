"""Keep one answer for each way into a project, and say which are missing, unproven or older than the code.

The sheet is the report a person reads: a Markdown table in a folder that Git ignores, since it can name open holes."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any, NamedTuple

from ..core import policy as _policy
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage

if TYPE_CHECKING:
    from .security_data import Table
    from .caller_checks import Door
    from .project_code import Sources

FOLDER = "security"
NAME = "check.md"
COLUMNS = ["Way in", "Where", "Verdict", "Shown by"]
PROVEN = ("refused", "fixed")
SAID = ("public", "harmless", "unseen")
VERDICTS = (*PROVEN, *SAID, "open")
ADDED = "added"  # A row a person or an agent wrote, for a way in the scan does not know.
SHARED = ("", "")  # Where the state keeps the checks that stand in front of several doors, in place of a name and a file.
STATE = re.compile(r"<!-- nicodeen-security ([\[{].*[\]}]) -->")
LINES = re.compile(r":(\d+)(?:, \d+)*(?: #\d+)?$")
CITED = re.compile(r"(?P<path>[\w@.()\[\]/-]*[\w\]]\.\w+)(?::(?P<line>\d+))?")
HEADER = """# Security check

One row for each way in. Write a verdict and what shows it, then run the command again. It keeps your answers and notes, adds what is new and asks again
about code that changed. Add a row yourself for a way in it cannot see, with the file that answers there under Where.

- `refused`: a stranger and another customer were turned away. Name the test, such as `tests/access.test.ts:12`.
- `fixed`: it was open, and a test now fails without the fix. Name the test. For a secret, say who replaced it and when.
- `public`: meant for everyone. Say who decided.
- `harmless`: a lead that leads nowhere. Say why.
- `unseen`: could not be tried. Say what is missing.
- `open`: a hole that is still there."""


@dataclass(frozen=True)
class Row:
    """One way in: what it is called, where it stands now, and a fingerprint of the code that answers there."""
    name: str
    where: str
    fingerprint: str
    kind: str


class Answered(NamedTuple):
    """A row as the sheet holds it, with what the last run saved about it."""
    name: str
    where: str
    verdict: str
    shown: str
    fingerprint: str = ""
    answer: str = ""
    kind: str = ADDED


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def rows(doors: list[Door], tables: list[Table], findings: list[dict[str, Any]], sources: Sources) -> list[Row]:
    found, seen = [], Counter()
    for door in doors:
        where = f"{door.file}:{door.line}"
        seen[door.name, where] += 1  # Two of one name can stand on one line.
        found.append(Row(door.name, where + (f" #{count}" if (count := seen[door.name, where]) > 1 else ""), door.fingerprint, "door"))
    found += [Row(f"table {table.name}", f"{table.file}:{table.line}", table.fingerprint, "table") for table in tables if table.reached]
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for finding in findings:
        grouped.setdefault((finding["kind"], finding["file"]), []).append(finding)
    for (kind, file), same in grouped.items():
        lines = dict(enumerate(sources.text(file).split("\n"), 1))
        about = sorted(lines.get(row["line"], "") + row.get("fingerprint", "") for row in same)
        where = ", ".join(str(row["line"]) for row in same if row["line"])
        found.append(Row(kind, f"{file}:{where}" if where else file, _hash("\n".join(about)), "lead"))
    return found


def _plain(text: str) -> str:
    return " ".join(text.split())


def _cell(text: str) -> str:
    return _plain(text).replace("|", "\\|")


def _place(row: Row | Answered) -> tuple[str, str]:
    """What a way in is called, and in which file. Several can share both."""
    return _plain(row.name), LINES.sub("", _plain(row.where))


def _line(row: Row | Answered) -> int:
    return int(found[1]) if (found := LINES.search(row.where)) else 0


def _cells(line: str) -> list[str]:
    """The cells of a row. The last takes in what follows, as an answer can have bars of its own."""
    cells = line.strip().replace("\\|", "\0").removeprefix("|").removesuffix("|").split("|", len(COLUMNS) - 1)
    return [cell.strip("| ").replace("\0", "|") for cell in (*cells, *[""] * (len(COLUMNS) - len(cells)))]


def _read(text: str) -> tuple[str, list[Answered], str, list[str]]:
    """What someone wrote above the table, its rows, each with what the last run saved about it, what stands below, and the shared checks of that run."""
    lines, rows = STATE.sub("", text).split("\n"), []
    start = next((at for at, line in enumerate(lines) if _cells(line)[:3] == COLUMNS[:3]), len(lines))
    end = next((at for at in range(start, len(lines)) if not lines[at].lstrip().startswith("|")), len(lines))
    for name, where, verdict, shown in (_cells(line) for line in lines[start + 1:end] if line.strip("|-: ")):
        rows.append(Answered(name, where, verdict.strip("`* ").lower(), shown))
    above, below = ("\n".join(part).strip("\n") for part in (lines[:start], lines[end:]))
    found = STATE.search(text)
    try:
        saved = json.loads(found[1]) if found else []
    except ValueError:
        saved = []
    if isinstance(saved, dict):  # Older sheets gave all of one name in a file one answer, and nobody can say whose it was.
        names = Counter(map(_place, rows))
        rows = [row for row in rows if names[_place(row)] == 1]
        saved = [[row.name, row.where, *entry[:2], *(entry[2:] or ["door"])] for row in rows if (entry := saved.get(" in ".join(_place(row))))]
    about = {tuple(entry[:2]): entry[2:] for entry in saved if isinstance(entry, list) and all(isinstance(part, str) for part in entry)}
    return above, [Answered(*row[:4], *about.get((row.name, row.where), ())[:3]) for row in rows], below, about.get(SHARED, [])


def _matched(ways_in: list[Row], answered: list[Answered]) -> dict[int, Answered]:
    """The answer of each way in. Where several in a file share a name, it goes with the code, then in the order of their lines. When one of
    them came or went as well, none is guessed: they are asked about again, since a wrong guess calls an open door shut."""
    places: dict[tuple[str, str], tuple[list[int], list[Answered]]] = {}
    for index in sorted(range(len(ways_in)), key=lambda index: _line(ways_in[index])):
        places.setdefault(_place(ways_in[index]), ([], []))[0].append(index)
    for row in sorted(answered, key=_line):
        if _place(row) in places:
            places[_place(row)][1].append(row)
    found: dict[int, Answered] = {}

    def pair(now: list[int], before: list[Answered]) -> None:
        if len(now) == len(before):
            found.update(zip(now, before))

    for now, before in places.values():
        for code in dict.fromkeys(ways_in[index].fingerprint for index in now):
            pair([index for index in now if ways_in[index].fingerprint == code], [row for row in before if row.fingerprint == code])
        taken = [id(found[index]) for index in now if index in found]
        pair([index for index in now if index not in found], [row for row in before if id(row) not in taken])
    return found


def _by_hand(root: Path, answered: list[Answered], known: set[tuple[str, str]]) -> list[Row]:
    """The rows someone wrote for a way in the scan cannot see. A change to the file they name asks again."""
    found = []
    for row in answered:
        if row.name and row.kind == ADDED and _place(row) not in known:
            file = root / _place(row)[1]
            found.append(Row(row.name, row.where, _hash(file.read_text(encoding="utf-8", errors="replace")) if row.where and file.is_file() else "", ADDED))
    return found


def _wrong(root: Path, row: Row, verdict: str, shown: str) -> str | None:
    """Why an answer does not count yet."""
    if verdict not in VERDICTS:
        return f"`{verdict}` is no verdict: use {', '.join(VERDICTS)}"
    if verdict in SAID or row.kind == "lead":
        return None if verdict == "open" or len(shown.split()) > 1 else "say why in a few words"
    if verdict == "open":
        return None
    for match in CITED.finditer(shown):
        path = root / match["path"]
        if _recognize_tests.is_test_path(match["path"]) and path.is_file():
            count = len(path.read_bytes().splitlines())
            return f"{match['path']} has {count} lines" if match["line"] and int(match["line"]) > count else None
    return "name the test that shows it"


def update(root: Path, ways_in: list[Row], shared: list[dict[str, Any]]) -> dict[str, Any]:
    """Write the sheet for the code as it is now, and say what still wants an answer. `shared` are the checks that stand in front of several doors."""
    path = Path(_storage.ignored_folder(str(root / _policy.STATE_DIRS[0]), FOLDER)) / NAME
    above, answered, below, stood = _read(_storage.read_text(path) if path.exists() else "")
    stand = [check["fingerprint"] for check in shared]
    gone = Counter(stood) - Counter(stand)  # It may have closed any door, in whichever file, while a new one opens none.
    ways_in = ways_in + _by_hand(root, answered, {_place(row) for row in ways_in})
    matched, names = _matched(ways_in, answered), Counter(map(_place, ways_in))
    lines, state = [f"| {' | '.join(COLUMNS)} |", "|---|---|---|---|"], [[*SHARED, *stand]] if stand else []
    report: dict[str, Any] = {"path": path.relative_to(root).as_posix(), "rows": len(ways_in), "unanswered": [], "changed": [], "unproven": [], "open": [], "unseen": []}
    for index, row in enumerate(ways_in):
        title = f"{row.name} in {row.where if names[_place(row)] > 1 else _place(row)[1]}"
        before = matched.get(index, Answered(row.name, row.where, "", ""))
        verdict, shown = before.verdict, before.shown
        # An answer that stood at the last run was about the code of that run; one written since is about today's.
        if verdict and before.answer == _hash(verdict + shown) and (before.fingerprint != row.fingerprint or gone and row.kind == "door"):
            report["changed"].append(title)
            verdict = shown = ""
        elif not verdict:
            report["unanswered"].append(title)
        elif why := _wrong(root, row, verdict, shown):
            report["unproven"].append(f"{title}: {why}")
        elif verdict in ("open", "unseen"):
            report[verdict].append(title)
        state.append([_plain(row.name), _plain(row.where), row.fingerprint, _hash(verdict + shown), row.kind])
        lines.append(f"| {_cell(row.name)} | {_cell(row.where)} | {_cell(verdict)} | {_cell(shown)} |")
    report["complete"] = not any(report[kind] for kind in ("unanswered", "changed", "unproven", "open"))
    kept = json.dumps(state).replace("--", "-\\u002d")  # Two dashes would end the comment.
    body = "\n".join([above or HEADER, "", *lines, "", *([below, ""] if below else []), f"<!-- nicodeen-security {kept} -->", ""])
    _storage.write_bytes(path, body.encode())
    return report


def lines(report: dict[str, Any] | None) -> list[str]:
    if not report:
        return []
    out = ["", f"{report['path']}: {report['rows']} ways in, " + ("each with an answer." if report["complete"] else "not finished.")]
    for kind, title in (("open", "Still open"), ("changed", "Changed since the answer: try again"), ("unanswered", "No answer yet"), ("unproven", "Not shown yet"), ("unseen", "Could not be tried")):
        if rows := report[kind]:
            out += [f"{title} ({len(rows)})", *(f"  {row}" for row in rows[:20]), *([f"  and {len(rows) - 20} more"] if len(rows) > 20 else [])]
    return out
