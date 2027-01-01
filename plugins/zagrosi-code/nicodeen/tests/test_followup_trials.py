"""The surprise only opens after freezing both implementations and preserving the old checks."""
import importlib
import json
import sys
import tempfile
import time
from types import SimpleNamespace

import pytest

from forge_test_helpers import ROOT, git_out
from test_workflow_brief import shop as shop, write

ORIGINAL = json.dumps([sys.executable, "-c", "from src.orders import load_order; assert load_order()==1"])
FOLLOWUP = json.dumps([sys.executable, "-c", "from src.orders import load_order; assert load_order(3)==3"])


@pytest.fixture
def tool(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    return importlib.import_module("followup_trials")


@pytest.fixture
def pair(shop, tool, capsys):
    """Two worktrees with the same behaviour, and how to run one stage of the trial on them."""
    peer = shop.parent / f"{shop.name}-peer"
    git_out(shop, "worktree", "add", "-q", "--detach", str(peer))
    folder = shop.parent / f"{shop.name}-trial"

    def run(root, stage, *argv, status=0):
        assert tool.main([stage, "--target-dir", str(root), "--trial-dir", str(folder), *argv]) == status
        return json.loads(capsys.readouterr().out)
    return shop, peer, folder, run


def reveal(run, root, name, check=FOLLOWUP):
    run(root, "reveal", "--candidate", name, "--agent", f"editor-{name}", "--task", "Accept an optional order number", "--command", check)


def test_two_frozen_versions_get_the_same_task_and_a_blind_vote(pair, tool, monkeypatch):
    shop, peer, folder, run = pair
    write(peer, {"src/orders.py": "def load_order():\n    return 1\n"})
    run(shop, "freeze", "--candidate", "sun", "--command", ORIGINAL)
    assert "two" in run(shop, "reveal", "--candidate", "sun", status=1)["error"]
    assert "ID of its own" in run(peer, "freeze", "--candidate", "Sun", "--command", ORIGINAL, status=1)["error"]  # Some disks take both for one.
    assert "other than blind" in run(peer, "freeze", "--candidate", "Blind", "--command", ORIGINAL, status=1)["error"]
    run(peer, "freeze", "--candidate", "moon", "--command", ORIGINAL)
    for root, name in ((shop, "sun"), (peer, "moon")):
        reveal(run, root, name)
    write(shop, {"src/orders.py": "def load_order(n=1): return n\n"})
    write(peer, {"src/orders.py": "def load_order(n=2): return n\n"})
    good, bad = run(shop, "measure", "--candidate", "sun"), run(peer, "measure", "--candidate", "moon", status=1)
    assert (good["regressions"], good["followup_passed"], good["files"], good["edited_lines"]) == (0, True, 1, 2)
    assert (bad["regressions"], bad["followup_passed"]) == (1, True)  # It broke what worked before.

    monkeypatch.setattr(tool, "SystemRandom", lambda: SimpleNamespace(sample=lambda names, count: sorted(names)))
    comparison = run(shop, "compare")
    assert comparison["arms"]["A"]["regressions"] == 1 and comparison["arms"]["B"]["regressions"] == 0
    assert "sun" not in str(comparison) and "moon" not in str(comparison) and "n=2" in (folder / "blind/A.diff").read_text()
    kept = (folder / "blind/A.diff").read_bytes()
    (folder / "blind/A.diff").write_bytes(kept + b"+ better\n")
    assert "Patch changed" in run(shop, "judge", "--preference", "A", status=1)["error"]
    (folder / "blind/A.diff").write_bytes(kept)
    verdict = run(shop, "judge", "--preference", "A")
    assert verdict["mapping"] == {"A": "moon", "B": "sun"} and verdict["preferred"] == "moon"
    assert "already" in run(shop, "judge", "--preference", "B", status=1)["error"]


def test_the_folder_stays_outside_the_checkout_and_holds_a_trial(pair, tool, capsys):
    shop, _, folder, run = pair
    assert tool.main(["compare", "--target-dir", str(shop), "--trial-dir", str(shop / "inside")]) == 1
    assert "external trial" in capsys.readouterr().out and not (shop / "inside").exists()
    with tempfile.TemporaryDirectory() as system:  # On macOS, a link leads there.
        assert tool.main(["compare", "--target-dir", str(shop), "--trial-dir", system]) == 1
        assert "Freeze two candidates" in capsys.readouterr().out
    folder.mkdir()
    for held in ("[]", '{"rows": []}', '{"rows": {"sun": {}}}'):
        (folder / "trial.json").write_text(held)
        assert "no record of a trial" in run(shop, "compare", status=1)["error"]


def test_unchanged_candidate_and_replaced_trial_scripts_are_refused(pair):
    shop, peer, folder, run = pair
    baseline, followup = shop.parent / f"{shop.name}-original.py", shop.parent / f"{shop.name}-surprise.py"
    baseline.write_text("assert True")
    followup.write_text("from pathlib import Path\nassert Path('added').exists()")
    write(shop, {"legacy.txt": ""})
    (shop / "legacy.txt").write_bytes(b"caf\xe9\n")  # Nobody changes it, so nobody has to read it.
    for root, name in ((shop, "sun"), (peer, "moon")):
        run(root, "freeze", "--candidate", name, "--command", json.dumps([sys.executable, str(baseline)]))
    reveal(run, shop, "sun", json.dumps([sys.executable, str(followup)]))
    assert "edit" in run(shop, "measure", "--candidate", "sun", status=1)["error"]
    write(shop, {"added": "new marker"})
    for script in (baseline, followup):
        old = script.read_text()
        script.write_text("print('different check')")
        assert "changed" in run(shop, "measure", "--candidate", "sun", status=1)["error"]
        script.write_text(old)
    assert run(shop, "measure", "--candidate", "sun")["success"]


def test_a_check_that_an_editor_could_change_is_refused_and_one_that_fails_says_why(pair):
    shop, _, _, run = pair
    for check in (["npm", "test"], [sys.executable, "tests/test_order.py"]):
        assert "absolute path" in run(shop, "freeze", "--candidate", "sun", "--command", json.dumps(check), status=1)["error"]
    broken = json.dumps([sys.executable, "-c", "import src.ordrs"])
    assert "No module named 'src.ordrs'" in run(shop, "freeze", "--candidate", "sun", "--command", broken, status=1)["error"]


def test_waiting_for_the_other_candidate_is_not_the_editors_time(pair, tool, monkeypatch):
    shop, peer, folder, run = pair
    for root, name in ((shop, "sun"), (peer, "moon")):
        run(root, "freeze", "--candidate", name, "--command", ORIGINAL)
    reveal(run, shop, "sun")
    write(shop, {"src/orders.py": "def load_order(n=1): return n\n"})
    began, lock = time.time(), tool.storage.file_lock

    def busy(path):
        monkeypatch.setattr(tool.time, "time", lambda: began + 3600)
        return lock(path)
    monkeypatch.setattr(tool.storage, "file_lock", busy)
    assert run(shop, "measure", "--candidate", "sun")["seconds"] < 1800


def test_a_blind_patch_shows_every_change_or_none(tool):
    snapshot = tool.change_snapshot.Snapshot
    before = snapshot("old", {"marker": b"ready\n", "tests/test_marker.py": b"assert 1\n", "old.txt": b"caf\xe9\n"})

    def patch(files, **more):
        return tool._measure(before, snapshot("new", {**before.files, **files}, **more))[0]
    assert patch({"marker": b""}) != patch({"marker": b"done"}) != patch({"marker": b"done\n"})
    twice = b"-- the orders of one customer\n"
    _, sizes = tool._measure(snapshot("old", {"orders.sql": twice + b"a\n"}), snapshot("new", {"orders.sql": b"a\n", "more.sql": twice * 3}))
    assert sizes == {"files": 2, "edited_lines": 4, "added_duplicate_lines": 2}
    assert "+++ /dev/null" in tool._measure(before, snapshot("new", {name: data for name, data in before.files.items() if name != "marker"}))[0]
    for files, more, said in (({"marker": b"ready"}, {}, "blind patch"), ({"extra": b""}, {}, "blind patch"), ({}, {"executable": {"marker"}}, "blind patch"),
                              ({"marker": b"\0"}, {}, "binary"), ({"old.txt": b"th\xe9\n"}, {}, "old.txt separately. It is not UTF-8"),
                              ({"tests/test_marker.py": b"assert True\n"}, {}, "Keep original tests intact")):
        with pytest.raises(ValueError, match=said):
            patch(files, **more)
