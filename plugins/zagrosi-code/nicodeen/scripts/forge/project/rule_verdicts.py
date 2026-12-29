"""Read and judge the verdict on each binding rule: its quote from the plan or the change, or the user's ruling."""

from __future__ import annotations

import functools
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..core import markdown_layout as _markdown_layout
from ..core import storage as _storage
from . import rule_header as _rule_header
from . import rule_sources as _rule_sources
from .rule_matching import select
from .rule_scope import RuleError, Scope, resolved_path

RECORD = Path("implementation") / "code_review" / "rules.json"
# Finish keeps its verdicts and the user's rulings beside the record, since it never edits plan or section files.
VERDICTS_PATH = RECORD.with_name("rule-verdicts.json")
RULINGS_LOG = RECORD.with_name("rule-decisions.md")
VERDICTS = ("followed", "not_applicable", "conflicting", "requires_decision")
RULED = frozenset({"conflicting", "requires_decision"})
PASSING = frozenset({"no_rules", "ruled", "conforming"})
MAX_VERDICT_BYTES = 1024 * 1024
MIN_EVIDENCE = 8
# Where a `followed` quote lies. Finish records each quote's side, so a later edit cannot leave it on the other.
SIDES = {"plan": "the plan", "added": "an added line of the change", "removed": "a removed line of the change",
         "touched": "the touched files"}
NO_RULES = "no rules apply"
QUOTED = re.compile(r'"[^"\n]*[^\s"][^"\n]*"|“[^”\n]*[^\s”][^”\n]*”')


def _quotable(planning_dir: Path, target_dir: Path, stage: str, current: Scope) -> tuple[dict[str, str], str]:
    """What a `followed` quote must lie within, by side, one line per row with its whitespace collapsed, and where
    that is: the plan's visible lines, the change's added and removed lines, or, when the change cannot be read, the
    touched files' current lines."""
    if stage == "plan":
        from ..plan import artifacts as _artifacts

        paths = [*current.sections, planning_dir / "sections" / "index.md",
                 _artifacts.implementation_plan_path(planning_dir)]
        lines = [line for path in dict.fromkeys(paths) if path is not None and path.is_file()
                 for line in _markdown_layout.visible_markdown(_storage.read_text(path)).split("\n")]
        sides, where = {"plan": lines}, SIDES["plan"]
    elif current.changes is not None:
        hunks = [hunk for change in current.changes for hunk in change.hunks]
        sides = {"added": [text for hunk in hunks for _, text in hunk.added],
                 "removed": [text for hunk in hunks for _, text in hunk.removed]}
        where = "an added or removed line of the change"
    else:
        lines, where = [], SIDES["touched"]
        sides = {"touched": lines}
        for relative in current.touched:
            if not (target_dir / relative).is_file():  # a folder, a deleted file, or a pipe that would never end
                continue
            try:
                lines.extend(_rule_sources.read_source(target_dir, relative).split("\n"))
            except _rule_header.SourceError:
                continue
    return {side: "\n".join(" ".join(line.split()) for line in lines) for side, lines in sides.items()}, where


def listed_verdicts(data: Any, code: str, label: str) -> list[dict[str, str]]:
    """Exactly `{"verdicts": [...]}`, each item exactly id, verdict, evidence and an optional ruling, as strings."""
    if not isinstance(data, dict) or set(data) != {"verdicts"} or not isinstance(data["verdicts"], list):
        raise RuleError(code, f'{label} must hold exactly {{"verdicts": [...]}}.')
    seen: set[str] = set()
    for number, item in enumerate(data["verdicts"], 1):
        if (not isinstance(item, dict) or not {"id", "verdict", "evidence"} <= set(item) <= {
                "id", "verdict", "evidence", "ruling"} or not all(isinstance(value, str) for value in item.values())):
            raise RuleError(code, f"{label} verdict {number} must hold exactly id, verdict, evidence and an optional "
                                  "ruling, all strings.")
        if item["verdict"] not in VERDICTS:
            raise RuleError(code, f"{label} gives {item['id']} the verdict {item['verdict']!r}; use "
                                  f"{', '.join(VERDICTS)}.")
        if item["id"] in seen:
            raise RuleError(code, f"{label} gives {item['id']} two verdicts.")
        seen.add(item["id"])
    return data["verdicts"]


def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """JSON keeps the last of two equal keys; a second verdict must not silently replace the first."""
    found: dict[str, Any] = {}
    for key, value in pairs:
        if key in found:
            raise ValueError(f"the key {key!r} appears twice")
        found[key] = value
    return found


def read_verdicts(value: str, target_dir: Path, planning_dir: Path) -> list[dict[str, str]]:
    """The verdicts file, read strictly. It stays outside the target or among the plan's own records there, which
    the change leaves out, so the change the quotes are checked against never holds the file itself."""
    from ..delivery.attestation import read_regular
    from ..changes.integrity import _excluded

    path = _storage.expand_home(value).absolute()
    located, root = resolved_path(path, value, "rules-bad-verdicts"), target_dir.resolve()
    if located == _storage.real_path(planning_dir / RECORD):
        raise RuleError("rules-bad-verdicts", f"{value} is the record the check writes; save the verdicts as "
                                              f"{VERDICTS_PATH.name} beside it.")
    if located.is_relative_to(root) and not located.relative_to(root).as_posix().startswith(
            _excluded(planning_dir, target_dir)):
        raise RuleError("rules-bad-verdicts", f"{value} is inside the target, where the change would hold its quotes; "
                                              "keep it outside the target or in the planning directory's "
                                              f"{VERDICTS_PATH.parent.as_posix()}.")
    try:
        data = json.loads(read_regular(path, MAX_VERDICT_BYTES).decode("utf-8-sig"), object_pairs_hook=unique_keys)
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise RuleError("rules-bad-verdicts", f"{value} is not a UTF-8 JSON file of at most "
                                              f"{MAX_VERDICT_BYTES // 1024} KiB: {exc}") from exc
    return listed_verdicts(data, "rules-bad-verdicts", value)


def _names(rule_id: str, text: str) -> bool:
    return re.search(rf"(?<![\w.-]){re.escape(rule_id)}(?![\w-]|\.\w)", text) is not None


def ruling_problem(rule_id: str, ruling: str | None, rows: dict[str, tuple[dict[str, str], list[str]]]) -> str | None:
    """Why a ruling does not record the user's decision on this rule, or None."""
    if not ruling or not ruling.strip():
        return "needs a ruling: the DEC-* decision-log row recording the user's decision"
    ruling = ruling.strip()
    if ruling not in rows:
        return f"names ruling {ruling}, which neither the plan's decision logs nor {RULINGS_LOG.name} holds"
    row, problems = rows[ruling]
    if problems:
        return f"names ruling {ruling}, which the decision-log check rejects: {problems[0]}"
    if row["Decided by"].lower() != "user":
        return f"names ruling {ruling}, decided by {row['Decided by'] or 'nobody'}, not the user"
    if not QUOTED.search(row["Rationale"]):
        return f"names ruling {ruling}, whose Rationale does not quote the user's words in double quotes"
    if not _names(rule_id, f"{row['Decision']} {row['Rationale']}"):
        return f"names ruling {ruling}, whose Decision and Rationale do not name {rule_id}"
    return None


def decision_rows(planning_dir: Path) -> dict[str, tuple[dict[str, str], list[str]]]:
    """The rows of the plan's decision logs and of Finish's rulings log, each held to the plan's requirement IDs."""
    from ..plan import decisions as _decisions
    from ..plan import validation as _validation
    from ..delivery.attestation import read_regular

    records = _validation.decision_records(planning_dir)
    log = planning_dir / RULINGS_LOG
    if log.exists() or log.is_symlink():
        try:
            records.append((log, read_regular(log, MAX_VERDICT_BYTES).decode("utf-8-sig")))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise RuleError("rules-bad-rulings", f"{log} is not a UTF-8 text file of at most "
                                                 f"{MAX_VERDICT_BYTES // 1024} KiB: {exc}") from exc
    return _decisions.logged_rows(records, _validation.decision_requirement_ids(planning_dir))


def _restates(evidence: str, entry: dict[str, Any], title: str) -> bool:
    """Whether a quote only repeats the rule, as a plan citing it does: the quote lies within the rule's title or
    text, or fewer than MIN_EVIDENCE letters and digits remain once its id, title and text are taken out."""
    quote = evidence.casefold()
    own = [" ".join(part.split()).casefold() for part in (title, entry["text"]) if part]
    if any(quote in part for part in own):
        return True
    for part in (*own, entry["id"].casefold()):
        quote = quote.replace(part, " ")
    return len(re.sub(r"[\W_]+", "", quote)) < MIN_EVIDENCE


def _judge(entry: dict[str, Any], title: str, given: dict[str, str] | None, quotable: tuple[dict[str, str], str],
           side: str | None, rows: Callable[[], dict[str, tuple[dict[str, str], list[str]]]]) -> dict[str, Any]:
    """One verdict judged; a `followed` quote names the side it lies on and, given the side the check recorded,
    must still lie there."""
    result = {"id": entry["id"], "level": entry["level"], "source": entry["source"],
              "verdict": given["verdict"] if given else None, "evidence": given["evidence"] if given else None,
              "ruling": given.get("ruling") if given else None, "quoted": None, "ok": False, "problem": None}
    evidence = " ".join(given["evidence"].split()).strip("\"'`“”").strip() if given else ""
    texts, where = quotable
    if given is None:
        result["problem"] = "no verdict"
    elif given["verdict"] == "followed":
        found = [name for name, text in texts.items() if evidence in text]
        if len(evidence) < MIN_EVIDENCE:
            result["problem"] = f"followed needs a quoted line of at least {MIN_EVIDENCE} characters"
        elif not found:
            result["problem"] = f"the quote is not within one line of {where}"
        elif side is not None and side not in found:
            result["problem"] = f"the quote no longer lies within {SIDES[side]}, where the check found it"
        elif _restates(evidence, entry, title):
            result["problem"] = "the quote repeats the rule's own words; quote the line that follows it"
        else:
            result["quoted"] = side or found[0]
    elif given["verdict"] == "not_applicable" and len(evidence) < MIN_EVIDENCE:
        result["problem"] = f"not_applicable needs a reason of at least {MIN_EVIDENCE} characters"
    elif given["verdict"] in RULED:
        result["problem"] = ruling_problem(entry["id"], given.get("ruling"), rows())
    result["ok"] = result["problem"] is None
    return result


def binding_count(count: int) -> str:
    return f"{count} MUST rule{'' if count == 1 else 's'}"


def evaluate(planning_dir: Path, target_dir: Path, stage: str, current: Scope, rules: list[dict[str, Any]],
             verdicts: list[dict[str, str]], limit: int | None, sides: dict[str, str] | None = None) -> dict[str, Any]:
    """Each selected MUST or MUST NOT rule's verdict, judged, its quote held to the side in `sides` by rule id;
    the status and its summary."""
    selected, omitted = select(rules, current.touched, current.context, limit, current.folders)
    required = [entry for entry in selected if entry["verdict_required"]]
    unchecked = [entry["id"] for entry in omitted if entry["verdict_required"]]
    advisory = [entry["id"] or f"{entry['source']}:{entry['line']}" for entry in selected
                if not entry["verdict_required"]]
    given = {item["id"]: item for item in verdicts}
    titles = {rule["id"]: rule["title"] for rule in rules}
    quotable = _quotable(planning_dir, target_dir, stage, current) if required else ({}, "")
    rows = functools.cache(lambda: decision_rows(planning_dir))
    results = [_judge(entry, titles.get(entry["id"], ""), given.get(entry["id"]), quotable,
                      (sides or {}).get(entry["id"]), rows) for entry in required]
    failed = [item["id"] for item in results if item["verdict"] is not None and not item["ok"]]
    missing = [item["id"] for item in results if item["verdict"] is None]
    ruled = [item["id"] for item in results if item["verdict"] in RULED]
    total = len(required) + len(unchecked)
    if not total:
        status, summary = "no_rules", f"no MUST rules apply; {len(advisory)} advisory" if advisory else NO_RULES
    elif failed:
        status, summary = "blocked", f"blocked: {', '.join(failed)} failing ({len(failed)} of {binding_count(total)})"
    elif missing or unchecked:
        gaps = ([f"no verdict for {', '.join(missing)}"] if missing else []) + (
            [f"{', '.join(unchecked)} past --limit {limit}"] if unchecked else [])
        status, summary = "not_checked", (f"not checked: {'; '.join(gaps)} "
                                          f"({len(missing) + len(unchecked)} of {binding_count(total)})")
    elif ruled:
        status, summary = "ruled", f"ruled: {binding_count(total)} checked, {len(ruled)} by user ruling ({', '.join(ruled)})"
    else:
        status, summary = "conforming", f"conforming: {binding_count(total)} checked"
    used = {item["id"] for item in results}
    ignored = [item for item in verdicts if item["id"] not in used]
    return {"status": status, "summary": summary, "results": results,
            "problems": [f"{item['id']}: {item['problem']}" for item in results if item["problem"]],
            "unchecked": unchecked, "advisory": advisory, "ignored": [item["id"] for item in ignored],
            "warnings": [f"{item['id']} is not among the rules checked here, so its {item['verdict']} verdict is "
                         "ignored." for item in ignored if item["verdict"] in RULED]}
