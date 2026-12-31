"""A very large project costs little more for each file, and meets no limit where none is needed."""

from itertools import combinations
import json
import subprocess
import sys
import tracemalloc

import pytest

from forge_test_helpers import git_out, load_zagrosi_module
from test_compact_plan import make_plan


@pytest.fixture
def forge():
    return load_zagrosi_module()


def commit(root):
    git_out(root, "add", "-A")
    git_out(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "change")


def project(root, files):
    """A repository of small sources, twenty to a folder."""
    for number in range(files):
        path = root / f"lib/area_{number // 20}/part_{number}.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"import json\n\n\ndef part_%d(value):\n    return json.dumps(value).strip().split()[0]\n" % number)
    git_out(root, "init", "-q")
    commit(root)
    return root


def calls(work):
    """How many functions `work` calls, in Python and in C: a busy computer makes no more of them than an idle one."""
    count = 0

    def seen(_frame, event, _argument):
        nonlocal count
        count += event in ("call", "c_call")

    sys.setprofile(seen)
    try:
        work()
    finally:
        sys.setprofile(None)
    return count


@pytest.mark.parametrize("name, limit", [("snapshot", 1000), ("tree", 1000), ("callers", 500)])
def test_each_further_file_takes_few_calls(forge, tmp_path, name, limit):
    plan = make_plan(tmp_path / "plan")
    work = {"snapshot": lambda root: forge.mutable_inputs.verification_snapshot(plan, root),
            "tree": lambda root: forge.state_first.observe_tree(plan, root),
            "callers": lambda root: forge.impact.Index(forge.change_snapshot.read(root, only=forge.change_snapshot.is_source).sources(), [])}[name]
    first, few, many = (project(tmp_path / f"of-{files}", files) for files in (1, 20, 120))
    work(first)  # The first use imports modules too.
    assert (calls(lambda: work(many)) - calls(lambda: work(few))) / 100 < limit  # Two to four times what it takes, as systems differ.


def test_a_folder_is_looked_up_once_for_all_its_files(forge, tmp_path):
    """`uncovered_names` leaves out what `covered` does, one path at a time."""
    target = tmp_path / "project"
    names = ["a.py", "plan/index.md", "plan/sections/one.md", "plan/sections/.one.md.abcd1234", "plan-b/index.md", "lib/deep/er/c.py", "lib/ü b.py"]
    paths = [target, *(target / name for name in names)]
    entries = [tmp_path, target, tmp_path / "other", *(target / name for name in ("plan", "plan/sections", "plan/sections/one.md", "a.py", "lib/deep"))]
    for size in range(3):
        for by in map(set, combinations(entries, size)):
            left = [path.relative_to(target).as_posix() for path in paths if not forge.mutable_inputs.covered(path, by)]
            assert forge.mutable_inputs.uncovered_names(target, paths, by) == left, by


def test_git_has_two_minutes_to_list_the_files(forge, tmp_path, monkeypatch):
    """A listing that took over ten seconds, as on a cold disk, was given up, and no check could be recorded there."""
    root, limits, run = project(tmp_path / "project", 1), [], subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda *args, **options: limits.append(options["timeout"]) or run(*args, **options))
    assert len(forge.mutable_inputs.source_paths(root)) == len(forge.evidence.evidence_files(root)) == 1
    assert len(limits) >= 2 and min(limits) == 120


@pytest.fixture
def mixed(tmp_path):
    """A repository with code and data of which some changed, in two commits and then on disk."""
    root = project(tmp_path / "project", 3)
    data = {name: root / "data" / name for name in ("same.bin", "edited.bin", "grown.bin", "gone.bin", "tool.bin", "later.bin")}
    (root / "data").mkdir()
    for number, path in enumerate(data.values()):
        path.write_bytes(bytes([number]) * 300)
    commit(root)
    data["edited.bin"].write_bytes(b"\xff" * 300)
    data["grown.bin"].write_bytes(b"\xff" * 400)
    data["gone.bin"].unlink()
    (root / "data/new.bin").write_bytes(b"\xff" * 300)
    (root / "lib/area_0/part_1.py").write_bytes(b"import lib\n")
    commit(root)
    git_out(root, "update-index", "--chmod=+x", "data/tool.bin")
    git_out(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "mode")
    data["later.bin"].write_bytes(b"\xff" * 300)
    return root


@pytest.mark.parametrize("head", [None, "HEAD"])
def test_a_comparison_keeps_code_and_what_changed(forge, mixed, head):
    snapshots = forge.change_snapshot
    read = snapshots.read(mixed, "HEAD~2"), snapshots.read(mixed, head)
    programs = snapshots.as_told(mixed, *read).executable  # Windows keeps no execute bit on disk.
    changed = {name for name in read[0].files.keys() | read[1].files.keys() if read[0].files.get(name) != read[1].files.get(name)
               or (name in read[0].executable) != (name in programs)}
    assert changed > {"data/edited.bin", "data/grown.bin", "data/gone.bin", "data/new.bin", "lib/area_0/part_1.py"}
    for whole in (False, True):
        for kept, side in zip(snapshots.compare(mixed, "HEAD~2", head, whole=whole), read):
            assert (kept.revision, kept.executable, kept.gaps) == (side.revision, side.executable, side.gaps)
            assert list(kept.files.items()) == [(name, data) for name, data in side.files.items() if whole or name in changed or name.endswith(".py")]
            assert kept.names.keys() == side.files.keys()


def test_a_reviewed_state_has_one_digest_whatever_it_is_compared_with(forge, mixed):
    def digest(base, head, **options):
        return forge.change_snapshot.compare(mixed, base, head, **options)[1].digest()

    seen = [digest("HEAD~2", None), digest("HEAD~1", None), digest("HEAD", None), digest("HEAD", None, whole=True)]
    assert len(set(seen)) == 1 and digest("HEAD~2", "HEAD") != seen[0]
    (mixed / "data/same.bin").write_bytes(b"\xfe" * 300)
    assert digest("HEAD", None) != seen[0]


def test_a_file_counts_as_it_is_when_it_is_read(forge, mixed, monkeypatch):
    """Listing a large project takes seconds, in which a log grows and a build writes its files anew."""
    snapshots, listed = forge.change_snapshot, forge.change_snapshot._listed

    def then_changed(root, revision, **options):
        answer = listed(root, revision, **options)
        if revision is None:
            (mixed / "data/new.bin").write_bytes(b"\xff" * 9000)
            (mixed / "data/same.bin").write_bytes(b"\xff" * 9000)
            (mixed / "data/edited.bin").write_bytes(b"\xff" * 3)
            (mixed / "data/later.bin").unlink(missing_ok=True)
        return answer

    monkeypatch.setattr(snapshots, "_listed", then_changed)
    for after in (snapshots.compare(mixed, "HEAD", None)[1], snapshots.read(mixed)):
        assert [len(after.files[f"data/{name}.bin"]) for name in ("new", "same", "edited")] == [9000, 9000, 3]
        assert "data/later.bin" not in after.files


@pytest.mark.parametrize("head", [None, "HEAD"])
def test_an_unchanged_file_larger_than_memory_is_not_held(forge, tmp_path, head):
    root = project(tmp_path / "project", 2)
    (root / "model.bin").write_bytes(bytes(1 << 24))
    commit(root)
    (root / "lib/area_0/part_1.py").write_bytes(b"import lib\n")
    commit(root)
    tracemalloc.start()
    try:
        after = forge.change_snapshot.compare(root, "HEAD~1", head)[1]
        assert tracemalloc.get_traced_memory()[1] < 1 << 23
    finally:
        tracemalloc.stop()
    assert "model.bin" in after.names and "model.bin" not in after.files


def test_data_that_stayed_the_same_counts_towards_no_limit(forge, mixed, monkeypatch, capsys):
    monkeypatch.setattr(forge.change_snapshot, "MAX_BYTES", 1200)
    review = ["review-diff", "--target-dir", str(mixed)]
    assert forge.entrypoint.main(review) == 0
    assert "data/later.bin" in [file["path"] for file in json.loads(capsys.readouterr().out)["files"]]
    assert forge.entrypoint.main([*review, "--", sys.executable, "-c", "pass"]) == 1  # It runs in a copy of the whole project.
    assert "Snapshot exceeds" in json.loads(capsys.readouterr().out)["error"]
