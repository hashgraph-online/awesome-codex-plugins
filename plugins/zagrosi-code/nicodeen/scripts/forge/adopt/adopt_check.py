"""Compare what an adopted codebase's list says with the code: `adopt check` reads, `adopt record` binds an area to it.

The check fails for whatever makes the list untrue: a requirement whose code changed, a way in that no requirement names,
one that is gone, or a sentence that guesses. What is only unproven or in no area yet it says without failing."""

from __future__ import annotations

from collections import Counter
import contextlib
import difflib
from pathlib import Path
from typing import Any

from ..changes import provenance as _provenance
from ..core import markdown as _markdown
from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..project import projects as _projects
from ..project import rule_sources as _rule_sources
from . import adopt_structure as _structure
from . import adopt_ways as _ways
from . import adopted as _adopted
from . import code_places as _places
from . import observed as _observed
from .adopted import Product
from .observed import Area, State
from .way import Way, owns, shares

ORDER = ("failing", "stale", "pending", "partly-proven", "unproven", "verified")
SHOWN, LISTED = 5, 12
RULE_CHARS = 700


def _named(area: Area, name: str, ways: list[Way]) -> list[Way]:
    """The ways in that a name in a spec stands for."""
    exact = [way for way in ways if name in (way.name, way.label)]
    return exact or [way for way in ways if name in area.left_out and owns(name, way)]


def _told(way: Way) -> str:
    return f"{way.name} ({way.behind or f'{way.file}:{way.line}'})"


def _coverage(product: Product, ways: list[Way]) -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, int], list[Way]]:
    """For each area what its list misses or names in vain, and which code behind it nobody cites; how many ways in wait
    in the others; and those in none."""
    findings: dict[str, list[str]] = {name: [] for name in product.areas}
    notes: dict[str, list[str]] = {name: [] for name in product.areas}
    kept = {name: _saved(area) for name, area in product.areas.items()}
    known = {name: saved["ways"] for name, saved in kept.items()}
    listed: set[Way] = set()
    lost: list[tuple[str, str, str]] = []
    for name, area in product.areas.items():
        begin: dict[str, list[str]] = {}  # The ways in that requirements name, by the file that holds the code of each.
        for behavior in area.behaviors.values():
            for one in behavior.ways:
                found = _named(area, one, ways)
                listed.update(found)
                for way in found if len(found) == 1 and found[0].kind != "table" else ():
                    begin.setdefault(way.behind.partition(":")[0] or way.file, []).append(way.label)
                    led = kept[name]["requirements"].get(behavior.id, {}).get("leads", {}).get(one, way.leads)
                    if led != way.leads:
                        findings[name].append(f"{behavior.id} may no longer be true: {one} led to {_observed.span(led)} and leads to {_observed.span(way.leads or 'nothing')} now "
                                              f"({way.file}:{way.line}). If its sentence still holds, run adopt record --req {behavior.id}.")
                if not found and behavior.ways[one]:
                    if not (product.target / behavior.ways[one]).is_file():
                        findings[name].append(f"{behavior.id} names {one} in {behavior.ways[one]}, which is not there.")
                elif not found:
                    lost.append((name, behavior.id, one))
                elif len(found) > 1:
                    findings[name].append(f"{behavior.id} names {one}, which {len(found)} files have: {', '.join(way.name for way in found[:SHOWN])}.")
        for one in area.left_out:
            found = _named(area, one, ways)
            listed.update(found)
            if not found:
                lost.append((name, "Left out", one))
        cited = {_split(one) for behavior in area.behaviors.values() for one in behavior.code}
        for file, labels in begin.items():
            if file not in cited:
                labels = list(dict.fromkeys(labels))
                notes[name].append(f"No requirement cites {file}, where {_listing(labels)} {'begins' if len(labels) == 1 else 'begin'}: a break there goes unnoticed. Cite the line that calls the rest.")
    boundaries = product.boundaries
    addresses = {label.partition(" ")[2]: name for name, labels in known.items() for label in labels if " /" in label}
    new: dict[str | None, list[Way]] = {}
    for way in ways:
        if way not in listed:
            own = _adopted.owner(way, boundaries)
            beside = addresses.get(way.own) if shares(way) else None
            new.setdefault(beside if own is None and beside and way.label not in known[beside] else own, []).append(way)
    for name in product.areas:
        open_ = [way for way in new.get(name, []) if way.label in known[name]]
        findings[name] += [f"New way in: {_told(way)}. Name it in a requirement, or under Left out with a reason." for way in new.get(name, []) if way not in open_]
        if open_:
            findings[name].append(f"{_wording.plural(len(open_), 'way')} in with no requirement yet: {_listing([way.label for way in open_], LISTED)}. "
                                  "Name each in one, or under Left out with a reason.")
    for name, own, one in lost:
        if one in known[name]:
            close = difflib.get_close_matches(one, [way.label for some in new.values() for way in some], 1, 0.6)
            findings[name].append(f"Gone: {own} names {one}, which is not there now." + (f" {close[0]} is new: has it a new name?" if close else ""))
        else:
            close = difflib.get_close_matches(one, [way.label for way in ways], 1, 0.6)
            findings[name].append(f"{own} names {one}, which adopt survey does not list." + (f" It has {close[0]}." if close else "")
                                  + ("" if own == "Left out" else " If it is a way in all the same, add its file, as in `z` (`templates/bash.txt`)."))
    return findings, notes, {name: len(new.get(name, [])) for name in product.waiting}, new.get(None, [])


def _listing(names: list[str], shown: int = SHOWN) -> str:
    return ", ".join(names[:shown]) + (f" and {len(names) - shown} more" if len(names) > shown else "")


def _split(cited: str) -> str:
    try:
        return _places.split(cited)[0]
    except ValueError:
        return ""


def _follow(history: _adopted.History | None, state: State, saved: dict[str, Any] | None, cited: list[str]) -> tuple[str, str]:
    """The command that shows what changed in the code behind an entry, and what the entry has to cite now if it still holds."""
    if not history or not saved or state.rerun or not state.changed:
        return "", ""
    commit, strayed = history.follow(state, saved, cited)
    if not commit:
        return " No commit here holds it as it was recorded.", ""
    return f" See it with git diff {commit[:9]} -- {' '.join(state.files)}.", " and ".join(f"cite by its name what does it now, as the lines of {one} are gone" if now == _adopted.GONE else f"cite {now} instead of {one}" for one, now in strayed.items())


def _hidden(target: Path, cited: set[str]) -> list[str]:
    """Those of these files that stand there, but that Git ignores or knows by another spelling: other checkouts lack them."""
    there = sorted(file for file in cited if (target / file).is_file())
    if there and _adopted.in_git(target):
        known = (_provenance.git(target, "--literal-pathspecs", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *there, check=False) or "").split("\0")
    else:
        known = [file for file in there if any(path.name == Path(file).name for path in _storage.entries((target / file).parent))]
    return [file for file in there if file not in known]


def _guarded(product: Product, name: str, area: Area, saved: dict[str, Any]) -> tuple[list[str], list[str]]:
    """What is wrong with the rule that guards an area, and what to tell of it."""
    try:
        path = guard(product, name)
    except ValueError as error:
        return [str(error)], []
    shown = path.relative_to(product.target).as_posix()
    if not path.exists():
        guards = any(behavior.code for own, behavior in area.behaviors.items() if own in saved["requirements"])
        return [], [f"{shown} is not there, so no later plan or review is told to keep what {name} does. adopt record --area {name} writes it."] if guards else []
    gone = sorted(set(_markdown.requirement_ids(_storage.read_text(path))) - area.behaviors.keys())
    return [f"{shown} still guards {', '.join(gone)}, which {name} has no entry for. adopt record --area {name} puts that right."] if gone else [], []


def _orphans(target: Path, *also: Path) -> list[str]:
    """The rules that guard an area which no list has any more. A list may stand above the code, in `also`."""
    kind = _adopted.GUARD.lower()
    rules = _storage.entries(target / _rule_sources.OWN_RULE_FOLDER, f"{kind}*.md")
    known = {_adopted.guard_id(folder, target, path.name).lower() for folder in {*_adopted.folders(target), *also} for path in _storage.entries(folder)} if rules else set()
    return [f"{rule.relative_to(target).as_posix()} guards an area that no list has any more: delete it."
            for rule in rules if rule.stem not in known and f"**{_adopted.GUARD}{rule.stem.removeprefix(kind)}** MUST: " in _storage.read_text(rule)]


def _area(product: Product, name: str, files: _places.Files, names: set[str], history: _adopted.History | None, coverage: tuple[list[str], list[str]]) -> dict[str, Any]:
    area = product.areas[name]
    findings, notes, rows, unbound = [*area.findings], [], {}, {}
    try:
        saved = _observed.load(area.folder)
    except ValueError as error:
        return {"area": name, "requirements": {}, "mistakes": {}, "findings": [str(error)], "notes": []}
    for own, (state, moved) in _observed.states(area, saved, files, product.said).items():
        behavior, held = area.behaviors[own], saved["requirements"].get(own)
        rows[own] = {"title": behavior.title, "state": state.state, "why": state.why, "rerun": state.rerun}
        since, strayed = _follow(history, state, held, behavior.code)
        unclear = _unclear(files, own, [*(behavior.code if state.state == "pending" else ()), *behavior.proof])
        if not moved and not strayed and (problem := _observed.misplaced(files, behavior)):
            unclear.append(f"{own}: {problem}")
        shifted = [f"{own}: {one}; correct the spec." for one in moved]
        if state.state == "pending":  # It can't be recorded before.
            unclear += shifted
        else:
            notes += shifted
        findings += (wrong := [*filter(None, [_observed.wording(own, product.said.get(own), product.brief)]), *unclear])
        if state.state == "pending" and not wrong and behavior.code:
            unbound.setdefault(state.why[0], []).append(own)
        elif state.state == "stale" and state.rerun and not unclear:
            findings.append(f"{own} has to be proven again: {'; '.join(state.why)}. Run adopt prove.")
        elif state.state == "stale" and not state.rerun:
            lost = [there for cited in behavior.code if held and cited in held["code"] and _places.compare(files, cited, held["code"][cited]).state == "gone"
                    and (there := _places.elsewhere(files, sorted(names), cited, held["code"][cited]))]
            findings.append(f"{own} may no longer be true: {'; '.join(state.why)}.{f' The same code stands at {lost[0]} now.' if lost else ''}{since}{f' If it still is, {strayed}.' if strayed else ''}")
        elif state.state == "failing":
            findings.append(f"{own} fails its own tests: {state.why[0]}")
        findings += [f"{own} cites {file}, which Git ignores or spells differently." for file in _hidden(product.target, set(map(_split, [*behavior.code, *behavior.proof])) - names)]
        if own in product.doubled:
            findings.append(f"{own} has two sentences in {product.brief}: keep the one that says what happens.")
        if behavior.gaps:
            notes.append(f"{own} accepts {_wording.plural(len(behavior.gaps), 'gap')} in its tests: {'; '.join(dict.fromkeys(behavior.gaps.values()))}")
    for wrong, told in (_odd(product, area, saved, files, history, unbound), _guarded(product, name, area, saved)):
        findings, notes = findings + wrong, notes + told
    notes += coverage[1]
    findings += [f"{', '.join(owns)}: {why}. Run adopt record --area {name}." for why, owns in unbound.items()]
    if not unbound and product.listed[name] != area.behaviors.keys():
        findings.append(f"The row of {name} in {_adopted.MANIFEST} names other requirements than its spec: adopt record --area {name} puts that right.")
    met = [held["proof"] for own, row in rows.items() if row["state"] in ("verified", "partly-proven") and (held := saved["requirements"][own])]
    return {"area": name, "requirements": rows, "mistakes": {field: sum(proof[field] for proof in met) for field in ("noticed", "tried", "possible")}, "findings": findings + coverage[0], "notes": notes}


def _odd(product: Product, area: Area, saved: dict[str, Any], files: _places.Files, history: _adopted.History | None, unbound: dict[str, list[str]]) -> tuple[list[str], list[str]]:
    """What is wrong with the rows of odd behavior, and what to tell of them. Those to record join `unbound`."""
    findings, notes, waiting = [], [], _observed.odd_states(area, saved, files)
    for odd in area.odd:
        if odd.id not in waiting:
            if odd.requirement and odd.requirement not in (area.behaviors if odd.ruling == "keep" else product.said):
                findings.append(f"{odd.id} became {odd.requirement}, which has no {'entry here' if odd.ruling == 'keep' else f'sentence in {product.brief}'}.")
            continue
        state, moved = waiting[odd.id]
        if state and state.state == "pending":
            findings += (unclear := _unclear(files, odd.id, odd.code))
            if odd.code and not unclear:
                unbound.setdefault(state.why[0], []).append(odd.id)
        elif state:
            since, strayed = _follow(history, state, saved["odd"][odd.id], odd.code)
            notes.append(f"{odd.id} may no longer happen: {'; '.join(state.why)}.{since} If it still does, {f'{strayed} and ' if strayed else ''}run adopt record --req {odd.id}. If not, take its row out.")
        notes += [f"{odd.id}: {one}; correct the spec." for one in moved]
        notes.append(f"{odd.id} waits for the user: {odd.what} Keep, fix or drop?")
    return findings, notes


def _unclear(files: _places.Files, own: str, cited: list[str]) -> list[str]:
    found = []
    for one in cited:
        try:
            _places.find(files, one)
        except ValueError as error:
            found.append(f"{own}: {error}")
    return found


def _saved(area: Area) -> dict[str, Any]:
    """The record of an area, or an empty one where it can't be read."""
    try:
        return _observed.load(area.folder)
    except ValueError:
        return {"ways": [], "requirements": {}}  # The area's own findings say why.


def _listed(area: Area, ways: list[Way]) -> set[str]:
    """What an area's list calls the ways in that are there."""
    named = {one for behavior in area.behaviors.values() for one in behavior.ways} | area.left_out.keys()
    return {one for one in named if _named(area, one, ways)}


def check(target: Path, given: str | None = None, only: str | None = None) -> dict[str, Any]:
    """What the list says that the code does not, and the reverse."""
    if not given and only is None and not _adopted.folders(target):
        left = _orphans(target)
        return {"success": not left, "status": "findings" if left else "not-started", "areas": [], "findings": left, "waiting": {}, "in_no_area": {"ways": 0, "examples": []}, "gaps": [],
                "next_action": f"Nothing of this codebase is taken over {'any more' if left else 'yet'}: {_adopted.BEGIN}"}
    product = _adopted.read(target, given)
    target = product.target
    if only is not None:
        _adopted.area(product, only, [])
    project, ways, gaps = _ways.find(target)
    missed, notes, waiting, nowhere = _coverage(product, ways)
    files, names, history = _places.Files(target), set(project.sources.names), _adopted.History(target) if _adopted.in_git(target) else None
    areas = [_area(product, name, files, names, history, (missed[name], notes[name])) for name in product.areas if only in (None, name)]
    owners = Counter(own for area in product.areas.values() for own in area.behaviors)
    findings = [f"{own} has an entry in {count} areas." for own, count in owners.items() if count > 1]
    if only is None:
        strayed = {own for name in product.lost for own in _observed.read(product.folder / name).behaviors}
        findings += [f"{own} stands in {product.brief}, but no area and no planned unit has it." for own in product.said if own not in {*owners, *product.planned, *strayed}]
        findings += [_adopted.astray(name) for name in product.lost] + _adopted.misnumbered(product.folder) + _orphans(target, product.folder)
        findings += _structure.broken(target, project)
    clean = not findings and not any(area["findings"] for area in areas)
    return {"success": clean, "status": "clean" if clean else "findings", "folder": str(product.folder), "areas": areas, "findings": findings, "waiting": waiting,
            "in_no_area": {"ways": len(nowhere), "examples": [way.name for way in nowhere[:SHOWN]]}, "gaps": gaps, "next_action": _next(areas, waiting, nowhere, clean, product.brief)}


def _next(areas: list[dict[str, Any]], waiting: dict[str, int], nowhere: list[Way], clean: bool, brief: str) -> str:
    states = Counter(row["state"] for area in areas for row in area["requirements"].values())
    if not clean:
        changed = " Record what changed again only once you have read it and its sentence still holds." if states["stale"] else ""
        return f"Put right what each line with ! names, in the area's spec.md or in {brief}.{changed}"
    if untried := next((area["area"] for area in areas if any(row["rerun"] for row in area["requirements"].values())), None):
        return f"Show that its tests notice a break: adopt prove --area {untried} -- TEST COMMAND."
    onward = f"take over the next area with adopt area {next(iter(waiting))}." if waiting else ""
    after = f" After that, {onward}" if onward else ""
    if states["unproven"]:
        return f"Write or name tests for what is unproven, the riskiest first, then run adopt prove.{after}"
    if states["partly-proven"]:
        return f"Write a test for each line above that a sentence is about, then run adopt prove with --req and its ID.{after}"
    if onward:
        return onward.capitalize()
    return "Give the ways in that are in no area one with adopt area." if nowhere else "Every way in is listed and every listed behavior is proven."


def guard(product: Product, name: str) -> Path:
    """The file with the rule that guards an area."""
    return _adopted.rule_file(product.target, _adopted.guard_id(product.folder, product.target, name))


def _rule(product: Product, name: str, area: Area, saved: dict[str, Any]) -> Path | None:
    """The rule by which later plans, builds and reviews meet this area: keep what it does, or ask."""
    path, rule = guard(product, name), _adopted.guard_id(product.folder, product.target, name)
    held = {own: area.behaviors[own] for own in saved["requirements"] if own in area.behaviors}
    paths = sorted({_places.split(cited)[0] for behavior in held.values() for cited in behavior.code})
    if not paths:
        path.unlink(missing_ok=True)
        return None
    told, left = "", len(held)
    for own, behavior in held.items():
        if len(told) + len(behavior.title) > RULE_CHARS:
            break
        told, left = f"{told}; {own} {behavior.title}" if told else f"{own} {behavior.title}", left - 1
    source = _adopted.shown(_projects.requirement_source(product.folder) or product.folder / "requirements.md", product.target)
    return _adopted.write_rule(
        product.target, rule, paths, f"What {name} does today", "Written by `adopt record`; do not edit.",
        f"- **{rule}** MUST: Keep what these files do today, as `{source}` words it: {told}{f'; and {left} more' if left else ''}. "
        "Change one only when the user says so: reword it there, change its test and the code, then run `adopt prove --req` with its ID.")


def protect(folder: Path, target: Path, name: str, ways: list[Way], again: list[str]) -> Path | None:
    """What follows once requirements are recorded: where their ways in lead is kept with them, the area's row in the
    manifest names them, and a rule guards their code. The area is read again, as another agent may have changed it. Where a
    way led when it was recorded stands until its requirement is named `again`."""
    product = _adopted.read(target, str(folder))
    area = _adopted.area(product, name, [])
    with _adopted.locked(target, name):
        saved = _observed.load(area.folder)
        for own, held in saved["requirements"].items():
            behavior = area.behaviors.get(own)
            now = {one: found[0].leads for one in (behavior.ways if behavior else ()) if len(found := _named(area, one, ways)) == 1 and found[0].leads}
            before = held.pop("leads", {})
            if leads := {one: to if own in again else before.get(one, to) for one, to in now.items()}:
                held["leads"] = leads
        _observed.save(area.folder, target, saved)
        _adopted.set_cell(folder, target, name, "requirements", ", ".join(area.behaviors) or "none yet")
        return _rule(product, name, area, saved)


def record(target: Path, given: str | None, name: str | None, again: list[str]) -> dict[str, Any]:
    """Bind the requirements and the odd rows of an area to the code they cite: new ones, and those that are named."""
    product = _adopted.read(target, given)
    target, area = product.target, _adopted.area(product, name, again, odd=True)
    guard(product, area.folder.name)  # Before anything is written, whether its rule can be.
    ways = _ways.find(target)[1]
    name, kept, bound, listed = area.folder.name, _adopted.kept(target), [], _listed(area, ways)
    history = _adopted.History(target) if again and _adopted.in_git(target) else None
    with _adopted.locked(target, name):
        saved, files = _observed.load(area.folder), _places.Files(target)
        saved["ways"] = sorted(listed.union(saved["ways"]))
        for own, (state, moved) in _observed.states(area, saved, files, product.said).items():
            behavior = area.behaviors[own]
            if state.state != "pending" and own not in again or _observed.wording(own, product.said.get(own), product.brief) or not behavior.code \
                    or _adopted.strayed(history, state, moved, saved["requirements"].get(own), behavior.code):
                continue
            try:
                saved["requirements"][own] = _observed.bound(files, behavior, product.said[own], kept.of(behavior.code), saved["requirements"].get(own))
            except ValueError:
                continue  # The check says why.
            bound.append(own)
        saved["requirements"] = {own: held for own, held in saved["requirements"].items() if own in area.behaviors}
        waiting, code = _observed.odd_states(area, saved, files), {odd.id: odd.code for odd in area.odd}
        odd = {own: held for own, held in saved.pop("odd", {}).items() if own in waiting}
        for own, (state, moved) in waiting.items():
            if (own in again or state and state.state == "pending") and code[own] and not _adopted.strayed(history, state, moved, odd.get(own), code[own]):
                with contextlib.suppress(ValueError):  # The check says why.
                    odd[own] = {"code": _observed.placed(files, code[own], odd.get(own, {}).get("code")), "commit": kept.of(code[own])}
                    bound.append(own)
        _observed.save(area.folder, target, {**saved, **({"odd": odd} if odd else {})})
    rule = protect(product.folder, target, name, ways, bound and again)
    report = check(target, str(product.folder), name)
    if left := [own for own in again if own not in bound]:
        report |= {"success": False, "status": "findings", "next_action": f"Put right what the lines above say, then record {', '.join(left)} again."}
    return {**report, "recorded": bound, "not_recorded": [own for own in (*area.behaviors, *waiting) if own not in {**saved["requirements"], **odd} or own in left],
            "rule": rule.relative_to(target).as_posix() if rule else None}


def text(payload: dict[str, Any]) -> list[str]:
    """Readable `adopt check` and `adopt record` output."""
    if payload["status"] == "not-started":
        return _wording.printable_lines([f"{_policy.PRODUCT} ADOPT", f"Next: {payload['next_action']}"])
    lines = [f"{_policy.PRODUCT} ADOPT", f"Status: {_wording.plain_status(payload['success'])}"]
    if "error" in payload:
        return _wording.printable_lines([*lines, payload["error"]])
    if "recorded" in payload:
        lines.append(f"Recorded: {', '.join(payload['recorded']) or 'nothing new'}")
        if payload["not_recorded"]:
            lines.append(f"Not recorded, for what the lines below say: {', '.join(payload['not_recorded'])}")
    for area in payload["areas"]:
        counts, met = Counter(row["state"] for row in area["requirements"].values()), area["mistakes"]
        lines.append(f"{area['area']}: {_wording.plural(sum(counts.values()), 'requirement')}" + (": " + ", ".join(f"{counts[one]} {one}" for one in ORDER if counts[one]) if counts else "")
                     + (f". Their tests noticed {met['noticed']} of {_wording.plural(met['tried'], 'mistake')} ({met['possible']} possible)" if met.get("tried") else ""))
        alike: dict[tuple[str, ...], list[str]] = {}
        for own, row in area["requirements"].items():
            if row["state"] in ("partly-proven", "unproven"):
                alike.setdefault((row["state"], *row["why"]), []).append(own)
        for (state, *why), ids in alike.items():
            if len(ids) > 1:
                lines.append(f"  {len(ids)} {state}, each because {'; '.join(why)}: {', '.join(ids)}")
            else:
                lines.append(f"  {ids[0]} {area['requirements'][ids[0]]['title']}: {state}. {'; '.join(why[:3])}" + (f"; and {len(why) - 3} more" if len(why) > 3 else ""))
        lines += [f"  ! {finding}" for finding in area["findings"]]
        lines += [f"  · {note}" for note in area["notes"]]
    lines += [f"! {finding}" for finding in payload["findings"]]
    lines += [f"{name}: not taken over yet, {_wording.plural(count, 'way')} in" for name, count in payload["waiting"].items()]
    if payload["in_no_area"]["ways"]:
        lines.append(f"In no area: {_wording.plural(payload['in_no_area']['ways'], 'way')} in, such as {', '.join(payload['in_no_area']['examples'])}")
    lines += [f"Not read: {gap}" for gap in payload["gaps"]]
    return _wording.printable_lines([*lines, f"Next: {payload['next_action']}"])


def run(args: Any) -> int:
    try:
        target = _storage.existing_path(Path(args.target_dir))
        payload = record(target, args.planning_dir, args.area, args.req) if args.adopt_action == "record" else check(target, args.planning_dir, args.area)
    except ValueError as error:
        payload = {"success": False, "status": "invalid", "error": str(error)}
    return _output.print_json(payload, 0 if payload["success"] else 1, text=text)
