"""A refactor's compatibility pair goes on in another checkout: its baseline and candidate are captured there again."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

from attestation_support import commit, forge, git, run
from carried_support import (PRESERVED, RECORDS, SECOND, SOURCES, UNIT, build, call, capture, check, checkout,
                             declared_pair, finish, follow, pair_repo, set_up, submit, targets, to_prove, unit_repo,
                             write)
from test_compact_plan import SECTION
from test_project_ledger import AUTH, ledger


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_a_required_pair_begun_elsewhere_is_captured_again_here(tmp_path, kind):
    """Its original source is the one hashed there; its baseline and candidate have to be captured here."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=False)
    here = checkout(repo, kind)
    entry = call(runtime, here, "next-section")
    assert entry["compatibility"]["stage"] == "activate" and targets(entry) == {str(here)}
    call(runtime, here, "implement-verify", "--section", SECTION, "--stage", "candidate", "--", *PRESERVED, ok=False)
    entry = set_up(runtime, here, "--section", SECTION)
    assert entry["compatibility"]["stage"] == "baseline"
    path = Path(f"{RECORDS}/verification/{SECTION}-compatibility.json")
    first, pair = (json.loads((root / path).read_text()) for root in (repo, here))
    assert pair["origin"] == first["origin"] and "baseline" not in pair
    assert (pair["planning_dir"], pair["target_dir"]) == (str(here / UNIT), str(here))
    capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline")
    capture(runtime, here, SECTION, check(SOURCES[SECTION]), ok=False)
    write(here, SECTION)
    assert "error" in submit(runtime, here, SECTION, ok=False), "no candidate yet"
    capture(runtime, here, SECTION, PRESERVED, "--stage", "candidate")
    capture(runtime, here, SECTION, check(SOURCES[SECTION]))
    assert submit(runtime, here, SECTION)["next_section"] == SECOND


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_a_carried_section_with_a_required_pair_is_proven_here(tmp_path, kind):
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=True)
    here = checkout(repo, kind)
    assert call(runtime, here, "status")["next_section"] == SECOND
    build(runtime, here, SECOND)
    commit(here, "build the second")
    assert call(runtime, here, "next-section")["compatibility"]["stage"] == "activate"
    entry = to_prove(runtime, here, SECTION)
    assert list(entry["carried_sections"]) == [SECTION] and SECOND not in entry["remaining_sections"]
    assert "restore" not in entry["next_action"]
    whole = entry["commands"]
    for command in ("verify_baseline", "verify_before", "verify_candidate", "verify_section"):
        entry = call(runtime, here, "next-section")
        assert next(name for name in runtime.agent_view._NEXT_COMMANDS if name in entry["commands"]) == command
        assert entry["commands"][command] == whole[command]
        follow(runtime, whole[command])
    pair = json.loads((here / RECORDS / f"verification/{SECTION}-compatibility.json").read_text())
    assert pair["baseline"]["before"]["changed"] == ["source.py", SOURCES[SECTION], SOURCES[SECOND]]
    submit(runtime, here, SECTION, "--file", "source.py")
    finish(runtime, here, SECTION, SECOND)
    commit(here, "prove the first")
    call(runtime, here, "attest-build")
    call(runtime, here, "postflight", "--phase", "implement", "--strict")


def test_a_shared_document_and_amendments_come_along_with_a_pair(tmp_path):
    """A contract names a document outside the plan by its full path, which differs here."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND, section_1="\nKeep [the limits](../../../limits.md).\n\n" + declared_pair())
    (repo / "limits.md").write_text("# Limits\n\nAuth stays short.\n")
    (repo / "callers.py").write_text("import source\nassert source.value\n")
    plan = repo / UNIT / "codex-plan.md"
    plan.write_text(plan.read_text().replace('"source": "spec.md"', '"source": "spec.md", "shared_documents": ["limits.md"]'))
    commit(repo, "share a document")
    set_up(runtime, repo)
    limits = repo / "limits.md"
    limits.write_text(limits.read_text().replace("short", "brief"))
    call(runtime, repo, "implement-progress", "--section", SECTION, "--stage", "amended", "--reason", "Review: brief, not short")
    commit(repo, "amend")
    here = checkout(repo, "clone")
    limits = here / "limits.md"
    limits.write_text(limits.read_text().replace("brief", "terse"))
    assert "amended" in json.dumps(call(runtime, here, "implement-setup", "--section", SECTION, "--flight", "off", ok=False))
    call(runtime, here, "implement-progress", "--section", SECTION, "--stage", "amended", "--reason", "Review: terse, not brief")
    entry = set_up(runtime, here, "--section", SECTION)
    assert entry["compatibility"]["stage"] == "baseline", entry["compatibility"]
    review = runtime.actions.whole_change_review(here / UNIT)
    assert [item["finding"] for item in review["amendments"]] == ["Review: brief, not short", "Review: terse, not brief"]
    capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline")
    limits.write_text(limits.read_text().replace("terse", "curt"))
    call(runtime, here, "implement-progress", "--section", SECTION, "--stage", "amended", "--reason", "Review: curt, not terse")
    assert call(runtime, here, "next-section")["compatibility"]["stage"] == "candidate"


def test_a_pair_whose_source_changed_already_takes_its_baseline_from_history(tmp_path):
    """The origin it recorded tells which commit holds that source, here two changes back."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=False)
    for value in (2, 3):
        (repo / "source.py").write_text(f"value = {value}\n")
        commit(repo, "change the source")
    here = checkout(repo, "clone")
    entry = set_up(runtime, here, "--section", SECTION)
    assert entry["compatibility"]["stage"] == "blocked" and "--stage baseline --before" in entry["next_action"]
    assert "--before" in entry["commands"]["verify_baseline"] and "with --before" in entry["compatibility"]["error"]
    assert "add --before" in capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline", ok=False)["error"]
    assert "original source" in capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline", "--before", "HEAD^", ok=False)["error"]
    capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline", "--before")
    capture(runtime, here, SECTION, PRESERVED, "--stage", "candidate")


def test_a_baseline_that_failed_here_is_captured_again_the_same_way(tmp_path):
    """As for want of a dependency: nothing then asks to put the old source back over begun work."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=False)
    (repo / "source.py").write_text("value = 2\n")
    commit(repo, "change the source")
    here = checkout(repo, "clone")
    set_up(runtime, here, "--section", SECTION)
    capture(runtime, here, SECTION, [sys.executable, "-c", "import source, missing"], "--stage", "baseline", "--before", ok=False)
    entry = call(runtime, here, "next-section")
    assert "--stage baseline --before" in entry["next_action"] and "--before" in entry["commands"]["verify_baseline"]


def test_a_pair_whose_source_never_changed_takes_its_baseline_as_it_is(tmp_path):
    """Its section changed another file, which the callers do not read."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=False)
    (repo / "notes.py").write_text("note = 1\n")
    commit(repo, "notes")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    (repo / "notes.py").write_text("note = 2\n")
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "candidate")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION, "--file", "notes.py")
    build(runtime, repo, SECOND)
    commit(repo, "build")
    here = checkout(repo, "clone")
    entry = to_prove(runtime, here, SECTION)
    assert "capture the baseline of its pair with --stage baseline, then capture its check with --before" in entry["next_action"]
    assert "--before" not in entry["commands"]["verify_baseline"]
    follow(runtime, [*entry["commands"]["verify_baseline"][:-len(PRESERVED) - 1], "--before", "--", *PRESERVED])
    follow(runtime, entry["commands"]["verify_baseline"])
    assert "with --before, which runs it" in call(runtime, here, "status")["next_action"]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows keeps no such modes")
@pytest.mark.parametrize("recorded", [True, False])
def test_an_origin_from_a_machine_with_other_modes_is_found(tmp_path, recorded):
    """Git keeps only whether a file runs, but a pair keeps the modes of the checkout that anchored it."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=recorded, mode=0o664)
    here = checkout(repo, "clone")
    (here / "source.py").chmod(0o644)
    entry = set_up(runtime, here, "--section", SECTION)
    assert entry["compatibility"]["stage"] == "blocked"
    capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline", "--before")
    capture(runtime, here, SECTION, PRESERVED, "--stage", "candidate")


def test_a_pair_is_read_by_the_folder_its_record_was_made_in(tmp_path):
    """The plan's folder moved, and a setup saw it, before the plan went on elsewhere."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=True)
    (repo / "docs").mkdir()
    git(repo, "mv", "project", "docs/project")
    moved = repo / "docs" / UNIT
    code, entry = run(runtime, "implement-setup", "--sections-dir", str(moved / "sections"), "--flight", "off")
    assert code == 0 and entry["carried_sections"] == {SECTION: str(repo / UNIT)}, entry
    commit(repo, "move the plan")
    for root in (repo, checkout(repo, "clone")):
        assert ledger(runtime, root / "docs/project")[1]["REQ-001"]["sections"][0]["state"] == "verified"
        code, status = run(runtime, "status", "--path", str(root / "docs" / UNIT))
        assert (status["next_section"], status["carried_sections"]) == (SECOND, {SECTION: str(repo / UNIT)})
        code, entry = run(runtime, "implement-setup", "--sections-dir", str(root / "docs" / UNIT / "sections"), "--section",
                          SECTION, "--flight", "off")
        assert code == 0, entry
        pair = json.loads((root / "docs" / RECORDS / f"verification/{SECTION}-compatibility.json").read_text())
        assert (pair["planning_dir"], pair["target_dir"]) == (str(root / "docs" / UNIT), str(root))


def test_a_declaration_changed_here_anchors_the_pair_here(tmp_path):
    """Review may change what a section begun elsewhere has to preserve before anything is set up here."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=False)
    here = checkout(repo, "worktree")
    section = here / UNIT / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace('["callers.py"]', '["callers.py", "more.py"]'))
    (here / "more.py").write_text("import source\n")
    assert call(runtime, here, "next-section")["compatibility"]["stage"] == "reanchor"
    call(runtime, here, "implement-reanchor", "--section", SECTION, "--reason", "Review: one more caller")
    pair = json.loads((here / RECORDS / "verification" / f"{SECTION}-compatibility.json").read_text())
    assert (pair["planning_dir"], pair["target_dir"], len(pair["reanchors"])) == (str(here / UNIT), str(here), 1)
    assert set_up(runtime, here, "--section", SECTION)["compatibility"]["stage"] == "baseline"


@pytest.mark.skipif(sys.platform == "win32", reason="needs links, which Windows gives only to some users")
def test_a_baseline_leaves_installed_packages_alone(tmp_path):
    """A link in a protected folder leads out of the copy: neither the control nor the modes tried reach through it."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND, section_1="\n" + declared_pair().replace('"source.py"', '"lib"'))
    (repo / "lib").mkdir()
    (repo / "lib/source.py").write_text("value = 1\n")
    (repo / "callers.py").write_text("import sys\nsys.path.insert(0, 'lib')\nimport source\nassert source.value\n")
    (repo / ".gitignore").write_text("node_modules/\n")
    commit(repo, "callers")
    set_up(runtime, repo)
    (repo / "lib/source.py").write_text("value = 2\n")
    commit(repo, "change the source")
    here = checkout(repo, "clone")
    tool = here / "lib/node_modules/tool/cli.js"
    tool.parent.mkdir(parents=True)
    tool.write_text("tool\n")
    (here / "lib/node_modules/.bin").mkdir()
    (here / "lib/node_modules/.bin/tool").symlink_to("../tool/cli.js")
    (here / "lib/link.js").symlink_to(tool)

    def seen() -> list:
        return [(path.name, path.stat().st_mode, path.stat().st_mtime_ns) for path in (tool, tool.parent, tool.parent.parent)]

    commit(here, "a link")
    before = seen()
    set_up(runtime, here, "--section", SECTION)
    capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline", "--before", "HEAD", ok=False)
    capture(runtime, here, SECTION, PRESERVED, "--stage", "baseline", "--before")
    assert seen() == before and tool.read_text() == "tool\n"


def test_a_pair_is_proven_with_its_checks_as_they_were(tmp_path):
    """A later section changed the callers, which no longer fit the source the pair protected."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=True)
    older = git(repo, "rev-parse", "HEAD")
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]), ok=False)
    write(repo, SECOND)
    (repo / "callers.py").write_text("import source\nassert source.value == 2\n")
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]))
    submit(runtime, repo, SECOND, "--file", "callers.py")
    commit(repo, "build the second")
    here = checkout(repo, "clone")
    entry = to_prove(runtime, here, SECTION)
    assert "callers.py changed since: if the baseline fails with that, save any edits of your own there" in entry["next_action"]
    baseline = entry["commands"]["verify_baseline"]
    follow(runtime, baseline, ok=False)
    git(here, "checkout", "-q", older, "--", "callers.py")
    follow(runtime, baseline)
    action = call(runtime, here, "status")["next_action"]
    assert "changed since" not in action and "record it, then restore callers.py, which is as it was then" in action
    for command in ("verify_before", "verify_candidate", "verify_section"):
        follow(runtime, call(runtime, here, "next-section")["commands"][command])
    submit(runtime, here, SECTION, "--file", "source.py")
    git(here, "checkout", "-q", "HEAD", "--", "callers.py")
    assert list(call(runtime, here, "status")["carried_sections"]) == [SECOND]


def test_a_check_file_that_was_never_committed_is_no_older_one(tmp_path):
    """The plan moved within its checkout, so its sections are proven again there, beside edits of the user's own."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=False)
    (repo / "callers.py").write_text("import source\nassert source.value == source.value\n")
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "baseline")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "candidate")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION)
    build(runtime, repo, SECOND)
    (repo / "project").rename(repo / "plans")
    code, entry = run(runtime, "implement-setup", "--sections-dir", str(repo / "plans" / AUTH / "sections"), "--target-dir", str(repo),
                      "--section", SECTION, "--flight", "off")
    assert code == 0 and "with --before" in entry["next_action"] and "restore" not in entry["next_action"], entry


def test_the_origin_of_a_pair_tells_which_commit_holds_it(tmp_path):
    """An earlier section changed the same source, and no commit holds this one's files just as they were recorded."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND, section_2="\n" + declared_pair())
    (repo / "callers.py").write_text("import source\nassert source.value\n")
    commit(repo, "callers")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    (repo / "source.py").write_text("value = 2\n")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION, "--file", "source.py")
    commit(repo, "build the first")
    set_up(runtime, repo, "--section", SECOND)
    (repo / "source.py").write_text("value = 3\n")
    capture(runtime, repo, SECOND, PRESERVED, "--stage", "baseline", "--before")  # As it is committed here.
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]), ok=False)
    write(repo, SECOND)
    capture(runtime, repo, SECOND, PRESERVED, "--stage", "candidate")
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]))
    submit(runtime, repo, SECOND, "--file", "source.py")
    (repo / SOURCES[SECOND]).write_text("# polished since\n")
    commit(repo, "build the second")
    here = checkout(repo, "clone")
    entry = set_up(runtime, here, "--section", SECOND)
    follow(runtime, entry["commands"]["verify_baseline"])
    pair = json.loads((here / RECORDS / f"verification/{SECOND}-compatibility.json").read_text())
    assert pair["baseline"]["before"]["commit"] == git(repo, "rev-parse", "HEAD^")


def test_damaged_evidence_of_another_checkout_is_captured_anew(tmp_path):
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=True)
    build(runtime, repo, SECOND)
    commit(repo, "build the second")
    here = checkout(repo, "clone")
    pair, saved = (here / RECORDS / name for name in (f"verification/{SECTION}-compatibility.json", "zagrosi_implement_state.json"))
    for damage in ({"declaration": {}}, {"baseline": {**json.loads(pair.read_text())["baseline"], "snapshot": {"version": 1}}, "section": None}):
        damaged = {key: value for key, value in {**json.loads(pair.read_text()), **damage}.items() if value is not None}
        pair.write_text(json.dumps(damaged))
        assert f"{SECTION} was recorded in" in call(runtime, here, "status")["next_action"]
    damaged = json.loads(saved.read_text())
    damaged["completed_sections"][SECTION]["input_snapshot"]["code"]["source.py"] = {"x": 1}
    saved.write_text(json.dumps(damaged))
    call(runtime, here, "status")
    assert "gives no failure" in capture(runtime, here, SECTION, PRESERVED, "--before", ok=False)["error"]
