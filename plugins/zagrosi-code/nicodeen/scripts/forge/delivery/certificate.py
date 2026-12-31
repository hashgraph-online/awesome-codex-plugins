"""Render a verified statement as a delivery certificate a client can read, and recheck one byte for byte."""

from __future__ import annotations

from datetime import timezone
import hashlib
import html
import os
from pathlib import Path
import re
import shlex

from ..core import output, storage, wording
from . import attestation
from .attestation_records import EvidenceError, moment, reanchor_summary
# The page's prose names the product only through PRODUCT.
from ..core.policy import PRODUCT
from ..core.redaction import HIDDEN

# Recheck commands expect the delivered repository in repo/ and the product's checkout in nicodeen/, side by side.
HELPER = "python3 nicodeen/scripts/zagrosi_skills.py"
CERTIFICATE_SUFFIX = ".certificate.html"
DATA_OPEN = '<script type="application/json" id="forge-statement">'
DATA_CLOSE = "</script>"
GENERATOR = re.compile(rb'<meta name="generator" content="([^"<>]{0,200})">')
# The page holds the statement twice, as data and as escaped text; four statement limits bound both.
CERTIFICATE_LIMIT = 4 * attestation.STATEMENT_LIMIT
# These would end the script element or trip some JSON readers; the \u escapes keep the parsed value.
DATA_ESCAPES = {"<": "\\u003c", ">": "\\u003e", "&": "\\u0026", "\u2028": "\\u2028", "\u2029": "\\u2029"}
_PART = r"[^\\/\s\"'`<>|:;]"
# A path in a home folder: /Users/NAME/..., /home/NAME/..., /root/..., C:\Users\NAME\... or WSL's /mnt/c/Users/NAME/...
# Case counts outside drive paths, so routes such as /users/42 stay whole; so do paths in URLs, after a host.
HOME_PATH = re.compile(rf"(?<![\w.\\/~-])(?:(?:/mnt/[a-z])?/Users/{_PART}+|/home/{_PART}+|/root(?![\w.-])"
                       rf"|[A-Za-z]:[\\/](?i:users)[\\/]{_PART}+)(?P<rest>(?:[\\/]{_PART}*)*)")
REVIEWS = {"pass": "passed review", "fixed": "passed review after fixes",
           "deferred": "deferred to the whole-change review"}
COMPATIBILITY = {"required": "required", "not_required": "not required", None: "not recorded"}
COVERAGE = {"baseline": "its check passing before the change", "differential": "the differential check"}
NO_RED = "None recorded: no failing run came before the passing one."
STYLE = """\
:root{color-scheme:light;--ink:#1d2327;--muted:#56606a;--line:#d5dce1;--accent:#1f5f4a;--wash:#f3f6f5}
*{box-sizing:border-box}
body{margin:0;background:#fff;color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
main{max-width:52rem;margin:0 auto;padding:2rem 1.25rem 3rem}
header{border-bottom:3px solid var(--accent);padding-bottom:1rem}
.eyebrow{margin:0;color:var(--accent);font-weight:600;letter-spacing:.04em;text-transform:uppercase;font-size:.8rem}
h1{margin:.25rem 0 .75rem;font-size:2rem;line-height:1.2}
h2{margin:2rem 0 .75rem;font-size:1.3rem;border-bottom:1px solid var(--line);padding-bottom:.3rem}
h3{margin:1.25rem 0 .5rem;font-size:1.05rem}
dl{display:grid;grid-template-columns:minmax(8rem,12rem) 1fr;gap:.4rem 1rem;margin:0}
dt{font-weight:600;color:var(--muted)}
dd{margin:0}
code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.88em;overflow-wrap:anywhere}
pre{background:var(--wash);border:1px solid var(--line);border-radius:6px;padding:.75rem;white-space:pre-wrap}
table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid var(--line);padding:.4rem .5rem;text-align:left;vertical-align:top}
article{border:1px solid var(--line);border-radius:8px;padding:0 1rem 1rem;margin:1rem 0;break-inside:avoid}
.text{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--wash);border-left:3px solid var(--line);padding:.5rem .75rem}
.waiver{border-left:3px solid #d9bf72;background:#fcf7e8;padding:.5rem .75rem;overflow-wrap:anywhere}
.limits{border:1px solid #d9bf72;background:#fcf7e8;border-radius:8px;padding:0 1rem}
footer{margin-top:2rem;color:var(--muted);font-size:.85rem}
@media (max-width:36rem){dl{grid-template-columns:1fr}dt{margin-top:.5rem}h1{font-size:1.6rem}}
@media print{body{font-size:11pt}main{max-width:none;padding:0}pre,.text{background:none}}
@page{margin:15mm}"""


def _masked(text: str) -> str:
    """Home-folder paths shortened to ~/…/NAME, so a printed page shows no user or checkout folder."""
    def shorten(match: re.Match) -> str:
        parts = [part for part in re.split(r"[\\/]", match["rest"]) if part]
        return f"~/…/{parts[-1]}" if parts else "~"

    return HOME_PATH.sub(shorten, text)


def _text(value) -> str:
    """A recorded value as page text: home paths shortened, hidden characters named, HTML escaped."""
    return html.escape(HIDDEN.sub(lambda match: f"[U+{ord(match.group()):04X}]", _masked(str(value))))


def _code(value) -> str:
    return f"<code>{_text(value)}</code>"


def _time(value: str | None) -> str:
    if value is None:
        return "time not recorded"
    try:
        at = moment(value).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return _text(value)
    # Formatted by hand: strftime pads years below 1000 differently across platforms.
    return f"{at.year:04d}-{at.month:02d}-{at.day:02d} {at.hour:02d}:{at.minute:02d}:{at.second:02d} UTC"


def _run(run: dict) -> str:
    """One recorded run in plain words."""
    if run["kind"] == "captured":
        return (f"Captured run of {_code(shlex.join(run['command']))}: {_text(run['outcome'])}, exit code "
                f"{_text(run['exit_code'])}, {_time(run['started_at'])} to {_time(run['finished_at'])}.")
    if run["kind"] == "declared":
        command = _code(run["command"]) if run["command"] is not None else "no command recorded"
        result = _text(run["result"]) if run["result"] is not None else "no result recorded"
        return f"Reported by the builder, not captured: {command}; result: {result}; {_time(run['recorded_at'])}."
    evidence = "; ".join(_text(item) for item in run["evidence"])
    return (f"Checked by hand ({_text(run['kind'])}), not captured: {_text(run['outcome'])}; evidence: {evidence}; "
            f"{_time(run['completed_at'])}.")


def _runs(title: str, runs: list[dict], empty: str | None) -> list[str]:
    if not runs and empty is None:
        return []
    return [f"<p>{title}</p>", "<ul>", *(f"<li>{_run(run)}</li>" for run in runs or ()),
            *([] if runs else [f"<li>{empty}</li>"]), "</ul>"]


def _red_gate(pre_gate: bool, waiver: dict | None) -> list[str]:
    """The waiver recorded instead of a red run, shown first, or the label of a section recorded before red runs were
    required."""
    if waiver is not None:
        # The schema gives every refactor waiver a coverage; other kinds name none.
        coverage = f"; recorded coverage: {COVERAGE[waiver['coverage']]}" if waiver["kind"] == "refactor" else ""
        return [f'<p class="waiver">Red run waived ({_text(waiver["kind"])}{coverage}): {_text(waiver["reason"])}</p>']
    if pre_gate:
        return ["<p>Pre-gate: recorded before red runs were required, so no red run or waiver was checked then.</p>"]
    return []


def _work_item(name: str, entry: dict, *, v1: bool) -> list[str]:
    pre_gate, waiver = attestation.red_gate(entry, v1)
    covers = ", ".join(_code(requirement) for requirement in entry["requirements"]) or "no requirement"
    journeys = ", ".join(_code(journey) for journey in entry["journeys"]) or "none"
    return [
        "<article>",
        f"<h3>Work item {_code(name)}</h3>",
        f"<p>Covers {covers}; {REVIEWS.get(entry['review'], _text(entry['review']))}; recorded "
        f"{_time(entry['recorded_at'])}. Compatibility checks: {COMPATIBILITY.get(entry['compatibility'], 'not recorded')}. "
        f"User journeys: {journeys}.</p>",
        # A re-anchor changes what the compatibility checks protect after work started; v1 defines none.
        *(f"<p>Compatibility checks re-anchored {_time(item['reanchored_at'])} after work started, binding the "
          f"contract as it then stood. Changed: {reanchor_summary(item, _code)}. Finding: {_text(item['reason'])}</p>"
          for item in ([] if v1 else entry.get("reanchors", []))),
        *_red_gate(pre_gate, waiver),
        *_runs("Failing before the change:", entry["red"], None if waiver is not None else NO_RED),
        *_runs("Passing after the change:", [entry["green"]], None),
        *_runs("Failing during the final review, before the integration run:", entry["late_red"], None),
        *([] if entry["notes"] is None else ["<p>Notes recorded, such as deviations:</p>",
                                              f'<p class="text">{_text(entry["notes"])}</p>']),
        "</article>",
    ]


def _review(review: dict) -> list[str]:
    if not review["reviewed"]:
        verdict = "not reviewed by a separate model; the reason given"
    elif review["model"] is None:
        verdict = "reviewed; the model was not recorded; its rulings"
    else:
        verdict = f"reviewed by {_code(review['model'])}; its rulings"
    return [f"<p>Final review of the whole change, recorded {_time(review['recorded_at'])}: {verdict}:</p>",
            f'<p class="text">{_text(review["rulings"])}</p>']


def _embedded(statement: dict) -> str:
    text = attestation.statement_bytes(statement).decode("ascii").removesuffix("\n")
    return re.sub("[<>&\u2028\u2029]", lambda match: DATA_ESCAPES[match.group()], text)


def render(statement: dict) -> bytes:
    """The certificate of a statement that passed `statement_errors`: the same statement gives the same bytes."""
    # Build and verify recollect first, which refuses a v1 statement this release did not build; a caller that skips
    # recollection still gets v1 read by v1's rules.
    predicate, v1 = statement["predicate"], attestation.is_v1(statement)
    plan, entries, source, builder = predicate["plan"], predicate["sections"], predicate["source"], predicate["builder"]
    built_with = (f"{PRODUCT} {_text(builder['version'])}" if builder["version"] is not None
                  else f"{PRODUCT}; the version was not recorded")
    path = f"{attestation.EVIDENCE}/{source['planning_path']}.intoto.json"
    digest = hashlib.sha256(attestation.statement_bytes(statement)).hexdigest()
    covering = {requirement: [] for requirement in plan["requirements"]}
    for name in plan["sections"]:
        for requirement in entries[name]["requirements"]:
            covering[requirement].append(name)
    lines = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        f'<meta name="generator" content="{html.escape(f"{PRODUCT} {attestation._forge_version()}")}">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
        '<meta name="referrer" content="no-referrer">',
        f"<title>Delivery certificate: {_text(source['planning_path'])}</title>",
        "<style>", STYLE, "</style>",
        "</head>",
        "<body>",
        "<main>",
        "<header>",
        f'<p class="eyebrow">{PRODUCT} delivery certificate</p>',
        "<h1>Proof of delivery</h1>",
        f"<p>This page sums up the evidence recorded while the work planned in {_code(source['planning_path'])} was "
        "built and tested. Every fact on it comes from the statement embedded in this file. Anyone can recheck it, "
        "and the last sections say how and what it cannot prove.</p>",
        "</header>",
        "<section>",
        "<h2>What was delivered</h2>",
        "<dl>",
        "<dt>Files delivered</dt>",
        f"<dd>Git tree {_code(source['tree'])}: a fingerprint of every committed file, leaving out statements such "
        f"as this one under {_code(attestation.EVIDENCE + '/')}.</dd>",
        "<dt>Repository</dt>",
        "<dd>Not named in the statement; the Git tree identifies the files.</dd>",
        "<dt>Plan</dt>",
        f"<dd>{_code(source['planning_path'])}, planned at {_text(plan['depth'])} depth: "
        f"{wording.plural(len(plan['requirements']), 'requirement')}, "
        f"{wording.plural(len(plan['sections']), 'work item')}.</dd>",
        "<dt>Result</dt>",
        f"<dd>Requirements covered: {sum(map(bool, covering.values()))} of {len(covering)}. Work items passing after "
        f"their change: {sum(attestation._passed(entries[name]['green']) for name in plan['sections'])} of "
        f"{len(plan['sections'])}. Integration run: {_text(predicate['integration']['outcome'])}.</dd>",
        "<dt>Built with</dt>",
        f"<dd>{built_with}</dd>",
        "<dt>Evidence collected</dt>",
        f"<dd>{_time(predicate['built_at'])}</dd>",
        "</dl>",
        "</section>",
        "<section>",
        "<h2>Requirements</h2>",
        "<p>Each requirement of the plan and the work items that cover it. The plan's own files hold their text.</p>",
        "<table>",
        "<thead><tr><th>Requirement</th><th>Covered by</th></tr></thead>",
        "<tbody>",
        *(f"<tr><td>{_code(requirement)}</td><td>{', '.join(_code(name) for name in names)}</td></tr>"
          for requirement, names in covering.items()),
        "</tbody>",
        "</table>",
        "</section>",
        "<section>",
        "<h2>Work items and their evidence</h2>",
        *(line for name in plan["sections"] for line in _work_item(name, entries[name], v1=v1)),
        "</section>",
        "<section>",
        "<h2>Checks on the whole change</h2>",
        *_runs("Integration run, after every work item:", [predicate["integration"]], None),
        *_review(predicate["finish_review"]),
        "</section>",
        "<section>",
        "<h2>Check this certificate yourself</h2>",
        "<dl>",
        "<dt>Statement SHA-256</dt>",
        f"<dd>{_code(digest)}</dd>",
        "<dt>Statement file</dt>",
        f"<dd>{_code(path)}</dd>",
        "</dl>",
        f"<p>Clone the repository into {_code('repo')} and put {built_with} from {_code(builder['id'])} in "
        f"{_code('nicodeen')}, side by side. The plan's folder, {_code(source['planning_path'])}, must be in the clone: "
        "the records behind the evidence live there. With Python 3.11 or later, run these next to them; "
        "CERTIFICATE.html is this file:</p>",
        f"<pre><code>git -C repo log -1 --format=%H -- {_text(path)}",
        "git -C repo checkout COMMIT",
        f"sha256sum repo/{_text(path)}",
        f"{HELPER} attest-verify --target-dir repo --require-records --statement repo/{_text(path)}",
        f"{HELPER} certificate verify CERTIFICATE.html --target-dir repo</code></pre>",
        "<p>The first prints the commit that last changed the statement: the delivered commit, which the second "
        "checks out in place of COMMIT. sha256sum prints the SHA-256 above; on macOS use shasum -a 256, on Windows "
        "certutil -hashfile FILE SHA256. The last two recheck, offline, the statement against the delivered files "
        "and records, and this file against the statement. Neither runs a recorded command.</p>",
        "<p>If the team signs statements in GitHub Actions, also check who signed this one; OWNER/REPO names the "
        "repository on GitHub:</p>",
        f"<pre><code>gh attestation verify repo/{_text(path)} --repo OWNER/REPO --predicate-type "
        f"{_text(statement['predicateType'])} --signer-workflow OWNER/REPO/.github/workflows/nicodeen-evidence.yml "
        "--source-ref refs/heads/main</code></pre>",
        "</section>",
        '<section class="limits">',
        "<h2>What this certificate does not prove</h2>",
        "<ul>",
        "<li>Tests prove only what they exercise: passing runs show that the recorded commands passed, not that the "
        "software has no defects.</li>",
        "<li>No person accepted the delivery here: acceptance stays between you and your supplier.</li>",
        "<li>It is not a security audit.</li>",
        "<li>An unsigned statement says nothing about who built it: anyone who can change the repository can write "
        "one. Only a signature checked with gh attestation verify ties it to the workflow that signed it.</li>",
        "<li>The records are files the builder's tools wrote. Rechecking shows that the statement, the records and "
        "the delivered files agree, not that the runs happened as recorded or on exactly these files. Times come "
        "from the builder's clock. Records and checks by hand keep whole seconds, so a failing run that ended in the "
        "second a check by hand was recorded counts as before it. Runs reported by the builder and checks by hand were not captured at all. "
        "Nothing but the command, the files' digests and the times pairs a failing run with the passing run after it; "
        "no run identifier links them. A waived red run, its coverage and a pre-gate label are the builder's word "
        "alone.</li>",
        "<li>Paths in home folders show here as ~/…/NAME; the embedded statement keeps them whole.</li>",
        "</ul>",
        "</section>",
        "<section>",
        "<h2>Records behind the evidence</h2>",
        "<p>The SHA-256 of each planning file and receipt the statement was read from.</p>",
        "<table>",
        "<thead><tr><th>File</th><th>SHA-256</th></tr></thead>",
        "<tbody>",
        *(f"<tr><td>{_code(name)}</td><td>{_code(record)}</td></tr>"
          for name, record in sorted(predicate["records"].items())),
        "</tbody>",
        "</table>",
        "</section>",
        "<footer>",
        f"<p>Rendered by {PRODUCT} from the statement embedded in this file. Changing any byte of the file makes "
        "certificate verify fail.</p>",
        "</footer>",
        "</main>",
        DATA_OPEN,
        _embedded(statement),
        DATA_CLOSE,
        "</body>",
        "</html>",
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def embedded(page: bytes) -> bytes:
    """The statement JSON a certificate embeds; anything but exactly one data block is refused."""
    opening = DATA_OPEN.encode()
    if (found := page.count(opening)) != 1:
        raise ValueError(f"expected one embedded statement, found {found}")
    start = page.index(opening) + len(opening)
    if (end := page.find(DATA_CLOSE.encode(), start)) < 0:
        raise ValueError("the embedded statement never ends")
    return page[start:end]


def first_difference(expected: bytes, found: bytes) -> dict | None:
    """The first line, counted from 1, where `found` departs from `expected`, with both versions shortened."""
    if expected == found:
        return None
    want, got = expected.splitlines(keepends=True), found.splitlines(keepends=True)
    # Past the shorter side, the first missing line differs.
    line = next((number for number, (a, b) in enumerate(zip(want, got, strict=False), 1) if a != b),
                min(len(want), len(got)) + 1)

    def shown(lines: list[bytes]) -> str | None:
        return lines[line - 1].rstrip(b"\r\n").decode("utf-8", "replace")[:200] if line <= len(lines) else None

    return {"line": line, "expected": shown(want), "found": shown(got)}


def _converted(found: bytes, expected: bytes) -> str:
    """A note for bytes that differ only in line endings, as when Git or an editor converted them."""
    return ("; only line endings differ, so Git or an editor converted them: restore the original bytes"
            if found.replace(b"\r\n", b"\n") == expected else "")


def _mismatch(rendered: bytes, page: bytes, difference: dict) -> str:
    """Name the release that rendered the page when it is not this one; otherwise the first differing line."""
    running, claimed = GENERATOR.search(rendered), GENERATOR.search(page)
    if claimed and claimed[1] != running[1]:
        by, now = (html.unescape(match[1].decode("utf-8", "replace")) for match in (claimed, running))
        return f"renderer-mismatch: rendered by {by}, running {now}: verify with {by}, or build the certificate again"
    return (f"certificate-mismatch: line {difference['line']} differs from the certificate the statement renders to"
            f"{_converted(page, rendered)}")


def _verify(certificate: Path, named: Path | None, target: Path) -> tuple[dict, dict | None]:
    """The statement report with certificate errors added, and the first differing line, if any."""
    unread = attestation.new_report(str(named or certificate))
    try:
        page = attestation.read_regular(certificate, CERTIFICATE_LIMIT)
        data = embedded(page)
    except (OSError, ValueError) as exc:
        unread["errors"].append(f"invalid-certificate: {exc}")
        return unread, None
    if named is not None:
        try:
            data = attestation.read_regular(named, attestation.STATEMENT_LIMIT)
        except (OSError, ValueError) as exc:
            unread["errors"].append(f"invalid-statement: {exc}")
            return unread, None
    # A certificate is for someone who cannot ask the builder, so its records must be rechecked.
    report, statement = attestation.verify_statement(named or certificate, target, require_records=True, data=data)
    if statement is None:
        return report, None
    errors = report["errors"]
    if named is not None and data != (canonical := attestation.statement_bytes(statement)):
        errors.append(f"non-canonical-statement: its bytes differ from those attest-build writes"
                      f"{_converted(data, canonical)}, so its SHA-256 is not the certificate's")
    if not attestation.STATEMENT_NAME.fullmatch(planning_path := statement["predicate"]["source"]["planning_path"]):
        errors.append(f"invalid-evidence-path: {attestation.NAME_RULE}, as do the certificate's commands: "
                      f"{planning_path!r}")
    if errors:  # Only a statement that passed every check is rendered, so a hostile one costs no more than they do.
        return report, None
    rendered = render(statement)
    if difference := first_difference(rendered, page):
        errors.append(_mismatch(rendered, page, difference))
    return report, difference


def _build(args) -> int:
    target = attestation.checkout(getattr(args, "target_dir", None))
    path = storage.absolute_path_no_follow(args.statement)
    try:
        data = attestation.read_regular(path, attestation.STATEMENT_LIMIT)
    except (OSError, ValueError) as exc:
        return attestation._refuse("invalid-statement", f"Cannot read {path}: {exc}. Write it with attest-build first.")
    report, statement = attestation.verify_statement(path, target, require_records=True, data=data)
    planning_path = None if statement is None else statement["predicate"]["source"]["planning_path"]
    if planning_path is not None and not attestation.STATEMENT_NAME.fullmatch(planning_path):
        return attestation._refuse("invalid-evidence-path", f"{attestation.NAME_RULE}, as do the certificate's "
                                                            f"commands: rename the planning folder {planning_path!r}, "
                                                            "then rebuild the statement.")
    if report["errors"]:
        return attestation._refuse("unverified-statement", "The statement fails attest-verify's checks: fix what they "
                                                           "name, rebuild it with attest-build and commit it, then "
                                                           "build the certificate again.", errors=report["errors"])
    if data != (canonical := attestation.statement_bytes(statement)):
        return attestation._refuse("non-canonical-statement", "Its bytes differ from those attest-build writes"
                                                              f"{_converted(data, canonical)}. Certificates embed and "
                                                              "fingerprint them byte for byte: rebuild the statement "
                                                              "with attest-build rather than edit it.")
    evidence = f"{attestation.EVIDENCE}/{planning_path}.intoto.json"
    blob = attestation._git(target, "hash-object", "--no-filters", "--stdin", data=data).strip()
    if attestation._run_git(target, "rev-parse", "--verify", "--quiet", f"HEAD:{evidence}").stdout.strip() != blob:
        return attestation._refuse("uncommitted-statement", f"Commit this statement as {evidence} first: the "
                                                            "certificate tells its reader to find it there.")
    page = render(statement)
    if len(page) > CERTIFICATE_LIMIT or len(embedded(page)) > attestation.STATEMENT_LIMIT:
        return attestation._refuse("certificate-too-large", "The certificate would pass what certificate verify "
                                                            "reads: shorten the recorded notes and rulings, then "
                                                            "rebuild the statement.")
    destination = (storage.absolute_path_no_follow(args.output) if args.output else
                   target.parent / f"{target.name}-{path.name.removesuffix('.intoto.json')}{CERTIFICATE_SUFFIX}")
    try:
        # In the checkout it would dirty the work tree or get committed. The page replaces a link itself, so the folder
        # that holds one counts, as does the place it leads to.
        if any(storage.holds(target, storage.real_path(place)) for place in (destination, destination.parent)):
            return attestation._refuse("invalid-output", f"Write the certificate outside the checkout, not to "
                                                         f"{destination}: inside, it would dirty the work tree or get "
                                                         "committed, and the statement would no longer verify.")
        if storage.looked_up(destination).exists() and os.path.samefile(destination, path):
            return attestation._refuse("invalid-output", "The certificate would replace its statement: name another "
                                                         "file with --output.")
        storage.write_bytes(destination, page)
    except OSError as exc:
        return attestation._refuse("invalid-output", f"Cannot write {destination}: {exc}. Name a writable file with "
                                                     "--output.")
    warnings = [*report["warnings"], *attestation.private_path_warnings(statement["predicate"], target)]
    records = list(statement["predicate"]["records"])
    if len(attestation._committed_records(target, records)) < len(records):
        warnings.append(f"records-not-committed: {planning_path} is not committed, so certificate verify fails in a "
                        "clone without it: commit it, or send it with the certificate")
    return output.print_json({"success": True, "certificate_path": str(destination), "statement": str(path),
                              "sha256": hashlib.sha256(data).hexdigest(), "warnings": warnings})


def build(args) -> int:
    try:
        return _build(args)
    except EvidenceError as exc:
        return attestation._refuse(exc.code, str(exc))


def verify(args) -> int:
    try:
        target = attestation.checkout(getattr(args, "target_dir", None))
        certificate = storage.absolute_path_no_follow(args.certificate)
        named = storage.absolute_path_no_follow(args.statement) if args.statement is not None else None
        report, difference = _verify(certificate, named, target)
    except EvidenceError as exc:
        return attestation._refuse(exc.code, str(exc))
    payload = {"success": not report["errors"], "certificate": str(certificate), "statements": [report]}
    if difference:
        payload["first_difference"] = difference
    return output.print_json(payload, 0 if payload["success"] else 1)
