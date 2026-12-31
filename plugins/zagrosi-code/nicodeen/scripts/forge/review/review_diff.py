"""Plan-free review of local edits or a pinned pull request. Never publish a review."""
from __future__ import annotations

import ast
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from ..changes import change_range, change_snapshot, impact, integrity, module_names
from ..changes.provenance import commit_id, git, repo_root
from ..core import output
from ..core.command_args import command
from ..core.models import TeamError
from ..core.throwaway import ThrowawayFolder
from ..core.wording import plural, shell_command, some
from ..team import team
from ..testing import project_copy, python_in_copy
from . import reading_order

# Characters of JSON for what calls the code of one part, its gaps and what a check printed, beside `reading_order.ROOM`.
CALLERS, GAPS, PRINTED = 3000, 1800, 2400
CHECKS = 100  # Names whose callers are looked up for one part.
MOST = 5  # Callers named of one name, and findings of one file.


def _impact_lines(result):
    lines = [f"{result['path']} · {result['symbol']}"]
    for caller in result["callers"]:
        peers = ", ".join(peer["name"] for peer in caller["peers"])
        lines.append(f"- {caller['path']}:{caller['line']} ({caller['confidence']})"
                     + (f" · reserved by {peers}" if peers else ""))
    return lines + [f"Check manually: {gap}" for gap in result["gaps"]]


def impact_command(args):
    try:
        root = repo_root(Path(args.target_dir))
        snapshot = change_snapshot.read(root, only=change_snapshot.is_source)
        files = snapshot.sources()
        if args.source not in files or not args.symbol.strip():
            raise ValueError("Supply a repository-relative source file and a nonempty symbol.")
        try:
            sessions = team.roster(team.read_context(root))["sessions"]
        except (OSError, TeamError):
            sessions = []
            snapshot.gaps.append("Team reservations are unavailable. Confirm ownership before editing.")
        result = impact.analyze(files, args.source, args.symbol, sessions)
        unread = change_snapshot.unread(root, snapshot.listed)[args.source.endswith(".py")]
        result["gaps"] += change_snapshot.not_searched(unread) + snapshot.gaps + snapshot.unread
        return output.print_json({"success": True, **result}, text=_impact_lines)
    except (OSError, ValueError, RecursionError) as exc:
        return output.print_json({"success": False, "error": str(exc)}, 1)


def _sides(root, base, head, *, whole=False):
    """Both sides of the change, and by the reason what it changed that neither holds as a file: submodules, and links that lead nowhere here."""
    rows = git(root, "-c", "diff.autoRefreshIndex=true", "diff", "--raw", "--no-abbrev", "-z", "--no-renames", "--ignore-submodules=dirty", base, *([head] if head else []), "--").split("\0")
    before, after = change_snapshot.compare(root, base, head, whole=whole)
    extra = {name: "" for name in after.listed - before.listed if after.content(name) is None}
    modules, unread = [], [f"{name} (new)" for name in extra]
    for row, name in zip(rows[::2], rows[1::2]):
        old, new = row[1:7] == "160000", row[8:14] == "160000"
        if old or new:
            modules.append(f"{name} ({'at another commit' if old and new else 'gone' if old else 'new'})")
        elif row[-1] == "D" and before.content(name) is None:
            unread.append(f"{name} (gone)")
        elif row[-1] != "D" and name in before.listed and after.content(name) is None:
            unread.append(name)
        else:
            continue
        # Raw worktree diffs use zeros for the destination. Ask Git for the checkout's actual gitlink.
        if new and not head and not row.split()[3].strip("0"):
            row = git(root, "--literal-pathspecs", "diff", "--no-ext-diff", "--no-textconv", "--submodule=short",
                      "--ignore-submodules=dirty", base, "--", name)
        extra[name] = row
    apart = {why: names for why, names in ((reading_order.MODULE, modules), (reading_order.UNREAD, unread)) if names}
    return before, after, apart, extra


def _snapshots(root, args, gaps):
    """What `_sides` says. What others added to its base since the change began is none of it."""
    if args.pr is None:
        if args.head and commit_id(root, args.head) is None:
            raise ValueError(f"{args.head} names no commit here.")
        start = change_range.start_of(root, args.base or "HEAD", args.head or "HEAD")
        gaps += [start.note] if start.note else []
        return _sides(root, start.commit, args.head, whole=bool(args.argv))
    if args.pr < 1 or not args.base or not re.fullmatch(r"[\w.-]+", args.remote) or args.remote.startswith("-"):
        raise ValueError("Review a positive PR number with its target branch after --base and a named remote.")
    git(root, "check-ref-format", "refs/heads/" + args.base)
    url = git(root, "remote", "get-url", args.remote).strip()
    if Path(url).is_dir():
        url = str(Path(url).resolve())
    elif not re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)[\w.-]+/[\w.-]+/?", url):
        raise ValueError("Use a GitHub remote or local mirror, or review fetched revisions using --head.")
    # Fetch both names in a single negotiation. No FETCH_HEAD, ref, object or checkout in the source changes.
    with ThrowawayFolder(prefix="nicodeen-pr-") as directory:
        scratch = Path(directory)
        git(scratch, "init", "--bare", "--template=")
        git(scratch, "fetch", "--no-tags", "--no-recurse-submodules", "--", url,
            f"refs/heads/{args.base}:refs/heads/base", f"refs/pull/{args.pr}/head:refs/heads/proposal", timeout=120)
        common = git(scratch, "merge-base", "base", "proposal").strip()
        return _sides(scratch, common, "proposal")


def _definitions(text):
    names = {}
    for node in module_names.parsed(text).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names[node.name] = node
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name != "*":
                    names[alias.asname or alias.name] = node
    return names


def _guards(function):
    """The types that a function insists on, each alone or as one of several reasons to raise."""
    for node in function.body:
        if not isinstance(node, ast.If) or not any(isinstance(n, ast.Raise) for n in node.body):
            continue
        several = isinstance(node.test, ast.BoolOp) and isinstance(node.test.op, ast.Or)
        for reason in node.test.values if several else [node.test]:
            test = reason.operand if isinstance(reason, ast.UnaryOp) and isinstance(reason.op, ast.Not) else None
            if (isinstance(test, ast.Call) and isinstance(test.func, ast.Name) and test.func.id == "isinstance"
                    and len(test.args) == 2 and isinstance(test.args[0], ast.Name)):
                yield test.args[0].id, ast.unparse(test.args[1]), node.lineno


def _excerpt(text: str, limit: int = 180) -> str:
    """Keep generated identifiers and compound type expressions within a finding's display budget."""
    if len(text) <= limit and len(json.dumps(text)) <= limit + 2:
        return text
    prefix = text[:limit]
    while len(json.dumps(prefix)) > limit + 2:
        prefix = prefix[:len(prefix) // 2]
    return prefix + "…"


def _weakened_guards(path, name, old, new, source):
    remaining = {(var, kind) for var, kind, _ in _guards(new)}
    for var, kind, line in _guards(old):
        if (var, kind) in remaining:
            continue
        for call in ast.walk(new):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
                continue
            owner = call.func.value
            if isinstance(owner, ast.Name) and owner.id == var:
                label, method = _excerpt(kind), _excerpt(call.func.attr, 80)
                yield {"path": path, "line": call.lineno, "confidence": "candidate", "symbol": _excerpt(name),
                       "evidence": _excerpt(source.splitlines()[call.lineno - 1].strip()),
                       "reason": f"The {label} check at base line {line} {'is another one now' if any(var == other for other, _ in remaining) else 'was removed'}. "
                                 f"{_excerpt(name, 80)} can call {_excerpt(var, 80)}.{method}() on a different type.",
                       "check": f"Pass a non-{label} object with a recording {method} method. "
                                "Check the public error and zero calls."}
                break


def _inspect(file: reading_order.File) -> dict[str, bool] | None:
    """The names that this change may have altered for those who use them, and whether each is gone; None where Python cannot be read. Checks that
    the change dropped go to the file's findings."""
    if not file.path.endswith(".py"):
        old, new = module_names.exported(file.before), module_names.exported(file.after)
        said = set(re.findall(r"[\w$]+", "\n".join(line for line in file.patch if line[:1] in "+-")))
        return {name: name not in new for name in sorted({*old, *new}, key=lambda name: (name not in said, name))}
    try:
        old, new = _definitions(file.before), _definitions(file.after)
    except (SyntaxError, ValueError, RecursionError):
        return None
    names, dropped = {}, []
    for name, node in old.items():
        if name not in new or ast.dump(node) != ast.dump(new[name]):
            names[name] = name not in new
            if name in new and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and isinstance(new[name], type(node)):
                dropped.extend(_weakened_guards(file.path, name, node, new[name], file.after))
    file.findings = dropped[:MOST]
    # A long path is repeated for every candidate. Reserve room for the patch and the file record.
    while len(file.findings) > 1 and len(json.dumps(file.findings)) > reading_order.ROOM // 2:
        file.findings.pop()
    if len(dropped) > len(file.findings):
        file.findings[-1]["reason"] += f" So may {len(dropped) - len(file.findings)} more functions here."
    return names | dict.fromkeys(sorted(new.keys() - old.keys()), False)


def _few(places: list[str]) -> list[str]:
    return [*places[:MOST], *([f"{len(places) - MOST} more"] if len(places) > MOST else [])]


def _runs(link: impact.Link, path: str) -> bool:
    """Whether a script that imports this gets code of it: a declaration of types has none, and an ending such as .cjs has to be named."""
    special = re.search(r"\.(?:(d)\.[cm]?ts|[cm][jt]s)$", path)
    return not special or not special[1] and bool(re.search(r"\.[cm][jt]s$", link.module))


class _Users:
    """Who uses a name, before the change and after it."""

    def __init__(self, before: dict[str, str], now: dict[str, str]) -> None:
        self.files, self.indexes, self.gaps = {"before": before, "now": now}, {}, []
        self.old: dict[str, list[str]] = {}  # Where a file that moved or is gone is imported as before.

    def _index(self, side: str) -> impact.Index:
        if side not in self.indexes:
            self.indexes[side] = impact.Index(self.files[side], [])
        return self.indexes[side]

    def old_imports(self, files: list[reading_order.File], listed: set[str]) -> list[str]:
        """Note who imports a file that moved or is gone as before: who leads to it once it is put back, and for sure to no other module without it.
        Whether that still works is for the reader to say, as a package, a build or an installation may offer the name. The answer is what was not read."""
        gone = {name: file for file in files if file.status in "DR" and (name := file.was or file.path) in self.files["before"]}
        if not gone:
            return []
        python, scripts = {Path(name).stem for name in gone if name.endswith(".py")}, any(not name.endswith(".py") for name in gone)

        def may_import(path: str, text: str) -> bool:
            """In Python an import names the module, or the folder of a package. The settings of a script give a file any name."""
            return ("__init__" in python or not python.isdisjoint(re.findall(r"\w+", text))) if path.endswith(".py") else scripts

        put_back = {name: self.files["before"][name] for name in gone}
        back, now = impact.Index({path: text if may_import(path, text) else "" for path, text in self.files["now"].items()} | put_back, []), self._index("now")
        sure: Counter[impact.Link] = Counter()
        for path, links in now.incoming.items():
            for link, guess in links:
                sure[link] += _runs(link, path) * (1 if guess else 2)  # Where it may lead to one of two, it does lead to one.
        modules = {(link.path, link.line, link.local) for link in sure if link.kind == "namespace" and sure[link] > 1}

        def leads_on(link: impact.Link) -> bool:
            paths = now.modules if link.path.endswith(".py") else now.scripts
            return sure[link] > 1 or (link.path, link.line, link.local) in modules or bool(link.module) and not paths.outer(link.module)

        for name, file in gone.items():
            self.old[name] = [f"{path}:{line}" for path, line in sorted({(link.path, link.line) for link, _ in back.incoming[name] if link.path not in gone and not leads_on(link)})]
            file.left = _few(self.old[name])
        kinds = (*(change_snapshot.UNREAD[True] if python else ()), *(change_snapshot.UNREAD[False] if scripts else ()))
        return now.gaps + change_snapshot.not_searched(sorted(name for name in listed if f"/{name}".endswith(kinds)))

    def of(self, file: reading_order.File, name: str, gone: bool) -> dict[str, Any] | None:
        found: dict[str, list[str]] = defaultdict(list)
        for side, path in (("now", file.path), ("before", file.was or file.path)):
            if path not in self.files[side]:
                continue
            result = self._index(side).analyze(path, name)
            self.gaps += result["gaps"]
            still = {place.rpartition(":")[0] for places in (*found.values(), self.old.get(file.was or file.path, ())) for place in places}
            for row in result["callers"]:
                kind = "callers" if row["confidence"] == "static" else "possible"
                if side == "now" or row["path"] not in still:
                    found[kind if side == "now" else side].append(f"{row['path']}:{row['line']}")
        shown = {kind: _few(places) for kind, places in found.items()}
        return {"path": file.path, "symbol": name, **({"gone": True} if gone else {}), **shown} if shown else None

    def of_all(self, files: list[reading_order.File], names: dict[str, dict[str, bool] | None]) -> tuple[list[dict[str, Any]], list[str]]:
        """As many rows as one answer has room for, and the names that have none. Nobody calls a test."""
        rows, left, room, checks = [], [], CALLERS, 0
        for file in files:
            for name, gone in (names.get(file.path) or {}).items():
                if file.group in (reading_order.WEAKER, reading_order.TESTS) and name.lower().startswith("test"):
                    continue
                checks += 1
                row = self.of(file, name, gone) if checks <= CHECKS and room > 0 else None
                room -= len(json.dumps(row)) if row else 0
                if checks > CHECKS or room <= 0:
                    left.append(f"{name} in {file.path}")
                elif row:
                    rows.append(row)
        return rows, left


def _reproduce(root, base, head, changed, args, gaps):
    if args.argv[:1] != ["--"] or len(args.argv) < 2:
        raise ValueError("Supply the trusted reproduction command after --.")
    argv = args.argv[1:]
    with ThrowawayFolder(prefix="nicodeen-review-") as directory:
        folders = [Path(directory) / label for label in ("before", "after")]
        for folder, snapshot in zip(folders, (base, head)):
            snapshot.materialize(folder)
        shared, note = project_copy.keep_apart(root, argv, folders[0])
        before, after = (change_snapshot.probe(folder, argv, args.timeout, project=root, shared=shared, changed=changed) for folder in folders)
        note = python_in_copy.doubt(note, folders, changed)
    if note:
        gaps.insert(0, note)
    if before["returncode"] or before["timed_out"] or after["timed_out"]:
        gaps.insert(0, "Probe timed out or the baseline failed. The result cannot isolate a regression.")
    printed = (after["stderr"] or after["stdout"])[-PRINTED:]
    while len(json.dumps(printed)) > PRINTED:  # A box or an accent takes six characters.
        printed = printed[len(printed) // 20 + 1:]
    return {"before": before["returncode"], "after": after["returncode"],
            "timed_out": before["timed_out"] or after["timed_out"],
            "diagnostic": printed}


def _page(report: dict[str, Any]) -> list[str]:
    part = f", part {report['part']} of {report['parts']}" if "parts" in report else ""
    lines = [f"{report['base']} → {report['head']}", f"Review of {plural(report['file_count'], 'changed file')}{part}"]
    lines += [f"In the parts · {'; '.join(report['order'])}"] if "order" in report else []
    lines += [f"Read in this order · {some([row['path'] + ' (' + row['why'] + ')' for row in report['files']], 12)}"] if report["files"] else []
    lines += [f"Imports to check · {row.get('was', row['path'])} in {', '.join(row['imports_to_check'])}" for row in report["files"] if "imports_to_check" in row]
    lines += [f"Not shown · {left}" for left in report.get("not_shown", [])]
    for item in report["findings"][:5]:
        lines.append(f"- {item['path']}:{item['line']} ({item['confidence']}) {item['reason']} {item['check']}")
    if not report["findings"]:
        lines.append("No automatic findings. Review the patch and caller contracts manually.")
    for kind, label, limit in (("callers", "Linked callers", 8), ("possible", "Possible matches", 3), ("before", "Callers before the change alone", 3)):
        if places := sorted({place for row in report["impact"] for place in row.get(kind, []) if ":" in place}):
            lines.append(f"{label} · {some(places, limit)}")
    if probe := report["reproduction"]:
        lines.append(f"Probe exit codes before {probe['before']}, after {probe['after']}.")
    lines += [f"- Gap: {gap}" for gap in report["gaps"][:6]]
    if len(report["gaps"]) > 6:
        lines.append(f"See JSON for {len(report['gaps']) - 6} additional gaps.")
    return [*lines, "The patches are in the JSON, without --pretty." + (f" The part after this one: {report['next_command']}" if "next_command" in report else "")]


def _next(args, base: str, head: str, digest: str) -> str:
    """The command for the part after this one, of the very same change."""
    which = (["--pr", str(args.pr), "--base", args.base, "--remote", args.remote] if args.pr
             else ["--base", base, *(["--head", head] if args.head else [])])
    return shell_command(command("review-diff", "--target-dir", args.target_dir, *which, "--part", str(args.part + 1), "--digest", digest[:12]))


def _within(gaps: list[str], room: int) -> list[str]:
    """As many as there is room for, each once, and how many more there are."""
    shown = []
    for gap in (gaps := list(dict.fromkeys(gaps))):
        room -= len(json.dumps(gap))
        if room < 0:
            return [*shown, f"{len(gaps) - len(shown)} more gaps."]
        shown.append(gap)
    return shown


def _review(args) -> dict[str, Any]:
    root, about = repo_root(Path(args.target_dir)), []
    if args.pr and args.argv:
        raise ValueError("Remote PR code is read-only. Inspect and trust it before probing a local --head.")
    base, head, apart, extra = _snapshots(root, args, about)
    old, new = base.sources(), head.sources()
    told = change_snapshot.as_told(root, base, head)
    changed = base.differing(told)
    if not changed and not apart:
        if base.gaps or head.gaps:
            raise ValueError("Comparison incomplete. " + " ".join(_within(base.gaps + head.gaps, GAPS)))
        raise ValueError("No changed files found between the selected revisions.")
    files, others = reading_order.read(base, told, changed)
    # A file replacing a submodule or unreadable link has two explanations but only one path.
    file_count = len(changed | extra.keys()) - sum(bool(file.was) for file in files)
    users = _Users(old, new)
    unread = users.old_imports(files, head.listed)
    names = {file.path: _inspect(file) for file in files if change_snapshot.SOURCE_SUFFIXES & {Path(file.path).suffix, Path(file.was).suffix}}
    lost = sorted([*(file.was or file.path for file in files if file.status in "RD" and file.path not in names),
                   *(name.removesuffix(" (gone)") for held in others.values() for name in held if name.endswith(" (gone)"))])
    files = reading_order.in_order(files, others)
    apart = others | {why: sorted(held) for why, held in apart.items()}
    parts = reading_order.parts(files) or [[]]
    not_shown, names_of_all = reading_order.not_shown(apart, parts[0])
    # A binary edit or a change beyond a line's preview can leave every displayed page identical.
    pages = [[piece.shown() for piece in part] for part in parts]
    identity = [base.revision, head.revision, base.digest(), told.digest(), sorted(extra.items()), pages, not_shown, names_of_all]
    digest = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    if args.digest and not digest.startswith(args.digest):
        raise ValueError("The change is another one now than when you read its first part. Start again without --part and --digest.")
    count = len(parts) + len(names_of_all)
    if not 1 <= args.part <= count:
        raise ValueError(f"This change has {plural(count, 'part')}.")
    pieces = parts[args.part - 1] if args.part <= len(parts) else []
    not_shown = not_shown if args.part == 1 else [] if pieces else names_of_all[args.part - len(parts) - 1]
    here = [piece.file for piece in pieces if piece.number == 1]
    first, last = args.part == 1, args.part == count
    rows, left = users.of_all(here, names)
    reproduction = _reproduce(root, base, head, changed, args, about) if args.argv else None
    doubts = {
        "Who uses these is not listed here. In a checkout that holds the file, `impact --file FILE --symbol NAME` lists it:": left,
        "Python cannot be read in": [file.path for file in here if names.get(file.path, {}) is None],
        "Who uses these, which moved or are gone, is not looked up:": lost if first else [],
        "Callers are looked up in Python, JavaScript and TypeScript alone, not for": [
            file.path for file in here if file.path not in names and file.group <= reading_order.CODE and file.status not in "RD"],
        "Check imports and side effects, as no changed declaration was found in": [file.path for file in here if names.get(file.path) == {} and file.patch]}
    gaps = [*(["No check ran. Confirm each candidate with a targeted reproduction."] if first and not reproduction else []), *about,
            *(f"{doubt} {reading_order.some(held)}." for doubt, held in doubts.items() if held), *users.gaps, *(unread + base.gaps + base.unread + head.gaps + head.unread if first else [])]
    return {"success": True, "base": base.revision, "head": head.revision, "digest": digest, "file_count": file_count,
            **({"part": args.part, "parts": count} if count > 1 else {}),
            **({"order": reading_order.plan(parts, len(names_of_all))} if first and not last else {}),
            **({} if last else {"next_command": _next(args, base.revision, head.revision, digest)}),
            **({"not_shown": not_shown} if not_shown else {}),
            "files": [piece.shown() for piece in pieces], "findings": [item for file in here for item in file.findings], "impact": rows,
            "reproduction": reproduction, "gaps": _within(gaps, GAPS)}


def run(args):
    try:
        return output.print_json(_review(args), text=_page)
    except (OSError, ValueError, RecursionError, integrity.IntegrityError) as exc:
        return output.print_json({"success": False, "error": str(exc)}, 1)
