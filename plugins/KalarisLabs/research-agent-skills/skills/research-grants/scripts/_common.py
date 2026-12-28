"""Shared helpers for the research-grants scripts (console setup, loading, output, text parsing).

Usage (library):
    from _common import setup_console, load_data, emit, split_sections
"""

from __future__ import annotations

import datetime as _dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _yamlish import YamlishError, load_file  # noqa: E402

EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
PLACEHOLDER = re.compile(r"\[(INPUT NEEDED|UNVERIFIED)[^\]]*\]")


def setup_console() -> None:
    """Make stdout/stderr UTF-8 so quotes and symbols print on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


def usage_error(msg: str) -> None:
    """Print a usage/input error and exit 2."""
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(EXIT_USAGE)


def load_data(path: str | Path):
    """Load YAML/JSON or exit 2 with a readable message."""
    p = Path(path)
    if not p.is_file():
        usage_error(f"file not found: {p}")
    try:
        return load_file(p)
    except (YamlishError, UnicodeDecodeError) as exc:
        usage_error(str(exc))


def as_date(value) -> _dt.date | None:
    """Return a date for an ISO string or date object, else None."""
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    if isinstance(value, str):
        try:
            return _dt.date.fromisoformat(value.strip()[:10])
        except ValueError:
            return None
    return None


def emit(result: dict, as_json: bool, human_lines: list[str]) -> None:
    """Print either JSON or the human-readable lines."""
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    else:
        print("\n".join(human_lines))


def norm(s: str) -> str:
    """Normalise a heading for loose matching: lower case, collapse spaces, drop trailing punctuation."""
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", s)).strip().rstrip(":.").lower()


def read_text(path: str | Path) -> str:
    """Read a UTF-8 text draft (Markdown or plain text) or exit 2."""
    p = Path(path)
    if not p.is_file():
        usage_error(f"file not found: {p}")
    if p.suffix.lower() in (".docx", ".pdf", ".odt"):
        usage_error(f"{p.name}: export the draft to Markdown or plain text first (e.g. pandoc -t gfm)")
    return p.read_text(encoding="utf-8-sig")


def split_sections(text: str) -> list[dict]:
    """Split Markdown into sections by heading. Returns [{title, level, body, line}] (preamble has title '')."""
    out = [{"title": "", "level": 0, "body": [], "line": 1}]
    in_code = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_code = not in_code
        m = None if in_code else HEADING.match(line)
        if m:
            out.append({"title": m.group(2).strip(), "level": len(m.group(1)), "body": [], "line": n})
        else:
            out[-1]["body"].append(line)
    for s in out:
        s["body"] = "\n".join(s["body"]).strip("\n")
    return out


def section_text(sections: list[dict], title: str) -> str | None:
    """Return the body of the section whose heading matches title, including its sub-sections."""
    for i, s in enumerate(sections):
        if s["level"] and norm(s["title"]) == norm(title):
            parts = [s["body"]]
            for t in sections[i + 1:]:
                if t["level"] <= s["level"]:
                    break
                parts.append(t["title"] + "\n" + t["body"])
            return "\n".join(parts).strip()
    return None
