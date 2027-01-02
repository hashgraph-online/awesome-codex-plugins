"""One-page review packet for the human approver, composed from saved records: no model call and no network."""

from __future__ import annotations

import contextlib
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

from ..changes import integrity, provenance
from ..checks import mutable_inputs, verification
from ..core import managed_path, markdown, markdown_layout, output, redaction, storage
from ..delivery import attestation
from ..delivery.attestation_records import EvidenceError, collect, reanchor_summary
from ..implement import actions, session_links, state, state_first
from ..plan import artifacts
from ..plan.ownership import extract_section_owned_paths
from ..project import journeys
from . import exhibits, prevention, review_findings, review_map
from .review_map import _cell, _code, _place, _plural, _why

NAME = "review-packet.md"
HOTSPOTS = 5
RULINGS = 600
SUMMARY = 160
DIRECTION = ("Decision", "User impact", "Exclusions", "Retirements")
SPOT_FIELDS = ("path", "start", "end", "status", "tags", "complexity", "lines", "score")
MAP_STATES = {"missing": "not built", "stale": "stale", "malformed": "malformed"}
COPIES = "exhibits"  # the bundle's folder of exhibit copies
# Saved reviews in the records folder: `NAME-review.md`, or `NAME-review.json` for a saved provider-review result.
SAVED_REVIEW = re.compile(r".+-review\.(?:md|json)", re.IGNORECASE)
TEMP = "$TMPDIR"  # the system temp folder, named by alias as the home folder is `~`
# Where a path starts, not inside one such as `~/tmp` or `src/tmp`: the temp folder is often a short `/tmp`.
_PATH_START = r"(?<![\w.~$-])"
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")  # what a bundled copy's name, and so its Markdown link, leaves out
NON_VERIFYING = ("Exhibits show what a user tester saw. They verify nothing: no receipt, section record, journey or "
                 "attestation reads them.")


def _integration_error(current: dict) -> EvidenceError:
    capture = "Capture the plan's full test_command with implement-verify, without --section, then build the packet."
    if current["outcome"] == "missing":
        if Path(current["receipt_path"]).is_file():
            return EvidenceError("no-integration", f"The integration receipt cannot be read ({current['error']}). "
                                                   f"{capture}")
        return EvidenceError("no-integration", f"No integration run is recorded. {capture}")
    if current["outcome"] in ("failed", "timed_out"):
        return EvidenceError("failed-integration", f"The integration run {current['outcome'].replace('_', ' ')}; "
                                                   f"fix it. {capture}")
    return EvidenceError("stale-integration", f"{current['error']} {capture}")


def _hotspots_ok(saved: dict) -> bool:
    """Every hotspot holds the fields the packet reads, each of its type."""
    spots = saved.get("hotspots")
    return isinstance(spots, list) and all(
        isinstance(spot, dict) and set(SPOT_FIELDS) <= set(spot) and review_map._valid_hotspot(spot)
        and type(spot["complexity"]) is int and type(spot["lines"]) is int and type(spot["score"]) in (int, float)
        for spot in spots)


def _map(planning: Path, target: Path) -> tuple[dict | None, str]:
    """The saved review map while it binds the current integration run, and its state."""
    path = planning.joinpath(*review_map.RECORDS, review_map.SAVED["review_map"])
    try:
        if review_map.attestation_summary(planning, target) is None:
            return None, "stale" if path.exists() else "missing"
        saved = json.loads(path.read_bytes())
        if not _hotspots_ok(saved):
            raise ValueError("Malformed review map hotspots.")
    except ValueError:
        return None, "malformed"
    return saved, "current"


def _section_files(planning: Path, target: Path, names: list[str]) -> dict[str, list[str]]:
    """Each section's recorded files, else the files its contract declares, repository-relative."""
    completed = state.load_implementation_state(planning).get("completed_sections", {})
    files = {}
    for name in names:
        record = completed.get(name) if isinstance(completed.get(name), dict) else {}
        items = [*provenance._listed(record.get("files_changed")), *provenance._listed(record.get("test_files"))]
        section = planning / "sections" / f"{name}.md"
        if not items and section.is_file():
            items = extract_section_owned_paths(storage.read_text(section))
        files[name] = sorted({path for item in items if (path := provenance.relative(item, target, target))})
    return files


def _findings(planning: Path, target: Path) -> list[dict]:
    """Only show findings checked for this checkout and this version of the report."""
    target_digest = mutable_inputs.digest(str(target))
    folder = planning.joinpath(*review_map.RECORDS)
    found = []
    # By name, as POSIX orders paths: Windows orders them ignoring case, so the packet's bytes would differ there.
    for path in sorted(folder.glob("*.findings.json"), key=_name) if folder.is_dir() else []:
        if not managed_path.check_managed_path(planning, path, single_link=True):
            continue
        with review_findings._state_lock(planning, path):  # never read while a check replaces it
            try:
                record = review_findings.load_record(path)
                report = planning / record["report"]
                stale = None
                if record.get("target_digest") != target_digest:
                    stale = "was not checked in this checkout"
                elif not report.is_file() or hashlib.sha256(report.read_bytes()).hexdigest() != record["report_sha256"]:
                    stale = "changed since its check"
            except (OSError, ValueError):
                found.append({"name": path.name, "record": None, "stale": False})
                continue
        found.append({"name": record["report"].removeprefix("implementation/code_review/"), "record": record,
                      "stale": stale})
    return found


def _name(path: Path) -> str:
    return path.name


def _identity(path: Path) -> tuple[int, int] | None:
    """Which file `path` names, so two spellings of one file, such as names differing in case where the filesystem
    ignores case, count as one."""
    try:
        info = path.stat()
    except OSError:
        return None
    return info.st_dev, info.st_ino


def _unchecked(planning: Path, found: list[dict]) -> list[str]:
    """Saved reviews no findings record covers, so none of their findings was weighed: a readable record covers the
    review it names, and a malformed one the reviews whose check would save it, as the packet lists it as malformed."""
    folder = planning.joinpath(*review_map.RECORDS)
    named = {_identity(planning / entry["record"]["report"]) for entry in found if entry["record"]} - {None}
    malformed = {_identity(folder / entry["name"]) for entry in found if not entry["record"]} - {None}
    return [path.name for path in (sorted(folder.iterdir(), key=_name) if folder.is_dir() else [])
            if SAVED_REVIEW.fullmatch(path.name) and path.is_file() and _identity(path) not in named
            and _identity(path.with_name(f"{path.stem}.findings.json")) not in malformed]


def _exhibit_file(item: dict) -> tuple[Path, str]:
    """Where an exhibit's file is, and whether it is `here`, `missing` or `changed` since it was recorded."""
    folder = Path(item["evidence_dir"])
    try:
        path = folder.expanduser() / item["name"]
    except RuntimeError:  # `~` while no home folder is known
        return folder / item["name"], "missing"
    if not path.is_absolute():  # saved on another system, such as `D:\evidence` read on POSIX
        return path, "missing"
    try:
        data = exhibits.read_file(path)
    except OSError:
        data = None
    if data is None:
        return path, "missing"
    return path, "here" if hashlib.sha256(data).hexdigest() == item["sha256"] else "changed"


def _at(commit: str, dirty: bool | None) -> str:
    return f"`{commit[:12]}`" + (" with uncommitted edits" if dirty else "")


def _plan_name(planning: Path, target: Path) -> str:
    """The plan folder from the target or, kept outside it, from the home folder; a path elsewhere may name an account,
    so there only the folder's own name."""
    if planning.is_relative_to(target):
        return planning.relative_to(target).as_posix()
    shown = exhibits.home_relative(planning)
    return shown if shown.startswith("~") else planning.name


def _folder_name(path: Path) -> str:
    """A folder's own name, or `~` for the home folder, whose name is the account's."""
    return "~" if exhibits.home_relative(path) == "~" else path.name


def _built_for(target: Path) -> str:
    """The repository, folder and commit a plan kept outside its target was built in, as the commit that holds the
    change may not hold the packet. A linked worktree's own folder need not carry the repository's name; the one holding
    its Git data does."""
    try:
        common = session_links.git_common_dir(target)
        if common is None:  # outside Git
            return _code(_folder_name(target))
        holder = common.parent if common.name in (".git", ".bare") else common  # `app/.git`, or a bare `app.git`
        inside = (provenance.git(target, "rev-parse", "--show-prefix") or "").rstrip("/\n")
        name = _code("/".join(filter(None, (_folder_name(holder).removesuffix(".git"), inside))))
        commit = provenance.commit_id(target, "HEAD")
        if commit is None:  # nothing committed yet
            return name
        return f"{name} at commit {_at(commit, bool(attestation.dirty_paths(target)))}"
    except ValueError:  # no Git here, or a repository it cannot read: the line informs, so the packet still builds
        return f"{_code(_folder_name(target))}, whose commit Git could not read"


def _direction(planning: Path) -> dict[str, str]:
    """Only single, explicit lines in the canonical plan. Examples and conflicting entries cannot set direction."""
    plan = artifacts.implementation_plan_path(planning)
    if plan is None:
        return {}
    visible, _ = markdown_layout.markdown_visible_lines(storage.read_text(plan))
    bodies = [body for heading, body in markdown.markdown_h2_sections("\n".join(visible))
              if heading.casefold() == "product direction"]
    if len(bodies) != 1:
        return {}
    values = {}
    for line in bodies[0].splitlines():
        label, _, value = line.partition(":")
        key = label.strip().casefold()
        values[key] = value.strip() if key not in values else ""
    return {label: value for label in DIRECTION if (value := values.get(label.casefold()))
            and value.casefold() not in {"unknown", "pending", "tbd", "todo"}}


def _cases(planning: Path, target: Path, names: list[str]) -> list[dict]:
    """Show even a failed, pending or missing journey, before its section can be recorded."""
    coverage = None
    rows = []
    for name in names:
        cases = journeys.declarations(storage.read_text(planning / "sections" / f"{name}.md"))
        if cases:
            if coverage is None:
                coverage = journeys.source_coverage(planning, target)
            for row in journeys.observed(planning, target, name, cases, coverage=coverage):
                rows.append({"section": name, **row})
    return rows


def gather(planning: Path, target: Path) -> dict:
    """Everything the packet shows, read from saved records; EvidenceError when there is nothing current to show."""
    if state_first.active(planning):
        raise EvidenceError("state-first", "State-first runs keep their checks in status.json; the packet reads a "
                                           "section plan's records.")
    current = verification.integration_report(planning, target)
    if not current["success"]:
        raise _integration_error(current)
    collected = collect(planning, target, external=True)
    names = collected["plan"]["sections"]
    saved_map, map_state = _map(planning, target)
    found = _findings(planning, target)
    return {"planning": _plan_name(planning, target), "target": target, "collected": collected,
            "direction": _direction(planning), "cases": _cases(planning, target, names),
            "built_for": None if planning.is_relative_to(target) else _built_for(target),
            "current": state.completed_sections(planning, target_dir=target), "map": saved_map,
            "map_state": map_state, "files": _section_files(planning, target, names), "findings": found,
            "unchecked": _unchecked(planning, found), "prevention": prevention.inspect(planning, target),
            "integrity": integrity.postflight_report(planning, target),
            "amendments": actions.whole_change_review(planning).get("amendments", []),
            "exhibits": [(item, *_exhibit_file(item)) for item in exhibits.load(planning)]}


def _shown_command(argv: list[str], data: dict) -> str:
    """Respect the journey's replay limits wherever the same command appears."""
    case = next((row for row in data.get("cases", []) if row["argv"] == argv), None)
    return _replay(case, data["target"]) if case else _command(argv, data["target"])


def _run(run: dict | None, data: dict) -> str:
    if run is None:
        return "none"
    if run["kind"] == "captured":
        return f"{_shown_command(run['command'], data)} exited {run['exit_code']}"
    return f"{run['kind']} evidence ({run['outcome']})"


def _verdicts(runs: list[dict]) -> list[dict]:
    """Failing runs that show a check failing: declared ones, and captured ones whose exit code is the check's own
    verdict, never a pass whose child processes escaped or a cancelled run."""
    return [run for run in runs if run["kind"] != "captured" or run["exit_code"] not in verification.NO_VERDICT]


def _reds(runs: list[dict], waiver: dict | None = None) -> str:
    """Failing runs by kind, after the waiver a section records instead of a red run, as `_waiver` shows it."""
    kinds = {kind: sum(run["kind"] == kind for run in _verdicts(runs)) for kind in ("captured", "declared")}
    shown = [] if waiver is None else [f"waived ({waiver['kind']})"]
    return ", ".join(shown + [f"{count} {kind}" for kind, count in kinds.items() if count]) or "none"


def _waiver(entry: dict, target: Path) -> dict[str, str] | None:
    """The kind and reason of the waiver a section records instead of a red run, ready to show, or None without one.
    The packet renders records that no longer hold, so a garbled field shows as unreadable."""
    if (waiver := entry.get("waiver")) is None:
        return None
    kind, reason = (waiver.get(key) if isinstance(waiver, dict) else None for key in ("kind", "reason"))
    return {"kind": _code(kind) if isinstance(kind, str) else "unreadable",
            "reason": _summary(reason, target) if isinstance(reason, str) else "unreadable"}


def _counts(saved_map: dict | None) -> dict[str, dict[str, int]]:
    if saved_map is None:
        return {}
    return {entry["path"]: {status: sum(item["lines"] for item in entry["ranges"] if item["status"] == status)
                            for status in review_map.STATUSES} for entry in saved_map["files"]}


def _shorten(text: str, target: Path, limit: int) -> str:
    """Text from a record as one code span, so no Markdown, link or HTML in it renders; made private before it is cut
    short, so a cut never leaves part of a path or secret the filter would miss."""
    text = _private(text, target)
    return _code(text if len(text) <= limit else f"{text[:limit - 1]}…")


def _summary(text: str, target: Path, limit: int = SUMMARY) -> str:
    """Free text from a record on one line, made private while its lines are apart, as the secret filter reads
    them; then line breaks read as spaces, other spacing as written."""
    return _shorten(re.sub(r"[ \t]*[\r\n]+[ \t]*", " ", _private(text.strip(), target)), target, limit)


def _command(argv: list[str], target: Path) -> str:
    """A recorded command quoted as a shell takes it. Each argument is made private before quoting, which would turn a
    `'` in a path into `'"'"'` the path filter never matches. A home path keeps its `~/` bare, which a shell expands
    to the reader's home; an argument recorded with a leading `~` of its own, and any other alias, such as `$TMPDIR`,
    which a shell might expand to nothing, stay quoted as text."""
    def quoted(argument: str) -> str:
        private = _private(argument, target)
        home = "" if argument.startswith("~") else "~/" if private.startswith("~/") else "~" if private == "~" else ""
        rest = private[len(home):]
        return home + (shlex.quote(rest) if rest or not home else "")

    return _shorten(" ".join(map(quoted, argv)), target, SUMMARY)


def _confirmed_by(item: dict, data: dict) -> str:
    """Show the matched diagnostic, even when the check printed a summary afterwards."""
    run = item["confirmations"][-1]
    return (f"confirmed by {_shown_command(run['command'], data)}, which exited {run['exit_code']} "
            f"after printing {_summary(run['expect_failure'], data['target'])}")


def _location(item: dict, links: dict[str, str] | None) -> str:
    """Where to view an exhibit: its bundled copy, or its file in the evidence folder."""
    return _code(links[item["id"]] if links is not None else f"{item['evidence_dir']}/{item['name']}")


def _needs_eyes(data: dict, links: dict[str, str] | None) -> list[str]:
    collected, saved, target, eyes = data["collected"], data["map"], data["target"], []
    for spot in sorted(saved["hotspots"] if saved else [], key=lambda spot: spot["status"] != "unproven")[:HOTSPOTS]:
        eyes.append(f"- {spot['status'].capitalize()}: {_code(_place(spot))} ({_why(spot)})")
    if saved and saved["coverage"]["source"] == "none":
        eyes.append("- The review map measured no coverage, so its unproven lines only show that none was measured.")
    if data["map_state"] != "current":
        eyes.append(f"- Review map {MAP_STATES[data['map_state']]}: no line shows whether a test proves it; build it "
                    "with `review-map --base <commit before the change>` from the current integration run.")
    for entry in data["findings"]:
        if entry["record"] is None:
            eyes.append(f"- Findings record {_code(entry['name'])} is malformed; check its review again.")
        elif entry["stale"]:
            eyes.append(f"- The review {_code(entry['name'])} {entry['stale']}; check it again.")
        else:
            for item in entry["record"]["findings"]:
                if item["status"] == "supported":
                    continue
                where = _code(_place(item["location"])) if item["location"] else "no location"
                what = ("unsupported: " + ", ".join(item["reasons"]) if item["status"] == "unsupported"
                        else _confirmed_by(item, data))
                eyes.append(f"- Finding {item['id']} of {_code(entry['name'])} ({item['severity'] or 'no severity'}, "
                            f"{where}) {what}: {_summary(item['summary'], target)}")
    for name in data["unchecked"]:
        eyes.append(f"- The review {_code(name)} has no findings record, so none of its findings was checked "
                    "against the code it cites (`review-findings check`).")
    if not data["unchecked"] and not any(entry["record"] and not entry["stale"] for entry in data["findings"]):
        eyes.append("- No review was checked against the code it cites (`review-findings check`).")
    scan = data["integrity"]
    if scan is None:
        eyes.append("- Integrity scan did not run: no base was recorded at implement setup.")
    elif "flags" not in scan:
        eyes.append(f"- Integrity scan failed: {_summary(scan.get('error') or 'unknown error', target)}")
    for flag in (scan or {}).get("flags", []):
        verdict = (f"justified: {_summary(flag['justification'], target)}" if "justification" in flag
                   else "unjustified" if flag["blocking"] else "advisory")
        where = f"{flag['path']}:{flag['line']}" if flag.get("line") else str(flag["path"])
        eyes.append(f"- Integrity flag {_code(str(flag['kind']))} at {_code(where)}: {verdict}")
    if (integration := collected["integration"]) and integration["kind"] != "captured":
        eyes.append(f"- Integration passed on {integration['kind']} evidence, not a captured run.")
    for name in collected["plan"]["sections"]:
        entry = collected["sections"].get(name)
        if entry is None:
            eyes.append(f"- {name} is not recorded.")
            continue
        if name not in data["current"]:
            eyes.append(f"- {name}'s record no longer holds: its contract, evidence or a section it depends on "
                        "changed since; record it again.")
        if entry["green"]["kind"] != "captured":
            evidence = "; ".join(entry["green"].get("evidence") or [])
            eyes.append(f"- {name} passed on {entry['green']['kind']} evidence, not a captured run: "
                        f"{_summary(evidence, target)}")
        reds = _verdicts(entry["red"])
        if (waiver := _waiver(entry, target)) is not None:
            eyes.append(f"- {name} waives its red run ({waiver['kind']}) on the builder's word: {waiver['reason']}")
        elif not any(run["kind"] == "captured" for run in reds):
            eyes.append(f"- {name} has no captured failing run before its passing run"
                        + (", only a declared one" if reds else "")
                        + ("; it was recorded before red runs were required." if entry["pre_gate"] else "."))
        for item in entry.get("reanchors", []):
            eyes.append(f"- {name}'s compatibility checks were re-anchored after its work started, binding its "
                        "contract as it then stood; check that the checks still protect what callers rely on and "
                        "that the contract still meets the request "
                        f"({reanchor_summary(item, _code)}): {_summary(item['reason'], target)}")
    for item in data["amendments"]:
        eyes.append(f"- {item['section']}'s contract was amended after its work started; check that it still meets the "
                    f"request: {_summary(item['finding'], target) if item['finding'] else 'no finding was saved.'}")
    for item, _, presence in data["exhibits"]:
        name = f"Exhibit {item['id']} {_code(item['name'])}"
        if presence == "missing":
            eyes.append(f"- {name} is missing from {_code(item['evidence_dir'])}; bundles leave it out.")
        elif presence == "changed":
            eyes.append(f"- {name} changed since it was recorded; record it again if the new file is what the "
                        "tester saw. Bundles leave it out.")
        else:
            eyes.append(f"- {name} ({item['kind']}, {', '.join(item['requirements'])}): view it at "
                        f"{_location(item, links)}; it verifies nothing.")
    rulings = collected["finish_review"]
    if rulings is None:
        eyes.append("- No whole-change rulings are saved.")
    else:
        model = _code(rulings["model"]) if rulings["model"] else "an unnamed model"
        label = f"Whole-change rulings recorded at Finish by {model}" if rulings["reviewed"] else "Not reviewed"
        eyes.append(f"- {label}: {_summary(rulings['rulings'], target, RULINGS)}")
    return eyes


def _verified(data: dict) -> list[str]:
    """What saved runs show by machine: captured runs only, from records that still hold."""
    collected, current = data["collected"], data["current"]
    names = collected["plan"]["sections"]
    entries = {name: entry for name, entry in collected["sections"].items() if name in current}
    integration = collected["integration"]
    passing = sum(entry["green"]["kind"] == "captured" and entry["green"]["outcome"] == "passed"
                  for entry in entries.values())
    red = sum(any(run["kind"] == "captured" for run in _verdicts(entry["red"])) for entry in entries.values())
    lines = ([f"- Integration: {_run(integration, data)} on sources `{integration['source_digest'][:12]}`."]
             if integration["kind"] == "captured" else [])
    lines += [f"- Sections passing on a captured run: {passing} of {len(names)}.",
              f"- Sections with a captured failing run before passing: {red} of {len(names)}."]
    recorded = {(name, case) for name, entry in entries.items() for case in entry["journeys"]}
    verified = sorted(f"{case['section']}: {case['id']}" for case in data.get("cases", [])
                      if case["status"] == "passed" and (case["section"], case["id"]) in recorded)
    if verified:
        lines.append(f"- Acceptance journeys: {', '.join(map(_code, verified))}.")
    if saved := data["map"]:
        summary, mutation, coverage = saved["summary"], saved["mutation"], saved["coverage"]["source"]
        lines.append(f"- Review map: {summary['proven']} of {_plural(summary['measured'], 'changed line')} proven "
                     + ("with no coverage" if coverage == "none" else f"by {coverage} coverage")
                     + (f"; mutants: {mutation['detected']} detected, {mutation['survived']} survived."
                        if mutation.get("loaded") else "."))
    scan = data["integrity"]
    if scan is not None and "flags" in scan:
        lines.append("- Integrity scan: " + ("clean." if not scan["flags"] else
                                             f"{_plural(len(scan['flags']), 'flag')}, {len(scan['unjustified'])} "
                                             "unjustified.") + (f" {_summary(scan['note'], data['target'])}" if "note" in scan else ""))
    if records := [entry["record"] for entry in data["findings"] if entry["record"] and not entry["stale"]]:
        counts = {status: sum(item["status"] == status for record in records for item in record["findings"])
                  for status in review_findings.STATUSES}
        shown = ", ".join(f"{count} {status}" for status, count in counts.items())
        lines.append(f"- Review findings as checked: {shown} across {_plural(len(records), 'checked review')}.")
    return lines


def _each(entries: dict[str, dict], show) -> str:
    """One requirement's cell: the only section's value, or each section's value under its name."""
    if len(entries) == 1:
        return show(*entries.values())
    return "; ".join(f"{name}: {show(entry)}" for name, entry in entries.items())


def _requirements(data: dict) -> list[str]:
    collected, counts = data["collected"], _counts(data["map"])
    files = "Files (proven/weak/unproven lines)" if data["map"] else "Files"
    rows = [f"| Requirement | Sections | {files} | Passing run | Failing first | Late failing | Journeys |",
            "|---|---|---|---|---|---|---|"]
    for requirement in collected["plan"]["requirements"]:
        covering = [name for name, entry in collected["sections"].items() if requirement in entry["requirements"]]
        if not covering:
            rows.append(f"| {requirement} | not covered | | | | | |")
            continue
        paths = sorted({path for name in covering for path in data["files"][name]})
        shown = [_code(path) + (" ({proven}/{weak}/{unproven})".format(**counts[path]) if path in counts else "")
                 for path in paths]
        entries = {name: collected["sections"][name] for name in covering}
        rows.append("| " + " | ".join(_cell(cell) for cell in (
            requirement, ", ".join(covering), ", ".join(shown) or "none",
            _each(entries, lambda entry: _run(entry["green"], data)),
            _each(entries, lambda entry: _reds(entry["red"], _waiver(entry, data["target"]))),
            _each(entries, lambda entry: _reds(entry["late_red"])),
            _each(entries, lambda entry: ", ".join(map(_code, entry["journeys"])) or "none"))) + " |")
    return rows


def _exhibit_rows(data: dict, integration_digest: str | None, links: dict[str, str] | None) -> list[str]:
    rows = [NON_VERIFYING, "", "| Exhibit | Kind | Requirements | Commit | SHA-256 | Sources | Secret scan | File |",
            "|---|---|---|---|---|---|---|---|"]
    for item, _, presence in data["exhibits"]:
        sources = ("commit only" if item["source_digest"] is None else "not compared" if integration_digest is None
                   else "same sources" if item["source_digest"] == integration_digest else "other sources")
        if presence != "here":
            place = presence
        else:
            place = f"[here]({links[item['id']]})" if links is not None else f"here: {_location(item, links)}"
        rows.append("| " + " | ".join(_cell(cell) for cell in (
            f"{item['id']} {_code(item['name'])}", item["kind"], ", ".join(item["requirements"]),
            _at(item["commit"], item["dirty"]),
            f"`{item['sha256'][:12]}`", sources, "scanned" if item["scanned"] else "not scanned", place)) + " |")
    return rows


def _product(data: dict) -> str:
    fields, target = data.get("direction", {}), data["target"]
    lines = [f"{label}: " + (_summary(fields[label], target) if label in fields else "unknown")
             for label in DIRECTION]
    return "**Product direction** · " + " · ".join(lines)


def _private_option(arg: str) -> bool:
    # Unknown switches can take inline programs as values, including combined flags like sh -lc.
    if arg in {"-q", "-v", "-B", "-m", "--quiet", "--verbose"}:
        return False
    return arg.startswith("-") or arg.casefold() in {"/c", "/k"} or redaction.secret_name(arg)


def _replay(case: dict, target: Path) -> str:
    """Show a short check directly. Keep inline programs, credentials and long commands in the plan."""
    argv, selector = case["argv"], case["check"]
    if (len(shlex.join(argv)) <= SUMMARY
            and all(re.fullmatch(r"[\w./:-]+", arg) and not _private_option(arg) for arg in argv[1:])):
        return _command(argv, target)
    private = any(value == selector and _private_option(flag) for flag, value in zip(argv, argv[1:]))
    show = not private and re.fullmatch(r"[\w./:-]+", selector) and not _private_option(selector)
    prefix = f"{_summary(selector, target)} using the " if show else "See the "
    return (f"{prefix}declared argv for {_code(case['id'])} "
            f"in {_code('sections/' + case['section'] + '.md')}")


def _journey_rows(data: dict) -> list[str]:
    target = data["target"]
    rows = ["The driver reports observations and causes. Check the declared command before replaying it.", ""]
    for case in data["cases"]:
        identity = _code(f"{case['section']}: {case['id']}")
        status = case["status"]
        if "exit_code" in case:
            status += f", exited {case['exit_code']}"
        observed = _summary(case["observed"], target) if "observed" in case else "no observation"
        cause = f" · Reported cause: {case['cause']}" if "cause" in case else ""
        rows.extend([f"- {identity} ({case['requirement']}, {status}) · Actor: {_summary(case['actor'], target)}",
                     f"  - Start: {_summary(case['starting_state'], target)} · Action: {_summary(case['action'], target)}",
                     f"  - Expected: {_summary(case['expected'], target)} · Observed: {observed}{cause}",
                     f"  - Replay: {_replay(case, target)}"])
    return rows


def _prevention(data: dict) -> list[str]:
    target = data["target"]
    lines = ["These links add no verification credit. Check the counterexample and control against the finding.", ""]
    for note in data["prevention"]:
        reference = f"{note['report']}#{note['finding']}"
        decision = note["method"] if note["state"] == note["method"] else f"{note['method']}, {note['state']}"
        lines.append(f"- {_code(reference)} ({decision}) in {_summary(note['area'], target)}. "
                     f"Cause {_summary(note['cause'], target)}. Owner {_summary(note['owner'], target)}. "
                     f"Gap {_summary(note['gap'], target)}.")
        if note["state"] == "stale":
            lines.append(f"  - {_summary(note['reason'], target)}")
        else:
            lines.append(f"  - Counterexample {_summary(note['expect_failure'], target)}.")
            if note["state"] == "paired":
                lines.append(f"  - Control {_summary(note['expect_pass'], target)} in {_code(note['receipt'])}.")
    return lines


def _evidence_links(data: dict) -> list[str]:
    """Where the packet's evidence is. Attestations and certificates reread the plan from below the target root, so a
    plan kept outside it has neither."""
    saved_map = "/".join((data["planning"], *review_map.RECORDS, review_map.SAVED["markdown"]))
    shown_map = "- Review map: " + (f"{_code(saved_map)}." if data["map"] else f"{MAP_STATES[data['map_state']]}.")
    if data.get("built_for"):
        return ["Paths are in the plan folder, outside the target.", "", shown_map,
                ("- Attestation statement and delivery certificate: none, as both reread the plan from below the "
                 "target root."),
                ("- Requirement history: `why REQ-ID --planning-dir PLAN`, where PLAN is the plan folder, explains a "
                 "requirement from these records.")]
    statement = attestation.statement_name(data["planning"])
    verify = f"attest-verify --statement {statement}"
    return ["Paths are in the repository.", "", shown_map,
            (f"- Attestation statement: {_code(statement)}, once attest-build runs after the commit that holds this "
             f"packet; check it offline with {_code(verify)}."),
            "- Delivery certificate: `certificate build` writes it beside the checkout.",
            "- Requirement history: `why REQ-ID` explains a requirement from these records."]


def render(data: dict, links: dict[str, str] | None = None) -> str:
    """The packet's Markdown; with `links`, which maps exhibit IDs to bundled copies, the bundle's copy."""
    collected = data["collected"]
    integration = collected["integration"]
    digest = integration.get("source_digest") if integration["kind"] == "captured" else None
    recorded = len(collected["sections"])
    summary = data["map"]["summary"] if data["map"] else None
    built_for = f" for {data['built_for']}" if data.get("built_for") else ""
    head = (f"Plan {_code(data['planning'])}{built_for}: "
            f"{_plural(len(collected['plan']['requirements']), 'requirement')}, "
            f"{_plural(len(collected['plan']['sections']), 'section')} ({recorded} recorded). Integration "
            f"{_run(integration, data)}" + (f" on sources `{digest[:12]}`" if digest else "")
            + ". Review map: "
            + (f"{summary['score']}% proven ({summary['proven']} proven, {summary['weak']} weak, "
               f"{_plural(summary['unproven'], 'unproven line')})." if summary and summary["measured"]
               else "no measured lines." if summary else f"{MAP_STATES[data['map_state']]}."))
    out = ["# Review packet", "", head, "", _product(data), "", "## Needs human eyes", "", *_needs_eyes(data, links), "",
           "## Machines verified", "", *_verified(data), "", "## Requirements", "", *_requirements(data), ""]
    if data.get("cases"):
        out.extend(["## Journey replay", "", *_journey_rows(data), ""])
    if data.get("prevention"):
        out.extend(["## Prevention (non-verifying)", "", *_prevention(data), ""])
    if data.get("properties"):
        out.extend(["## Property checks (non-verifying)", "", data["properties"], ""])
    if data.get("outcomes"):
        out.extend(["## Outcomes (non-verifying)", "", data["outcomes"], ""])
    if data.get("performance"):
        out.extend(["## Application performance", "", data["performance"], ""])
    if data["exhibits"]:
        out += ["## Runtime exhibits (non-verifying)", "", *_exhibit_rows(data, digest, links), ""]
    return "\n".join([*out, "## Evidence links", "", *_evidence_links(data), ""])


def _temp_folders() -> list[Path]:
    """The system temp folder, as named and resolved, unless it sits right under the filesystem root, as `/tmp` does:
    such a shared folder names no account, and a path in it means the same on every machine."""
    try:
        temp = Path(tempfile.gettempdir())
        return [] if temp.parent.parent == temp.parent else [temp, temp.resolve()]
    except (OSError, RuntimeError):  # No usable temp folder.
        return []


def _pytest_account(text: str, flags: int) -> str:
    """Pytest's temp folder `pytest-of-<account>` names the account wherever it sits, under any temp folder or a
    home-relative one: show `pytest-of-$USER`, for this account's name, which may hold spaces, or any other."""
    names = [r"[\w.@-]+"]
    with contextlib.suppress(ImportError, KeyError, OSError):  # No account name is known.
        names.insert(0, re.escape(getpass.getuser()))
    return re.sub(r"(?<![\w.-])pytest-of-(?:" + "|".join(names) + r")(?![\w.@-])", "pytest-of-$USER", text,
                  flags=flags)


def _private(text: str, target: Path) -> str:
    """Name no path under the checkout, the home folder or the system temp folder, no account in pytest's folders, and
    no secret: the packet may be committed or shared. A root matches with either slash, escaped as a Python repr or
    JSON text prints it, and on Windows in any case; the temp folder only where a path starts."""
    roots = {**dict.fromkeys(_temp_folders(), (TEMP, _PATH_START)), target: (".", "")}
    try:
        home = Path.home()
        roots.update({home: ("~", ""), home.resolve(): ("~", "")})
    except (OSError, RuntimeError):  # No home folder is known.
        pass
    # A filesystem root is its own parent: never a bare `/` or `C:\`, but a home such as `/root` all the same.
    spellings = {spelling: mapping for root, mapping in roots.items() if root.parent != root
                 for plain in (str(root), root.as_posix())
                 for spelling in (plain, plain.replace("\\", "\\\\"), json.dumps(plain)[1:-1])}
    flags = re.IGNORECASE if os.name == "nt" else 0
    for root, (alias, start) in sorted(spellings.items(), key=lambda item: len(item[0]), reverse=True):
        # Only where a path ends, never inside a longer name such as `repo2`.
        text = re.sub(start + re.escape(root) + r"(?![\w-]|\.\w)", lambda _, alias=alias: alias, text, flags=flags)
    return redaction.redact(_pytest_account(text, flags))


def _in_repository(folder: Path, place: Path) -> bool:
    """Whether a commit or receipt of the repository holding `place` could take `folder` in: it lies in that work tree,
    in another checkout of the repository or, outside Git, in `place` itself."""
    if storage.holds(exhibits.repository(place), folder):
        return True
    checkout = session_links.git_common_dir(next((part for part in (folder, *folder.parents) if part.is_dir()), None))
    common = session_links.git_common_dir(place)
    return checkout is not None and common is not None and checkout.samefile(common)


def _bundle(folder: Path, planning: Path, target: Path, data: dict) -> dict[str, str]:
    """Each present exhibit's copy in the bundle, once the folder is checked; missing or changed ones stay out."""
    if any(_in_repository(storage.real_path(folder), place) for place in (target, planning)):
        raise EvidenceError("invalid-bundle", "Write the bundle outside the repository, its other checkouts and the "
                                              "folder or repository that holds the plan, where it is neither "
                                              "committed nor read by receipts.")
    if folder.is_symlink() or (os.path.lexists(folder) and not folder.is_dir()):
        raise EvidenceError("invalid-bundle", f"{folder} is a link or a file; bundle into a new or empty folder.")
    if entries := sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []:
        more = ", …" if len(entries) > 3 else ""
        raise EvidenceError("invalid-bundle", f"{folder} holds {', '.join(entries[:3])}{more}; bundle into a new or "
                                              "empty folder.")
    return {item["id"]: f"{COPIES}/{item['id']}-{_UNSAFE.sub('-', item['name'])}"
            for item, _, presence in data["exhibits"] if presence == "here"}


def _move(staging: Path, folder: Path) -> None:
    """Move the staged bundle into place: one step on POSIX, which replaces the checked-empty folder. Where a folder
    cannot be replaced, as on Windows, the empty one goes first and comes back if the move fails."""
    try:
        os.replace(staging, folder)
    except OSError:
        if not folder.is_dir():
            raise
        folder.rmdir()  # checked empty
        try:
            os.replace(staging, folder)
        except OSError:
            folder.mkdir()
            raise


def _write_bundle(folder: Path, data: dict, links: dict[str, str], page: str) -> None:
    """Stage the copies and the packet in a hidden sibling folder, then move it into place, so a refusal or failure
    part way leaves nothing, not even a parent folder it made. Each copy holds the bytes whose digest matched,
    scanned again when they are text."""
    made = [parent for parent in (folder.parent, *folder.parent.parents) if not parent.exists()]  # deepest first
    staging = None
    try:
        folder.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=f".{folder.name}.", dir=folder.parent))  # owner-only, as is COPIES
        (staging / COPIES).mkdir(mode=0o700)
        for item, path, _ in data["exhibits"]:
            if item["id"] not in links:
                continue
            copy = exhibits.read_file(path)
            if copy is None or hashlib.sha256(copy).hexdigest() != item["sha256"]:
                raise EvidenceError("exhibit-changed", f"Exhibit {item['id']} changed while bundled; bundle again.")
            if item["kind"] in exhibits.TEXT_KINDS and (problem := exhibits.text_problem(item["name"], copy)):
                raise problem
            storage.write_bytes(staging / links[item["id"]], copy)
        storage.write_bytes(staging / NAME, page.encode("utf-8"))
        _move(staging, folder)
        made = []
    except OSError as exc:
        raise EvidenceError("invalid-bundle", f"Could not write the bundle {folder}: {exc}") from None
    finally:
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)
        for parent in made:
            with contextlib.suppress(OSError):
                parent.rmdir()


def build(args) -> int:
    """review-packet: write the one-page packet, and with --bundle a shareable copy beside the exhibits it lists."""
    try:
        planning = storage.resolve_path(args.planning_dir)
        exhibits.require_plan(planning)
        target = mutable_inputs.target_directory(planning, getattr(args, "target_dir", None))
        if args.bundle is not None and not args.bundle.strip():
            raise EvidenceError("invalid-bundle", "Name the folder to bundle into after --bundle.")
        bundle = storage.absolute_path_no_follow(args.bundle) if args.bundle is not None else None
        with verification.verification_lock(planning):
            data = gather(planning, target)
            if getattr(args, "property_report", None):
                from ..testing import properties

                data["properties"] = properties.packet(Path(args.property_report), target)
            if getattr(args, "outcome_report", None):
                from ..delivery import outcomes

                data["outcomes"] = outcomes.packet(Path(args.outcome_report), target)
            if getattr(args, "performance_report", None):
                from ..checks import performance

                data["performance"] = performance.packet(Path(args.performance_report), target)
            destination = planning.joinpath(*review_map.RECORDS, NAME)
            managed_path.check_managed_path(planning, destination, single_link=True)
            links = _bundle(bundle, planning, target, data) if bundle else None
            storage.write_bytes(destination, _private(render(data), target).encode("utf-8"))
            if bundle:  # after the packet, so a bundle that fails leaves the packet current and nothing else
                _write_bundle(bundle, data, links, _private(render(data, links), target))
    except EvidenceError as exc:
        return output.print_json({"success": False, **output.error_fields(exc)}, 1)
    except TimeoutError as exc:  # a capture or check held its lock past the wait: no record is at fault
        return output.print_json({"success": False, "error_code": "plan-busy", "error": str(exc)}, 1)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return output.print_json({"success": False, "error_code": "invalid-record", "error": str(exc)}, 1)
    away = [f"{item['id']} {item['name']} ({presence})" for item, _, presence in data["exhibits"] if presence != "here"]
    unscanned = [f"{item['id']} {item['name']}" for item, _, _ in data["exhibits"]
                 if links and item["id"] in links and item["kind"] not in exhibits.TEXT_KINDS]
    return output.print_json({"success": True, "packet_path": str(destination),
                              **({"exhibits_not_here": away} if away else {}),
                              **({"bundle": {"path": str(bundle), "exhibits": sorted(links.values()),
                                             "unscanned": unscanned,
                                             "note": "Nothing was uploaded, and exhibits not here were left out. Look "
                                                     "at each unscanned image or clip for secrets before you share "
                                                     "the bundle."}} if bundle and links is not None else {})})
