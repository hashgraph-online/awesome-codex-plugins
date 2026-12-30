"""Compare two complete runs of the same project check. Never execute the producer or rewrite its baseline."""

from __future__ import annotations

from collections import Counter
from pathlib import PurePosixPath

from ..core import evidence_text, output, storage


def _text(value) -> bool:
    return evidence_text.substantive(value) and value.isprintable() and value == value.strip()


def _load(file: str) -> tuple[str, list[dict]]:
    from ..delivery.attestation import STATEMENT_LIMIT, load_statement

    path = storage.absolute_path_no_follow(file)
    try:
        data = load_statement(storage.read_no_follow(str(path), STATEMENT_LIMIT))
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"Invalid diagnostics in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path} needs a diagnostics object.")
    rows = data.get("diagnostics")
    if not (_text(data.get("check")) and data.get("complete") is True and isinstance(rows, list)):
        raise ValueError(f"{path} needs a check name, complete set to true and a diagnostics array.")
    for index, row in enumerate(rows):
        if not (isinstance(row, dict) and set(row) == {"rule", "path", "line", "anchor", "why", "use"}
                and type(row["line"]) is int and row["line"] > 0
                and all(_text(row[field]) for field in ("rule", "path", "anchor", "why", "use"))):
            raise ValueError(f"{path} diagnostic {index + 1} needs rule, path, line, anchor, why and use.")
        name = row["path"]
        relative = PurePosixPath(name)
        if (not relative.parts or relative.is_absolute() or relative.as_posix() != name
                or ".." in relative.parts or ":" in name or "\\" in name):
            raise ValueError(f"{path} diagnostic {index + 1} needs a repository-relative path with / separators.")
    return data["check"], rows


def _identity(row: dict) -> tuple:
    return row["rule"], row["path"], row["anchor"]


def _extra(rows: list[dict], compared: list[dict]) -> list[dict]:
    """Ignore line drift, consume each matching occurrence at most once and return the unmatched locations."""
    remaining = Counter(map(_identity, compared))
    extra = []
    for row in rows:
        key = _identity(row)
        if remaining[key]:
            remaining[key] -= 1
        else:
            extra.append(row)
    return extra


def _diagnostics(report: dict) -> list[str]:
    counts = f"{len(report['new'])} new, {len(report['resolved'])} resolved, {report['retained']} retained."
    return [f"{report['check']}: {counts}", *(f"{row['path']}:{row['line']} [{row['rule']}] "
                                             f"{row['why']} {row['use']}" for row in report["new"])]


def ratchet(args) -> int:
    try:
        check, before = _load(args.baseline)
        other, now = _load(args.current)
        if other != check:
            raise ValueError("Choose reports with the same check, scope and rule version.")
    except (ValueError, OSError, RuntimeError) as exc:
        return output.print_json({"success": False, "error_code": "invalid-diagnostics", "error": str(exc)}, 1)
    new = _extra(now, before)
    return output.print_json({"success": not new, "check": check, "new": new, "resolved": _extra(before, now),
                              "retained": len(now) - len(new)}, int(bool(new)), text=_diagnostics)
