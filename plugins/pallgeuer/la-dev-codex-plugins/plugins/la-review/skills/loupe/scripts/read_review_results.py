#!/usr/bin/env python3
"""Read a Loupe result artifact as a summary or bounded pages.

This Python script must support Python 3.6+.
"""

import argparse
import json
import pathlib
import sys
from typing import Any, Dict, List, Optional, Sequence

MAX_OUTPUT_BYTES = 4096
MIN_EVIDENCE_PAGE_BYTES = 256
MIN_SUMMARY_PAGE_BYTES = 384
LIST_FIELDS = ("partial_messages", "partial_message_annotations", "diagnostics")
TEXT_FIELDS = ("stdout", "stderr", "session_id", "session_log_path")


def read_reviewers(path: str) -> List[Dict[str, Any]]:
    """Load completed runner results from the given artifact."""
    with pathlib.Path(path).open(encoding="utf-8") as artifact:
        payload = json.load(artifact)
    reviewers = payload.get("reviewers") if isinstance(payload, dict) else None
    if not isinstance(reviewers, list) or any(not isinstance(row, dict) or not isinstance(row.get("status"), str) for row in reviewers):
        raise ValueError("expected a completed reviewer results artifact")
    return reviewers


def summarize_reviewers(reviewers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """List all reviewers in artifact order with evidence availability."""
    return [
        {
            "reviewer": index,
            "reviewer_name": row["reviewer_name"],
            "status": row["status"],
            "return_code": row["return_code"],
            "elapsed_seconds": row["elapsed_seconds"],
            "has_stdout": bool(row.get("stdout")),
            "has_stderr": bool(row.get("stderr")),
            "partial_message_count": len(row.get("partial_messages", [])),
            "diagnostic_count": len(row.get("diagnostics", [])),
            "diagnostics_omitted": row.get("diagnostics_omitted", 0),
            "has_session_id": bool(row.get("session_id")),
            "has_session_log_path": bool(row.get("session_log_path")),
            **({"has_partial_message_annotations": True} if row.get("partial_message_annotations") else {}),
            **({"stderr_omitted_bytes": row["stderr_omitted_bytes"]} if row.get("stderr_omitted_bytes") else {}),
        }
        for index, row in enumerate(reviewers, start=1)
    ]


def json_line(value: Dict[str, Any]) -> str:
    """Serialize compact ASCII JSON so string length measures output bytes."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n"


def summary_page(rows: List[Dict[str, Any]], offset: int, max_bytes: int) -> str:
    """Return complete reviewer rows starting at a zero-based row offset."""
    if not 0 <= offset <= len(rows):
        raise ValueError("offset is outside the reviewer summary")
    page = json_line({"reviewers": [], "next_offset": None})
    for end in range(offset + 1, len(rows) + 1):
        candidate = json_line({"reviewers": rows[offset:end], "next_offset": end if end < len(rows) else None})
        if len(candidate) > max_bytes:
            if end == offset + 1:
                raise ValueError("reviewer {} summary row exceeds the output budget".format(end))
            break
        page = candidate
    return page


def evidence_page(reviewers: List[Dict[str, Any]], reviewer: int, field: str, offset: int, max_bytes: int) -> str:
    """Read a field at a zero-based character offset, leaving a cursor for its remainder."""
    if not 1 <= reviewer <= len(reviewers):
        raise ValueError("reviewer must be an index from the summary")
    value = reviewers[reviewer - 1].get(field)
    if field in LIST_FIELDS and isinstance(value, list):
        text = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)
    elif field in TEXT_FIELDS and isinstance(value, str):
        text = value
    else:
        raise ValueError("reviewer {} has no usable {} field".format(reviewer, field))
    if not 0 <= offset <= len(text):
        raise ValueError("offset is outside the selected field")

    def page_ending_at(end: int) -> str:
        return json_line({"reviewer": reviewer, "field": field, "offset": offset, "next_offset": end if end < len(text) else None, "text": text[offset:end]})

    end = min(len(text), offset + max_bytes)
    page = page_ending_at(end)
    if len(page) <= max_bytes:
        return page

    # The upper endpoint does not fit. At earlier endpoints the encoded size
    # grows monotonically, since the next offset is an integer until EOF.
    start = offset
    while end - start > 1:
        middle = (start + end) // 2
        if len(page_ending_at(middle)) <= max_bytes:
            start = middle
        else:
            end = middle
    return page_ending_at(start)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Print one summary or page and report read failures on stderr."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", help="Path to the reviewers.json artifact.")
    parser.add_argument("--reviewer", type=int, help="One-based reviewer index from the summary.")
    parser.add_argument("--field", choices=TEXT_FIELDS + LIST_FIELDS, help="Evidence field to read for the selected reviewer.")
    parser.add_argument("--offset", type=int, help="Start at this zero-based summary row or field character offset (default: 0).")
    parser.add_argument("--max-bytes", type=int, help="Page size limit including JSON escaping (default: {}).".format(MAX_OUTPUT_BYTES))
    args = parser.parse_args(argv)
    if (args.reviewer is None) != (args.field is None):
        parser.error("--reviewer and --field must be used together")
    min_bytes = MIN_SUMMARY_PAGE_BYTES if args.reviewer is None else MIN_EVIDENCE_PAGE_BYTES
    if args.max_bytes is not None and not min_bytes <= args.max_bytes <= MAX_OUTPUT_BYTES:
        parser.error("--max-bytes must be between {} and {}".format(min_bytes, MAX_OUTPUT_BYTES))

    try:
        reviewers = read_reviewers(args.artifact)
        if args.reviewer is not None:
            output = evidence_page(reviewers, args.reviewer, args.field, args.offset or 0, args.max_bytes or MAX_OUTPUT_BYTES)
        elif args.offset is not None or args.max_bytes is not None:
            output = summary_page(summarize_reviewers(reviewers), args.offset or 0, args.max_bytes or MAX_OUTPUT_BYTES)
        else:
            output = json_line({"reviewers": summarize_reviewers(reviewers)})
            if len(output) > MAX_OUTPUT_BYTES:
                raise ValueError("reviewer summary exceeds the output budget")
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        print("Could not read reviewer results: {}".format(exc), file=sys.stderr)
        return 1
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
