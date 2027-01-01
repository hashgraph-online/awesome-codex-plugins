"""Judge what a plan or review says as evidence: a real value or a placeholder, a verdict that passes, a check with its case and command."""

from __future__ import annotations

import re
from typing import Any, TypeGuard

from .markdown import split_markdown_fences_with_closure
from .markdown_layout import atx_heading, visible_markdown
from .recognize_tests import is_test_command

# Words that stand in for a value without giving one.
PLACEHOLDERS = frozenset({"", "none", "n/a", "tbd", "todo", "pending"})
BLANK = PLACEHOLDERS | {"-"}  # A table also leaves a cell empty with a dash.

VERIFICATION_LABELS = {"case", "expected", "command", "verification_mode", "inspection", "test_rationale"}
LABEL_ALIASES = {"test_case": "case", "behavior": "case", "test_command": "command"}
CASE_HELP = ("Each `Case:`, `Test case:` or `Behavior:` line starts a case, which needs its own `Expected:` and "
             "`Command:` lines; another case's lines do not count, but a `Command:` line before the first case, or a "
             "test command in backticks on an unlabeled line or in a fence tagged with its shell, such as `bash`, "
             "covers every case. For example, on three lines: "
             "`Behavior: test_trim_edges trims edges.` / `Expected: 'Ada'.` / "
             "`Command: uv run pytest tests/test_labels.py`.")
INSPECTION_SCOPE_RE = re.compile(r"\b(?:docs?|documentation|cosmetic|formatting)[ -]only\b", re.IGNORECASE)


def substantive(value: Any) -> TypeGuard[str]:
    """A string that says something: neither blank nor a placeholder such as TBD."""
    return isinstance(value, str) and value.strip().lower() not in PLACEHOLDERS


def passing_review(text: str, *, allow_legacy: bool = False) -> bool:
    """Validate current verdicts; fenced examples cannot supply review evidence."""
    blocks, lines = split_markdown_fences_with_closure(text)
    if any(not closed for _, _, closed in blocks):
        return False
    fields: dict[str, list[str]] = {"verdict": [], "reviewed": []}
    body: list[str] = []
    legacy_verdicts: list[str] = []
    normalized: list[str] = []
    for raw in lines:
        line = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", raw).strip().replace("**", "")
        normalized.append(line)
        match = re.match(r"(?i)^(verdict|reviewed):\s*(.*)$", line)
        if match:
            fields[match[1].lower()].append(match[2].strip())
        elif line and not atx_heading(line):
            body.append(line)
            if re.match(r"(?i)^(?:pass|fixed|blocked|fail|failed|pending|unresolved)[ \t]*[:—-]", line):
                legacy_verdicts.append(line)
    verdicts = fields["verdict"] + legacy_verdicts
    if verdicts and not all(
        re.match(r"(?i)^(?:pass|fixed)\b", verdict)
        and not re.search(r"(?i)(?:^|[/|,;:—(\[]|\s-\s|\b(?:and|or)\b)\s*(?:blocked|fail(?:ed)?|pending|unresolved)\b", verdict)
        for verdict in verdicts
    ):
        return False
    reviewed = fields["reviewed"]
    substantive_scope = bool(reviewed) and all(
        value.strip("`*. ").lower() not in PLACEHOLDERS
        for value in reviewed
    )
    if not allow_legacy:
        return bool(fields["verdict"] and substantive_scope)
    legacy_pass = re.search(
        r"(?im)^(?:pass:[ \t]*)?no (?:blocking|material) findings(?:[.!]|\s*$)", "\n".join(normalized),
    )
    if reviewed:
        return bool((verdicts or legacy_pass) and substantive_scope)
    return bool(legacy_pass or verdicts and body)


def _case_name(raw: str) -> str:
    named = re.search(r"`([^`]+)`", raw)
    return f"`{named.group(1) if named else ' '.join(raw.split()[:6])}`"


def _label_name(label: str) -> str:
    return re.sub(r"\s+", "_", label.lower())


def _repeat_gap(record: dict, key: str, label: str, heading: str) -> str:
    """A field given a second, different value: name both labels and, for a case, the case, the label that started
    it and where the repeat sits."""
    earlier, in_case = record["labels"][key], "name" in record
    if _label_name(earlier) == _label_name(label):
        opening = f"`{label}:` appears twice" + (" in one case" if in_case else "") + " with different values"
    else:
        alias = label if _label_name(label) in LABEL_ALIASES else earlier
        opening = (f"`{alias}:` counts as `{LABEL_ALIASES[_label_name(alias)].capitalize()}:`, so `{earlier}:` and "
                   f"`{label}:` give {'one case' if in_case else 'the text'} two different values")
    if not in_case:
        return f"{opening}; keep one."
    started = f"started by its `{record['label']}:` line"
    if record["repeated"]:
        return (f"{opening}. A `{record['repeated']}:` line with the same text as case {record['name']} continues that "
                "case instead of starting another; give each case its own text.")
    if heading == record["heading"]:
        return (f"{opening}. Both belong to case {record['name']}, {started}: start the next case with its own `Case:` "
                "or `Behavior:` line, or keep one value.")
    return (f"{opening}. The later `{label}:` under `{heading}` still belongs to case {record['name']}, {started}"
            + (f" under `{record['heading']}`" if record["heading"] else "") + ": `Expected:` and `Command:` lines "
            f"count for the case above them, even under a later heading. If `{heading}` starts a case, give it its own "
            "`Case:` or `Behavior:` line; otherwise keep one value, or reword that line without its label.")


def verification_gaps(text: str) -> list[str]:
    """Explain what keeps visible text from a regression or inspection contract; empty when it has one."""
    blocks, plain_lines = split_markdown_fences_with_closure(visible_markdown(text))
    if any(not closed for _, _, closed in blocks):
        return ["Close every Markdown code fence."]
    outside: dict = {"values": {}, "labels": {}}  # Lines outside any case; records keep each value's label.
    cases: list[dict] = []
    body = []
    unread = []
    heading = ""
    for line in plain_lines:
        line = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line).replace("**", "")
        if atx_heading(line):
            heading = line.strip()
        match = re.fullmatch(r"\s*([\w ]+):[ \t]*(.*)", line)
        if not match:
            body.append(line)
            continue
        label, raw = match.group(1).strip(), match.group(2)
        key = LABEL_ALIASES.get(_label_name(label), _label_name(label))
        if key not in VERIFICATION_LABELS:
            if key.startswith("expected"):
                unread.append(label)
            body.append(line)
            continue
        value = raw.strip().strip("`* ")
        if key == "case":
            if cases and cases[-1]["values"].get("case") == value:
                cases[-1]["repeated"] = label  # The same text continues the case above.
            else:
                cases.append({"name": _case_name(raw), "label": label, "heading": heading, "repeated": None,
                              "values": {}, "labels": {}})
        record = cases[-1] if cases and key in {"case", "expected", "command"} else outside
        if value.lower().rstrip(".") in PLACEHOLDERS:
            return [f"`{label}:` has no actual value."]
        if key in record["values"] and record["values"][key] != value:
            return [_repeat_gap(record, key, label, heading)]
        record["values"][key] = value
        record["labels"].setdefault(key, label)
    fields = outside["values"]
    mode = fields.get("verification_mode", "")
    if mode.lower() == "inspection":
        gaps = []
        if not INSPECTION_SCOPE_RE.search(fields.get("test_rationale", "")):
            gaps.append("`verification_mode: inspection` covers the whole section; give a docs-only, documentation-only, "
                        "cosmetic-only or formatting-only `test_rationale:`, or move tested requirements to another section.")
        if not fields.get("inspection"):
            gaps.append("Add an `Inspection:` line naming the actual check.")
        if not fields.get("expected"):
            gaps.append("In inspection mode put `Expected:` before the first `Case:` or `Behavior:` line, or move "
                        "tested cases to another section." if cases else "Add an `Expected:` line with the observable result.")
        return gaps
    if mode.lower() not in {"", "test", "automated"}:
        return [f"Unknown `verification_mode: {mode}`; use test or inspection."]
    plain = "\n".join(body)
    code = "\n".join("\n".join(lines) for language, lines, _ in blocks if language not in {"", "text", "txt", "plain", "plaintext", "markdown", "md"})
    commands = re.findall(r"`([^`\n]+)`", plain) + code.splitlines() + re.findall(r"(?im)^\s*run\s+(.+)$", plain)
    command = fields.get("command") or any(is_test_command(item) for item in commands)
    if cases:
        hints = [f"`{unread[0]}:` is not read; use `Expected:`"] if unread else []
        if fields.get("expected"):
            hints.append("an `Expected:` above the first case counts only in inspection mode")
        hint = f" ({'; '.join(hints)})" if hints else ""
        gaps = []
        for case in cases:
            started = f"; its `{case['label']}:` line starts that case."
            if not case["values"].get("expected"):
                gaps.append(f"Case {case['name']} has no `Expected:` line{hint}{started}")
            if not (case["values"].get("command") or command):
                gaps.append(f"Case {case['name']} has no `Command:` line of its own, and no command covers every "
                            f"case{started}")
        if gaps:
            gaps[0] += " " + CASE_HELP
        return gaps
    case = re.search(
        r"\b(?:test_[A-Za-z0-9_]+|Test[A-Z][A-Za-z0-9_]*)\b(?![.:])|"
        r"\b(?:it|test)\(\s*[\"'][^\"']+[\"']|"
        r"`[a-z][a-z0-9_]*_[a-z0-9_]+`\s+(?:expects|verifies|asserts)\b|"
        r"(?i:write\s+(?:red|failing)\b[^\n]*|(?:test\s+)?cases?\s*:)\s*`[a-z][a-z0-9_]*_[a-z0-9_]+`",
        plain + "\n" + code,
    )
    gaps = []
    if not case:
        gaps.append("Name a test case: a `Case:` or `Behavior:` line, or a `test_*` name.")
    if not command:
        gaps.append("Give the test command on a `Command:` line, in backticks on a line with no label, or in a fence "
                    "tagged with its shell.")
    return gaps


def verification_hint(text: str) -> str | None:
    """The first verification gaps as one recommendation."""
    return "; ".join(verification_gaps(text)[:3]) or None


def has_verification(text: str) -> bool:
    """Read visible regression/inspection contracts once for every quality gate."""
    return not verification_gaps(text)
