"""Review findings checked against the files they cite: only supported or confirmed findings enter the fix loop."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

from ..checks import mutable_inputs, verification, verification_allowance
from ..core import evidence_text, managed_path, markdown_layout, output, redaction, storage
from ..delivery.attestation_records import EvidenceError
from .review_map import RECORDS, _plural

# A diagnostic echoed by a traceback or a usage message is not an observed product failure.
SETUP = re.compile(
    r"(?im)^\s*(?:(?:E\s+)?(?:ModuleNotFoundError|ImportError|SyntaxError|FileNotFoundError|PermissionError"
    r"|NotADirectoryError|IsADirectoryError):"
    r"|usage:|error collecting |command not found\b|error: (?:file or directory not found|cannot find module)"
    r"|(?:\S+:\s+)?no tests (?:ran|found)\b)"
    r"|can't open file\b|no such file or directory\b|no module named\b|cannot find module\b"
    r"|(?:command not found|is not recognized as an internal or external command)\b"
)
KIND = "nicodeen-review-findings"
STATUSES = ("supported", "unsupported", "confirmed")
SEVERITIES = ("critical", "high", "medium", "low")
REASONS = ("no-location", "outside-target", "plan-file", "missing-file", "not-text", "line-out-of-range", "no-evidence",
           "quote-too-short", "quote-not-found", "invalid-receipt")  # in the order a finding lists them
MIN_QUOTE = 8  # non-space characters; shorter quotes match by chance
MAX_BYTES = 4 * 1024 * 1024
FIX_LOOP = ("supported", "confirmed")
TAIL_LINES = 8  # of a check's output shown with its result

_ITEM = re.compile(r"(\d{1,9})[.)][ \t]+(?P<text>\S.*)")  # top level only: nested lists are indented
_STOP = re.compile(r"(?:[-*+][ \t]+)?[*_]{0,2}(?:Reviewed|Limits)[*_]{0,2}[ \t]*:", re.IGNORECASE)
_NONE = re.compile(r"^[ \t>*_-]*No findings\b", re.IGNORECASE | re.MULTILINE)
_FENCE = re.compile(r"(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})")
_EVIDENCE = re.compile(r"[ \t]*[-*+][ \t]+[*_]{0,2}(?P<label>Quote|Receipt)[*_]{0,2}[ \t]*:[*_]{0,2}[ \t]*"
                       r"(?P<value>.*)", re.IGNORECASE)
# A severity tag leading the text before or after the location, such as `high`, **High** or (high):
_LEADING_SEVERITY = re.compile(r"^[`*_ \t\[(]*(" + "|".join(SEVERITIES)
                               + r")(?![\w-])[`*_\])]*[ \t]*[:\u2013\u2014-]?[ \t]*", re.IGNORECASE)
# A bullet such as `none (no saved run)` or `n/a: quote only` that cites nothing.
_PLACEHOLDER = re.compile("(?:" + "|".join(re.escape(word) for word in sorted(evidence_text.PLACEHOLDERS) if word)
                          + r")(?![\w/])[ \t.]*(?:$|[:(\u2013\u2014-])", re.IGNORECASE)
_LOCATION = re.compile(r"(?P<path>[^\s`'\"*()\[\]<>:]+):(?P<start>\d+)(?:-(?P<end>\d+))?(?!\w|\.\w)")
_CITED = re.compile(r"(?P<path>[^`]+?):(?P<start>\d+)(?:-(?P<end>\d+))?")
_SPAN = re.compile(r"(?P<ticks>`+)(?P<code>.+?)(?<!`)(?P=ticks)(?!`)")
_LISTED = re.compile(r"[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+\S")
_BULLET = re.compile(r"[-*+][ \t]+(?P<text>\S.*)")  # top level only
_FIELD = re.compile(r"[*_]{0,2}[A-Za-z][A-Za-z -]{0,40}[*_]{0,2}[ \t]*:")  # a labelled bullet, such as `Evidence:`


@dataclass
class Parsed:
    headline: str
    quotes: list[str] = field(default_factory=list)
    receipts: list[str] = field(default_factory=list)


def _span(match: re.Match) -> str:
    """A code span's text as CommonMark reads it: one space stripped from each side of padded text."""
    code = match["code"]
    return code[1:-1] if len(code) > 2 and code[0] == code[-1] == " " and code.strip() else code


def _code(value: str) -> str:
    """A bullet value's leading code span, or the whole value."""
    value = value.strip()
    return _span(match) if (match := _SPAN.match(value)) else value


def _cited(headline: str) -> tuple[str, int, int, int, int] | None:
    """The cited path, first and last line, and where the citation sits in the headline. A whole code span comes
    first, so brackets and parentheses in paths such as `app/(auth)/page.tsx:3` survive."""
    for span in _SPAN.finditer(headline):
        if match := _CITED.fullmatch(_span(span)):
            start = int(match["start"])
            return match["path"], start, int(match["end"] or start), span.start(), span.end()
    if match := _LOCATION.search(headline):
        start = int(match["start"])
        return match["path"], start, int(match["end"] or start), match.start(), match.end()
    return None


def _tagged(headline: str) -> tuple[tuple[str, int, int, int, int] | None, str, re.Match[str] | None]:
    """A headline's cited location, its text after the location, and the severity tag that leads the text before or
    after it."""
    cited = _cited(headline)
    before, after = (headline[:cited[3]], headline[cited[4]:]) if cited else (headline, "")
    rest = after.lstrip(" \t:*_-\u2013\u2014")
    return cited, rest, _LEADING_SEVERITY.match(before) or _LEADING_SEVERITY.match(rest)


def _bullet_finding(line: str) -> bool:
    """A top-level bullet that reads as a finding in another format: it cites a location, and its label, if any, is a
    severity rather than a field such as `Evidence:`."""
    bullet = _BULLET.match(line)
    return bool(bullet and _cited(bullet["text"]) and (not _FIELD.match(bullet["text"])
                                                       or _LEADING_SEVERITY.match(bullet["text"])))


def _reads_as_finding(line: str) -> bool:
    """A top-level item that reads as a finding: a numbered item or a bullet finding, citing a location with a
    severity tag."""
    if item := _ITEM.match(line) or (_BULLET.match(line) if _bullet_finding(line) else None):
        cited, _, severity = _tagged(item["text"])
        return bool(cited and severity)
    return False


def parse(text: str) -> tuple[list[Parsed], bool, int]:
    """Top-level numbered findings, outside fences, until Reviewed or Limits follow them; whether the report says it
    has none and lists nothing else; and how many items are never read as findings: numbered ones after Reviewed or
    Limits, and top-level bullets citing a location. Reviewed or Limits before any finding is skipped with its
    indented lines and, when only emphasis follows its colon, the top-level list that starts after it, up to the
    next blank line; an item that reads as a finding is never part of that list.

    A `Quote:` bullet takes its inline code span, or the fenced block right after it as one multi-line quote; a
    bullet left as a placeholder such as `none` cites nothing. A heading or a bullet finding ends the finding above.
    """
    found: list[Parsed] = []
    none = listed = closed = leading = owns_list = in_list = False
    unread = 0
    current: Parsed | None = None
    fence: tuple[str, int, str] | None = None
    quote: list[str] | None = None
    awaiting = False
    for line in (raw.rstrip("\r") for raw in text.split("\n")):
        if fence is not None:
            char, length, indent = fence
            closing = line.strip()
            if closing and set(closing) == {char} and len(closing) >= length:
                if quote is not None and current is not None:
                    current.quotes.append("\n".join(quote).strip("\n"))
                fence = quote = None
            elif quote is not None:
                quote.append(line[len(indent):] if line.startswith(indent) else line.lstrip())
            continue
        if match := _FENCE.match(line):
            fence = (match["fence"][0], len(match["fence"]), match["indent"])
            quote = [] if awaiting and current is not None else None
            awaiting = False
            owns_list = owns_list and in_list and bool(match["indent"])  # only an item's own fence keeps the list
            continue
        if awaiting and not line.strip():
            continue
        awaiting = False
        if closed:
            unread += bool(_ITEM.match(line) or _bullet_finding(line))
            continue
        if match := _STOP.match(line):
            closed, leading = bool(found or none), not (found or none)
            # A leading label with nothing after its colon heads a list, such as the files it reviewed.
            owns_list, in_list = leading and not line[match.end():].strip(" \t*_"), False
            continue
        indented = line[:1] in (" ", "\t")
        if owns_list and not line.strip():
            owns_list = not in_list  # blank lines may come before the list; one after an item ends it
        elif owns_list:
            if not indented and _LISTED.match(line) and not _reads_as_finding(line):
                in_list = True
                continue  # an item of the leading label's own list
            owns_list = in_list and indented  # an item's own indented line keeps the list; any other line ends it
        if leading and (not line.strip() or indented):
            continue  # the leading Reviewed or Limits bullet's own lines
        leading = False
        if match := _ITEM.match(line):
            current = Parsed(match["text"])
            found.append(current)
        elif markdown_layout.atx_heading(line):
            current = None
        elif _bullet_finding(line):
            current, listed, unread = None, True, unread + 1
        elif current is not None and (match := _EVIDENCE.match(line)):
            raw = match["value"].strip()
            value = _code(raw)
            if value and (value.strip(" -\u2014.").lower() in evidence_text.PLACEHOLDERS
                          or not raw.startswith("`") and _PLACEHOLDER.match(raw)):
                continue
            if match["label"].lower() == "receipt":
                current.receipts += [value] if value else []
            elif value:
                current.quotes.append(value)
            else:
                awaiting = True
        elif _NONE.match(line):
            none = True
        elif _LISTED.match(line):
            listed = True  # findings in another format, such as bullets under severity headings
    if fence is not None:
        raise EvidenceError("unparsed-report", "A code fence in the review is never closed, so the findings after it "
                                               "cannot be read.")
    return found, none and not listed, unread


def _inside(root: Path, text: str) -> Path | None:
    """`text` as a path under `root`, links resolved; None when it leaves `root`."""
    path = Path(os.path.normpath(root / text))
    return path if path.is_relative_to(root) and storage.real_path(path).is_relative_to(root) else None


def _text_lines(path: Path) -> list[str] | str:
    """The file's lines as editors number them, or the reason it cannot be read as text. One closed to this user is
    not missing: its finding may be true, so the error ends the check."""
    try:
        if not storage.looked_up(path).is_file():
            return "missing-file"
        if path.stat().st_size > MAX_BYTES:
            return "not-text"
        data = path.read_bytes()
    except PermissionError:
        raise
    except OSError:
        return "missing-file"
    if b"\0" in data:
        return "not-text"
    try:
        lines = [line.removesuffix("\r") for line in data.decode("utf-8").split("\n")]
    except UnicodeDecodeError:
        return "not-text"
    return lines[:-1] if lines and lines[-1] == "" else lines


def _squeeze(text: str) -> str:
    return " ".join(text.split())


def _found_at(lines: list[str], quote: str, start: int) -> int | None:
    """The line nearest `start` where the quote's lines occur on consecutive lines, whitespace runs folded. A quote
    copied from a diff, each line marked `+` as added, is also looked for without its markers."""
    squeezed = [_squeeze(line) for line in lines]
    parts = quote.split("\n")
    for wanted in ([parts, [part[1:] for part in parts]] if all(part.startswith("+") for part in parts) else [parts]):
        wanted = [_squeeze(part) for part in wanted]
        if hits := [number for number in range(1, len(lines) - len(wanted) + 2)
                    if all(part in squeezed[number - 1 + offset] for offset, part in enumerate(wanted))]:
            return min(hits, key=lambda number: (abs(number - start), number))
    return None


def _saved_run(path: Path):
    """The JSON saved at `path`, or None when it is no regular file of JSON within the size cap. One closed to this user
    ends the check, as a cited source does."""
    try:
        if not storage.looked_up(path).is_file() or path.stat().st_size > MAX_BYTES:
            return None
        return json.loads(path.read_bytes())
    except PermissionError:
        raise
    except (OSError, ValueError, RecursionError):  # Python 3.11 to 3.13 raise RecursionError for JSON nested too deep
        return None


def _captured_run(planning: Path, target: Path, text: str) -> bool:
    """Whether `text` names a captured run saved in the plan's verification folder. A capture running now has no
    verdict yet, so its receipt refuses the check rather than making the finding unsupported; one that stopped before
    it finished counts as no run."""
    folder = planning / "implementation" / "verification"
    path = storage.real_path(os.path.normpath(target / text))
    if not path.is_relative_to(folder) or path.suffix != ".json":
        return False
    run = _saved_run(path)
    if (isinstance(run, dict) and run.get("version") == 1 and run.get("source") == "captured"
            and run.get("outcome") == "pending" and "completed_at" not in run
            # A `history` folder, beside any receipt, keeps archived copies no capture writes again.
            and "history" not in path.relative_to(folder).parts):
        # A capture holds the plan's verification lock for its whole run, but so may another plan command: the lock
        # says only that the receipt may still be written. Never waiting on it joins no lock cycle.
        try:
            with _state_lock(planning, planning / "implementation" / ".mutable-state", 0):
                run = _saved_run(path)  # no capture runs now, so a receipt still pending is one that stopped
        except TimeoutError:
            raise EvidenceError("capture-running", f"`{_shown(target, text)}` is pending, and a capture or another "
                                                   "plan command holds the plan's verification lock; check this review "
                                                   "again once that command ends.") from None
    return (isinstance(run, dict) and run.get("version") == 1 and run.get("source") == "captured"
            and verification.is_argv(run.get("command")) and type(run.get("exit_code")) is int
            and run.get("outcome") in ("passed", "failed", "timed_out"))


def _shown(target: Path, text: str) -> str:
    path = Path(os.path.normpath(target / text))
    return path.relative_to(target).as_posix() if path.is_relative_to(target) else text


def check_finding(planning: Path, target: Path, plan: set[Path], item: Parsed, number: int) -> dict:
    """One parsed finding with its status and the reasons it is unsupported, in REASONS order. `plan` holds the plan's
    own files, which prove nothing."""
    headline = item.headline
    cited, rest, severity = _tagged(headline)
    reasons: list[str] = []
    lines: list[str] | None = None
    place, start = None, 1
    if cited is None:
        reasons.append("no-location")
    elif (path := _inside(target, cited[0])) is None:
        reasons.append("outside-target")
    else:
        start, end = cited[1], cited[2]
        place = {"path": path.relative_to(target).as_posix(), "start": start, "end": end}
        read = "plan-file" if mutable_inputs.covered(path, plan) else _text_lines(path)
        if isinstance(read, str):
            reasons.append(read)
        else:
            lines = read
            if not 1 <= start <= end <= len(lines):
                reasons.append("line-out-of-range")
    if not item.quotes and not item.receipts:
        reasons.append("no-evidence")
    quotes = []
    for quote in item.quotes:
        found = None
        if len("".join(quote.split())) < MIN_QUOTE:
            reasons.append("quote-too-short")
        elif lines is not None and (found := _found_at(lines, quote, start)) is None:
            reasons.append("quote-not-found")
        quotes.append({"text": redaction.redact(quote), "found_at": found})
    if not all(_captured_run(planning, target, receipt) for receipt in item.receipts):
        reasons.append("invalid-receipt")
    reasons = sorted(set(reasons), key=REASONS.index)
    summary = _LEADING_SEVERITY.sub("", rest if re.search(r"\w{3}", rest) else headline, count=1).strip()
    return {"id": f"F{number}", "severity": severity[1].lower() if severity else None,
            "summary": redaction.redact(summary)[:300],
            "location": place, "quotes": quotes,
            "receipts": [_shown(target, receipt) for receipt in item.receipts],
            "status": "unsupported" if reasons else "supported", "reasons": reasons, "confirmations": []}


def _summarize(record: dict) -> dict:
    record["fix_loop"] = [item["id"] for item in record["findings"] if item["status"] in FIX_LOOP]
    record["counts"] = {status: sum(item["status"] == status for item in record["findings"]) for status in STATUSES}
    return record


def _location_ok(value) -> bool:
    return value is None or (isinstance(value, dict) and isinstance(value.get("path"), str)
                             and type(value.get("start")) is int and type(value.get("end")) is int)


def _run_ok(run) -> bool:
    optional_text = ("outcome", "stdout_tail", "stderr_tail", "expect_failure")
    return (isinstance(run, dict) and type(run.get("confirmed")) is bool and verification.is_argv(run.get("command"))
            and (run.get("exit_code") is None or type(run.get("exit_code")) is int)
            and all(isinstance(run.get(key), (str, type(None))) for key in optional_text))


def setup_error(run: dict) -> bool:
    return any(SETUP.search(run.get(key) or "") for key in ("stdout_tail", "stderr_tail"))


def _diagnostic_error(run: dict, expected: str | None) -> str | None:
    """Only a completed failure with a predeclared product diagnostic earns confirmation credit."""
    code = run.get("exit_code")
    reason = verification.no_verdict(run)
    if run.get("outcome") != "failed" or type(code) is not int or code <= 0 or reason or run.get("termination_error"):
        why = reason or "the check did not finish with its own failure"
        return f"Exit code {code}: {why}, which confirms nothing."
    if run.get("stdout_truncated") or run.get("stderr_truncated"):
        return "The output was truncated. Narrow the check so its diagnostic and any setup errors are visible."
    if setup_error(run):
        return "The check reported a setup error. Verify the command and prerequisites before retrying."
    if not expected:
        return "Give --expect-failure with the exact product failure line before running the check."
    for stream in ("stdout", "stderr"):
        lines = (run.get(f"{stream}_tail") or "").splitlines()
        if any(line.strip() == expected for line in lines):
            return None
    return "The captured output did not contain the exact --expect-failure line."


def _valid_diagnostic(value: str) -> bool:
    return (MIN_QUOTE <= len(value) <= 500 and value.isprintable() and evidence_text.substantive(value)
            and value == value.strip() and redaction.REDACTED not in value and redaction.redact(value) == value)


def confirmed(item: dict, target_digest: str | None) -> bool:
    """Only the latest capture can confirm a finding, and only for its own checkout."""
    if not item["confirmations"]:
        return False
    run = item["confirmations"][-1]
    expected = run.get("expect_failure")
    return bool(target_digest and run.get("target_digest") == target_digest
                and run["confirmed"] and not run.get("reason") and expected and _valid_diagnostic(expected)
                and _diagnostic_error(run, expected) is None)


def _report_ok(value) -> bool:
    """A saved report path: relative, inside the plan's review folder."""
    parts = PurePosixPath(value).parts if isinstance(value, str) and "\\" not in value else ()
    return len(parts) > len(RECORDS) and parts[:len(RECORDS)] == RECORDS and ".." not in parts


def load_record(path: Path) -> dict:
    """A saved findings record; ValueError when it is malformed."""
    try:
        record = json.loads(path.read_bytes())
    except RecursionError:  # Python 3.11 to 3.13 raise it for JSON nested too deep
        raise ValueError(f"Malformed findings record: {path}") from None
    if not (isinstance(record, dict) and record.get("version") == 1 and record.get("kind") == KIND
            and _report_ok(record.get("report")) and isinstance(record.get("report_sha256"), str)
            and isinstance(record.get("findings"), list)
            and all(isinstance(item, dict) and isinstance(item.get("id"), str)
                    and re.fullmatch(r"F[1-9][0-9]*", item["id"]) is not None and item.get("status") in STATUSES
                    and isinstance(item.get("summary"), str) and item.get("severity") in (*SEVERITIES, None)
                    and "location" in item and _location_ok(item["location"])
                    and isinstance(item.get("reasons"), list) and all(why in REASONS for why in item["reasons"])
                    and isinstance(item.get("confirmations"), list) and all(map(_run_ok, item["confirmations"]))
                    for item in record["findings"])):
        raise ValueError(f"Malformed findings record: {path}")
    for item in record["findings"]:
        if item["status"] == "confirmed" and not confirmed(item, record.get("target_digest")):
            item["status"] = "unsupported" if item["reasons"] else "supported"
    return _summarize(record)


def _paths(args) -> tuple[Path, Path, Path, Path]:
    """Planning folder, target, report and its record; the report must sit in the review folder receipts ignore."""
    planning = storage.resolve_path(args.planning_dir)
    target = storage.looked_up(mutable_inputs.target_directory(planning, getattr(args, "target_dir", None)))
    report = storage.resolve_path(args.report)
    folder = planning.joinpath(*RECORDS)
    if not report.is_relative_to(folder) or report == folder:
        raise EvidenceError("report-outside-records", f"Save the review under {folder}, which receipts ignore, "
                                                      "and check it there.")
    if report.name.endswith(".findings.json"):
        raise EvidenceError("invalid-report", "That is a findings record; pass the saved review itself.")
    record = report.with_name(f"{report.stem}.findings.json")
    try:
        exists = managed_path.check_managed_path(planning, report, single_link=True)
        managed_path.check_managed_path(planning, record, single_link=True)
    except ValueError as exc:
        raise EvidenceError("invalid-report", str(exc)) from None
    if not exists:
        raise EvidenceError("missing-report", f"No review at {report}; save the reviewer's report there verbatim.")
    return planning, target, report, record


def _report(report: Path) -> tuple[str, str]:
    """The review text, from Markdown or a saved provider-review result, and the SHA-256 of the file."""
    raw = report.read_bytes()
    try:
        if len(raw) > MAX_BYTES:
            raise ValueError
        text = raw.decode("utf-8-sig")
    except (UnicodeDecodeError, ValueError):
        raise EvidenceError("invalid-report", f"Save the review as UTF-8 text under {MAX_BYTES} bytes.") from None
    if report.suffix.lower() == ".json":
        try:
            saved = json.loads(text)
        except (ValueError, RecursionError):  # Python 3.11 to 3.13 raise RecursionError for JSON nested too deep
            saved = None
        if isinstance(saved, dict) and isinstance(saved.get("review"), str):
            if saved.get("success") is not True:
                raise EvidenceError("invalid-report", "That provider review did not succeed, so its findings are no "
                                                      "evidence; rule them disputed as unsupported.")
            text = saved["review"]
    return text, hashlib.sha256(raw).hexdigest()


@contextmanager
def _state_lock(planning: Path, state: Path, timeout_seconds: float = storage.LOCK_WAIT_SECONDS):
    """The lock of one of the plan's state files, its lock file checked as the verification lock's is. A findings
    record has its own, not the plan's verification lock, so a capture never holds up a check."""
    lock = state.with_name(f"{state.name}.lock")
    managed_path.check_managed_path(planning, lock, single_link=True)
    with storage.file_lock(state, timeout_seconds):
        managed_path.check_managed_path(planning, lock, single_link=True)
        yield


def _current(path: Path, report: Path, finding: str) -> tuple[dict, dict]:
    """The saved record of the unchanged report, and its finding `finding`."""
    if not path.exists():
        raise EvidenceError("unchecked-report", "Run review-findings check on this report first.")
    try:
        record = load_record(path)
    except ValueError as exc:
        raise EvidenceError("invalid-record", f"{exc}; run review-findings check again.") from None
    if record["report_sha256"] != _report(report)[1]:
        raise EvidenceError("changed-report", "The report changed since its check; run review-findings check "
                                              "again.")
    item = next((item for item in record["findings"] if item["id"] == finding), None)
    if item is None:
        known = ", ".join(item["id"] for item in record["findings"]) or "none"
        raise EvidenceError("unknown-finding", f"No finding {finding} in this report: {known}.")
    return record, item


def _refuse(exc: Exception) -> int:
    return output.print_json({"success": False, **output.error_fields(exc)}, 1)


def _confirmed_finding(item: dict) -> tuple:
    """A finding's summary and place, whatever its number."""
    place = item["location"] or {}
    return item["summary"], place.get("path"), place.get("start"), place.get("end")


def _identities(findings: list[dict]) -> list[tuple]:
    """What a confirming run of each finding is about: its summary and place, whatever its number, and for findings
    alike in both, as summaries are cut to 300 characters, which of how many it is. A run never moves to another
    finding alike: when their count changes, no run of theirs carries over."""
    keys = [_confirmed_finding(item) for item in findings]
    return [(*key, keys[:number].count(key), keys.count(key)) for number, key in enumerate(keys)]


def _about(record: dict, finding: dict) -> tuple:
    """What a confirming run of `finding`, one of the record's findings, is about."""
    return next(about for item, about in zip(record["findings"], _identities(record["findings"])) if item is finding)


def _still_current(path: Path, report: Path, finding: str, sha: str, about: tuple,
                   target_digest: str) -> tuple[dict, dict]:
    """After a run, the record read again and its finding `finding`, while they are still the report the run started
    from, unchanged, and the finding it ran for: a check may have saved the record during the run."""
    changed = EvidenceError("changed-report", f"The report, checkout or finding {finding} changed during the "
                                              "run, so the run is not saved; check the report again, then confirm "
                                              "its findings again.")
    try:
        record = load_record(path)
        current = _report(report)[1]
    except (OSError, ValueError) as exc:  # the record or the report is gone or no longer readable
        raise changed from exc
    item = next((item for item in record["findings"] if item["id"] == finding), None)
    if (record.get("target_digest") != target_digest or record["report_sha256"] != sha or current != sha
            or item is None or _about(record, item) != about):
        raise changed
    return record, item


def _run_fields(result: dict) -> dict:
    return {"outcome": result["outcome"], "exit_code": result["exit_code"], "output_tail": tail_lines(result)}


def check(args) -> int:
    """review-findings check: save which findings cite matching evidence; confirmations survive an unchanged report."""
    try:
        planning, target, report, path = _paths(args)
        with _state_lock(planning, path):
            text, sha = _report(report)
            items, none, unread = parse(text)
            if not items and not none:
                raise EvidenceError("unparsed-report", "No numbered findings, and no `No findings.` alone: rule its "
                                                       "findings disputed as unsupported, or ask the reviewer for "
                                                       "numbered findings with path:line.")
            try:
                previous = load_record(path) if path.exists() else None
            except ValueError:
                previous = None  # a malformed record is replaced, never trusted
            # A run stays with the finding it confirmed, which a parser change can number differently.
            before = previous["findings"] if previous and previous["report_sha256"] == sha else []
            kept = dict(zip(_identities(before), (item["confirmations"] for item in before)))
            plan = mutable_inputs.plan_scope(planning, target)
            findings = [check_finding(planning, target, plan, item, number)
                        for number, item in enumerate(items, start=1)]
            target_digest = mutable_inputs.digest(str(target))
            for item, about in zip(findings, _identities(findings)):
                item["confirmations"] = kept.get(about, [])
                if confirmed(item, target_digest):
                    item["status"] = "confirmed"
            record = _summarize({"version": 1, "kind": KIND, "report": report.relative_to(planning).as_posix(),
                                 "report_sha256": sha, "target_digest": target_digest, "findings": findings})
            storage.write_json(path, record)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return _refuse(exc)
    unsupported = [{"id": item["id"], "reasons": item["reasons"], "summary": item["summary"]}
                   for item in findings if item["status"] == "unsupported"]
    hint = {"next_action": "Rule each unsupported finding disputed as unsupported. Fix one only after review-findings "
                           "confirm matches --expect-failure in a failing check."} if unsupported else {}
    if unread:
        hint["unread_items"] = (f"Not read as findings: {_plural(unread, 'item')} numbered after Reviewed or "
                                "Limits, or bulleted with a location. Number each finding above Reviewed and Limits.")
    return output.print_json({"success": True, "record_path": str(path), "findings": len(findings),
                              "supported": [item["id"] for item in findings if item["status"] == "supported"],
                              "unsupported": unsupported,
                              "confirmed": [item["id"] for item in findings if item["status"] == "confirmed"],
                              "fix_loop": record["fix_loop"], **hint})


def _sources(planning: Path, target: Path) -> dict:
    """Each source file that is not the plan's own, with its observed digest."""
    plan = mutable_inputs.plan_scope(planning, target)
    names = mutable_inputs.uncovered_names(target, mutable_inputs.source_paths(target), plan)
    return mutable_inputs.code_observations(target, names)


def tail_lines(result: dict) -> list[str]:
    """The last lines the check printed, from its redacted output tails."""
    lines = "\n".join(part for part in (result.get("stdout_tail"), result.get("stderr_tail")) if part).splitlines()
    return [line for line in lines if line.strip()][-TAIL_LINES:]


def confirm(args) -> int:
    """review-findings confirm: match a predeclared diagnostic in one fresh failing check."""
    from ..team import team_workflow

    allowance = None
    try:
        planning, target, report, path = _paths(args)
        expected = args.expect_failure
        if expected is not None and not _valid_diagnostic(expected):
            raise EvidenceError("invalid-diagnostic", "Give one specific, secret-free --expect-failure line "
                                                      "of 8 to 500 characters without surrounding spaces.")
        argv = args.command_argv[1:]
        if args.command_argv[:1] != ["--"] or not argv or not all(argv):
            raise EvidenceError("missing-command", "Give the check to run after --, as explicit arguments.")
        if not 0 < args.timeout <= 86400:
            raise EvidenceError("invalid-timeout", "Check timeout must be positive and at most 86400 seconds.")
        team = team_workflow.guard(planning, target, None)
        if team is not None and not team["success"]:
            return output.print_json({**team, "team": team}, 1)
        with verification.verification_lock(planning):
            with _state_lock(planning, path):  # never read while a check replaces it
                record, finding = _current(path, report, args.finding)
            target_digest = mutable_inputs.digest(str(target))
            if record.get("target_digest") != target_digest:
                raise EvidenceError("unchecked-report", "Run review-findings check in this checkout first.")
            sha, about = record["report_sha256"], _about(record, finding)
            allowance = verification_allowance.Allowance(planning, target, args.allowance_seconds)
            timeout = allowance.reserve(args.timeout)  # at most what the allowance has left
            with allowance.preparation():
                before = _sources(planning, target)
            result = verification.run_check(argv, target, timeout)
            reason = None
            try:
                allowance.settle(result)
            except (OSError, ValueError) as exc:
                reason = str(exc)
            if reason is None:
                try:
                    after = _sources(planning, target)
                    if changed := sorted(name for name in before.keys() | after.keys()
                                         if before.get(name) != after.get(name)):
                        more = f" and {len(changed) - 5} more" if len(changed) > 5 else ""
                        reason = (f"The check changed {', '.join(changed[:5])}{more}, so it shows nothing about the "
                                  "reviewed code; restore those files.")
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    reason = f"The sources could not be read after the check, so it shows nothing: {exc}"
            if reason is None and result["outcome"] == "timed_out" and timeout < args.timeout:
                reason = (f"The verification allowance stopped the check after {timeout:g} s, before its --timeout; "
                          "that timeout confirms nothing.")
            if reason is None:
                reason = _diagnostic_error(result, expected) or verification.failure_error({**result, "version": 1})
            run = {**verification.check_summary(result), "command": result["command"], "outcome": result["outcome"],
                   "started_at": result.get("started_at"), "finished_at": result.get("finished_at"),
                   "target_digest": target_digest, "expect_failure": expected,
                   "timeout": timeout, "confirmed": reason is None, "reason": reason}
            # A check takes only the record's lock, so it may have saved the record during the run: save to that one,
            # and only while it still holds the finding the run was for, of the report the run started from.
            try:
                with _state_lock(planning, path):
                    record, finding = _still_current(path, report, args.finding, sha, about, target_digest)
                    finding["confirmations"].append(run)
                    finding["status"] = ("confirmed" if confirmed(finding, target_digest)
                                         else "unsupported" if finding["reasons"] else "supported")
                    storage.write_json(path, _summarize(record))
            except (OSError, ValueError) as exc:  # the run happened, so its result is shown even unsaved
                return output.print_json({"success": False, **output.error_fields(exc), **_run_fields(result),
                                          **allowance.report()}, 1)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return output.print_json({"success": False, **output.error_fields(exc),
                                  **(allowance.report() if allowance else {})}, 1)
    name, status = finding["id"], finding["status"]
    if reason is None:
        advice = (f"Check that the output shows the failure {name} names. If the check failed for another reason, "
                  "such as an import or usage error or a missing tool, run the right check: the latest run decides.")
    elif status == "supported":
        advice = f"This run confirms nothing, so {name} stays supported: verify it before fixing it."
    else:
        advice = (f"This run confirms nothing, so {name} stays unsupported and out of the fix loop: run a check that "
                  "fails because of what it names, or rule it disputed as unsupported.")
    payload = {"success": reason is None, "record_path": str(path), "finding": name, "status": status,
               **_run_fields(result), "expect_failure": expected, "fix_loop": record["fix_loop"],
               **allowance.report(), "next_action": advice}
    if reason is not None:
        payload.update(error_code="not-confirmed", error=reason)
    return output.print_json(payload, 0 if reason is None else 1)
