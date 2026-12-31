"""Findings of a quality check: their form, score, JSONL or SARIF export, word budgets and missing terms."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import argparse
import json
import re

from . import markdown as _markdown
from . import markdown_layout as _markdown_layout
from . import models as _models
from . import output as _output
from . import policy as _policy
from . import quality_profiles as _quality_profiles
from . import recognize_tests as _recognize_tests
from . import session as _session
from . import storage as _storage
from . import term_groups as _term_groups


def finding(
    severity: str,
    code: str,
    message: str,
    path: Path | str | None = None,
    recommendation: str | None = None,
    category: str | None = None,
) -> _models.Finding:
    return _models.Finding(
        severity=severity,
        code=code,
        message=message,
        path=str(path) if path else None,
        recommendation=recommendation,
        category=category or category_for_code(code),
    )


def category_for_code(code: str) -> str:
    if any(term in code for term in ("security", "privacy", "auth", "permission")):
        return "security"
    if any(term in code for term in ("traceability", "requirement", "orphan")):
        return "traceability"
    if any(term in code for term in ("test", "tdd")):
        return "testing"
    if any(term in code for term in ("scope", "section-too", "vague", "file-path")):
        return "scope"
    if any(term in code for term in ("migration", "rollout", "rollback")):
        return "migration"
    if any(term in code for term in ("readiness", "state", "missing")):
        return "readiness"
    return "general"


def quality_score(findings: list[_models.Finding], profile: str = "solo") -> int:
    penalties = {"critical": 35, "high": 20, "medium": 10, "low": 4}
    profile_weights = _quality_profiles.QUALITY_PROFILES.get(profile, _quality_profiles.QUALITY_PROFILES["solo"])
    total_penalty = 0
    for item in findings:
        weight = profile_weights.get(item.category, profile_weights["general"])
        total_penalty += round(penalties.get(item.severity, 0) * weight)
    score = 100 - total_penalty
    return max(0, min(100, score))


def quality_payload(
    name: str,
    findings: list[_models.Finding],
    extras: dict[str, Any] | None = None,
    profile: str = "solo",
    strict: bool = False,
) -> dict[str, Any]:
    score = quality_score(findings, profile)
    blocking_severities = {"critical", "high"}
    if strict:
        blocking_severities.add("medium")
    blocking = [item for item in findings if item.severity in blocking_severities]
    payload: dict[str, Any] = {
        "success": not blocking,
        "gate": name,
        "profile": profile,
        "strict": strict,
        "score": score,
        "finding_count": len(findings),
        "findings": [item.to_dict() for item in findings],
    }
    if extras:
        payload.update(extras)
    return payload


def write_findings_export(payload: dict[str, Any], output_path: Path, export_format: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    findings = payload.get("findings", [])
    if export_format == "jsonl":
        output_path.write_text(
            "\n".join(json.dumps(item, sort_keys=True) for item in findings) + ("\n" if findings else ""),
            encoding="utf-8",
        )
        return
    if export_format == "sarif":
        sarif = {
            "version": "2.1.0",
            "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "runs": [
                {
                    "tool": {
                        "driver": {
                            "name": _policy.PRODUCT,
                            "informationUri": _policy.REPOSITORY_URL,
                        }
                    },
                    "results": [
                        {
                            "ruleId": item["code"],
                            "level": {
                                "critical": "error",
                                "high": "error",
                                "medium": "warning",
                                "low": "note",
                            }.get(item["severity"], "warning"),
                            "message": {"text": item["message"]},
                            "locations": [
                                {
                                    "physicalLocation": {
                                        "artifactLocation": {"uri": item.get("path", "")}
                                    }
                                }
                            ],
                        }
                        for item in findings
                    ],
                }
            ],
        }
        output_path.write_text(json.dumps(sarif, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return
    raise ValueError(f"Unsupported export format: {export_format}")


def emit_payload(payload: dict[str, Any], args: argparse.Namespace, exit_code: int | None = None) -> int:
    if exit_code is None:
        exit_code = 0 if payload.get("success", False) else 1
    captured = _session._QUALITY_CAPTURE.get()
    if captured is not None:
        if captured:
            raise ValueError("Gate emitted more than one quality payload")
        captured.update(payload)
        return exit_code
    export_path = getattr(args, "export", None)
    if export_path:
        write_findings_export(payload, _storage.resolve_path(export_path), getattr(args, "export_format", "jsonl"))
    return _output.print_json(payload, exit_code)


def quality_from_args(
    name: str,
    findings: list[_models.Finding],
    args: argparse.Namespace,
    extras: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return quality_payload(
        name,
        findings,
        extras,
        profile=getattr(args, "profile", "solo"),
        strict=getattr(args, "strict", False),
    )


def emit_quality(
    name: str,
    findings: list[_models.Finding],
    args: argparse.Namespace,
    extras: dict[str, Any] | None = None,
    exit_code: int | None = None,
) -> int:
    return emit_payload(quality_from_args(name, findings, args, extras), args, exit_code)


def add_budget_finding(
    findings: list[_models.Finding],
    text: str,
    budget_words: int,
    artifact_label: str,
    code: str,
    path: Path,
) -> int:
    """Report text over its word budget, naming its largest part; return its word count."""
    actual_words = _markdown.word_count(text)
    if actual_words > budget_words:
        part = _markdown.largest_part(text)
        findings.append(
            finding(
                "medium",
                code,
                f"{artifact_label} has {actual_words}/{budget_words} words, {actual_words - budget_words} over budget.",
                path,
                (f"Shorten {part[0]} first ({part[1]} of {actual_words} words). " if part else "")
                + "Delete repetition; keep only decisions, evidence, contracts, tests, risks, and acceptance criteria. "
                "nicodeen counts each run of letters, digits or underscores as a word, so paths and IDs count several times.",
            )
        )
    return actual_words


# Facts a multi-section compact plan states once in its shared plan and index.
SHARED_TERMS = {"goal", "dependencies", "risks", "rollback", "acceptance"}


def shared_term_texts(groups: dict[str, list[str]], text: str, shared: str) -> list[tuple[str, dict[str, list[str]]]]:
    """Pair term groups with the text that may satisfy them; only shared facts count from the shared plan."""
    if not shared:
        return [(text, groups)]
    return [(f"{text}\n{shared}", {key: value for key, value in groups.items() if key in SHARED_TERMS}),
            (text, {key: value for key, value in groups.items() if key not in SHARED_TERMS})]


def test_discovery_evidence(text: str, terms: list[str]) -> bool:
    blocks, lines = _markdown.split_markdown_fences_with_closure(_markdown_layout.visible_markdown(text))
    if any(not closed for _, _, closed in blocks):
        return False
    legacy = []
    for raw in lines:
        line = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", raw).strip().replace("**", "")
        if not re.match(r"(?i)^test discovery\b", line):
            legacy.append(line)
            continue
        match = re.fullmatch(r"(?i)test discovery:\s*(\S.*)", line)
        if not match or re.search(r"(?i)\b(?:pending|tbd|todo)\b", match[1]):
            continue
        if any(_recognize_tests.is_test_path(path.strip("`")) for path in _policy.FILE_PATH_RE.findall(match[1])) or re.search(
            r"\b(?:test_[A-Za-z0-9_]+|Test[A-Z][A-Za-z0-9_]*)\b(?![.:])", match[1],
        ):
            return True
    return _markdown.contains_any("\n".join(legacy), terms)


def add_term_findings(
    findings: list[_models.Finding], text: str, groups: dict[str, list[str]], path: Path, severity: str = "medium",
) -> None:
    """Report each term group the text lacks, naming its accepted words and a line that satisfies it."""
    stubs = [match[0].strip() for match in _term_groups.UNFINISHED_FIELD_RE.finditer(text)]
    text = _term_groups.UNFINISHED_FIELD_RE.sub("", text)
    for label, terms in groups.items():
        covered = test_discovery_evidence(text, terms) if label == "test-discovery" else _markdown.contains_any(text, terms)
        if not covered:
            if label == "test-discovery":
                advice = "Add a `Test discovery:` line naming a test file or test function"
            else:
                # Quotes keep the spaces a term needs, such as "rg ".
                *others, last = [f'"{term}"' if term != term.strip() else term for term in terms]
                advice = "Add one line containing " + (f"{', '.join(others)} or {last}" if others else last)
            example = _term_groups.TERM_EXAMPLES.get(label)
            stub = next((line for line in stubs if _markdown.contains_any(line, terms)), None)
            findings.append(finding(
                severity, f"missing-{label}",
                f"Missing {label.replace('-', ' ')}." + (f" `{stub}` is unfinished." if stub else ""), path,
                advice + (f', e.g. "{example}"' if example else "."),
            ))
