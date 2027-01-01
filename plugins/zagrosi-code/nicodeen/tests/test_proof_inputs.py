"""Review-map inputs: git changes, coverage reports and mutation results parse into one shape."""

import hashlib
import json
import os
import subprocess
import time

import pytest

from forge_test_helpers import ROOT
from runtime_support import load_runtime


@pytest.fixture(scope="module")
def inputs():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py").proof_inputs


def git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid", *args],
                          cwd=repo, check=True, capture_output=True).stdout.decode()


def write(repo, path, text):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def coverage_reports(tmp_path, target):
    """One file, three formats: lines 1, 2 and 4 executed, line 3 missed."""
    coverage_py = tmp_path / "coverage.json"
    coverage_py.write_text(json.dumps({
        "meta": {"format": 3, "version": "7.18.0"},
        "files": {"src/app.py": {"executed_lines": [1, 2, 4], "missing_lines": [3], "excluded_lines": [],
                                 "contexts": {"1": [""], "2": ["tests/test_app.py::test_add|run"]}}},
    }))
    istanbul = tmp_path / "coverage-final.json"
    statements = {str(i): {"start": {"line": line, "column": 0}, "end": {"line": line, "column": 9}}
                  for i, line in enumerate([1, 2, 3, 4])}
    istanbul.write_text(json.dumps({"./src/app.py": {
        "path": "./src/app.py", "statementMap": statements, "s": {"0": 1, "1": 4, "2": 0, "3": 2},
        "fnMap": {}, "f": {}, "branchMap": {}, "b": {}}}))
    lcov = tmp_path / "lcov.info"
    lcov.write_text(f"TN:test_add\nSF:{target / 'src/app.py'}\nDA:1,1\nDA:2,3\nDA:3,0\nDA:4,1\nend_of_record\n"
                    "TN:\nSF:/elsewhere/vendor.py\nDA:1,1\nend_of_record\n")
    return coverage_py, istanbul, lcov


def test_coverage_formats_agree(inputs, tmp_path):
    target = tmp_path / "repo"
    target.mkdir()
    reports = coverage_reports(tmp_path, target)
    parsed = {}
    for report in reports:
        files, used = inputs.load_coverage([report], target)
        assert set(files) == {"src/app.py"} and used[0]["path"] == str(report), used
        parsed[used[0]["format"]] = files["src/app.py"]
    assert set(parsed) == {"coverage.py", "istanbul", "lcov"}
    for entry in parsed.values():
        assert (entry["executed"], entry["missing"]) == ({1, 2, 4}, {3})
    assert parsed["coverage.py"]["contexts"] == {2: {"tests/test_app.py::test_add"}}
    assert parsed["lcov"]["contexts"] == {1: {"test_add"}, 2: {"test_add"}, 4: {"test_add"}}
    merged, used = inputs.load_coverage(list(reports), target)
    assert [item["format"] for item in used] == ["coverage.py", "istanbul", "lcov"]
    assert merged["src/app.py"]["missing"] == {3}


def test_coverage_merge_keeps_a_line_missing_only_when_no_report_executes_it(inputs, tmp_path):
    target = tmp_path / "repo"
    target.mkdir()
    first, second = tmp_path / "a.info", tmp_path / "b.info"
    first.write_text("SF:src/app.py\nDA:1,0\nDA:2,0\nend_of_record\n")
    second.write_text("SF:src/app.py\nDA:2,5\nend_of_record\n")
    files, _ = inputs.load_coverage([first, second], target)
    assert (files["src/app.py"]["executed"], files["src/app.py"]["missing"]) == ({2}, {1})


@pytest.mark.parametrize("text", ['{"total": 3}', "not coverage", "[1, 2]"])
def test_unrecognized_reports_fail_when_named_and_are_skipped_when_discovered(inputs, tmp_path, text):
    report = tmp_path / "report.json"
    report.write_text(text)
    with pytest.raises(ValueError, match="Unrecognized coverage report"):
        inputs.load_coverage([report], tmp_path)
    assert inputs.load_coverage([report], tmp_path, strict=False) == ({}, [])


@pytest.mark.parametrize(("name", "text", "message"), [
    ("lcov.info", "SF:src/app.py\nDA:one,1\nend_of_record\n", r"Malformed lcov line 2 in .*lcov\.info"),
    ("lcov.info", "SF:src/app.py\nDA:1,inf\nend_of_record\n", r"Malformed lcov line 2 in .*lcov\.info"),
    ("coverage.json", json.dumps({"meta": {}, "files": {"src/app.py": {"executed_lines": ["2"]}}}),
     r"Malformed coverage report .*coverage\.json"),
    ("coverage.json", json.dumps({"meta": {}, "files": {"src/app.py": {"executed_lines": [1],
                                                                       "contexts": {"abc": ["t"]}}}}),
     r"Malformed coverage report .*coverage\.json"),
    ("coverage-final.json", json.dumps({"src/app.py": {"statementMap": {"0": {"start": {"line": "3"}}},
                                                       "s": {"0": 1}}}),
     r"Malformed coverage report .*coverage-final\.json"),
])
def test_malformed_coverage_names_the_report(inputs, tmp_path, name, text, message):
    report = tmp_path / name
    report.write_text(text)
    with pytest.raises(ValueError, match=message):
        inputs.load_coverage([report], tmp_path)


def test_oversized_coverage_reports_are_refused_unread(inputs, tmp_path, monkeypatch):
    report = tmp_path / "lcov.info"
    report.write_text("SF:src/app.py\nDA:1,1\nend_of_record\n")
    monkeypatch.setattr(inputs, "MAX_REPORT_BYTES", 10)
    with pytest.raises(ValueError, match=r"lcov\.info has \d+ bytes, over the 10 the map reads; leave out test contexts"):
        inputs.load_coverage([report], tmp_path, strict=False)


def test_missing_inputs_name_their_path(inputs, tmp_path):
    with pytest.raises(ValueError, match=r"Cannot read coverage report .*absent\.info"):
        inputs.load_coverage([tmp_path / "absent.info"], tmp_path)
    with pytest.raises(ValueError, match=r"Cannot read mutation results .*absent\.json"):
        inputs.load_mutations(tmp_path / "absent.json")


def mutation_results(**overrides):
    mutants = [
        {"id": "M1", "path": "src/app.py", "line": 2, "end_line": 2, "operator": "compare",
         "original": "    return a < b", "mutated": "    return a <= b", "status": "killed",
         "suite": "normal", "killed_by": ["tests/test_app.py::test_less"]},
        {"id": "M2", "path": "src/app.py", "line": 3, "original": "x = 1", "mutated": "x = 2",
         "status": "survived", "suite": None, "killed_by": []},
        {"id": "M3", "path": "src/app.py", "line": 4, "original": "y", "mutated": "z", "status": "timeout",
         "suite": "sealed", "killed_by": []},
        {"id": "M4", "path": "src/app.py", "line": 4, "original": "y", "mutated": None, "status": "no_coverage",
         "description": "comparison -> <="},
        {"id": "M5", "path": "src/app.py", "line": 5, "original": "q", "mutated": "r", "status": "error"},
        {"id": "M6", "path": "src/app.py", "line": 5, "original": "q", "mutated": "s", "status": "skipped"},
    ]
    return {"version": 1, "kind": "forge-mutation-results", "tool": "fixture", "paths": ["src/app.py", "src/empty.py"],
            "mutants": mutants, **overrides}


def test_mutation_results_validate(inputs, tmp_path):
    path = tmp_path / "mutation.json"
    path.write_text(json.dumps(mutation_results()))
    results = inputs.load_mutations(path)
    assert results["tool"] == "fixture" and results["paths"] == {"src/app.py", "src/empty.py"}
    assert results["snapshot_digest"] is None
    outcomes = {mutant["id"]: mutant["outcome"] for mutant in results["mutants"]}
    assert outcomes == {"M1": "detected", "M2": "undetected", "M3": "detected", "M4": "undetected",
                        "M5": "ignored", "M6": "ignored"}
    first = results["mutants"][0]
    assert (first["end_line"], first["suite"], first["killed_by"]) == (2, "normal", ["tests/test_app.py::test_less"])
    assert results["mutants"][1]["end_line"] == 3
    described = results["mutants"][3]
    assert (described["mutated"], described["description"]) == (None, "comparison -> <=")


@pytest.mark.parametrize(("change", "message"), [
    (lambda data: data["mutants"][1].update(line="3"), r"mutants\[1\]\.line"),
    (lambda data: data["mutants"][1].update(end_line=1), r"mutants\[1\]\.line"),
    (lambda data: data["mutants"][1].pop("original"), r"mutants\[1\]\.original"),
    (lambda data: data["mutants"][1].update(mutated=3), r"mutants\[1\]\.mutated must be a string or null"),
    (lambda data: data["mutants"][1].update(description=["x"]), r"mutants\[1\]\.description must be a string"),
    (lambda data: data["mutants"][1].update(status="lived"), r"mutants\[1\]\.status"),
    (lambda data: data["mutants"][1].update(killed_by="tests"), r"mutants\[1\]\.killed_by"),
    (lambda data: data["mutants"][1].update(path="../outside.py"), r"mutants\[1\]\.path"),
    (lambda data: data["mutants"][1].update(path="/abs/app.py"), r"mutants\[1\]\.path"),
    (lambda data: data["mutants"][1].update(id="M1"), r"mutants\[1\]\.id 'M1' repeats"),
    (lambda data: (data["mutants"][0].update(id="M2"), data["mutants"][1].pop("id")),  # fallback id M2 is taken
     r"mutants\[1\]\.id 'M2' repeats"),
    (lambda data: data["mutants"][1].update(edited=[3]), r"mutants\[1\]\.edited"),  # only on a hand-written row
    (lambda data: data["mutants"][1].update(origin="hand-written", edited=[4]), r"mutants\[1\]\.edited"),
    (lambda data: data["mutants"][1].update(origin="hand-written", edited=[]), r"mutants\[1\]\.edited"),
    (lambda data: data["mutants"][1].update(origin="hand-written", edited=[3, 3]), r"mutants\[1\]\.edited"),
    (lambda data: data["mutants"][1].update(origin="hand-written", edited=[True]), r"mutants\[1\]\.edited"),
    (lambda data: data["mutants"][1].update(origin="hand-written", edited="3"), r"mutants\[1\]\.edited"),
    (lambda data: data.update(kind="other"), "forge-mutation-results"),
    (lambda data: data.update(paths="src/app.py"), "paths"),
    (lambda data: data.update(mutants={}), "mutants"),
    (lambda data: data.update(snapshot="a" * 64), "snapshot must be an object"),
    (lambda data: data.update(snapshot={"source_digest": 42}), "snapshot.source_digest"),
    (lambda data: data.update(snapshot={"source_digest": "abc"}), "snapshot.source_digest"),
])
def test_malformed_mutation_results_name_the_field(inputs, tmp_path, change, message):
    data = mutation_results()
    change(data)
    path = tmp_path / "mutation.json"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=message):
        inputs.load_mutations(path)


def test_hand_written_rows_keep_their_edited_lines(inputs, tmp_path):
    data = mutation_results()
    data["mutants"][1].update(origin="hand-written", end_line=5, edited=[3, 5])
    path = tmp_path / "mutation.json"
    path.write_text(json.dumps(data))
    rows = inputs.load_mutations(path)["mutants"]
    assert (rows[1]["edited"], rows[0]["edited"]) == ([3, 5], None)


def test_mutation_snapshot_digest_is_kept(inputs, tmp_path):
    path = tmp_path / "mutation.json"
    path.write_text(json.dumps(mutation_results(snapshot={"source_digest": "a" * 64}), indent=1))
    results = inputs.load_mutations(path)
    assert results["snapshot_digest"] == "a" * 64
    assert results["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    path.write_text(json.dumps(mutation_results(snapshot={"source_digest": None})))
    assert inputs.load_mutations(path)["snapshot_digest"] is None


def test_reports_carry_the_digest_of_the_bytes_parsed(inputs, tmp_path):
    report = tmp_path / "lcov.info"
    report.write_text("SF:src/app.py\nDA:1,1\nend_of_record\n")
    _, used = inputs.load_coverage([report], tmp_path)
    assert used[0]["sha256"] == hashlib.sha256(report.read_bytes()).hexdigest()


def test_contexts_drop_only_the_pytest_phase(inputs, tmp_path):
    """A static context such as a platform label prefixes the test id; only |setup, |run and |teardown go."""
    report = tmp_path / "coverage.json"
    report.write_text(json.dumps({"meta": {}, "files": {"src/app.py": {
        "executed_lines": [1], "missing_lines": [], "excluded_lines": [2],
        "contexts": {"1": ["linux|tests.billing.test_refund", "linux|tests.billing.test_limit",
                           "tests/test_app.py::test_add|setup", "tests/test_app.py::test_add|run"]}}}}))
    files, _ = inputs.load_coverage([report], tmp_path)
    assert files["src/app.py"]["contexts"] == {1: {"linux|tests.billing.test_refund", "linux|tests.billing.test_limit",
                                                    "tests/test_app.py::test_add"}}
    assert files["src/app.py"]["missing"] == {2}  # an excluded line counts as missed unless a test ran it


def test_windows_report_keys_match_posix_paths(inputs, tmp_path):
    target = tmp_path / "repo"
    write(target, "src/app.py", "x = 1\n")
    report = tmp_path / "coverage.json"
    report.write_text(json.dumps({"meta": {}, "files": {"src\\app.py": {"executed_lines": [1]}}}))
    files, _ = inputs.load_coverage([report], target)
    assert set(files) == {"src/app.py"}


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "src/app.py", "".join(f"line {i}\n" for i in range(1, 11)))
    write(repo, "src/old_name.py", "".join(f"keep {i}\n" for i in range(1, 21)))
    write(repo, "src/gone.py", "a\nb\nc\n")
    (repo / "logo.png").write_bytes(b"\x89PNG\0\0data")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    return repo


def test_changed_files_from_git(inputs, repo):
    base = git(repo, "rev-parse", "HEAD").strip()
    write(repo, "src/app.py", "line 1\nCHANGED 2\nline 3\nNEW\nline 4\nline 5\nline 6\nline 7\nline 8\n")
    git(repo, "mv", "src/old_name.py", "src/new_name.py")
    write(repo, "src/new_name.py", "".join(f"keep {i}\n" if i != 7 else "edited 7\n" for i in range(1, 21)))
    (repo / "src/gone.py").unlink()
    (repo / "logo.png").write_bytes(b"\x89PNG\0\0other data")
    write(repo, "src/staged.py", "s1\ns2\n")
    git(repo, "add", "src/staged.py")
    write(repo, "src/ünïcode dir/new file.py", "u1\nu2\nu3\n")
    write(repo, "plan/sections/index.md", "planning\n")
    base_sha, files = inputs.changed_files(repo, "HEAD", exclude=["plan"])
    assert base_sha == base
    by_path = {item["path"]: item for item in files}
    assert set(by_path) == {"src/app.py", "src/new_name.py", "src/gone.py", "logo.png", "src/staged.py",
                            "src/ünïcode dir/new file.py"}
    assert by_path["src/app.py"]["kind"] == "modified"
    assert by_path["src/app.py"]["added"] == [2, 4]
    assert by_path["src/app.py"]["removed"] == 3
    renamed = by_path["src/new_name.py"]
    assert (renamed["kind"], renamed["old_path"], renamed["added"]) == ("renamed", "src/old_name.py", [7])
    assert by_path["src/gone.py"]["kind"] == "deleted" and by_path["src/gone.py"]["removed"] == 3
    assert by_path["logo.png"]["binary"] is True and by_path["logo.png"]["added"] == []
    assert (by_path["src/staged.py"]["kind"], by_path["src/staged.py"]["added"]) == ("added", [1, 2])
    untracked = by_path["src/ünïcode dir/new file.py"]
    assert (untracked["kind"], untracked["added"]) == ("untracked", [1, 2, 3])


def test_changed_files_ignores_hostile_git_config(inputs, repo, tmp_path, monkeypatch):
    """Fused hunks, forced context and blank context lines must not count unchanged lines."""
    write(repo, "src/app.py", "line 1\nline 2\n\nline 4\nline 5\n")
    write(repo, "src/ünï.py", "u1\nu2\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "unicode")
    for key, value in [("diff.noprefix", "true"), ("diff.mnemonicPrefix", "true"), ("color.diff", "always"),
                       ("diff.relative", "true"), ("diff.renames", "false"), ("core.quotePath", "true"),
                       ("diff.interHunkContext", "5"), ("diff.suppressBlankEmpty", "true")]:
        git(repo, "config", key, value)
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    monkeypatch.setenv("GIT_DIFF_OPTS", "--unified=3")
    write(repo, "src/app.py", "line 1\nCHANGED 2\n\nline 4\nCHANGED 5\n")
    write(repo, "src/ünï.py", "u1\nU2\n")
    _, files = inputs.changed_files(repo, "HEAD")
    assert [(item["path"], item["added"], item["removed"]) for item in files] == [
        ("src/app.py", [2, 5], 2), ("src/ünï.py", [2], 1)]


def test_stat_only_changes_keep_alignment(inputs, repo):
    """With index refresh off, Git lists a touched but unchanged file and prints no patch for it."""
    git(repo, "config", "diff.autoRefreshIndex", "false")
    later = time.time() + 5
    os.utime(repo / "src/gone.py", (later, later))
    write(repo, "src/app.py", "line 1\nCHANGED 2\n" + "".join(f"line {i}\n" for i in range(3, 11)))
    _, files = inputs.changed_files(repo, "HEAD")
    assert [(item["path"], item["added"]) for item in files] == [("src/app.py", [2])]


def test_submodule_log_config_keeps_alignment(inputs, repo):
    inner = repo / "inner"
    inner.mkdir()
    git(inner, "init", "-q")
    write(inner, "a.txt", "a\n")
    git(inner, "add", "-A")
    git(inner, "commit", "-qm", "inner")
    git(repo, "add", "inner")
    git(repo, "commit", "-qm", "gitlink")
    write(inner, "a.txt", "b\n")
    git(inner, "commit", "-qam", "moved")
    git(repo, "config", "diff.submodule", "log")
    write(repo, "src/app.py", "line 1\nCHANGED 2\n" + "".join(f"line {i}\n" for i in range(3, 11)))
    _, files = inputs.changed_files(repo, "HEAD")
    assert [(item["path"], item["added"]) for item in files] == [("inner", [1]), ("src/app.py", [2])]


def test_git_failures_keep_their_reason(inputs, tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(ValueError, match="(?i)not a git repository"):
        inputs.changed_files(plain, "HEAD")


def test_type_change_keeps_diff_alignment(inputs, repo):
    """Git prints a file replaced by a symlink as a deletion and a creation of one path."""
    (repo / "src/gone.py").unlink()
    try:
        (repo / "src/gone.py").symlink_to("app.py")
    except OSError:
        pytest.skip("Symlinks are unavailable")
    write(repo, "src/app.py", "line 1\nCHANGED 2\n" + "".join(f"line {i}\n" for i in range(3, 11)))
    _, files = inputs.changed_files(repo, "HEAD")
    assert [(item["path"], item["kind"], item["added"], item["removed"]) for item in files] == [
        ("src/app.py", "modified", [2], 1), ("src/gone.py", "typechange", [1], 3)]


def test_base_is_measured_from_its_merge_base(inputs, repo):
    base = git(repo, "rev-parse", "HEAD").strip()
    branch = git(repo, "branch", "--show-current").strip()
    git(repo, "checkout", "-qb", "upstream")
    write(repo, "src/gone.py", "upstream moved on\n")
    git(repo, "commit", "-qam", "upstream")
    git(repo, "checkout", "-q", "--orphan", "unrelated")
    git(repo, "commit", "-qm", "unrelated root")
    git(repo, "checkout", "-q", branch)
    write(repo, "src/app.py", "line 1\nCHANGED 2\n" + "".join(f"line {i}\n" for i in range(3, 11)))
    sha, files = inputs.changed_files(repo, "upstream")
    assert sha == base and [item["path"] for item in files] == ["src/app.py"]
    with pytest.raises(ValueError, match="No merge base"):
        inputs.changed_files(repo, "unrelated")


@pytest.mark.parametrize("base", ["no-such-ref", "--output=/tmp/x", ""])
def test_unknown_base_fails(inputs, repo, base):
    with pytest.raises(ValueError, match="base"):
        inputs.changed_files(repo, base)


def test_file_lines_reject_binary_and_strip_line_endings(inputs, tmp_path):
    write(tmp_path, "crlf.py", "")
    (tmp_path / "crlf.py").write_bytes(b"a = 1\r\nb = 2\r\n")
    assert inputs.file_lines(tmp_path, "crlf.py") == ["a = 1", "b = 2"]
    # Git numbers lines by newline only; form feeds, lone CRs and Unicode separators stay inside a line.
    (tmp_path / "odd.py").write_bytes("x = 1\n\x0c\ny = ' '\ra\n".encode())
    assert inputs.file_lines(tmp_path, "odd.py") == ["x = 1", "\x0c", "y = ' '\ra"]
    (tmp_path / "blob.bin").write_bytes(b"x\0y")
    assert inputs.file_lines(tmp_path, "blob.bin") is None
    assert inputs.file_lines(tmp_path, "missing.py") is None
    (tmp_path / "bom.py").write_bytes(b'\xef\xbb\xbf"""Doc."""\nx = 1\n')  # line numbers stay; the mark goes
    assert inputs.file_lines(tmp_path, "bom.py") == ['"""Doc."""', "x = 1"]
