"""Note the areas of a codebase that is being taken over, and begin the list of one: `adopt area`.

It keeps the mechanical parts right, such as the manifest's row and the lines a spec repeats of it. What an area does is
for the agent to read and for the user to correct."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
import difflib
import glob
from pathlib import Path
import re
from typing import Any

from ..changes import provenance as _provenance
from ..core import markdown_layout as _markdown_layout
from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..install import hosts as _hosts
from ..project import projects as _projects
from ..project import rule_globs as _rule_globs
from . import adopt_survey as _survey
from . import adopt_ways as _ways
from . import adopted as _adopted
from . import observed as _observed
from .way import Way, owns, shares

BRIEF = """# What this product does today

Each line says what the product does, as its code and its tests show. None says that anyone asked for it.
"""
MANIFEST = """<!-- NICODEEN_META
{{"artifact_type": "project_manifest", "depth_mode": "lean", "source": "{source}"}}
END_NICODEEN_META -->
# This product, area by area

<!-- SPLIT_MANIFEST
END_MANIFEST -->

| Split | REQ | Depends on | Owns/boundary | Next command |
|---|---|---|---|---|

An area says what the code does today. What is to be built gets a row of its own, with a spec and `{plan}` as its next command.

- Execution order: areas in any order, then the units that change what they do.
- Parallel: several agents can each take over an area at the same time.
- Cross-cutting: behavior that several areas share belongs to the one that has its code.
"""
SPEC = """# {split}

What this part of the product does today. The sentences stand in [{source}](../{source}); this says where each behavior lives and what proves it.

Dependencies: none
Boundary: {boundary}
Observed: {commit}

## What it does

## Left out

## Odd behavior

| ID | What happens | Code | Ruling | In the user's words |
|---|---|---|---|---|
"""
SHOWN = 5


def _folder(target: Path, given: str | None) -> Path:
    """Where the list stands or shall stand: a project that nicodeen planned a part of takes its other parts too."""
    if given:
        folder = _storage.real_path(given)
        if not _storage.holds(_repository(target), folder):
            raise ValueError(f"{folder} lies outside this repository: the list belongs to the code.")
        return folder
    adopted = _adopted.folders(target) or _adopted.manifests(target)
    if len(adopted) > 1:
        raise ValueError(f"Name one with --planning-dir: {', '.join(map(str, adopted))}.")
    return adopted[0] if adopted else _folder(target, str(target / _adopted.DEFAULT))  # Its `docs` may be a link that leads elsewhere.


def _shared(target: Path, folder: Path) -> None:
    """Refuse a folder that Git ignores: the list would be on this computer alone."""
    kept = [(folder / name).relative_to(_repository(target)).as_posix() for name in ("requirements.md", _adopted.MANIFEST, "01-area/spec.md", f"01-area/{_observed.RECORD}")]
    if _adopted.in_git(target) and (hidden := _provenance.git(_repository(target), "check-ignore", "--", *kept, check=False)):
        raise ValueError(f"Git ignores {hidden.splitlines()[0].replace('01-area', 'AREA')}, so nobody else would get the list. Take that out of .gitignore, or name another folder with --planning-dir.")


def _repository(target: Path) -> Path:
    try:
        return _provenance.repo_root(target)
    except ValueError:
        return target


def _asked(names: list[str], covers: list[str]) -> dict[str, list[str]]:
    """Each area that was asked for, with what belongs to it: `cart=/api/cart,src/cart/**`, or one name and --covers."""
    asked = {}
    for name, equals, globs in (one.partition("=") for one in names):
        own = re.sub(r"[^a-z0-9]+", "-", re.sub(r"^\d{2}-", "", name.strip().lower())).strip("-")
        if not own or own in asked:
            raise ValueError(f"{own} is there twice." if own else "Give the area a name that a product person would use, such as sign-in.")
        if covers and (equals or len(names) > 1):
            raise ValueError("--covers is for one area. Name several as in 'cart=/api/cart,src/cart/**' 'sign-in=/login'.")
        asked[own] = list(dict.fromkeys(token.strip().strip("`") for token in (globs.split(",") if equals else covers)))
    return asked


def _covers(given: list[str], ways: list[Way], names: list[str]) -> list[str]:
    """The parts of a boundary, each of which has to cover something. The full name of a way in, such as `page /*`, is for
    that one alone, though it reads like a glob."""
    named = {way.label for way in ways}
    tokens = [(glob.escape(token) if "*" in token and token in named else token).replace("|", "?") for token in given]  # A | would end a cell of the manifest's table.
    for token in tokens:
        if not token or re.search(r"[`\n]", token):
            raise ValueError(f"{token!r} can't stand in a table: write a * for what it holds.")
        if not any(owns(token, way) for way in ways) and not any(_rule_globs.glob_match(token.rstrip("/"), name) for name in names):
            near = difflib.get_close_matches(token, [*{way.own if token.startswith("/") else way.label for way in ways}, *({name.rpartition("/")[0] for name in names} if "/" in token.strip("/") else ())], 3, 0.6)
            raise ValueError(f"{token} covers no way in and no file." + (f" Near it: {', '.join(near)}." if near else " adopt survey --all lists the names."))
    return tokens


def _begin(folder: Path) -> str:
    """The brief and the manifest, made where they are missing. Returns the brief's name."""
    if (source := _projects.requirement_source(folder)) is None:
        source = folder / "requirements.md"
        _storage.write_bytes(source, BRIEF.encode(), new_mode=0o644)
    if not _storage.has_record(folder / _adopted.MANIFEST):
        _storage.write_bytes(folder / _adopted.MANIFEST, MANIFEST.format(source=source.name, plan=_policy.skill_ref("plan")).encode(), new_mode=0o644)
    return source.name


def _headed(folder: Path, target: Path, source: str, own: str) -> None:
    """Give an area its heading in the brief, under which its sentences go."""
    title = own.replace("-", " ").capitalize()
    with _adopted.locked(target, "manifest"):
        text = (folder / source).read_bytes().decode("utf-8")
        lines, _ = _markdown_layout.markdown_visible_lines(text)
        if not any(heading and heading[1].strip().lower() == title.lower() for heading in map(_markdown_layout.atx_heading, lines)):
            end = "\r\n" if "\r\n" in text else "\n"
            _storage.write_bytes(folder / source, f"{text.rstrip()}{end * 2}## {title}{end}".encode())


def _command(split: str, base: str) -> str:
    skill = _policy.skill_ref("adopt")
    return f"Use ${skill} on {split} in {base}" if _hosts.detect_host() == "codex" else f"/{skill} {split} in {base}"


def _row(split: str, boundary: str, base: str, has: Iterable[str] = ()) -> dict[str, str]:
    return {"split": split, "requirements": ", ".join(has) or "none yet", "dependencies": "none", "boundary": boundary, "command": _command(split, base)}


def _spec(folder: Path, target: Path, split: str, source: str, boundary: str) -> None:
    commit = _adopted.commit(target)
    _storage.write_bytes(folder / split / "spec.md", SPEC.format(split=split, source=source, boundary=boundary, commit=commit[:12] if commit else _observed.WITHOUT_GIT).encode(), new_mode=0o644)
    _headed(folder, target, source, split[3:])


def _known(folder: Path, target: Path, split: str, ways: list[str]) -> None:
    """Note where the code is and which ways in there are, so that a later one is told as new."""
    with _adopted.locked(target, split):
        _observed.save(folder / split, target, {**_observed.load(folder / split), "ways": sorted(set(ways))})


def area(target: Path, given: str | None, names: list[str], covers: list[str], later: bool) -> dict[str, Any]:
    """Add areas, or begin the list of one that waits."""
    asked = _asked(names, covers)
    folder = _folder(target, given)
    target = _adopted.code_of(folder, target)
    _shared(target, folder)
    project, ways, _ = _ways.find(target)
    rows = {_adopted.split_name(row): row for row in _adopted.rows(folder)} if _storage.has_record(folder / _adopted.MANIFEST) else {}
    lost = {split[3:]: split for split in _adopted.lost(folder, [split for split, row in rows.items() if _projects.adopts(row)])}  # Their rows are gone or damaged, their lists are not.
    there = {split[3:]: split for split in rows if split not in lost.values()}
    held = {split: _observed.spans(row["boundary"]) for split, row in rows.items() if _projects.adopts(row)}
    taken = {token: split for split, tokens in held.items() if split[3:] not in asked for token in tokens}
    for own, tokens in asked.items():
        if own in there and there[own] not in held:
            raise ValueError(f"{there[own]} is a unit that was planned here: give the area another name.")
        if not tokens and own in lost:
            tokens = _observed.read(folder / lost[own]).boundary
        if not tokens and own not in there:
            raise ValueError("Say what belongs to it, as in --covers '/api/cart' --covers 'src/cart/**' --covers 'table Cart*'.")
        asked[own] = _covers(tokens, ways, project.sources.names)
        if not tokens:
            _covers(held[there[own]], ways, project.sources.names)
        for token in asked[own] or held[there[own]]:
            if other := taken.get(token):
                raise ValueError(f"{other} covers {token} already. Where two areas overlap, a way in belongs to the one with the longer glob, and to a name or address before a file: say more closely what this one has.")
            taken[token] = own
    base = _adopted.shown(folder, target)
    source, before = _begin(folder), dict(held)
    splits = []
    for own, tokens in asked.items():
        boundary = ", ".join(f"`{token}`" for token in tokens)
        if own in lost and lost[own] in rows:
            split = lost[own]
            for column, value in (("boundary", boundary), ("command", _command(split, base))):
                _adopted.set_cell(folder, target, split, column, value)
        elif not (split := there.get(own)):
            split = _adopted.add_row(folder, target, lambda number: _row(lost[own], boundary, base, _observed.read(folder / lost[own]).behaviors) if own in lost else _row(f"{number:02d}-{own}", boundary, base))
        elif tokens:
            _adopted.set_cell(folder, target, split, "boundary", boundary)
        held[split] = tokens or held[split]
        spec = folder / split / "spec.md"
        if _storage.has_record(spec) and tokens:
            _storage.write_bytes(spec, _observed.bounded(spec.read_bytes().decode("utf-8"), boundary).encode())
        elif not later and not _storage.has_record(spec):
            _spec(folder, target, split, source, ", ".join(f"`{token}`" for token in held[split]))
        splits.append(split)
    owned = {way: _adopted.owner(way, held) for way in ways}
    beside = {way.own: own for way, own in owned.items() if own and shares(way)}  # Other methods of an address that an area has.
    rated = _survey.rate(project, ways)
    areas = []
    for split in splits:
        begun = _storage.has_record(folder / split / "spec.md")
        if begun:
            _known(folder, target, split, [way.label for way in ways if (owned[way] or beside.get(way.own)) == split])
        elsewhere = Counter(owned[way] for way in ways if owned[way] != split and any(owns(token, way) for token in held[split]))
        areas.append({"area": split, "begun": begun, "has": len(_observed.read(folder / split).behaviors) if begun else 0, "covers": held[split], "covered": before.get(split) if before.get(split) != held[split] else None,
                      "list": [_survey.listed(one) for one in rated if owned[one.way] == split], "elsewhere": dict(elsewhere)})
    nowhere = [way.name for way in ways if owned[way] is None]
    return {"success": True, "status": "begun" if any(one["begun"] for one in areas) else "noted", "folder": str(folder), "brief": str(folder / source), "areas": areas,
            "in_no_area": {"ways": len(nowhere), "examples": nowhere[:SHOWN]}, "next_action": _next(areas, source)}


def _next(areas: list[dict[str, Any]], source: str) -> str:
    if begun := next((one["area"] for one in areas if one["begun"]), None):
        if any(one["area"] == begun and one["has"] for one in areas):
            return f"See what that changed with adopt check --area {begun}."
        return (f"Read the code behind these. Then give each behavior its sentence in {source} and an entry under What it does in {begun}/spec.md, "
                f"and run adopt record --area {begun}.")
    return f"Take over the first with adopt area {areas[0]['area']}."


def text(payload: dict[str, Any]) -> list[str]:
    """Readable `adopt area` output."""
    lines = [f"{_policy.PRODUCT} ADOPT AREA"]
    if not payload["success"]:
        return _wording.printable_lines([*lines, payload["error"]])
    lines.append(f"In {payload['folder']}:")
    for one in payload["areas"]:
        lines.append(f"{one['area']}{'' if one['begun'] else ' waits'}: {_wording.plural(len(one['list']), 'way')} in")
        if one["covered"]:
            lines.append(f"  It covered {', '.join(one['covered'])} before.")
        lines += map(_survey.line, one["list"]) if one["begun"] else ()
        lines += [f"  {_wording.plural(count, 'more way')} in that it covers {'belongs' if count == 1 else 'belong'} to {other}, which names {'it' if count == 1 else 'them'} more closely." for other, count in one["elsewhere"].items()]
    if payload["in_no_area"]["ways"]:
        lines.append(f"In no area: {_wording.plural(payload['in_no_area']['ways'], 'way')} in, such as {', '.join(payload['in_no_area']['examples'])}. To widen an area, run this again with all that it shall cover.")
    return _wording.printable_lines([*lines, f"Next: {payload['next_action']}"])


def run(args: Any) -> int:
    try:
        payload = area(_storage.existing_path(Path(args.target_dir)), args.planning_dir, args.name, args.covers or [], args.later)
    except ValueError as error:
        payload = {"success": False, "status": "invalid", "error": str(error)}
    return _output.print_json(payload, 0 if payload["success"] else 1, text=text)
