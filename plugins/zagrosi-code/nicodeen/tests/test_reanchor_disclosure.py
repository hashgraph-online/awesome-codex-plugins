"""Each re-anchor of a section's compatibility checks reaches the statement, the certificate and the review packet."""
from __future__ import annotations

import json
import sys
import time

import pytest

from attestation_support import PLAN, STATEMENT, check, commit, declare_red, finish, forge, git, new_repository, run
from test_compact_plan import SECTION

FINDING = "Review: export callers no longer read the extra checks, so they leave the pair."
WIDER = "Review: <b>tools</b> & export callers import extra.py too, so it joins the pair."
CALLERS = "import runpy\nassert runpy.run_path('source.py')['value'] >= 1\n"
SOURCE = ["source.py"]
WIDE = ["source.py", "extra.py"]


def declare(repo, check_paths, source_paths=SOURCE, author="Public caller expectations"):
    section = repo / PLAN / "sections" / f"{SECTION}.md"
    text = section.read_text(encoding="utf-8").split("\n## Compatibility\n", 1)[0]
    declared = {"version": 1, "mode": "required", "source_paths": source_paths, "check_paths": check_paths,
                "check_provenance": {"source": "existing", "author": author}}
    section.write_text(text + "\n## Compatibility\n```json\n" + json.dumps(declared) + "\n```\n", encoding="utf-8")


def capture(runtime, repo, stage):
    code, result = run(runtime, "implement-verify", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo),
                       "--section", SECTION, "--stage", stage, "--", sys.executable, "-B", "tests/callers.py")
    assert code == 0, result


def recapture(runtime, repo):
    """A re-anchor closes no work: a baseline on the original source, then a candidate on the change."""
    source = repo / "source.py"
    source.write_text("value = 1\n", encoding="utf-8")
    capture(runtime, repo, "baseline")
    source.write_text("value = 2\n", encoding="utf-8")
    capture(runtime, repo, "candidate")


def reanchor(runtime, repo, reason, *args):
    code, result = run(runtime, "implement-reanchor", "--planning-dir", str(repo / PLAN), "--section", SECTION,
                       "--reason", reason, *args)
    assert code == 0, result


def activate(runtime, repo):
    """Setup, a baseline on the original source and a red run, then the change and its candidate."""
    code, result = run(runtime, "implement-setup", "--sections-dir", str(repo / PLAN / "sections"),
                       "--target-dir", str(repo), "--depth", "lean")
    assert code == 0, result
    capture(runtime, repo, "baseline")
    check(runtime, repo, 1, "--section", SECTION)
    declare_red(runtime, repo, "pytest tests/test_labels.py")
    (repo / "source.py").write_text("value = 2\n", encoding="utf-8")
    capture(runtime, repo, "candidate")


def record(runtime, repo):
    green = check(runtime, repo, 0, "--section", SECTION)
    code, result = run(runtime, "implement-record-section", "--sections-dir", str(repo / PLAN / "sections"),
                       "--target-dir", str(repo), "--section", SECTION, "--review-status", "pass", "--flight", "off",
                       "--verification-receipt", green["receipt_path"])
    assert code == 0, result


def attest(runtime, repo):
    return run(runtime, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))


def repository(tmp_path):
    """A repository whose plan declares one caller check, with a second check and an extra module on disk."""
    repo = new_repository(tmp_path / "repo")
    (repo / "tests").mkdir()
    for name in ("callers.py", "more_callers.py"):
        (repo / "tests" / name).write_text(CALLERS, encoding="utf-8")
    (repo / "extra.py").write_text("label = 1\n", encoding="utf-8")
    declare(repo, ["tests/callers.py"])
    return repo


def test_reanchors_are_disclosed_to_reviewers(tmp_path, monkeypatch):
    runtime = forge()
    repo = repository(tmp_path)
    with monkeypatch.context() as patched:  # The base commit predates activation by more than its whole second.
        for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            patched.setenv(name, f"@{int(time.time()) - 3600} +0000")
        commit(repo, "compatibility")
    base = git(repo, "rev-parse", "HEAD")
    activate(runtime, repo)
    # The first re-anchor adds a source path, proven from the base commit, a check and a new provenance; the second
    # drops the check again.
    declare(repo, ["tests/callers.py", "tests/more_callers.py"], WIDE, "Public caller expectations, reviewed")
    reanchor(runtime, repo, WIDER, "--base", base)
    recapture(runtime, repo)
    declare(repo, ["tests/callers.py"], WIDE, "Public caller expectations, reviewed")
    reanchor(runtime, repo, FINDING)
    recapture(runtime, repo)
    record(runtime, repo)
    finish(runtime, repo)
    commit(repo, "implementation")
    code, built = attest(runtime, repo)
    assert code == 0, built
    predicate = json.loads((repo / STATEMENT).read_text(encoding="utf-8"))["predicate"]
    first, second = predicate["sections"][SECTION]["reanchors"]
    assert first == {"reason": WIDER, "reanchored_at": first["reanchored_at"], "base": base,
                     "source_added": ["extra.py"], "source_dropped": [], "checks_added": ["tests/more_callers.py"],
                     "checks_dropped": [], "other_changes": ["check_provenance"]}
    assert second == {"reason": FINDING, "reanchored_at": second["reanchored_at"], "base": None, "source_added": [],
                      "source_dropped": [], "checks_added": [], "checks_dropped": ["tests/more_callers.py"],
                      "other_changes": []}
    # The statement digests each receipt a re-anchor superseded.
    pair = json.loads((repo / PLAN / f"implementation/verification/{SECTION}-compatibility.json").read_text())
    archived = {f"{PLAN}/implementation/verification/history/{SECTION}-compatibility/{entry['superseded']}.json":
                entry["superseded"] for entry in pair["reanchors"]}
    assert len(archived) == 2 and archived.items() <= predicate["records"].items()
    commit(repo, "evidence")
    code, result = run(runtime, "certificate", "build", str(repo / STATEMENT), "--target-dir", str(repo))
    assert code == 0, result
    page = (repo.parent / f"{repo.name}-feature.certificate.html").read_text(encoding="utf-8")
    escaped = "Review: &lt;b&gt;tools&lt;/b&gt; &amp; export callers import extra.py too, so it joins the pair."
    assert ("binding the contract as it then stood. Changed: protected source added: <code>extra.py</code>; checks "
            "added: <code>tests/more_callers.py</code>; also changed: <code>check_provenance</code>; new source hashed "
            f"from commit <code>{base}</code>. Finding: {escaped}</p>") in page, page
    assert f"Changed: checks dropped: <code>tests/more_callers.py</code>. Finding: {FINDING}</p>" in page, page
    assert "<b>tools</b>" not in page
    code, result = run(runtime, "review-packet", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert code == 0, result
    packet = (repo / PLAN / "implementation/code_review/review-packet.md").read_text(encoding="utf-8")
    assert (f"- {SECTION}'s compatibility checks were re-anchored after its work started, binding its contract as it "
            "then stood; check that the checks still protect what callers rely on and that the contract still meets "
            f"the request (checks dropped: `tests/more_callers.py`): `{FINDING}`") in packet, packet
    assert (f"(protected source added: `extra.py`; checks added: `tests/more_callers.py`; also changed: "
            f"`check_provenance`; new source hashed from commit `{base}`)") in packet, packet
    # A statement cannot be built once a superseded receipt leaves history or changes there.
    oldest = repo / next(iter(archived))
    raw = oldest.read_bytes()
    for broken, error in ((raw + b" ", "re-anchor 1 superseded changed at"),
                          (None, "re-anchor 1 superseded is missing from")):
        oldest.unlink()
        if broken is not None:
            oldest.write_bytes(broken)
        with pytest.raises(runtime.attestation_records.EvidenceError, match=error):
            runtime.attestation_records.collect(repo / PLAN, repo)


OUT = "Review: the label fix also needs the second caller check while it is reviewed."
BACK = "Review: the second caller check repeats callers.py, so the pair drops it again."


def test_a_reanchor_back_to_the_recorded_declaration_supersedes_the_record(tmp_path):
    runtime = forge()
    repo, planning = repository(tmp_path), tmp_path / "repo" / PLAN
    commit(repo, "compatibility")
    activate(runtime, repo)
    record(runtime, repo)
    assert SECTION in runtime.state.completed_sections(planning, target_dir=repo)
    # Out to a wider declaration and back again: the record's pair binds the current declaration and contract once
    # more, but it was copied from an earlier generation of the live pair, so it no longer counts.
    declare(repo, ["tests/callers.py", "tests/more_callers.py"])
    reanchor(runtime, repo, OUT)
    declare(repo, ["tests/callers.py"])
    reanchor(runtime, repo, BACK)
    assert SECTION not in runtime.state.completed_sections(planning, target_dir=repo)
    finish(runtime, repo)
    commit(repo, "implementation")
    code, built = attest(runtime, repo)
    assert (code, built.get("error_code")) == (1, "incomplete-sections"), built
    # Fresh captures and a new record complete the section, and the statement shows both re-anchors.
    recapture(runtime, repo)
    record(runtime, repo)
    assert SECTION in runtime.state.completed_sections(planning, target_dir=repo)
    finish(runtime, repo)
    commit(repo, "implementation again")
    code, built = attest(runtime, repo)
    assert code == 0, built
    shown = json.loads((repo / STATEMENT).read_text(encoding="utf-8"))["predicate"]["sections"][SECTION]["reanchors"]
    assert [item["reason"] for item in shown] == [OUT, BACK]
