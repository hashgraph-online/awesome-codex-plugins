"""What the `packages` commands print for people, and the sentence at the end that says what to do next."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from ..core import wording as _wording
from . import package_facts as _facts
from . import package_licences as _licences
from . import package_names as _names
from . import package_neighbours as _neighbours
from . import package_verdicts as _verdicts
from . import supported_runtimes as _runtimes
from . import versions_to_take as _choice

SHOWN = 60
ALIKE, NAMED = 3, 12  # From so many packages with the same answer on, they share one line, which names so many of them.
AFTER_CHECK = {
    _verdicts.STOP: "Do not install what says stop. Tell the user why, and offer the version under `instead` or another package.",
    _verdicts.LOOK: "Settle each reason before you install: read the script, open the repository, or ask the user.",
    _verdicts.UNKNOWN: "Tell the user what was not checked, and why: that does not mean fine. Where only a company's mirror stands in the way, "
                       "`packages check NAME --public` looks a name up, once the user says that it is no secret.",
    _verdicts.FINE: "Let the package manager lock exactly these versions without installing them, run `packages check --changed` on what comes along, and only then install.",
}
NOT_ALL = "Tell the user as well what was not checked, and why: that does not mean fine."
AFTER_UPGRADE = ("Read the notes from the version in use up to the first step, and look there for what the project uses. Ask the user first where a step changes what people see. Take what has "
                 "to move before this step as a step of its own. Then run `packages step begin` with the project's own checks, make the edits and run the command, run `packages check --changed "
                 "--base HEAD`, install, mend the code, and run `packages step end`, which counts as the begin of the next step. Commit, and run this command again: it plans from the version "
                 "that you have by then.")
HELD = ("What is held back does not go with the packages named beside it, in no version of them that is out: npm and Python's tools refuse that, the others only warn. Tell the user, who "
        "may replace one of the two or do without it, wait for a release that fits, or go there all the same with")
NO_WAY = ("Where the command finds no versions that go together, nothing has moved: a package that came along may refuse one of them. Tell the user what it names, and where several "
          "were to move, run it again without that one.")
ONE_STEP = "`packages step begin`, the command, `packages check --changed --base HEAD`, and only then the install and `packages step end`, which counts as the begin of the next step"
AFTER_RENEWAL = (f"Others brought this package in, and their ranges decide how far these commands can move it. Take them as one step: {ONE_STEP}. Where a version stays, "
                 "upgrade what brings it in; forcing a version with an override is the user's decision.")
KEPT = ("Where a line says who holds a copy that came along, or that what is newer is none to move to yet, no command moves that copy. Upgrade what holds it or brought it in, or tell the "
        "user, who may decide on an override.")
COPIES = "Other packages brought in copies of it with known faults, which the project's own request does not move."
FORCED = "What the project's own overrides hold is the user's decision."
STUCK = "No newer version is one to move to, and something speaks against the one in use: tell the user, and look for another package or do without it."
RAISE = "Something speaks against the version in use, and what would replace it waits for a newer Node or Python: tell the user both, since only they can raise that."
HASTE = ("Something speaks against the version in use, and against what is newer only that it came out so short a while ago. Tell the user both, who may wait and run this again. "
         "Where the fault cannot wait, read what that release changed, and plan it now with")
WAITS = "What is newer is none to move to yet, as the reason beside it says: look again later."
RUNTIME = "Tell the user what waits for a newer Node or Python: only they can raise that."
AFTER_OUTDATED = {
    "offline": "Some look-ups got no answer, so this list is not whole. Run it again: it goes on from the answers that it has.",
    "fix_first": "Begin with what is to be fixed first.",
    "renew": f"Renew what came along with a fault, as one step: {ONE_STEP}. Where a version stays, upgrade what brings it in.",
    "kept": KEPT,
    "together": f"What can move together stays inside its line and is one step: {ONE_STEP}. {NO_WAY}",
    "forced": FORCED,
    "patched": "What the project patches needs its patch made again for the new version.",
    "one_at_a_time": "Take the others one at a time with `packages upgrade NAME`.",
    "runtime": RUNTIME,
}


def row(verdict: _verdicts.Verdict) -> dict[str, Any]:
    """The verdict as the command prints it."""
    question, facts = verdict.question, verdict.facts
    line: dict[str, Any] = {"package": f"{question.ecosystem}:{question.name}", "version": verdict.version or question.version or None, "verdict": verdict.word,
                            "reasons": [reason.text for reason in sorted(verdict.reasons, key=lambda reason: -_verdicts.ORDER.index(reason.word))]}
    if before := [number for number in question.before if number != question.version]:
        line["before"] = before
    if not question.direct:
        line["came_along"] = True
    if verdict.instead:
        line["instead"] = verdict.instead
    if verdict.similar:
        line["similar"] = verdict.similar
    release = facts.releases.get(verdict.version) if facts else None
    if facts and release and question.direct:
        dates = [row.at for row in facts.releases.values() if row.at]
        licence = _facts.said(verdict.licence, 80) if _licences.plain(verdict.licence) or not verdict.licence else _facts.quoted(verdict.licence)
        line["facts"] = {"published": _verdicts.day(release.at), "first_published": _verdicts.day(min(dates, default="")), "last_published": _verdicts.day(max(dates, default="")),
                         "versions": len(facts.releases), "well_known": _names.known(facts.ecosystem, facts.name), "licence": licence, "repository": verdict.proven or facts.repository,
                         "repository_is": "proven by the registry's build record" if verdict.proven else "claimed by the publisher" if facts.repository else "not stated",
                         "needs": f"{_runtimes.ENGINES[facts.ecosystem]} {_verdicts.shown_range(facts.ecosystem, release.engine)}" if release.engine else "",
                         "peers": {peer: _verdicts.shown_range(facts.ecosystem, wanted) for peer, wanted in release.peers if peer not in release.soft}}
    if verdict.notes and question.direct:
        line["notes"] = verdict.notes
    if verdict.flaws:
        line["vulnerabilities"] = [{"id": flaw.id, "weight": "malware" if flaw.malware else flaw.weight or "not stated", "mended_in": flaw.mended(question.ecosystem, verdict.version) or None}
                                   for flaw in verdict.flaws]
    words = {"summary": facts.summary if facts and question.direct else "", "deprecated": release.deprecated if release else "", "withdrawn": release.yanked if release else "",
             "status": facts.status if facts else "", "vulnerability": verdict.flaws[0].summary if verdict.flaws else ""}
    if any(words.values()):
        line["publisher_says"] = {key: text for key, text in words.items() if text}
    if facts and facts.asked:
        line["asked"] = facts.asked
    return line


def after_step(when: str, report: dict[str, Any]) -> str:
    """What to do once the checks have run before a step, or after it."""
    if when == "begin":
        if report.get("not_installed"):
            return "The disk holds other packages than the lockfile, so the checks would show the wrong start. Install what the lockfile holds, with the extras and groups in use here, then begin."
        return ("Take the step now, install it, then run `packages step end`." if report["success"] else
                "No check passes before the step, so none of them could show what it breaks. Install the packages or mend the checks first, or name another check.")
    if report["disagree"]:
        return ("Let the package manager write the lockfile again with the command that `packages upgrade` names, then install and run this again. "
                "An override that still decides has to be edited too, which is the user's decision.")
    if report["not_installed"]:
        return "The checks would run with the old packages. Install what the lockfile holds, with the extras and groups in use here, then run this again."
    if report["left_over"]:
        return ("A fresh install has nothing of what is left over, so a check could pass here and fail there. Take it off the disk with the command beside it, then run this again. "
                "Where the project's own code turns out to use such a package, the manifest has to name it.")
    if report["success"] and report["unchanged"]:
        return ("The manifests and lockfiles are as they were when the step began, so there is no step to commit. Where a command was to move something, read what it printed: "
                "a range, an override or the registry may hold it back.")
    if report["success"]:
        return "Commit the manifest, the lockfile and the code of this step together. These checks count as the start of the next step, so it needs no new `begin`."
    results = {row["result"] for row in report["checks"]}
    advice = []
    if results & {"broken", "worse"}:
        advice.append("This step broke what is listed as broken or worse. Read the notes for what the project uses and mend the code, never the check. Where the cause stays hidden, "
                      "take a shorter step with `packages upgrade NAME --to VERSION`; to give the step up, put the manifest and the lockfile back and install again.")
    if "fails otherwise" in results:
        advice.append("A check that failed before the step says something else now, and from here nobody can tell whether the step brought that. Look at the line that it names: mend what "
                      "the new version changed; where the step has no part in it, mend that check first, or put the packages back and begin without it.")
    if "fewer tests" in results:
        advice.append("Name the tests that are gone or skipped, and why, and bring them back. Where the user agrees that they go, commit and let `packages step begin` count from the new number.")
    return " ".join(advice) or "Every check failed before the step too, so nothing shows whether it works. Mend a check or name another one with `packages step begin`."


def after_check(worst: str, *, named: bool, count: int, unasked: bool, whole: bool) -> str:
    """What to do after a check of named packages, or of what a change brought in; `whole` says that nothing of it was left out."""
    if worst != _verdicts.FINE or named:
        return f"{AFTER_CHECK[worst]} {NOT_ALL}" if unasked and worst != _verdicts.UNKNOWN else AFTER_CHECK[worst]
    if whole:
        return "Every package that the change brought in is fine." if count else "No package changed."
    return ("What was checked is fine" if count else "No package changed in what was read") + ", but not all of it was: see what is not covered."


def after_renewal(along: dict[str, Any]) -> str:
    """What to do about a package that others brought in, or that the project holds in place itself."""
    return " ".join([*([FORCED] if along["forced"] else []), *([AFTER_RENEWAL] if along["do"] else []), *([KEPT] if _kept(along) else [])])


def _kept(along: dict[str, Any]) -> bool:
    """Whether something that came along stays where it is, whatever command runs."""
    return any("held_by" in row or "waits" in row for row in along.get("packages", []))


def _held(report: dict[str, Any]) -> list[str]:
    return [f"{HELD} `packages upgrade {report['package'].partition(':')[2]} --to {report['held_back'][-1]['to']}`."] if report["held_back"] else []


def nothing_newer(report: dict[str, Any], to: str) -> str:
    """What to say where a package has no step to take, up to the version that somebody asked for."""
    along, name, ripening = report.get("came_along") or {}, report["package"].partition(":")[2], report["ripening"]
    raising = [line for line in report["left_out"] if f": {_choice.NEEDS} " in line]  # A newer Node or Python, which no waiting brings.
    if to and report["in_use"] and not report["held_back"]:
        lines = [f"{name} {report['now']} is the newest version for {_facts.said(to, 80)} to move to, and what speaks against it stays there. Newer ones may mend that: `packages upgrade {name}`."]
    elif report["in_use"] and not report["held_back"]:
        lines, raising = [f"{HASTE} `packages upgrade {name} --to {ripening[-1]}`." if ripening else RAISE if raising else STUCK], raising if ripening else []
    elif report["held_back"]:
        lines = _held(report)
    else:
        lines = [f"{name} {report['now']} is the newest version " + (f"for {_facts.said(to, 80)}" if to else "to move to today") + ", so the project's own request needs no step."]
        lines += [WAITS] if len(raising) < len(report["left_out"]) else []
    return " ".join([*lines, *([RUNTIME] if raising else []), *([COPIES, after_renewal(along)] if along else [])])


def after_upgrade(report: dict[str, Any]) -> str:
    """What to do with a plan, which may lack what some look-ups did not tell."""
    return " ".join([*([] if report["success"] else [AFTER_OUTDATED["offline"].replace("list", "plan")]), AFTER_UPGRADE, NO_WAY, *_held(report), *([COPIES] if report.get("came_along") else [])])


def after_outdated(report: dict[str, Any], whole: bool) -> str:
    """What to do with a list of outdated packages, which may lack what some look-ups did not tell."""
    along = report["came_along"]
    waits = [*(row["why"] for row in report["waiting"]), *(row.get("waits", "") for row in along.get("packages", []))]
    told = {**report, "offline": not whole, "runtime": any(f"{_choice.NEEDS} {engine} " in why for why in waits for engine in _runtimes.ENGINES.values()),
            "renew": along.get("do"), "kept": _kept(along)}
    lines = [line for key, line in AFTER_OUTDATED.items() if told[key]]
    lines = lines or ["Every package that could be checked is at its newest good version." if report["current"]
                      else "An install takes the newest good version of every package today. Commit a lockfile, so that it takes the same ones tomorrow." if report["compared"]
                      else "No package here could be compared with its registry."]
    return " ".join([*lines, *([NOT_ALL] if report["not_checked"] else [])])


def _when(asked: str) -> str:
    return asked[:16].replace("T", " ")


def _told(report: dict[str, Any]) -> list[str]:
    return [f"The registries answered on {_when(report['asked'])} UTC."] if report["asked"] else []


def _package(row: dict[str, Any]) -> tuple[str, str, list[str]]:
    """What is said about one package: its name with its versions, the reasons or the facts, and the lines below."""
    name = row["package"] + (f" {row['version']}" if row["version"] else "") + (f" (was {', '.join(row['before'])})" if row.get("before") else "")
    facts = row.get("facts") or {}
    origin = ("built from " if facts.get("repository_is", "").startswith("proven") else "its publisher names ") + facts["repository"] if facts.get("repository") else ""
    fine = list(filter(None, [f"published {facts['published']}", facts["licence"], origin, "no known vulnerability" * ("vulnerabilities" not in row)])) if facts else []
    below = [f"instead: {row['instead']}"] if row.get("instead") else []
    below += [f'its publisher says ({key}): "{text}"' for key, text in row.get("publisher_says", {}).items() if key in ("deprecated", "withdrawn", "status")]
    return name, "; ".join([reason.removeprefix(f"{row['version']} ") for reason in row["reasons"]] or fine), [*below, *row.get("notes", [])]


def check(report: dict[str, Any]) -> list[str]:
    alike: dict[tuple[str, str, tuple[str, ...]], list[str]] = {}  # By what is said, the packages that it is said about.
    for row in report["packages"]:
        name, said, below = _package(row)
        alike.setdefault((row["verdict"], said, tuple(below)), []).append(name + ", which came along" * row.get("came_along", False))
    lines = []
    for (word, said, below), names in alike.items():
        if len(names) < ALIKE:
            lines += [line for name in names for line in (f"{word}: {name}: {said}", *(f"  {text}" for text in below))]
        else:
            lines += [f"{word}, {len(names)} packages: {said}", *(f"  {text}" for text in below), f"  {_wording.some([name.partition(', which')[0] for name in names], NAMED)}"]
    if more := report["not_shown"]:
        lines.append(f"{_wording.plural(more, 'package')} more, which came along: fine." if more <= report["counts"].get(_verdicts.FINE, 0) and len(report["packages"]) < SHOWN
                     else f"{_wording.plural(more, 'package')} more. In all: {', '.join(f'{count} {word}' for word, count in report['counts'].items())}.")
    lines += [f"Not covered: {gap}" for gap in report["gaps"]]
    if report["asked"]:
        first, last = _when(report["asked"]["first"]), _when(report["asked"]["last"])
        lines.append(f"The registries answered on {last} UTC" + (f", the oldest answer is from {first}" if first != last else "") + ".")
    return lines


def _first(lines: list[str]) -> list[str]:
    """The start of a long list, and how much longer it is."""
    return lines if len(lines) <= SHOWN else [*lines[:SHOWN], f"  and {len(lines) - SHOWN} more"]


def _moves(moves: Iterable[dict[str, Any]]) -> list[str]:
    """The edits and commands of one step."""
    lines = []
    for move in moves:
        edits = [f"  edit {edit['file']}, {edit['kind']}: " + (f"add {edit['name']} {edit['to']}" if "new" in edit else f"{edit['name']} {edit['from'] or 'any version'} -> {edit['to']}")
                 + " (narrower, so that no newer version comes instead)" * ("narrower" in edit) for edit in move.get("edit", [])]
        lines += edits if len(edits) <= SHOWN else [*edits[:SHOWN], f"  and {len(edits) - SHOWN} more edits: without --pretty, `do` lists them all"]
        lines += [f"  run  {command}" for command in move.get("run", [])]
        lines += ["  which puts the packages on the disk as well, so look at what it brings before anything uses it"] if "installs_too" in move else []
        lines += [f"  which renews other copies too, inside the ranges that ask for them: {_wording.some(move['renews_too'], 8)}"] if "renews_too" in move else []
        lines += [f"  {move['by_hand']}"] if "by_hand" in move else []
        lines += [f"  then {move['then_install']}"] if "then_install" in move else []
    return lines


def _beside(row: dict[str, Any]) -> str:
    """What has to be done about a package that stands in the way."""
    if not row["ready"]:
        return row["when"]
    if not row["has"]:
        return f"{row['when']}, in {row['ready']}"
    first = f" with `packages upgrade {row['package'].partition(':')[2]} --to {row['ready']}`" if row["when"].startswith("before") else ""
    return f"{row['ready']} fits, move it {row['when']}{first}"


def _holders(rows: list[dict[str, Any]]) -> list[str]:
    old = [row["package"].partition(":")[2] for row in rows if row["when"] == _neighbours.ALREADY]
    return [*((f"  {row['of'] + ', which moves along, ' if 'of' in row else ''}needs {row['package']} {row['range']}, and this project has {row['has']}: {_beside(row)}" if "needed" in row else
               f"  held by {row['package']} {row['has']}, which works with {row['of'] + ' ' if 'of' in row else ''}{row['range']}: {_beside(row)}")
              for row in rows if row["when"] != _neighbours.ALREADY),
            *([f"  not made for the version in use either, so nothing changes for {_wording.some(old, 6)}"] if old else [])]


def _faulty(title: str, rows: list[dict[str, Any]]) -> list[str]:
    """Packages with what speaks against the version in use, and the one that mends it."""
    lines = []
    for row in rows:
        better = f" -> {', '.join(filter(None, (row['mended_by'], row.get('how'), row.get('unsure'))))}" * bool(row["mended_by"]) + (f"; {row['waits']}" if "waits" in row else "")
        better += f", held by {_wording.some([each['package'] + ' (' + each['range'] + ')' for each in row['held_by']], 4)}" if "held_by" in row else ""
        why = "; ".join(reason.removeprefix(f"{row['has']} ") for reason in row["why"])
        lines.append(f"  {row['package']} {row['has'] or ''}: {why or 'no known fault'}{better}")
    return [f"{title} ({len(rows)}):", *_first(lines)] if rows else []


def _forced(rows: list[dict[str, str]]) -> str:
    return ", ".join(f"{pin['file']} forces {pin['range']} ({pin['kind']})" for pin in rows)


def _brought(along: dict[str, Any]) -> list[str]:
    if not along:
        return []
    return [*(f"  {row['package']}: {_forced(row['by'])}" for row in along["forced"]), *(f"  look first: {reason}" for reason in along.get("look_first", [])),
            *_moves(along["do"]), *_first([f"  brought in by: {command}" for command in along["brought_in_by"]])]


def upgrade(report: dict[str, Any]) -> list[str]:
    along = report.get("came_along") or {}
    copies = [*_faulty(f"{report['package']} came along" + (" in other versions" if "steps" in report else ""), along.get("packages", [])), *_brought(along)]
    if "steps" not in report:
        return [*copies, *(f"Not covered: {gap}." for gap in report["gaps"])]
    lines = [f"{report['package']}: {report['now']} -> {report['target']} in {_wording.plural(len(report['steps']), 'step')}" if report["steps"]
             else f"{report['package']} {report['now']}: no step to take"]
    lines += [f"  in use: {reason}" for reason in report["in_use"]]
    for number, step in enumerate(report["steps"], 1):
        mends = step.get("mends")
        lines.append(f"{number}. {step['to']}" + (f", published {step['published']}" if step.get("published") else "")
                     + (f", known vulnerabilities mended: {mends['count']}, the worst {mends['worst']}" if mends else ""))
        lines += [f"  passes {', '.join(step['passes'])}: read their notes too"] if step.get("passes") else []
        lines += [f"  look first: {reason}" for reason in step.get("look_first", [])]
        lines += [f"  {row['for'] + ', which moves along, ' if 'for' in row else ''}needs {row['package']} {row['range']}, "
                  + (f"and this project has {row['has']}" if row["has"] else "which no manifest here asks for") + f": {_beside(row)}" for row in step.get("needs", [])]
        lines += _holders(step.get("holders", []))
        lines += [f"  moves along: {', '.join(f'{name} {version}' for name, version in step['along'].items())}"] if step.get("along") else []
        lines += [f"  patched by this project ({file}): make the patch for {name} again, or drop it" for name, file in step.get("patched", {}).items()]
        lines += [f"  {pin['package'] + ' is ' if 'package' in pin else ''}forced to {pin['range']} by {pin['kind']} in {pin['file']}: whether that goes is the user's decision"
                  for pin in step.get("pinned_by", [])]
        lines += _moves(step.get("do", []))
    for row in report["held_back"]:
        lines.append(f"Held back: {row['to']}, published {row['published']}" + (f", which passes {', '.join(row['passes'])}" if row.get("passes") else ""))
        lines += _holders(row["held_by"])
    uses = report.get("uses") or {}
    if uses:
        lines.append(f"Used in {_wording.plural(uses['files'], 'file')}" + (":" if uses.get("modules") else "."))
        for row in uses.get("modules", []):
            names = ", ".join(f"{name} ({count})" for name, count in list(row.get("names", {}).items())[:12])
            lines.append(f"  {row['module']}: {names or 'loaded'}; {', '.join(row['for_example'][:3])}" + (f" and {row['files'] - 3} more" if row["files"] > 3 else ""))
        lines += [f"  {command}" for command in uses.get("commands", [])]
        lines += [f"  settings: {', '.join(uses['settings'])}"] if uses.get("settings") else []
    lines += [f"Notes: {link}" for link in report["notes"]] if report["steps"] or report["held_back"] else []
    return [*lines, *(f"Left out: {line}." for line in report["left_out"]), *copies, *(f"Not covered: {gap}." for gap in [*report["gaps"], *uses.get("gaps", [])]), *_told(report)]


def outdated(report: dict[str, Any]) -> list[str]:
    along, together = report["came_along"], report["together"]
    lines = [*_faulty("Fix first", report["fix_first"]), *_faulty("Came along, with known faults", along.get("packages", [])), *_brought(along)]
    if together:
        lines.append(f"Move together ({len(together['packages'])}):")
        lines += _first([f"  {row['package']} {row['has']} -> {row['to']}" for row in together["packages"]])
        lines += [f"  look first: {reason}" for reason in together.get("look_first", [])]
        lines += _moves(together["do"])
    lines += [f"Held by the project's own overrides ({len(report['forced'])}):"] if report["forced"] else []
    lines += _first([f"  {row['package']} {row['has']}, and {row['newer']} is out: {_forced(row['by'])}" for row in report["forced"]])
    lines += [f"Patched by the project ({len(report['patched'])}):"] if report["patched"] else []
    lines += _first([f"  {row['package']} {row['has']}, and {row['newer']} is out: {row['by']} patches it" for row in report["patched"]])
    lines += [f"One at a time ({len(report['one_at_a_time'])}):"] if report["one_at_a_time"] else []
    lines += _first([f"  {row['package']} {row['has']} -> {row['newest']}, {_wording.plural(row['lines'], 'line')} further"
                     + (f", held by {', '.join(row['held_by'])}" if "held_by" in row else "") for row in report["one_at_a_time"]])
    lines += [f"Waiting ({len(report['waiting'])}):"] if report["waiting"] else []
    lines += _first([f"  {row['package']} {row['has']}, and {row['newest']} is out, but {row['why']}" for row in report["waiting"]])
    lines += _first([f"Not checked: {row['package']}: {row['why']}" for row in report["not_checked"]])
    lines += [f"{_wording.plural(report['current'], 'package')} at the newest good version."] if report["current"] else []
    return [*lines, *(f"Not covered: {gap}." for gap in report["gaps"]), *_told(report)]


def step(report: dict[str, Any]) -> list[str]:
    began, more = report.get("began"), report.get("moved_more", 0)
    moved = [f"{row['package']} " + (f"{' and '.join(row['from']) or 'new'} -> " if row["from"] != [row["to"]] else "") + row["to"] + (f" ({row['note']})" if "note" in row else "")
             for row in report.get("moved", [])]
    lines = [f"The step began on {began['at']}" + (f" at {began['commit']}" if began["commit"] else "") + f", in {began['folder']}."] if began else []
    title = "Moved" if began else "Moved before the step began, so what that broke counts as broken before"
    lines += [f"{title} ({len(moved) + more}): {'; '.join(moved)}" + (f"; and {more} more" if more else "")] if moved else []
    if gone := report.get("gone"):
        rest = len(gone) + report["gone_more"] - 12
        lines.append(f"No longer locked ({len(gone) + report['gone_more']}): {'; '.join(gone[:12])}" + (f"; and {rest} more" if rest > 0 else ""))
    lines += ["No package has moved since the step began."] if report.get("moved") == [] and not gone else []
    lines += [*_first([f"Not locked: {line}" for line in report.get("disagree", [])]), *_first([f"Not installed yet: {line}" for line in report.get("not_installed", [])])]
    lines += [f"Left over on the disk, though {row['file']} gave it up: {_wording.some(row['packages'], 12)}. To take it away: {row['command']}" for row in report.get("left_over", [])]
    for row in report["checks"]:
        counts = f", {_wording.plural(row['tests']['passed'] + row['tests']['failed'], 'test')}" if row.get("tests") else ""
        lines.append(f"{row['result']}: {row['command']}" + (f": {row['why']}" if "why" in row else "") + f" ({row.get('seconds') or 0:g} s{counts})")
        end = [line for line in row.get("said", "").splitlines() if line.strip()][-12:]
        first = [line for line in row.get("first", []) if line not in {" ".join(shown.split()) for shown in end}]
        lines += [f"  {line}" for line in (*first, *(["…"] if first else []), *end)]
        if new := row.get("deprecated"):
            lines += ["  New in what it prints:", *(f"    {line}" for line in new), *([f"    and {row['deprecated_more']} more"] if row["deprecated_more"] else [])]
    if own := report.get("uncommitted"):
        more = report["uncommitted_more"]
        lines.append(f"Uncommitted before the step, so keep it out of its commit: {', '.join(own)}" + (f" and {more} more" if more else ""))
    return [*lines, *(f"Not covered: {gap}." for gap in report.get("gaps", []))]


def text(action: str, report: dict[str, Any]) -> list[str]:
    """The report of one action, line by line."""
    if "error" in report:
        return [report["error"]]
    place = [f"Part of the project in {report['project']}, whose files are named from there."] if "project" in report else []
    return [*place, *{"check": check, "outdated": outdated, "upgrade": upgrade, "step": step}[action](report), report["next_action"]]
