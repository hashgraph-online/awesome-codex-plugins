"""Declared acceptance journeys and their independently captured checks."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re

from ..checks import mutable_inputs
from ..core import evidence_text, markdown, markdown_layout, output, storage
from ..plan import sections

OBSERVATION = "NICODEEN_OBSERVATION "
CAUSES = ("infrastructure", "driver", "product", "unknown")


def declarations(text: str) -> dict[str, dict]:
    if "acceptance journeys" not in text.lower():
        return {}
    headings = markdown.markdown_h2_sections(markdown_layout.visible_markdown(text))
    bodies = [body for title, body in headings if title.casefold() == "acceptance journeys"]
    if not bodies or not any(markdown.split_markdown_fences_with_closure(body)[0] for body in bodies):
        return {}
    blocks, _ = markdown.split_markdown_fences_with_closure(bodies[0])
    if len(bodies) != 1 or len(blocks) != 1 or blocks[0][0] != "json" or not blocks[0][2]:
        raise ValueError("Acceptance journeys need one heading with one closed JSON array.")
    rows = json.loads("\n".join(blocks[0][1]))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Acceptance journeys must list at least one case.")
    _, prose = markdown.split_markdown_fences_with_closure(markdown_layout.visible_markdown(text))
    requirements = set(markdown.requirement_ids("\n".join(prose)))
    cases = {}
    checks = set()
    commands = set()
    fields = {"id", "requirement", "actor", "starting_state", "action", "expected", "check", "argv"}
    for row in rows:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError(f"Each acceptance journey needs {', '.join(sorted(fields))}.")
        for field in fields - {"argv"}:
            value = row[field]
            if not isinstance(value, str) or value.strip().lower() in {"", "todo", "tbd", "pending"}:
                raise ValueError(f"Acceptance journey needs a concrete {field}.")
        case_id, argv = row["id"], row["argv"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", case_id) or case_id in cases:
            raise ValueError(f"Invalid or duplicate acceptance journey ID: {case_id}")
        if row["requirement"] not in requirements:
            raise ValueError(f"{case_id}: name a requirement owned by this section.")
        if (not isinstance(argv, list) or len(argv) < 2
                or not all(isinstance(arg, str) and arg and "\0" not in arg for arg in argv)
                or row["check"] not in argv[1:] or row["check"] in checks or tuple(argv) in commands):
            raise ValueError(f"{case_id}: name a distinct check selector and include it as an argument in argv.")
        cases[case_id] = row
        checks.add(row["check"])
        commands.add(tuple(argv))
    return cases


def for_section(planning: Path, section: str) -> dict[str, dict]:
    if section not in sections.check_section_progress(planning).get("sections", []):
        raise ValueError("Acceptance journeys require a section in the plan manifest.")
    return declarations(storage.read_text(planning / "sections" / f"{section}.md"))


def receipt_path(planning: Path, section: str, case_id: str) -> Path:
    # All three public callers derive both names from validated plan declarations.
    return planning / "implementation" / "verification" / "journeys" / section / f"case-{case_id}.json"


def _diagnostic(receipt: dict) -> dict:
    """Read one explicit driver observation. A verdict never depends on what the driver printed."""
    from ..team import team_git
    from ..checks import verification
    from ..core import redaction
    from ..team.team_state import is_plain_text

    failed = receipt["outcome"] != "passed"
    result = {"cause": "unknown"} if failed else {}
    if type(receipt.get("exit_code")) is int:
        result["exit_code"] = receipt["exit_code"]
    if receipt.get("error") or (failed and verification.failure_error(receipt)):
        return result
    stdout = receipt.get("stdout_tail")
    if not isinstance(stdout, str) or len(stdout) > 2000 or receipt.get("stdout_truncated"):
        return result
    messages = [line[len(OBSERVATION):] for line in stdout.split("\n") if line.startswith(OBSERVATION)]
    if len(messages) != 1:
        return result
    try:
        message = json.loads(messages[0], object_pairs_hook=team_git._object)
    except (ValueError, RecursionError):
        return result
    if (not isinstance(message, dict) or message.keys() - {"journey", "observed", "cause"}
            or message.get("journey") != receipt["journey"] or message.get("cause", "unknown") not in CAUSES):
        return result
    observed = message.get("observed")
    if (not is_plain_text(observed, 160) or not evidence_text.substantive(observed) or observed.strip().casefold() == "unknown"
            or redaction.REDACTED in observed or redaction.redact(observed) != observed):
        return result
    result["observed"] = observed
    if failed:
        result["cause"] = message.get("cause", "unknown")
    return result


def _outcome(receipt: dict) -> str:
    """A launcher failure remains visible even though it cannot count as a failing product check."""
    from ..checks import verification

    outcome, code = receipt.get("outcome"), receipt.get("exit_code")
    if type(receipt.get("version")) is not int or receipt["version"] != 1:
        return "invalid"
    if outcome == "pending":
        return "pending" if code is None else "invalid"
    if outcome == "failed":
        return "failed" if type(code) is int and code != 0 else "invalid"
    if outcome == "timed_out":
        return "invalid" if verification.failure_error(receipt) else "timed_out"
    return "invalid" if verification.result_error(receipt) else "passed"


@dataclass(frozen=True)
class Coverage:
    snapshot: dict
    gaps: dict[tuple[str, str], list[str]] | None


def source_coverage(planning: Path, target: Path, features_map: list[dict] | None = None) -> Coverage:
    """Use the same source scan for every case and every way of reading its result."""
    from . import features

    bindings = features.journey_sources(planning, target, features_map)
    paths = {path for required in (bindings or {}).values() if required for path in required}
    snapshot, missing = mutable_inputs.verification_coverage(planning, target, None, tuple(paths))
    if bindings is None:
        return Coverage(snapshot, None)  # An unreadable map cannot establish which cases it covers.
    missing = set(missing)
    gaps = {key: sorted(required & missing) if required else [] for key, required in bindings.items()
            if required is None or not required.isdisjoint(missing)}
    return Coverage(snapshot, gaps)


def observed(planning: Path, target: Path, section: str, cases: dict, *,
             coverage: Coverage | None = None) -> list[dict]:
    """Check receipts against the current plan, implementation and the case's mapped sources."""
    from ..core.managed_path import check_managed_path

    if not cases:
        return []
    if coverage is None:
        coverage = source_coverage(planning, target)
    current = {**coverage.snapshot, "section": section}
    rows = []
    for name, case in cases.items():
        path = receipt_path(planning, section, name)
        receipt = storage.load_json(path) if check_managed_path(planning, path, single_link=True) else None
        state = "missing"
        if receipt is not None:
            if (not isinstance(receipt, dict) or receipt.get("source") != "captured"
                    or receipt.get("journey") != name or receipt.get("command") != case["argv"]):
                state = "invalid"
            else:
                if receipt.get("snapshot") != current:
                    state = "stale"
                elif coverage.gaps is None or (section, name) in coverage.gaps:
                    state = "uncovered"
                else:
                    state = _outcome(receipt)
        rows.append({**case, "status": state, "receipt_path": str(path),
                     "receipt_digest": mutable_inputs.digest(receipt) if isinstance(receipt, dict) else None})
        if state in ("failed", "timed_out", "passed"):
            rows[-1].update(_diagnostic(receipt))
        if state == "uncovered":
            rows[-1]["uncovered_sources"] = (coverage.gaps or {}).get((section, name), [])
    return rows


def completion(planning: Path, target: Path, section: str) -> dict:
    rows = observed(planning, target, section, for_section(planning, section))
    gaps = [f"{row['id']} ({row['status']})" for row in rows if row["status"] != "passed"]
    if gaps:
        raise ValueError("Acceptance journeys still need current captured checks: " + ", ".join(gaps))
    return {row["id"]: {key: row[key] for key in ("requirement", "check", "status", "receipt_digest")}
            for row in rows}


def record_error(planning: Path, section: str, text: str, evidence: dict | None, *, elsewhere: bool = False) -> str | None:
    """Check the saved case results, without invalidating a record on unrelated source edits, or one made `elsewhere` by
    its proof here, which reruns them."""
    from ..core.managed_path import check_managed_path

    cases = declarations(text)
    if not cases and evidence is None:
        return None
    if not isinstance(evidence, dict) or evidence.keys() != cases.keys():
        return "Recorded evidence does not cover each declared acceptance journey."
    for name, case in cases.items():
        row = evidence[name]
        if (not isinstance(row, dict) or row.get("status") != "passed"
                or row.get("check") != case["check"] or row.get("requirement") != case["requirement"]
                or not isinstance(row.get("receipt_digest"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", row["receipt_digest"])):
            return f"Missing or mismatched captured evidence for acceptance journey {name}."
        path = receipt_path(planning, section, name)
        if not check_managed_path(planning, path, single_link=True):
            return f"Missing recorded receipt for acceptance journey {name}."
        current = storage.load_json(path)
        if mutable_inputs.digest(current) != row["receipt_digest"] and not (
                elsewhere and mutable_inputs.captured_in(current) == str(storage.real_path(planning))):
            outcome = current.get("outcome") if isinstance(current, dict) else "invalid"
            return f"A newer receipt for acceptance journey {name} is {outcome}. Verify the case and record the section again."
    return None


def status(args):
    planning = storage.resolve_path(args.planning_dir)
    try:
        target = storage.looked_up(mutable_inputs.target_directory(planning, args.target_dir))
        rows = observed(planning, target, args.section, for_section(planning, args.section))
        return output.print_json({"success": True, "section": args.section, "journeys": rows})
    except (ValueError, OSError) as exc:
        return output.print_json({"success": False, "error": str(exc)}, 1)
