"""Say before an edit who uses the files, what covers them and what a rollout has to mind, with what could not be traced."""
from collections.abc import Iterable
from difflib import get_close_matches
import os
from pathlib import Path, PurePosixPath
import re
from typing import Any
import unicodedata

from ..changes import change_range, change_snapshot, impact, integrity, leftovers, module_names, path_kinds, provenance
from ..core import models, output, recognize_tests, storage, wording
from ..packages import package_files
from ..project import features, handover, lesson_commands, lessons, rule_scope
from ..pull_requests import pr_split
from ..team import team, team_state
from . import declared_packages

MOST = {"callers": 12, "tests": 12, "workloads": 5, "features": 5, "notes": 3, "lessons": 5}  # Named of each unless --all is given; the rest is counted.
EXAMPLES = 5
FILES, CALLERS = 4, 5  # Code files that a lean change edits, and that import what it edits, at most.
# What a rollout has to mind for each kind of path. The kinds are those that sort the open pull requests.
ROLLOUT = {
    "sign-in or permissions": "Check who may do what before and after, for each existing caller.",
    "payments": "Check amounts, existing callers and a payment that is under way.",
    "database schema": "Check the order of the migration, the way back, and that the version now running still works with it.",
    "CI or deployment": "Check where it deploys, in which order, and the way back.",
    "dependencies": "Check version limits, the build and a fresh installation.",
}
DEEP = ("sign-in or permissions", "payments", "database schema")
# Files that say how a project is built, beside the manifests and lockfiles that `package_files` knows.
BUILDS = re.compile(r"(?:^|/)(?:CMakeLists\.txt|Makefile|build\.sbt|settings\.gradle(?:\.kts)?|conanfile\.(?:py|txt)|vcpkg\.json|pnpm-workspace\.yaml|[^/]+\.(?:cabal|gemspec|lock|versions\.toml))$")
PROSE = (".md", ".mdx", ".rst", ".txt")
WORKLOAD = re.compile(r"(?<![a-z0-9])(?:bench(?:mark)?s?|perf|workloads?)(?![a-z0-9])", re.IGNORECASE)


def _namesakes(path: str, names: Iterable[str]) -> list[str]:
    """The tests or benchmarks that go by a module's name, as tests/test_orders.py and bench/orders.py do for src/orders.py. Where many
    folders use the name, as main.py, theirs must be the same but for those like src and tests."""
    def folders(name: str) -> set[str]:
        return {*PurePosixPath(name).parent.parts} - pr_split.PLACES

    subject, common = pr_split._subject(path)
    plain = {name: WORKLOAD.sub("", name).strip("/") for name in names if name != path}
    return [name for name, bare in plain.items() if pr_split._subject(bare)[0] == subject
            and (folders(bare) == folders(path) if common else pr_split._belongs(bare, path))]


def _examples(index: impact.Index, accepted: dict[str, str], files: list[str]) -> list[dict[str, Any]]:
    """The accepted modules beside the edited ones, those that most files here import first."""
    folders, found = {*files, *(PurePosixPath(path).parent.as_posix() for path in files)}, []  # A folder may be named itself.
    for path, text in accepted.items():
        if path in files or recognize_tests.is_test_path(path) or PurePosixPath(path).parent.as_posix() not in folders:
            continue
        try:
            names = module_names.offered(path, text, own=True)
        except module_names.UNPARSED:
            continue
        if names:
            found.append({"path": path, "symbols": names[:4], "imported_by": len({link.path for link, _ in index.incoming.get(path, ())})})
    return sorted(found, key=lambda item: (-item["imported_by"], item["path"]))[:EXAMPLES]


def _callers(index: impact.Index, sources: dict[str, str], files: list[str], gaps: list[str]) -> tuple[dict[str, dict[str, Any]], set[str]]:
    """The files that use an edited one, by path, and the edited ones that are used."""
    callers: dict[str, dict[str, Any]] = {}
    used = set()
    for path in files:
        if path not in sources:
            continue
        text, passed_on = sources[path], any(link.name == "*" and link.kind in ("import", "reexport") for link, _ in index.incoming.get(path, ()))
        try:
            offered, whole = module_names.offered(path, text), not module_names.hides_names(path, text)
        except module_names.UNPARSED:
            offered, whole = [], False
        if passed_on and not whole:
            gaps.append(f"Not every name that {path} offers is known, so a file that gets one through the wildcard of another module is not listed.")
        loads = {link.path for link, _ in index.incoming.get(path, ()) if link.kind == "dynamic"
                 and (PurePosixPath(link.path).stem == "index" or "export" in sources[link.path].split("\n")[link.line - 1])}
        if loads:
            gaps.append(f"{wording.some(sorted(loads))} may hand on what it loads from {path}, so look who uses that.")
        for row in index.importers(path, offered):
            used.add(path)
            known = callers.setdefault(row["path"], row | {"uses": []})
            known["uses"] += [name for name in row["uses"] if name not in known["uses"]]
            known["confidence"] = "static" if "static" in (known["confidence"], row["confidence"]) else "uncertain"
    return callers, used


def _builds(path: str) -> bool:
    """Whether a file says what the project takes from others, or how it is built."""
    return bool(package_files.manifest(path) or package_files.lockfile(path) or package_files.other(path) or BUILDS.search(path))


def _why_unknown(root: Path, path: str, accepted: set[str], index: impact.Index, sure: bool) -> str | None:
    """Why nobody can say who uses a file that no import leads to; None where that is no question. It is `sure` when no import was left unread."""
    if not os.path.lexists(root / path) and path not in accepted:
        return "Not in this project, so nothing was traced"
    if (root / path).is_dir():
        return "A folder, so name the files in it to have them traced"
    if recognize_tests.is_test_path(path) or path.endswith(PROSE) or _builds(path):
        return None
    if index.scripts.offered(path):
        return "Named by a package.json, so whoever uses the package may use it"
    if path in index.files and not path.endswith(".json"):
        return ("No file that was read imports it, so search for what starts it or loads it by name" if sure
                else "No import that could be read leads to it, but not every one could, so search for its name")
    return ("A link, or no UTF-8 text, so not traced" if PurePosixPath(path).suffix in change_snapshot.SOURCE_SUFFIXES
            else "Not traced, as only imports in Python, JavaScript and TypeScript are read")


def _rollout(files: list[str]) -> list[dict[str, Any]]:
    kinds = {path: {*path_kinds.risks_of(path), *(["dependencies"] if _builds(path) else [])} for path in files if not recognize_tests.is_test_path(path)}
    rows = [{"kind": kind, "files": [path for path in kinds if kind in kinds[path]], "note": note} for kind, note in ROLLOUT.items()]
    return [row for row in rows if row["files"]]


def _depth(files: list[str], callers: list[dict[str, Any]], rollout: list[dict[str, Any]], unknown: list[str]) -> tuple[str, str]:
    """The depth to suggest, and why. It is advice: lean unless what is edited, or how much imports it, says otherwise."""
    if risky := [f"{wording.some(row['files'], 3)} ({row['kind']})" for row in rollout if row["kind"] in DEEP]:
        return "deep", f"By their paths, these need care: {'; '.join(risky)}."
    code = [path for path in files if PurePosixPath(path).suffix in integrity.CODE_SUFFIXES and not recognize_tests.is_test_path(path)]
    if len(code) > FILES:
        return "standard", f"{len(code)} code files change."
    if len(callers) > CALLERS:
        sure = all(row["confidence"] == "static" for row in callers)
        return "standard", f"{len(callers)} code files import what changes{'' if sure else ' or may do so'}."
    if unknown:
        return "lean", f"Few files change, but who uses {wording.some(unknown, 3)} is unknown."
    return "lean", f"Few files change{', few import them' if callers else ''} and no path speaks of money, sign-in or stored data."


def _board(root: Path, gaps: list[str]) -> list[dict[str, Any]]:
    """The sessions on the team board as this computer last saw it."""
    try:
        if not team.configured(root):
            return []
        gaps.append("Reservations are those that this computer last saw. Run team status for the current ones.")
        with team.workspace(root) as context:
            return team.roster(team._observe(context, offline=True))["sessions"]
    except (OSError, models.TeamError) as exc:
        gaps.append(f"The team board cannot be read, so check the reservations before you edit: {exc}")
        return []


def _features(root: Path, affected: set[str], gaps: list[str]) -> list[str]:
    try:
        return [row["name"] for row in features._load_map(root)[0] if affected.intersection(features._sources(row))]
    except (OSError, ValueError) as exc:
        gaps.append(f"The feature map cannot be read: {exc}")
        return []


def _folded(name: str) -> str:
    """A name without its letter case, and with each accent in its letter."""
    return unicodedata.normalize("NFC", name).casefold()


def _as_listed(root: Path, path: str, names: dict[str, str]) -> str:
    """The name that Git has for a file, which a Mac or Windows also opens as Orders.py when it is orders.py."""
    name = names.get(_folded(path), path)
    return name if name != path and all(os.path.exists(root / one) for one in (path, name)) and (root / name).samefile(root / path) else path


def _notes(root: Path, files: list[str], most: int | None, gaps: list[str]) -> tuple[list[dict[str, Any]], int]:
    try:
        return handover.told(root, files, most, gaps)
    except (OSError, ValueError) as exc:
        gaps.append(f"The notes of earlier sessions cannot be read: {exc}")
        return [], 0


def _brief(root: Path, given: list[str], base: str | None, most: dict[str, int | None]) -> dict[str, Any]:
    current = rule_scope.scope(None, root, None, "", given)
    working, gaps = change_snapshot.read(root, only=change_snapshot.is_source), []
    names = {_folded(name): name for name in working.listed}
    files = current.touched = list(dict.fromkeys(path if path in working.listed else _as_listed(root, path, names) for path in current.touched))
    start = change_range.start_of(root, base)
    accepted = change_snapshot.read(root, start.commit, only=change_snapshot.is_source) if start.tip else change_snapshot.Snapshot("")
    trusted, sources = accepted.sources(), working.sources()
    # What is edited stays in, also a file that is deleted already or that Git ignores, so that whoever imports it is found.
    ignored = change_snapshot.Snapshot("", {path: (root / path).read_bytes() for path in files if path not in working.listed
                                            and change_snapshot.is_source(PurePosixPath(path)) and (root / path).is_file()})
    sources |= {path: text for path, text in (trusted | ignored.sources()).items() if path in files and path not in sources}
    index = impact.Index(sources, [], declared_packages.declared(root, working.listed) if any(path.endswith(".py") for path in files) else ())
    found, used = _callers(index, sources, files, gaps)
    sparse = (provenance.git(root, "config", "--bool", "--get", "core.sparseCheckout", check=False) or "").strip() == "true"
    unread = change_snapshot.unread(root, working.listed)

    def sure(path: str) -> bool:
        """Whether every import was read that may lead to a file."""
        python = path.endswith(".py")
        return not (sparse or working.gaps or working.unread or unread[python] or index.doubts(python)
                    or any(name != path and name.endswith(".py") == python for name in index.unread))

    unknown = {path: why for path in files if path not in used and (why := _why_unknown(root, path, accepted.listed, index, sure(path)))}
    like = {name for path in unknown if not os.path.lexists(root / path) for name in get_close_matches(path, working.listed, 1, 0.8)}
    gaps = [*(f"{why}: {wording.some([path for path in unknown if unknown[path] == why])}." for why in dict.fromkeys(unknown.values())),
            *([f"There is {wording.some(sorted(like))}: check the spelling."] if like else []),
            *(doubt for python in sorted({path.endswith(".py") for path in unknown if path in sources}) for doubt in index.doubts(python)), *gaps]
    if start.note or not start.tip:
        gaps.append(start.note if start.tip else "No accepted branch is known here, so nothing is shown as an example. Name one with --base.")
    gaps += change_snapshot.not_searched([name for python in sorted({path.endswith(".py") for path in files if path in sources}) for name in unread[python]])
    if sparse:
        gaps.append("This is a sparse checkout, so nothing outside it was read.")
    sessions = _board(root, gaps)

    def peers(path: str) -> list[str]:
        try:
            return [row["name"] for row in sessions if team_state.paths_cover(row["paths"], [path])]
        except models.TeamError:  # Not every system can have the name.
            gaps.append(f"{path}: cannot compare this path with team reservations.")
            return []

    reserved = {path: names for path in files if (names := peers(path))}
    others = [row | ({"reserved_by": names} if (names := peers(path)) else {}) for path, row in sorted(found.items()) if path not in files]
    callers = sorted((row for row in others if not recognize_tests.is_test_path(row["path"])), key=lambda row: row["confidence"])
    tests = {path: "edited" for path in files if recognize_tests.is_test_path(path)}
    tests |= {row["path"]: why for sure, why in (("static", "imports it"), ("uncertain", "may import it")) for row in others
              if row["confidence"] == sure and recognize_tests.is_test_path(row["path"])}
    named = sorted(filter(recognize_tests.is_test_path, working.listed))
    tests |= {name: "has its name" for path in files for name in _namesakes(path, named) if name not in tests}
    measured = sorted(filter(WORKLOAD.search, working.listed))
    rollout = _rollout(files)
    depth, reason = _depth(files, callers, rollout, list(unknown))
    learned, warnings, _ = lessons.loadable(root)
    titles = {(lesson["source"], lesson["line"]): lesson["title"] for lesson in learned}
    notes, kept = _notes(root, files, most["notes"], gaps)
    parts = {"callers": callers, "tests": [{"path": path, "why": why} for path, why in tests.items()],
             "workloads": list(dict.fromkeys([*(name for name in measured if name in found), *(name for path in files for name in _namesakes(path, measured))])),
             "features": _features(root, {*files, *found}, gaps),
             "lessons": [{"title": titles[row["source"], row["line"]], "source": f"{row['source']}:{row['line']}"}
                         for row in lesson_commands.matching_lessons(learned, current)]}
    shown = {name: rows[:most[name]] for name, rows in parts.items()}
    more = {name: len(rows) - len(shown[name]) for name, rows in parts.items()} | {"notes": kept - len(notes)}
    gaps = list(dict.fromkeys([*gaps, *index.gaps, *(gap for side in (accepted, working, ignored) for gap in side.gaps + side.unread), *warnings]))
    return {"success": True, "files": files, "depth": depth, "reason": reason, "base": start.commit if start.tip else None,
            "reserved": reserved, **shown,
            "examples": _examples(index, trusted, files), "rollout": rollout, "notes": notes,
            "more": {name: count for name, count in more.items() if count > 0},
            "gaps": leftovers.few(gaps, 5 if any(most.values()) else len(gaps))}


def _note(row: dict[str, Any]) -> list[str]:
    return [f"{row['branch'] or 'no branch'}, saved {row['saved'][:16].replace('T', ' ')}: {row['path']}",
            *([f"  names {wording.some(row['names'])}"] if row["names"] else []), *([f"  for: {row['goal']}"] if row["goal"] else []),
            *([f"  decided: {row['decided']}"] if row["decided"] else []), *([f"  {handover.passed_then(row['checked'], row['here'])}"] if "checked" in row else [])]


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"]:
        return [report["error"]]
    lines = [f"Suggested depth: {report['depth']}. {report['reason']}"]

    def part(title: str, name: str, rows: Iterable[str]) -> None:
        if report[name]:
            more = report["more"].get(name)
            lines.extend(["", title, *(f"  {row}" for row in rows), *([f"  and {more} more, which --all names"] if more else [])])

    part("Reserved", "reserved", (f"{path} by {', '.join(names)}" for path, names in report["reserved"].items()))
    part("Used by", "callers", (f"{row['path']}:{row['line']}" + (f" uses {wording.some(row['uses'], 3)}" if row["uses"] else "")
                                + (" (uncertain)" if row["confidence"] != "static" else "")
                                + (f", reserved by {', '.join(row['reserved_by'])}" if "reserved_by" in row else "") for row in report["callers"]))
    part("Tests", "tests", (f"{row['path']} ({row['why']})" for row in report["tests"]))
    part("Benchmarks", "workloads", report["workloads"])
    part("Features on the map", "features", report["features"])
    part("Accepted examples beside it", "examples", (f"{row['path']}: {', '.join(row['symbols'])} (imported by {wording.plural(row['imported_by'], 'file')})"
                                                     for row in report["examples"]))
    part("For the rollout", "rollout", (f"{wording.some(row['files'], 3)} ({row['kind']}): {row['note']}" for row in report["rollout"]))
    part("Notes of earlier sessions", "notes", (line for row in report["notes"] for line in _note(row)))
    part("Lessons that match", "lessons", (f"{row['title']} ({row['source']})" for row in report["lessons"]))
    part("Not covered", "gaps", report["gaps"])
    return lines


def run(args) -> int:
    try:
        root = provenance.repo_root(target := storage.resolve_path(args.target_dir))
        folder = root / provenance.git(target, "rev-parse", "--show-prefix").rstrip("\n")  # As Git writes it, where a disk takes Src for src.
        report = _brief(root, [str(folder / name) for name in args.files], args.base, dict.fromkeys(MOST) if args.all else MOST)
    except (OSError, ValueError, RecursionError, rule_scope.RuleError) as exc:
        report = {"success": False, "error": str(exc)}
    return output.print_json(wording.shown(report), 0 if report["success"] else 1, text=_text)
