"""User-test evidence recorded as runtime exhibits: bound to requirements, a commit and a digest, verifying nothing."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from attestation_support import (PLAN, STATEMENT, commit, finish, forge as load_forge, git, new_repository,
                                 record_section, run)
from forge_test_helpers import ROOT
from test_project_commands import BOUND_BY_PERMISSIONS, CHANGES, hide_change, link_to_itself, unreadable
from test_state_first import PLAN as STATE_FIRST, write_workspace

PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(24))
TOKEN = "Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123456789"
GOOD = {"id": "E1", "name": "home.png", "kind": "screenshot", "bytes": 32, "sha256": "a" * 64,
        "requirements": ["REQ-001"], "commit": "b" * 40, "dirty": False, "source_digest": None, "scanned": False,
        "evidence_dir": "~/evidence", "recorded_at": "2026-12-03T00:00:00Z"}


@pytest.fixture(scope="module")
def forge():
    return load_forge()


@pytest.fixture
def repo(tmp_path):
    return new_repository(tmp_path / "repo")


@pytest.fixture
def evidence(tmp_path):
    folder = tmp_path / "evidence"
    folder.mkdir()
    (folder / "home.png").write_bytes(PNG)
    return folder


def exhibit(forge, repo: Path, evidence: Path, name: str, *requirements: str, commit_rev: str | None = None,
            planning: Path | None = None, target: Path | None = None):
    return run(forge, "usertest-exhibit", "--planning-dir", str(planning or repo / PLAN),
               "--target-dir", str(target or repo), "--evidence-dir", str(evidence), "--file", name,
               *(part for req in requirements for part in ("--req", req)),
               *(("--commit", commit_rev) if commit_rev else ()))


def saved(repo: Path) -> list[dict]:
    path = repo / PLAN / "implementation/code_review/exhibits.json"
    return json.loads(path.read_text(encoding="utf-8"))["exhibits"]


def test_record_binds_a_screenshot_to_requirements_and_the_tested_sources(forge, repo, evidence, monkeypatch):
    monkeypatch.setenv("HOME", str(evidence.parent))
    monkeypatch.setenv("USERPROFILE", str(evidence.parent))
    record_section(forge, repo)
    finish(forge, repo)
    commit(repo, "implementation")
    planning = repo / PLAN
    before = forge.attestation_records.collect(planning, repo)
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 0, result
    receipt = json.loads((planning / "implementation/verification/integration.json").read_text(encoding="utf-8"))
    (entry,) = saved(repo)
    assert {key: value for key, value in entry.items() if key != "recorded_at"} == {
        "id": "E1", "name": "home.png", "kind": "screenshot", "bytes": len(PNG),
        "sha256": hashlib.sha256(PNG).hexdigest(), "requirements": ["REQ-001"],
        "commit": git(repo, "rev-parse", "HEAD"),
        "dirty": False, "source_digest": receipt["snapshot"]["source_digest"], "scanned": False,
        "evidence_dir": "~/evidence"}
    assert "verify nothing" in result["note"]
    assert "Exhibit E1: home.png (screenshot) for REQ-001" in forge.readable.format_pretty(result)
    # Recording reads no receipt and writes none: integration stays current and attestation evidence is unchanged.
    assert forge.verification.integration_report(planning, repo)["success"] is True
    assert forge.attestation_records.collect(planning, repo) == before


def test_commits_dirty_trees_and_replacement(forge, repo, evidence):
    commit(repo, "second")
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001", commit_rev="HEAD~1")
    assert code == 0, result
    assert result["exhibit"]["commit"] == git(repo, "rev-parse", "HEAD~1")
    assert result["exhibit"]["dirty"] is None and result["exhibit"]["source_digest"] is None
    (repo / "source.py").write_text("value = 2\n", encoding="utf-8")
    (evidence / "home.png").write_bytes(PNG + b"later")
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 0 and result["exhibit"]["id"] == "E1" and result["exhibit"]["dirty"] is True, result
    assert result["exhibit"]["sha256"] == hashlib.sha256(PNG + b"later").hexdigest()
    (evidence / "run.log").write_text("Opened the home page.\nSaw the label.\n", encoding="utf-8")
    code, result = exhibit(forge, repo, evidence, "run.log", "REQ-001")
    assert code == 0 and result["exhibit"]["id"] == "E2" and result["exhibit"]["scanned"] is True, result
    assert [item["id"] for item in saved(repo)] == ["E1", "E2"] and len(saved(repo)) == 2
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001", commit_rev="no-such-commit")
    assert code == 1 and result["error_code"] == "unknown-commit", result


@pytest.mark.parametrize("layout", ["folder", "root"])
def test_a_clean_head_stays_clean_whatever_the_plan_and_its_records_add(forge, repo, evidence, layout):
    planning = repo / PLAN
    if layout == "root":  # the plan's own files sit at the repository root
        shutil.copytree(planning, repo, dirs_exist_ok=True)
        shutil.rmtree(repo / "planning")
        planning = repo
        commit(repo, "plan at the root")
    for name in (".nicodeen/lessons.md", STATEMENT):  # Finish adds lessons and the statement after testing
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("{}\n", encoding="utf-8")
    for _ in range(2):  # the second record also sees the first one's exhibits.json and its lock
        code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001", planning=planning)
        assert code == 0 and result["exhibit"]["dirty"] is False, result
    (repo / "source.py").write_text("value = 3\n", encoding="utf-8")
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001", planning=planning)
    assert code == 0 and result["exhibit"]["dirty"] is True, result


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("change", CHANGES)
def test_an_exhibit_never_calls_a_tree_git_cannot_open_clean(forge, repo, evidence, change):
    """A state-first plan keeps no digest of its sources to compare, so Git's status alone tells what was tested."""
    planning = write_workspace(repo) / ".planning"
    (planning / "plan.md").write_text(STATE_FIRST, encoding="utf-8")
    code, result = run(forge, "plan-setup", "--file", str(planning / "spec.md"), "--target-dir", str(repo),
                       "--state-first")
    assert code == 0, result
    commit(repo, "plan")
    closed = hide_change(repo, change)
    with unreadable(closed):
        code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001", planning=planning)
    assert code == 1 and f"Permission denied: '{closed.resolve()}'" in result["error"], result
    assert not (planning / "implementation/code_review/exhibits.json").exists()


def test_an_exhibit_says_when_git_cannot_tell_what_was_tested(forge, repo, evidence):
    planning = write_workspace(repo) / ".planning"
    (planning / "plan.md").write_text(STATE_FIRST, encoding="utf-8")
    assert run(forge, "plan-setup", "--file", str(planning / "spec.md"), "--target-dir", str(repo), "--state-first")[0] == 0
    commit(repo, "plan")
    (repo / ".git/index").write_bytes(b"cut short")
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001", planning=planning)
    assert code == 1 and result["error_code"] == "unknown-commit", result


def test_inherited_git_settings_never_choose_the_commit(forge, repo, evidence, tmp_path, monkeypatch):
    other = new_repository(tmp_path / "other")
    commit(other, "elsewhere")
    head = git(repo, "rev-parse", "HEAD")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001")
    monkeypatch.delenv("GIT_DIR")
    assert code == 0 and result["exhibit"]["commit"] == head, result


def test_a_source_binding_failure_is_reported_not_dropped(forge, repo, evidence, monkeypatch):
    def stale(*_):
        raise ValueError("The prepared contract is stale.")

    monkeypatch.setattr(forge.mutable_inputs, "verification_snapshot", stale)
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 1 and "stale" in result["error"], result


def test_a_filesystem_root_home_keeps_the_folder_in_full(forge, repo, evidence, monkeypatch):
    for variable in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, os.path.abspath(os.sep))
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 0 and result["exhibit"]["evidence_dir"] == str(evidence.resolve()), result


@pytest.mark.skipif(os.name == "nt", reason="Windows reads a backslash in a file name as a folder")
def test_a_name_readers_refuse_is_never_saved(forge, repo, evidence):
    """A backslash is part of a file name on POSIX but a folder on Windows, so readers refuse such a name: recording
    refuses it before saving, and the record stays readable."""
    (evidence / "screen\\shot.png").write_bytes(PNG)
    assert exhibit(forge, repo, evidence, "home.png", "REQ-001")[0] == 0
    code, result = exhibit(forge, repo, evidence, "screen\\shot.png", "REQ-001")
    assert code == 1 and result["error_code"] == "invalid-name" and "Rename the file" in result["error"], result
    assert [item["name"] for item in forge.exhibits.load(repo / PLAN)] == ["home.png"]


def test_a_file_of_the_same_name_in_the_working_directory_is_never_read(forge, repo, evidence, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    link_to_itself(tmp_path / "home.png")
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 0, result


def test_a_mistyped_plan_folder_is_refused_before_anything_is_written(forge, repo, evidence):
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001", planning=repo / "planning/feautre")
    assert code == 1 and result["error_code"] == "missing-plan", result
    assert str(Path("planning/feautre")) in result["error"], result  # in the system's own separators
    assert not (repo / "planning/feautre").exists()


def test_evidence_in_the_repository_outside_the_target_is_refused(forge, repo):
    (repo / "app").mkdir()
    folder = repo / "evidence"
    folder.mkdir()
    (folder / "home.png").write_bytes(PNG)
    code, result = exhibit(forge, repo, folder, "home.png", "REQ-001", target=repo / "app")
    assert code == 1 and result["error_code"] == "evidence-inside-target", result


@pytest.mark.parametrize("change", [
    {"name": "../../.ssh/id_ed25519"}, {"name": "/etc/passwd"}, {"name": ""}, {"name": "shots\\home.png"},
    {"name": "C:/x.png"},
    {"requirements": ["![x](https://example.test/p.png)"]},
    {"commit": None}, {"commit": "HEAD"}, {"requirements": [1]}, {"requirements": []},
    {"requirements": ["REQ-002", "REQ-001"]}, {"sha256": "zz"}, {"bytes": -1}, {"dirty": "no"}, {"dirty": 1},
    {"scanned": 1}, {"kind": "transcript"}, {"evidence_dir": "relative/evidence"}, {"source_digest": 5},
    {"recorded_at": None},
])
def test_malformed_exhibit_records_are_refused(forge, repo, change):
    path = repo / PLAN / "implementation/code_review/exhibits.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "kind": forge.exhibits.KIND, "exhibits": [{**GOOD, **change}]}),
                    encoding="utf-8")
    with pytest.raises(ValueError):
        forge.exhibits.load(repo / PLAN)


def test_a_record_written_on_another_system_reads(forge, repo):
    path = repo / PLAN / "implementation/code_review/exhibits.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    folders = [{**GOOD, "id": "E2", "evidence_dir": "D:\\evidence"}, {**GOOD, "id": "E3", "evidence_dir": "/Volumes/x"},
               {**GOOD, "id": "E4", "name": "a:b.png"}]  # a POSIX name with no root on Windows either
    path.write_text(json.dumps({"version": 1, "kind": forge.exhibits.KIND, "exhibits": [GOOD, *folders]}),
                    encoding="utf-8")
    assert forge.exhibits.load(repo / PLAN) == [GOOD, *folders]


def test_files_are_read_byte_for_byte_and_never_through_a_link(forge, tmp_path):
    data = b"a\r\n\x1ab" + PNG  # Windows text mode would turn CRLF into LF and stop at Ctrl-Z
    (tmp_path / "shot.png").write_bytes(data)
    assert forge.exhibits.read_file(tmp_path / "shot.png") == data
    assert forge.exhibits.read_file(tmp_path / "gone.png") is None and forge.exhibits.read_file(tmp_path) is None
    try:
        (tmp_path / "link.png").symlink_to(tmp_path / "shot.png")
    except OSError as exc:  # Windows without the right to create links
        pytest.skip(f"Host cannot create this link: {exc}")
    assert forge.exhibits.read_file(tmp_path / "link.png") is None


def test_a_file_swapped_before_it_is_opened_is_never_read(forge, tmp_path, monkeypatch):
    path, other = tmp_path / "shot.png", tmp_path / "other.png"
    path.write_bytes(PNG)
    other.write_bytes(b"other" + PNG)
    real_open = os.open

    def swapped(*args, **kwargs):  # the path names another regular file by the time it is opened
        os.replace(other, path)
        return real_open(*args, **kwargs)

    monkeypatch.setattr(forge.exhibits.os, "open", swapped)
    assert forge.exhibits.read_file(path) is None
    assert path.read_bytes() == b"other" + PNG and not other.exists()


def test_duplicate_exhibits_are_refused(forge, repo):
    path = repo / PLAN / "implementation/code_review/exhibits.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    for second in ({**GOOD, "name": "other.png"}, {**GOOD, "id": "E2"}):
        path.write_text(json.dumps({"version": 1, "kind": forge.exhibits.KIND, "exhibits": [GOOD, second]}),
                        encoding="utf-8")
        with pytest.raises(ValueError):
            forge.exhibits.load(repo / PLAN)
    path.write_text(json.dumps({"version": 1, "kind": forge.exhibits.KIND, "exhibits": [GOOD]}), encoding="utf-8")
    assert forge.exhibits.load(repo / PLAN) == [GOOD]


def test_the_size_limit_admits_its_own_size(forge, repo, evidence, monkeypatch):
    monkeypatch.setattr(forge.exhibits, "MAX_BYTES", len(PNG))
    assert exhibit(forge, repo, evidence, "home.png", "REQ-001")[0] == 0
    monkeypatch.setattr(forge.exhibits, "MAX_BYTES", len(PNG) - 1)
    code, result = exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 1 and result["error_code"] == "exhibit-too-large", result


def test_secret_refusals_stay_short_name_the_marker_and_find_key_blocks(forge, repo, evidence):
    (evidence / "run.log").write_text(f"{TOKEN}\n" * 3000, encoding="utf-8")
    code, result = exhibit(forge, repo, evidence, "run.log", "REQ-001")
    assert code == 1 and result["error_code"] == "exhibit-secret", result
    assert "and 2995 more" in result["error"] and "[REDACTED]" in result["error"] and len(result["error"]) < 300, result
    key = "-----BEGIN PRIVATE KEY-----\n" + "A" * 64 + "\n" + "B" * 64 + "\n-----END PRIVATE KEY-----\n"
    (evidence / "run.log").write_text(f"Opened the page.\nSaw the key:\n{key}", encoding="utf-8")
    code, result = exhibit(forge, repo, evidence, "run.log", "REQ-001")
    assert code == 1 and "on line 3;" in result["error"] and "AAAAAAAA" not in json.dumps(result), result
    (evidence / "run.log").write_text("GET /api\nAuthorization: Bearer [REDACTED]\n", encoding="utf-8")
    assert exhibit(forge, repo, evidence, "run.log", "REQ-001")[0] == 0


def test_parallel_records_get_distinct_ids(repo, evidence):
    for index in range(4):
        (evidence / f"shot{index}.png").write_bytes(PNG + bytes([index]))
    processes = [subprocess.Popen(
        [sys.executable, str(ROOT / "scripts/zagrosi_skills.py"), "usertest-exhibit",
         "--planning-dir", str(repo / PLAN),
         "--target-dir", str(repo), "--evidence-dir", str(evidence), "--file", f"shot{index}.png", "--req", "REQ-001"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for index in range(4)]
    for process in processes:
        stdout, stderr = process.communicate(timeout=300)
        assert process.returncode == 0, stdout + stderr
    assert sorted(item["id"] for item in saved(repo)) == ["E1", "E2", "E3", "E4"]


@pytest.mark.parametrize("case, error", [
    ("inside", "evidence-inside-target"), ("link", "not-a-file"), ("folder", "not-a-file"), ("escape", "not-a-file"),
    ("alias", "not-a-file"), ("loop", "not-a-file"), ("pipe", "not-a-file"), ("har", "unsupported-exhibit"),
    ("large", "exhibit-too-large"), ("requirement", "unknown-requirement"), ("secret", "exhibit-secret"),
    ("binary", "not-utf8"),
])
def test_refusals_record_nothing(forge, repo, evidence, monkeypatch, case, error):
    folder, name, requirement = evidence, "home.png", "REQ-001"
    if case == "inside":
        folder = repo / "evidence"
        folder.mkdir()
        (folder / name).write_bytes(PNG)
    elif case == "link":
        name = "link.png"
        try:
            (evidence / name).symlink_to(evidence / "home.png")
        except OSError as exc:  # Windows without the right to create links
            pytest.skip(f"Host cannot create this link: {exc}")
    elif case == "folder":
        name = "shots.png"
        (evidence / name).mkdir()
    elif case == "escape":
        name = "../outside.png"
        (evidence.parent / "outside.png").write_bytes(PNG)
    elif case == "alias":  # a hard link changes whenever the file it shares changes
        name = "alias.png"
        os.link(evidence / "home.png", evidence / name)
    elif case == "loop":
        name = "loop.png"
        link_to_itself(evidence / name)
    elif case == "pipe":
        if not hasattr(os, "mkfifo"):
            pytest.skip("No named pipes here.")
        name = "pipe.log"
        os.mkfifo(evidence / name)
    elif case == "har":
        name = "session.har"
        (evidence / name).write_text("{}", encoding="utf-8")
    elif case == "large":
        monkeypatch.setattr(forge.exhibits, "MAX_BYTES", 16)
    elif case == "requirement":
        requirement = "REQ-999"
    elif case == "secret":
        name = "run.log"
        (evidence / name).write_text(f"GET /api\n{TOKEN}\n", encoding="utf-8")
    elif case == "binary":
        name = "run.log"
        (evidence / name).write_bytes(b"\xff\xfe broken")
    code, result = exhibit(forge, repo, folder, name, requirement)
    assert code == 1 and result["error_code"] == error, result
    assert not (repo / PLAN / "implementation/code_review/exhibits.json").exists()
    if case == "secret":
        assert "line 2" in result["error"] and "abcdefghijklmnop" not in json.dumps(result)


def test_usertest_skill_records_exhibits_that_verify_nothing():
    path = ROOT / "skills/user-testing/SKILL.md"
    text = " ".join(path.read_text(encoding="utf-8").split())
    assert "Never record it as delivery `acceptance` or as verification evidence" in text
    assert "usertest-exhibit" in text and "verify nothing" in text
    assert "`--req`" in text and "`--commit`" in text  # a test that ran before a fix names its own commit
    assert len(path.read_bytes()) < 8000
