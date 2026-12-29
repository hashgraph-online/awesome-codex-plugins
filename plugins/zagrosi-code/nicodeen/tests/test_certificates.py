"""certificate build renders a verified statement as one page a client reads; certificate verify rechecks every byte."""

from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import time

import pytest

from attestation_support import (PLAN, SECOND, STATEMENT, WAIVER, add_section, as_pre_gate, commit, finish,
                                 finished_repository, forge, git, new_repository, record_section, run)
from forge_test_helpers import ROOT
from test_compact_plan import SECTION
from test_project_commands import BOUND_BY_PERMISSIONS, CHANGES, hide_change, link_to_itself, unreadable
from test_verification_symlinks import symlink

OPENING = b'<script type="application/json" id="forge-statement">'
# Text that would run, mislead or break the page if it were pasted in raw.
HOSTILE = "</script><script>alert('x')</script> \"quoted\" & javascript:alert(1) \u202egnp.exe\u0000 \u2028end"
TAGS = {"html", "head", "meta", "title", "style", "body", "main", "header", "section", "article", "footer", "h1", "h2",
        "h3", "p", "dl", "dt", "dd", "ul", "li", "code", "pre", "table", "thead", "tbody", "tr", "th", "td", "script"}


@pytest.fixture(scope="module")
def runtime():
    return forge()


@pytest.fixture(scope="module")
def attested(runtime, tmp_path_factory):
    """A finished run, with a Finish fix's red, whose statement and planning folder are committed."""
    repo = finished_repository(runtime, tmp_path_factory.mktemp("certified") / "repo", late_red=True)
    code, built = run(runtime, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert code == 0, built
    commit(repo, "evidence")
    return repo


@pytest.fixture
def copy(attested, tmp_path):
    """Each check gets its own checkout at another path, as a client's clone would be."""
    return Path(shutil.copytree(attested, tmp_path / "checkout", symlinks=True))


def certificate(repo: Path) -> Path:
    """Where build writes by default: beside the checkout, never in it."""
    return repo.parent / f"{repo.name}-feature.certificate.html"


def build(runtime, repo: Path, *args: str) -> tuple[int, dict]:
    return run(runtime, "certificate", "build", str(repo / STATEMENT), "--target-dir", str(repo), *args)


def verify(runtime, repo: Path, page: Path | None = None, *args: str) -> tuple[int, dict]:
    return run(runtime, "certificate", "verify", str(page or certificate(repo)), "--target-dir", str(repo), *args)


def visible(page: bytes) -> str:
    """The page without its embedded statement: what a reader sees."""
    return re.sub(r'<script type="application/json" id="forge-statement">.*?</script>', "", page.decode("utf-8"),
                  flags=re.S)


def canonical(data: dict) -> bytes:
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()


def statement(repo: Path) -> dict:
    return json.loads((repo / STATEMENT).read_bytes())


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        self.found.append((tag, dict(attrs)))


def tags(page: bytes) -> list[tuple[str, dict]]:
    parser = Tags()
    parser.feed(page.decode("utf-8"))
    parser.close()
    return parser.found


def test_build_renders_a_deterministic_certificate(runtime, copy, tmp_path):
    code, built = build(runtime, copy)
    assert code == 0, built
    page, data = certificate(copy).read_bytes(), (copy / STATEMENT).read_bytes()
    assert Path(built["certificate_path"]).resolve() == certificate(copy).resolve()
    assert not any(warning.startswith("records-not-committed") for warning in built["warnings"]), built
    assert built["sha256"] == hashlib.sha256(data).hexdigest() and data == canonical(json.loads(data))
    assert build(runtime, copy)[0] == 0 and certificate(copy).read_bytes() == page
    code, result = run(runtime, "attest-verify", "--target-dir", str(copy), "--statement", str(copy / STATEMENT))
    assert code == 0, result
    elsewhere, output = Path(shutil.copytree(copy, tmp_path / "elsewhere", symlinks=True)), tmp_path / "sent.html"
    assert build(runtime, elsewhere, "--output", str(output))[0] == 0 and output.read_bytes() == page
    assert b"\r" not in page and page.startswith(b"<!DOCTYPE html>\n") and page.endswith(b"</html>\n")
    predicate, text = json.loads(data)["predicate"], visible(page)
    for fact in (predicate["source"]["tree"], predicate["builder"]["version"], "REQ-001", SECTION, "test-model",
                 "No findings.", "Deferred: Unicode labels.", "pytest tests/test_labels.py",
                 "pytest tests/test_review_fix.py", "Requirements covered: 1 of 1.", " UTC", built["sha256"],
                 "does not prove", f"git -C repo log -1 --format=%H -- {STATEMENT}",
                 f"attest-verify --target-dir repo --require-records --statement repo/{STATEMENT}",
                 "certificate verify CERTIFICATE.html --target-dir repo", f"gh attestation verify repo/{STATEMENT}",
                 runtime.attestation_records.PREDICATE_TYPE):
        assert fact in text, fact


def test_verify_accepts_its_own_certificate_anywhere(runtime, copy, tmp_path):
    assert build(runtime, copy)[0] == 0
    code, result = verify(runtime, copy)
    assert code == 0, result
    [report] = result["statements"]
    assert report["errors"] == [] and report["records_checked"] is True
    sent = Path(shutil.move(certificate(copy), tmp_path / "sent.html"))
    for args in ((), ("--statement", str(copy / STATEMENT))):
        code, result = verify(runtime, copy, sent, *args)
        assert code == 0, result


def last(old: bytes, new: bytes):
    """Replace the last occurrence, which lies in the embedded statement."""
    return lambda page: new.join(page.rsplit(old, 1))


EDITS = {
    "visible-text": lambda page: page.replace(b"test-model", b"best-model", 1),
    "appended-line": lambda page: page + b"<p>Accepted by the client.</p>\n",
    "line-endings": lambda page: page.replace(b"\n", b"\r\n"),
    "generator": lambda page: re.sub(rb'(<meta name="generator" content="[^"]*) [^" ]+">', rb'\1 0.0.1">', page),
    "embedded-value": last(b"No findings.", b"No problems."),
}


@pytest.mark.parametrize(("edit", "expected"), [
    ("visible-text", "certificate-mismatch: line"), ("appended-line", "certificate-mismatch: line"),
    ("line-endings", "certificate-mismatch: line 1 "), ("generator", "renderer-mismatch: rendered by"),
    ("embedded-value", "recollect-mismatch: finish_review"),
])
def test_verify_detects_any_edit(runtime, copy, edit, expected):
    assert build(runtime, copy)[0] == 0
    page = certificate(copy).read_bytes()
    edited = EDITS[edit](page)
    assert edited != page
    certificate(copy).write_bytes(edited)
    code, result = verify(runtime, copy)
    [report] = result["statements"]
    assert code == 1 and any(error.startswith(expected) for error in report["errors"]), result
    if edit == "embedded-value":  # A statement that fails its checks is never rendered, so no line is compared.
        assert "first_difference" not in result and not any("certificate-mismatch" in error
                                                               for error in report["errors"]), result
        return
    line = result["first_difference"]["line"]
    before, after = page.splitlines(keepends=True), edited.splitlines(keepends=True)
    assert before[:line - 1] == after[:line - 1] and before[line - 1:line] != after[line - 1:line]
    if edit == "line-endings":
        assert "line endings" in report["errors"][0]


def forge_page(runtime, repo: Path, tmp_path: Path, change) -> Path:
    """A self-consistent page rendered from an edited statement, as a forger would make it."""
    data = statement(repo)
    data["predicate"]["finish_review"].update(model="forged-model", rulings="Accepted by the client.")
    change(data)
    forged = tmp_path / "forged.html"
    forged.write_bytes(runtime.certificate.render(data))
    return forged


@pytest.mark.parametrize(("case", "expected"), [
    ("same-release", ["recollect-mismatch: finish_review/model", "recollect-mismatch: finish_review/rulings"]),
    ("other-release", ["recollect-skipped: built by nicodeen 0.7.0"]),
    ("unsafe-plan-path", ["invalid-evidence-path: "]),
])
def test_verify_rejects_consistent_forgeries(runtime, copy, tmp_path, case, expected):
    """Rendering an edited statement gives a self-consistent page; the statement checks still fail."""
    changes = {"same-release": lambda data: None,
               "other-release": lambda data: data["predicate"]["builder"].update(version="0.7.0"),
               "unsafe-plan-path": lambda data: data["predicate"]["source"].update(planning_path="planning/x$(touch y)")}
    code, result = verify(runtime, copy, forge_page(runtime, copy, tmp_path, changes[case]))
    [report] = result["statements"]
    assert code == 1 and all(any(error.startswith(want) for error in report["errors"]) for want in expected), result


def test_verify_needs_the_records(runtime, tmp_path):
    """A clone without the plan's folder cannot recheck the evidence, so the certificate does not verify there."""
    repo = finished_repository(runtime, tmp_path / "repo", ignore="/planning/\n")
    assert run(runtime, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))[0] == 0
    commit(repo, "evidence")
    code, built = build(runtime, repo)
    assert code == 0 and any(warning.startswith(f"records-not-committed: {PLAN} ") for warning in built["warnings"])
    assert verify(runtime, repo)[0] == 0
    clone = Path(shutil.copytree(repo, tmp_path / "clone", symlinks=True,
                                 ignore=lambda folder, names: ["planning"] if Path(folder) == repo else []))
    code, result = verify(runtime, clone, certificate(repo))
    [report] = result["statements"]
    assert code == 1 and report["errors"] == [f"records-not-checked: {PLAN} is not in the checkout"], result


@pytest.mark.parametrize(("case", "words"), [
    ("missing", "no such file"), ("no-statement", "found 0"), ("two-statements", "found 2"),
    ("linked", "not a regular file"), ("oversized", "larger than 1024 bytes"),
])
def test_verify_reports_invalid_certificates(runtime, copy, tmp_path, monkeypatch, case, words):
    assert build(runtime, copy)[0] == 0
    page, path = certificate(copy).read_bytes(), tmp_path / "c.html"
    if case == "no-statement":
        path.write_bytes(page.replace(b'id="forge-statement"', b'id="other"'))
    elif case == "two-statements":
        path.write_bytes(page.replace(OPENING, OPENING + b"{}</script>\n" + OPENING, 1))
    elif case == "linked":
        symlink(path, certificate(copy), directory=False)
    elif case == "oversized":
        monkeypatch.setattr(runtime.certificate, "CERTIFICATE_LIMIT", 1024)
        path.write_bytes(page)
    code, result = verify(runtime, copy, path)
    [report] = result["statements"]
    assert code == 1 and report["errors"][0].startswith("invalid-certificate: ") and words in report["errors"][0], result


def test_verify_names_a_reformatted_statement(runtime, copy, tmp_path):
    assert build(runtime, copy)[0] == 0
    reformatted = tmp_path / "reformatted.intoto.json"
    reformatted.write_bytes(json.dumps(statement(copy)).encode())
    code, result = verify(runtime, copy, None, "--statement", str(reformatted))
    [report] = result["statements"]
    assert code == 1 and [error.split(":")[0] for error in report["errors"]] == ["non-canonical-statement"], result


def test_certificate_commands_report_checkout_refusals(runtime, copy):
    """A link at a statement name stops the tree check; both commands refuse with its code, as attest-verify does."""
    assert build(runtime, copy)[0] == 0
    symlink(copy / ".nicodeen/evidence/linked.intoto.json", "../../source.py", directory=False)
    commit(copy, "link at a statement name")
    for code, result in (build(runtime, copy), verify(runtime, copy)):
        assert code == 1 and result["error_code"] == "invalid-evidence-path", result


def reformatted(repo: Path) -> None:
    (repo / STATEMENT).write_bytes(json.dumps(statement(repo)).encode())


def rewritten(repo: Path, change) -> None:
    data = statement(repo)
    change(data)
    (repo / STATEMENT).write_bytes(canonical(data))


@pytest.mark.parametrize(("case", "code", "words"), [
    ("tree-mismatch", "unverified-statement", "attest-build"), ("reformatted", "non-canonical-statement", "attest-build"),
    ("other-release", "unverified-statement", "attest-build"),
    ("renamed-plan", "invalid-evidence-path", "letters, digits"), ("missing", "invalid-statement", "attest-build"),
    ("uncommitted", "uncommitted-statement", "Commit"), ("inside-checkout", "invalid-output", "outside the checkout"),
    ("linked-from-checkout", "invalid-output", "outside the checkout"),
    ("respelled-checkout", "invalid-output", "outside the checkout"), ("below-a-loop", "invalid-output", "Cannot write"),
    ("over-statement", "invalid-output", "outside the checkout"), ("too-large", "certificate-too-large", "shorten"),
    ("not-git", "not-git", ""),
])
def test_build_refuses_with_code(runtime, attested, copy, tmp_path, monkeypatch, case, code, words):
    args = ()
    if case == "tree-mismatch":
        (copy / "source.py").write_text("value = 2\n")
    elif case == "reformatted":
        reformatted(copy)
    elif case == "other-release":
        rewritten(copy, lambda data: data["predicate"]["builder"].update(version="0.7.0"))
    elif case == "renamed-plan":
        rewritten(copy, lambda data: data["predicate"]["source"].update(planning_path="planning/odd name;$(touch x)"))
    elif case == "missing":
        (copy / STATEMENT).unlink()
    elif case == "uncommitted":  # Committed without the statement, which stays in the work tree.
        git(copy, "rm", "-q", "--cached", STATEMENT)
        git(copy, "commit", "-q", "-m", case)
    elif case == "inside-checkout":
        args = ("--output", str(copy / "docs/certificate.html"))
    elif case == "linked-from-checkout":  # The page would replace the link itself.
        link_to_itself(tmp_path / "loop")
        (copy / "linked.html").symlink_to(tmp_path / "loop")
        (copy / ".git/info").mkdir(exist_ok=True)
        (copy / ".git/info/exclude").write_text("linked.html\n", encoding="utf-8")
        args = ("--output", str(copy / "linked.html"))
    elif case == "respelled-checkout":
        respelled = copy.with_name(copy.name.upper())
        if not respelled.exists():
            pytest.skip("Letter case tells folders apart here.")
        args = ("--output", str(respelled / "docs/certificate.html"))
    elif case == "below-a-loop":
        link_to_itself(tmp_path / "loop")
        args = ("--output", str(tmp_path / "loop/certificate.html"))
    elif case == "over-statement":
        args = ("--output", str(copy / STATEMENT))
    elif case == "too-large":
        monkeypatch.setattr(runtime.certificate, "CERTIFICATE_LIMIT", 1024)
    elif case == "not-git":  # Windows will not delete Git's read-only objects, so the work tree is copied without them.
        copy = Path(shutil.copytree(attested, tmp_path / "no-git", symlinks=True, ignore=shutil.ignore_patterns(".git")))
    if case not in ("not-git", "uncommitted"):
        commit(copy, case)
    status, result = build(runtime, copy, *args)
    assert status == 1 and result["error_code"] == code and words in result["error"], result
    assert not certificate(copy).exists() and not (copy / "docs").exists()
    if case in ("tree-mismatch", "other-release"):
        prefix = "tree-mismatch: " if case == "tree-mismatch" else "recollect-skipped: "
        assert any(error.startswith(prefix) for error in result["errors"]), result


def test_build_replaces_a_link_at_its_output_not_the_file_it_leads_to(runtime, copy, tmp_path):
    """Also for an output named through a folder above what another link leads to."""
    kept, folder = tmp_path / "kept.html", tmp_path / "elsewhere"
    kept.write_text("Kept.\n", encoding="utf-8")
    (folder / "deep").mkdir(parents=True)
    symlink(tmp_path / "link", folder / "deep")
    symlink(folder / "sent.html", kept, directory=False)
    status, result = build(runtime, copy, "--output", f"{tmp_path / 'link'}/../sent.html")
    output = (tmp_path if os.name == "nt" else folder) / "sent.html"  # Windows takes `..` out of a path by its text.
    assert status == 0 and not output.is_symlink() and output.read_bytes().startswith(b"<!DOCTYPE html>"), result
    assert kept.read_text(encoding="utf-8") == "Kept.\n"


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("change", CHANGES)
def test_no_statement_verifies_beside_a_folder_git_cannot_open(runtime, copy, change):
    """Git's status calls the checkout clean, whatever the folder holds."""
    assert build(runtime, copy)[0] == 0
    closed = hide_change(copy, change)
    attest = ("attest-verify", "--statement", str(copy / STATEMENT), "--target-dir", str(copy))
    rebuild = ("attest-build", "--planning-dir", str(copy / PLAN), "--target-dir", str(copy))
    with unreadable(closed):
        answers = [run(runtime, *rebuild), run(runtime, *attest), build(runtime, copy), verify(runtime, copy)]
    for status, result in answers:
        assert status == 1 and result["error_code"] == "unreadable-worktree", result
        assert f"Permission denied: '{closed.resolve()}'" in result["error"], result


@BOUND_BY_PERMISSIONS
def test_a_statement_verifies_once_git_ignores_the_folder_as_advised(runtime, copy):
    """The line goes where it changes nothing the statement attests."""
    attest = ("attest-verify", "--statement", str(copy / STATEMENT), "--target-dir", str(copy))
    (copy / "extra").mkdir()
    with unreadable(copy / "extra"):
        line, file = re.search(r"with the line (\S+) in (.+)\.$", run(runtime, *attest)[1]["error"]).groups()
        with open(file, "a", encoding="utf-8") as ignored:
            ignored.write(f"{line}\n")
        status, result = run(runtime, *attest)
    assert status == 0, result


def test_git_that_fails_is_no_closed_folder(runtime, copy):
    (copy / ".git/index").write_bytes(b"cut short")
    status, result = run(runtime, "attest-verify", "--statement", str(copy / STATEMENT), "--target-dir", str(copy))
    assert status == 1 and result["error_code"] == "not-git", result


@BOUND_BY_PERMISSIONS
def test_build_names_the_output_it_cannot_write(runtime, copy, tmp_path):
    """Not the temporary file it is saved through."""
    output = tmp_path / "closed/certificate.html"
    output.parent.mkdir()
    with unreadable(output.parent):
        status, result = build(runtime, copy, "--output", str(output))
    assert status == 1 and result["error_code"] == "invalid-output", result
    assert f"Permission denied: '{output}'" in result["error"], result


def hostile(data: dict) -> dict:
    """Each recorded string the page shows, set to hostile text or a private path."""
    predicate = data["predicate"]
    entry = predicate["sections"][SECTION]
    entry.update(notes=f"{HOSTILE} C:\\Users\\alice\\clients\\acme\\x.py GET /users/42/orders", journeys=[HOSTILE],
                 waiver={"kind": "refactor", "reason": f"{HOSTILE} /Users/alice/clients/acme/w.py", "coverage": "baseline"})
    entry["green"]["command"] = ["/Users/alice/clients/acme/repo/.venv/bin/python", HOSTILE, "/home/runner/w/y.py",
                                 "--path=/usr/bin:/home/alice/bin", "/mnt/c/Users/alice/z.py"]
    for red in entry["red"] + entry["late_red"]:
        if red["kind"] == "declared":
            red.update(command=HOSTILE, result=f"{HOSTILE} \u034f\ufe0f\u3164")
    predicate["integration"] = {"kind": "attestation", "outcome": HOSTILE, "evidence": [HOSTILE], "completed_at": None}
    predicate["finish_review"].update(model=HOSTILE, rulings=HOSTILE)
    predicate["builder"]["version"] = HOSTILE
    predicate["plan"]["depth"] = HOSTILE
    predicate["source"]["planning_path"] = "planning/</script><b>x"
    predicate["records"]["planning/</script><b>x.md"] = "0" * 64
    return data


def test_hostile_strings_stay_inert(runtime, attested):
    data = hostile(statement(attested))
    page = runtime.certificate.render(data)
    found = tags(page)
    assert {tag for tag, _ in found} <= TAGS, found
    assert [attrs for tag, attrs in found if tag == "script"] == [{"type": "application/json", "id": "forge-statement"}]
    assert page.lower().count(b"</script") == 1 and page.count(OPENING) == 1
    names = {name for _, attrs in found for name in attrs}
    assert not any(name.startswith("on") for name in names) and not names & {"href", "src", "action", "style"}, names
    for raw in ("\u202e", "\u0000", "\u2028", "\u034f", "\ufe0f", "\u3164"):
        assert raw.encode() not in page, raw
    text = visible(page)
    for shown in ("[U+202E]", "[U+0000]", "[U+2028]", "[U+034F]", "[U+FE0F]", "[U+3164]", "&quot;quoted&quot;",
                  "javascript:alert(1)", "&lt;/script&gt;", "~/…/python", "~/…/x.py", "~/…/y.py", "~/…/bin",
                  "~/…/z.py", "~/…/w.py", "GET /users/42/orders"):
        assert shown in text, shown
    assert "alice" not in text and "acme" not in text
    assert json.loads(runtime.certificate.embedded(page)) == data


def test_hostile_records_round_trip(runtime, tmp_path):
    """Hostile text saved through nicodeen's own helpers survives build and verify as inert text."""
    repo = new_repository(tmp_path / "repo")
    record_section(runtime, repo)
    finish(runtime, repo, rulings=f"Whole-change rulings: test-model: {HOSTILE}")
    commit(repo, "implementation")
    assert run(runtime, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))[0] == 0
    commit(repo, "evidence")
    code, built = build(runtime, repo)
    assert code == 0, built
    page = certificate(repo).read_bytes()
    assert "\u202e".encode() not in page and page.lower().count(b"</script") == 1 and "[U+202E]" in visible(page)
    code, result = verify(runtime, repo)
    assert code == 0, result


def test_deferred_reviews_read_as_deferred_to_the_whole_change_review(runtime, tmp_path):
    """A lean plan with several sections defers each section's review; the certificate says to what, and verifies."""
    repo = new_repository(tmp_path / "repo")
    add_section(repo)
    for name in (SECTION, SECOND):
        record_section(runtime, repo, section=name, review="deferred")
    finish(runtime, repo, rulings=f"Whole-change rulings: test-model: Reviewed: {SECTION}, {SECOND}. No findings.")
    commit(repo, "implementation")
    code, result = run(runtime, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert code == 0, result
    assert {entry["review"] for entry in statement(repo)["predicate"]["sections"].values()} == {"deferred"}
    commit(repo, "evidence")
    code, built = build(runtime, repo)
    assert code == 0, built
    assert visible(certificate(repo).read_bytes()).count("; deferred to the whole-change review; recorded ") == 2
    code, result = verify(runtime, repo)
    assert code == 0, result


def test_waived_and_pre_gate_work_items_say_so(runtime, tmp_path):
    """A waiver shows before a work item's runs, never as "None recorded"; a pre-gate work item is labelled."""
    repo = new_repository(tmp_path / "repo")
    add_section(repo)
    record_section(runtime, repo, red=False)
    record_section(runtime, repo, red=False, section=SECOND)
    as_pre_gate(repo, SECOND)
    finish(runtime, repo)
    commit(repo, "implementation")
    code, result = run(runtime, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert code == 0, result
    commit(repo, "evidence")
    code, built = build(runtime, repo)
    assert code == 0, built
    page = visible(certificate(repo).read_bytes())
    waived, pre_gate = page.split("<h3>Work item ")[1:]
    kind, reason = WAIVER
    assert f'<p class="waiver">Red run waived ({kind}): {reason}</p>' in waived and "None recorded" not in waived
    assert waived.index("Red run waived") < waived.index("Passing after the change:")
    assert "<p>Pre-gate: recorded before red runs were required, so no red run or waiver was checked" in pre_gate
    assert "None recorded" in pre_gate
    assert "A waived red run, its coverage and a pre-gate label are the builder's word alone." in page
    # Captured runs keep microseconds; only records and checks by hand round to the second.
    assert "Records and checks by hand keep whole seconds" in page and "clock and keep whole seconds" not in page
    code, result = verify(runtime, repo)
    assert code == 0, result


@pytest.mark.parametrize(("waiver", "shown"), [
    ({"kind": "refactor", "reason": "Renames <b>.", "coverage": "differential"},
     "Red run waived (refactor; recorded coverage: the differential check): Renames &lt;b&gt;."),
    ({"kind": "docs", "reason": "Prose.", "coverage": "x"}, "Red run waived (docs): Prose."),  # Only refactors name one.
])
def test_waivers_name_a_refactors_coverage(runtime, attested, waiver, shown):
    entry = statement(attested)["predicate"]["sections"][SECTION]
    entry.update(red=[], waiver=waiver)
    item = "".join(runtime.certificate._work_item(SECTION, entry, v1=False))
    assert f'<p class="waiver">{shown}</p>' in item and "None recorded" not in item and "Pre-gate" not in item


@pytest.mark.parametrize("pre_gate", [None, False])
def test_v1_work_items_read_as_pre_gate(runtime, attested, pre_gate):
    """A v1 statement predates the red-run gate: each work item is labelled pre-gate, and fields v1 does not define,
    `pre_gate` and `waiver`, go unread."""
    data = statement(attested)
    data["predicateType"] = data["predicateType"].replace("/evidence/v2", "/evidence/v1")
    entry = data["predicate"]["sections"][SECTION]
    del entry["pre_gate"]
    if pre_gate is not None:
        entry["pre_gate"] = pre_gate
    entry["waiver"] = "unread"
    assert runtime.attestation.statement_errors(data) == []
    page = visible(runtime.certificate.render(data))
    assert "<p>Pre-gate: recorded before red runs were required" in page and "Red run waived" not in page
    assert "--predicate-type https://github.com/zagrosi-code/zagrosi-forge/attestations/evidence/v1 " in page


def test_every_review_verdict_and_coverage_the_schema_allows_has_client_text(runtime):
    schema = json.loads((ROOT / "scripts/forge/schemas/forge-evidence-v2.schema.json").read_text(encoding="utf-8"))
    assert set(schema["$defs"]["section"]["properties"]["review"]["enum"]) <= set(runtime.certificate.REVIEWS)
    [refactor] = [shape for shape in schema["$defs"]["waiver"]["oneOf"] if "coverage" in shape["properties"]]
    assert set(refactor["properties"]["coverage"]["enum"]) <= set(runtime.certificate.COVERAGE)


def test_private_path_warnings_name_checkout_and_home(runtime, tmp_path, monkeypatch):
    home, target = tmp_path / "home" / "user", tmp_path / "work" / "repo"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    value = {"a": [str(target / "x"), "relative"], "b": str(home / "y"), "c": "/elsewhere"}
    assert runtime.attestation.private_path_warnings(value, target) == ["private-path: /a/0", "private-path: /b"]


def test_documented_certificate_commands_parse(runtime):
    doc = (ROOT / "docs/attestations.md").read_text(encoding="utf-8")
    finish_review = (ROOT / "skills/implement/references/finish-review.md").read_text(encoding="utf-8")
    commands = [match[1] for line in (doc + finish_review).splitlines()
                if (match := re.search(r'zagrosi_skills\.py"? (certificate [^`\n]*)', line))]
    assert {tuple(shlex.split(command)[:2]) for command in commands} == {("certificate", "build"), ("certificate", "verify")}
    parser = runtime.cli.build_parser()
    for command in commands:
        parser.parse_args(shlex.split(command))
    source = (ROOT / "scripts/forge/delivery/certificate.py").read_text(encoding="utf-8")
    codes = {*re.findall(r'_refuse\("([a-z-]+)"', source), *re.findall(r'f?"([a-z]+(?:-[a-z]+)+): ', source)}
    assert {"unverified-statement", "certificate-mismatch", "renderer-mismatch", "invalid-certificate"} <= codes, codes
    assert [code for code in sorted(codes) if f"`{code}`" not in doc] == []
    assert "certificate build" in finish_review



def test_repeated_names_are_refused_quickly(runtime, copy, tmp_path):
    """Repeated names would multiply rendering work; both verify commands refuse them before any rendering."""
    data = statement(copy)
    plan = data["predicate"]["plan"]
    plan.update(requirements=plan["requirements"] * 20_000, sections=plan["sections"] * 20_000)
    repeated = tmp_path / "repeated.intoto.json"
    repeated.write_bytes(canonical(data))
    expected = ["duplicate-requirement: REQ-001", f"duplicate-section: {SECTION}"]
    code, result = run(runtime, "attest-verify", "--target-dir", str(copy), "--statement", str(repeated))
    assert code == 1 and result["statements"][0]["errors"] == expected, result
    page = tmp_path / "repeated.html"
    page.write_bytes(OPENING + canonical(data) + b"</script>\n")
    started = time.monotonic()
    code, result = verify(runtime, copy, page)
    assert code == 1 and result["statements"][0]["errors"] == expected and "first_difference" not in result, result
    # Rendering these took minutes; refusing them takes well under a second, so the bound only catches a regression.
    assert time.monotonic() - started < 30
