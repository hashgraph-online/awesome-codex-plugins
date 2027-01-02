"""What keeps a codebase easy to find the way in: ceilings that only fall, and a check that says what broke them."""

import json
import os
import re
import shutil
import subprocess

import pytest

from forge_test_helpers import ROOT, run_raw
from search_support import STOCK, ask, commit, forge, shop
from test_undo import git, write

FILE = ".nicodeen/agent-ready.json"


def orders(lines):
    return '"""Orders."""\n' + "ORDER = 1\n" * lines


def raised(root, **sizes):
    """The kept file with these sizes in it, as a person writes them."""
    held = json.loads((root / FILE).read_text())
    return {FILE: json.dumps(held | {"sizes": held["sizes"] | {f"shop/{name}.py": size for name, size in sizes.items()}}, indent=2, sort_keys=True) + "\n"}


def broken(root):
    return [(item["kind"], item["path"]) for item in ask(root, "--check", code=1)["broken"]]


def test_ceilings_only_fall(shop):
    commit(shop, {"shop/orders.py": orders(5000)}, "Take orders")
    kept = ask(shop, "--keep")
    file = shop / FILE
    assert json.loads(file.read_text())["sizes"] == {"shop/orders.py": 50_014} and kept["success"]
    assert ask(shop, "--check")["success"]
    write(shop, {"shop/orders.py": orders(6000)})
    assert broken(shop) == [("size", "shop/orders.py")]
    ask(shop, "--keep")
    assert json.loads(file.read_text())["sizes"] == {"shop/orders.py": 50_014}
    write(shop, {"shop/orders.py": orders(4500)})
    ask(shop, "--keep")
    assert json.loads(file.read_text())["sizes"] == {"shop/orders.py": 45_014}


def test_the_check_runs_from_the_command_line(shop):
    run = run_raw("agent-ready", "--target-dir", str(shop), "--check", "--pretty")
    assert run.returncode == 1 and "--keep" in run.stdout
    run = run_raw("agent-ready", "--target-dir", str(shop), "--keep", "--pretty")
    assert run.returncode == 0 and FILE in run.stdout and (shop / FILE).is_file()
    write(shop, {"shop/orders.py": orders(5000)})
    run = run_raw("agent-ready", "--target-dir", str(shop), "--check", "--pretty")
    assert run.returncode == 1 and "[size] shop/orders.py: 50,014 bytes; one read shows 40,000" in run.stdout and "--split" in run.stdout
    assert "Of 3 kept changes, searches find 2 in time; it was 2." in run.stdout


def test_a_file_may_grow_a_little(shop):
    commit(shop, {"shop/orders.py": orders(5000)}, "Take orders")
    ask(shop, "--keep")
    write(shop, {"shop/orders.py": orders(5200)})
    assert ask(shop, "--check")["success"]
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["sizes"] == {"shop/orders.py": 50_014}


DESK, MAIL = '"""The desk."""\n' + "DESK = 1\n" * 5000, '"""The mail."""\n' + "MAIL = 1\n" * 9000


@pytest.fixture
def two(shop):
    """A shop with two long files under ceilings that are committed."""
    commit(shop, {"shop/desk.py": DESK, "shop/new_desk.py": MAIL}, "Write a desk, and a new one")
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    return shop


@pytest.mark.parametrize("told", ["not yet", "with the sizes", "after them"])
def test_a_size_goes_along_with_a_file_that_git_shows_as_renamed(shop, told):
    commit(shop, {"shop/desk.py": DESK}, "Write a desk")
    ask(shop, "--keep")
    if told == "after them":
        commit(shop, {}, "Keep it so")
    git(shop, "mv", "shop/desk.py", "shop/till.py")
    if told != "not yet":
        commit(shop, {}, "Call it a till")
        assert ask(shop, "--check")["success"]
        write(shop, {"shop/till.py": DESK.replace("DESK", "BELL")})  # Whatever becomes of it later.
    assert ask(shop, "--check")["success"]
    shutil.copy(shop / "shop/till.py", shop / "shop/bar.py")
    assert broken(shop) == [("size", "shop/bar.py")]
    (shop / "shop/bar.py").unlink()
    write(shop, {"shop/till.py": DESK + "DESK = 1\n" * 600})
    [grown] = ask(shop, "--check", code=1)["broken"]
    assert grown["path"] == "shop/till.py" and grown["text"] == f"{len(DESK) + 5400:,} bytes; it was kept at {len(DESK):,} as shop/desk.py and may pass that by 5%"
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["sizes"] == {"shop/till.py": len(DESK)}


def test_a_new_file_under_the_old_name_of_a_renamed_one_is_new(two):
    git(two, "mv", "shop/desk.py", "shop/till.py")
    git(two, "mv", "shop/mail.py", "shop/post.py")  # For which no size is kept.
    commit(two, {}, "Call it a till")
    write(two, {"shop/desk.py": DESK.replace("DESK", "BELL"), "shop/mail.py": orders(5000)})
    assert [(item["path"], item["text"]) for item in ask(two, "--check", code=1)["broken"]] == [
        ("shop/desk.py", f"{len(DESK):,} bytes; one read shows 40,000, and the size under its name went with another file to shop/till.py"),
        ("shop/mail.py", "50,014 bytes; one read shows 40,000, and no size is kept for it")]


def test_any_other_long_file_is_told_as_it_is(two):
    new = f"{len(DESK):,} bytes; one read shows 40,000, and no size is kept for it. Kept for files that are gone or short now: shop/desk.py"
    (two / "shop/desk.py").rename(two / "shop/till.py")
    told = {"kind": "size", "path": "shop/till.py", "text": new}
    assert ask(two, "--check", code=1)["broken"] == [told]  # Git has not heard of it.
    assert "If it only moved, git add it" in run_raw("agent-ready", "--target-dir", str(two), "--check", "--pretty").stdout
    git(two, "add", "shop/till.py")
    assert ask(two, "--check")["success"]
    write(two, {"shop/till.py": DESK.replace("DESK", "BELL")})  # Renamed and rewritten at once.
    assert ask(two, "--check", code=1)["broken"] == [told]
    write(two, {"shop/till.py": DESK, "shop/desk.py": "from .till import *\n"})  # The old name is still there.
    assert ask(two, "--check", code=1)["broken"] == [told]
    ask(two, "--keep")
    assert json.loads((two / FILE).read_text())["sizes"] == {"shop/new_desk.py": len(MAIL)}
    write(two, raised(two, till=len(DESK)))
    assert ask(two, "--check")["success"]


@pytest.mark.parametrize("after", ["another was raised", "a short file got the name", "two branches came together"])
def test_a_size_goes_along_though_the_ceilings_were_written_since(two, after):
    """What touches the file last need not have written each name in it."""
    longer = MAIL + "MAIL = 1\n" * 2000
    git(two, "switch", "-qc", "other")
    if after == "two branches came together":
        commit(two, raised(two, desk=len(DESK) - 1), "Hold the desk a little lower")
    git(two, "mv", "shop/desk.py", "shop/till.py")
    commit(two, {}, "Call it a till")
    git(two, "switch", "-q", "main")
    if after == "two branches came together":
        # In another place of the file, and it changes the desk that the other branch renames.
        commit(two, {"shop/new_desk.py": longer, "shop/desk.py": DESK.replace('"""The desk."""', '"""The desk of the shop."""')}, "Write more of the new desk")
        commit(two, {FILE: (two / FILE).read_text().replace('"floods": []', '"floods": ["api/"]')}, "Let the interface come up")
        git(two, "merge", "-q", "other", "-m", "Bring the till")
        assert '"floods": ["api/"]' in (two / FILE).read_text() and f'"shop/desk.py": {len(DESK) - 1}' in (two / FILE).read_text()
        (two / "shop/new_desk.py").write_text(MAIL)
    else:
        git(two, "merge", "-q", "other")
        if after == "a short file got the name":
            commit(two, {"shop/desk.py": "from .till import *\n"}, "Let the old name lead to the till")
        commit(two, {"shop/new_desk.py": longer} | raised(two, new_desk=len(longer)), "Let the new desk be this long")
    assert "shop/desk.py" in json.loads((two / FILE).read_text())["sizes"]
    assert ask(two, "--check")["success"]
    ask(two, "--keep")
    assert [*json.loads((two / FILE).read_text())["sizes"]] == ["shop/new_desk.py", "shop/till.py"]


def test_a_size_stays_with_a_long_file_that_took_a_name_over(two):
    git(two, "mv", "shop/desk.py", "shop/till.py")
    commit(two, {}, "Call it a till")
    commit(two, {"shop/desk.py": MAIL.replace("MAIL", "BELL")} | raised(two, desk=len(MAIL), till=len(DESK)), "Write another desk, as long as the mail")
    write(two, {"shop/till.py": DESK + "DESK = 1\n" * 1000})
    assert broken(two) == [("size", "shop/till.py")]


@pytest.mark.parametrize(("told", "now"), [
    (["R desk till"], {"desk": "till"}), (["M desk desk", "R desk till"], {"desk": "till"}), (["R till bar", "R desk till"], {"desk": "bar"}), (["R mail post"], {}),
    (["A desk desk", "R desk till"], {"desk": "till"}), (["D desk desk", "A desk desk", "R desk till"], {}), (["R desk till", "D desk desk"], {"desk": "till"})])
def test_what_became_of_the_file_that_had_a_name(forge, told, now):
    """The newest commit comes first. One of another branch may still change a file that this one renamed."""
    File, Commit = forge.past_changes.File, forge.past_changes.Commit
    today, commits = {}, []
    for number, (status, old, new) in enumerate(map(str.split, told)):
        file = File(status, old, new, today.get(new, new), "")
        today[old] = file.now
        commits.append(Commit(str(number), "", "", (file,)))
    assert forge.past_changes.History(commits, False, {}).went(["desk"]) == now


def test_a_file_that_came_back_under_its_name_keeps_its_size(two):
    """Moved in one commit and brought back in the next, a file is split so that Git still knows who wrote both parts."""
    git(two, "mv", "shop/desk.py", "shop/old_desk.py")
    commit(two, {}, "Move the desk")
    commit(two, {"shop/desk.py": DESK[:-900], "shop/old_desk.py": DESK[:900]}, "Leave only the old part there")
    assert ask(two, "--check")["success"]
    write(two, {"shop/post.py": orders(5000)})
    assert broken(two) == [("size", "shop/post.py")]
    ask(two, "--keep")
    assert json.loads((two / FILE).read_text())["sizes"] == {"shop/desk.py": len(DESK) - 900, "shop/new_desk.py": len(MAIL)}


def test_a_file_that_was_not_read_is_not_called_short(forge):
    sources = forge.own_code.Sources(code={"shop/mail.py": ""}, unread={"shop/desk.py": "Permission denied"}, outside={"shop/till.py"})
    old = forge.ceilings.State(sizes={f"shop/{name}.py": 50_000 for name in ("desk", "gone", "mail", "till")})
    ceilings, [new] = forge.ceilings._too_long(old, {"shop/bar.py": 45_000}, sources, {})
    assert ceilings == {f"shop/{name}.py": 50_000 for name in ("desk", "mail", "till")}
    assert new["text"] == "45,000 bytes; one read shows 40,000, and no size is kept for it. Kept for files that are gone or short now: shop/gone.py, shop/mail.py"


def test_a_size_ends_with_its_file(two):
    (two / "shop/desk.py").unlink()
    assert ask(two, "--check")["success"]
    ask(two, "--keep")
    write(two, {"shop/desk.py": DESK})
    assert broken(two) == [("size", "shop/desk.py")]


def test_files_may_have_one_name_in_turn(shop):
    commit(shop, {"shop/desk.py": DESK}, "Write a desk")
    git(shop, "mv", "shop/desk.py", "shop/old_desk.py")
    git(shop, "commit", "-qm", "Set the desk aside")
    commit(shop, {"shop/desk.py": MAIL}, "Write another")
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    git(shop, "mv", "shop/desk.py", "shop/till.py")
    git(shop, "commit", "-qm", "Call it a till")
    git(shop, "mv", "shop/old_desk.py", "shop/desk.py")
    git(shop, "commit", "-qm", "Take the old desk again")
    assert ask(shop, "--check")["success"]
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["sizes"] == {"shop/desk.py": len(DESK), "shop/till.py": len(MAIL)}
    assert ask(shop, "--check")["success"]


def test_a_project_without_commits_has_ceilings_too(tmp_path):
    git(tmp_path, "init", "-q")
    write(tmp_path, {"shop/orders.py": orders(6000)})
    ask(tmp_path, "--keep")
    assert ask(tmp_path, "--check")["success"]
    (tmp_path / "shop/orders.py").rename(tmp_path / "orders.py")
    assert broken(tmp_path) == [("size", "orders.py")]


def test_a_person_may_raise_the_ceiling_of_a_file_that_moved(two):
    git(two, "mv", "shop/desk.py", "shop/bar.py")
    write(two, {"shop/bar.py": DESK + "DESK = 1\n" * 1000})
    assert broken(two) == [("size", "shop/bar.py")]
    write(two, raised(two, bar=len(DESK) + 9000))  # Beside that of its old name.
    assert ask(two, "--check")["success"]
    # Another one doesn't take that back, nor the size of a new file under the old name.
    write(two, {"shop/post.py": orders(5000), "shop/desk.py": DESK.replace("DESK", "BELL")})
    assert broken(two) == [("size", "shop/post.py")]


def test_of_two_sizes_for_one_file_the_greater_counts(two):
    git(two, "mv", "shop/desk.py", "shop/bar.py")
    write(two, raised(two, bar=len(DESK) - 4500))
    assert ask(two, "--check")["success"]  # That of its old name.
    write(two, {"shop/bar.py": DESK + "DESK = 1\n" * 1000} | raised(two, bar=len(DESK) + 2000))
    [grown] = ask(two, "--check", code=1)["broken"]
    assert grown["text"] == f"{len(DESK) + 9000:,} bytes; it was kept at {len(DESK) + 2000:,} and may pass that by 5%"


def test_a_new_file_says_what_it_is_for_where_all_others_do(shop):
    commit(shop, {f"shop/part{number}.py": f'"""Part {number} of the shop and what it sells."""\n' for number in range(12)}, "Sell parts")
    assert ask(shop, "--keep")["ceilings"]["silent"] == {".py": 1}  # The version.
    commit(shop, {"shop/spoken.py": '"""What a customer said on the phone."""\n'}, "Write calls down")
    assert ask(shop, "--check")["success"]
    commit(shop, {"shop/__init__.py": "from .spoken import *\n"}, "Pass on what was said")  # It holds nothing itself.
    assert ask(shop, "--check")["success"]
    commit(shop, {"shop/mute.py": "def dial(): ...\n"}, "Dial")
    assert broken(shop) == [("silent", "shop/mute.py")]
    write(shop, {"shop/another.py": "def hang_up(): ...\n"})  # The newest are named first, as many as there are too many.
    assert broken(shop) == [("silent", "shop/another.py"), ("silent", "shop/mute.py")]
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["silent"] == {".py": 1}
    write(shop, {f"shop/{name}.py": f'"""What the shop needs to {name}."""\nneeded = 1\n' for name in ("version", "mute", "another")})
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["silent"] == {".py": 0}


@pytest.mark.parametrize(("sources", "old", "held"), [
    ({"unread": {"shop/till.py": "Permission denied"}}, {}, {}), ({"unread": {"shop/till.py": "Permission denied"}}, {".py": 3}, {".py": 2}),
    ({"unread": {"shop/till.py": "all past its first 16 MiB"}, "code": {"shop/till.py": ""}}, {}, {".py": 1}),  # Its start was read.
    ({"unread": {"shop/till.py": "Permission denied"}, "hidden": {"shop/till.py"}}, {}, {".py": 1}), ({"unread": {"shop/till.py": "not text"}}, {".py": 3}, {".py": 1}),
    ({"unread": {"dist/till.py": "Permission denied"}}, {}, {".py": 1}), ({"unread": {"shop/till.go": "Permission denied"}}, {}, {".py": 1})])
def test_first_lines_are_held_where_all_were_read(forge, sources, old, held):
    assert forge.ceilings._spoken(forge.own_code.Sources(**sources), {".py": (["shop/version.py"], 12)}, old) == held


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs POSIX permissions that bind the caller")
def test_a_file_that_is_closed_to_this_user_may_say_nothing(shop):
    commit(shop, {f"shop/part{number}.py": f'"""Part {number} of the shop and what it sells."""\n' for number in range(12)}, "Sell parts")
    write(shop, {"shop/orders.py": orders(5000)})
    closed = [shop / "shop/version.py", shop / "shop/orders.py"]  # Both say too little, and the size of the second shows from outside.
    for first in (True, False):
        for path in closed:
            path.chmod(0)
        try:
            report = ask(shop, "--keep")
        finally:
            for path in closed:
                path.chmod(0o644)
        assert report["ceilings"] == {"sizes": 1, "floods": 0, "silent": {} if first else {".py": 2}} and len(report["not_looked_at"]) == 2
        assert ask(shop, "--check")["success"] and ask(shop, "--keep")["ceilings"]["silent"] == {".py": 2}


@pytest.mark.parametrize(("spoken", "mute", "held"), [(8, 2, {".go": 2}), (7, 3, {}), (9, 0, {})])
def test_first_lines_are_held_from_ten_files_and_four_in_five_on(shop, spoken, mute, held):
    commit(shop, {f"desk/part{number}.go": ("// Sells what a customer asks for.\n" if number < spoken else "") + f"package desk\n\nfunc sell{number}() {{}}\n" for number in range(spoken + mute)}, "Sell parts")
    assert ask(shop, "--keep")["ceilings"]["silent"] == held


def test_a_silent_file_that_moved_with_the_ceilings_is_not_blamed(shop):
    commit(shop, {f"shop/part{number}.py": f'"""Part {number} of the shop and what it sells."""\n' for number in range(12)}, "Sell parts")
    git(shop, "mv", "shop/version.py", "shop/release.py")
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    commit(shop, {"shop/part3.py": "def sell3(): ...\n"}, "Say less")
    commit(shop, {"shop/release.py": "VERSION = 2\n\n\ndef version(): ...\n"}, "Tell the version")
    assert broken(shop) == [("silent", "shop/part3.py")]


def test_the_file_that_fell_silent_is_named(shop):
    commit(shop, {f"shop/part{number}.py": f'"""Part {number} of the shop and what it sells."""\n\n\ndef sell{number}(): ...\n' for number in range(12)}, "Sell parts")
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    write(shop, {"shop/part3.py": "def sell3(): ...\n"})
    assert broken(shop) == [("silent", "shop/part3.py")]
    commit(shop, {}, "Say less")
    # These changed later, but they said as little before, one of them in another place.
    commit(shop, {"shop/version.py": "VERSION = 2\n\n\ndef version(): ...\n"}, "Tell the version")
    assert broken(shop) == [("silent", "shop/part3.py")]
    (shop / "desk").mkdir()
    git(shop, "mv", "shop/version.py", "desk/version.py")
    git(shop, "commit", "-qm", "Tell it at the desk")
    assert broken(shop) == [("silent", "shop/part3.py")]
    # Of more than there are too many, the one that changed last is named.
    commit(shop, {"desk/version.py": '"""Which version this shop sells."""\nVERSION = 3\n'}, "Say what it is")
    assert ask(shop, "--check")["success"]
    commit(shop, {"shop/part7.py": "def sell7(): ...\n"}, "Say less of another one")
    commit(shop, {"shop/part1.py": (shop / "shop/part1.py").read_text() + "\n\nopen = True\n"}, "Open a part")
    assert broken(shop) == [("silent", "shop/part7.py")]


def test_a_silent_helper_of_the_tests_is_new_in_the_code(shop):
    commit(shop, {f"shop/part{number}.py": f'"""Part {number} of the shop and what it sells."""\n' for number in range(12)} | {"tests/samples.py": "def sample(): ...\n"}, "Sell parts")
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    git(shop, "mv", "tests/samples.py", "shop/samples.py")
    commit(shop, {}, "Give samples to customers")
    commit(shop, {"shop/version.py": "VERSION = 2\n\n\ndef version(): ...\n"}, "Tell the version")
    assert broken(shop) == [("silent", "shop/samples.py")]
    assert "1 .py file that says nothing about itself" in run_raw("agent-ready", "--target-dir", str(shop), "--check", "--pretty").stdout


def test_what_can_not_be_read_any_more_is_not_blamed(forge, shop, monkeypatch):
    commit(shop, {"shop/part.py": "def sell(): ...\n" * 10}, "Sell parts")
    done = forge.replay.judged(shop, forge.own_code.read(shop), forge.past_changes.read(shop), most=0)[0]
    monkeypatch.setattr(forge.change_snapshot, "MAX_TEXT", 100)
    assert forge.ceilings._silent_before(shop, ["shop/part.py", "shop/version.py", "shop/gone.py"], done) == {name: name for name in ("shop/part.py", "shop/version.py")}


@pytest.mark.parametrize("told", [True, False])
def test_a_silent_file_may_change_its_language(shop, told):
    said = "// Sells what a customer asks for.\nexport function sell() {}\n"
    commit(shop, {f"web/part{number}.{kind}": said for number in range(12) for kind in ("js", "ts")} | {"web/cart.js": "export function total() {}\n", "web/desk.ts": "export function open() {}\n"}, "Build the web shop")
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    git(shop, "mv", "web/cart.js", "web/cart.ts")
    if told:
        git(shop, "commit", "-qm", "Give the cart types")
    assert ask(shop, "--check")["success"]
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["silent"] == {".js": 0, ".ts": 2}
    commit(shop, {}, "Keep that")
    commit(shop, {"web/desk.ts": "export function open() { return 1 }\n"}, "Open the desk")
    assert ask(shop, "--check")["success"]
    write(shop, {"web/till.ts": "export function pay() {}\n"})
    assert broken(shop) == [("silent", "web/till.ts")]


def test_what_a_tool_writes_does_not_creep_in(shop):
    chunk = "// remind customers of overdue invoices, reserve only free items\n" * 9 + "var a=1;" * 9000
    commit(shop, {"desk/dist/chunk0.js": chunk}, "Build the desk")
    assert json.loads((shop / FILE).read_text())["floods"] == ["desk/dist/chunk0.js"] if ask(shop, "--keep") else False
    commit(shop, {f"shop/static/dist/chunk{number}.js": chunk for number in range(3)}, "Add the front end")
    assert broken(shop) == [("flood", "shop/static/dist/")]
    ask(shop, "--keep")  # Which raises nothing. A person may.
    assert broken(shop) == [("flood", "shop/static/dist/")]
    held = json.loads((shop / FILE).read_text())
    (shop / FILE).write_text(json.dumps(held | {"floods": ["desk/dist/chunk0.js", "shop/static/dist/"]}))
    assert ask(shop, "--check")["success"]
    write(shop, {".ignore": "/desk/\n"})
    ask(shop, "--keep")  # What a search no longer sees is known no more, and so it may not come back.
    assert json.loads((shop / FILE).read_text())["floods"] == ["shop/static/dist/"]
    (shop / ".ignore").unlink()
    assert broken(shop) == [("flood", "desk/dist/chunk0.js")]


@pytest.mark.parametrize("told", ["not yet", "after the ceilings", "before them"])
def test_what_a_tool_wrote_may_move(shop, told):
    chunk = "// remind customers of overdue invoices, reserve only free items\n" * 9 + "var a=1;" * 9000
    client = "# Code generated by a tool. DO NOT EDIT.\n" + "# remind customers of overdue invoices, reserve only free items\n" * 1200
    commit(shop, {f"desk/dist/chunk{number}.js": chunk for number in range(3)} | {"api/client.py": client, "api/till.py": "OPEN = 1\n"}, "Build the desk")
    assert ask(shop, "--keep")["ceilings"]["floods"] == 2
    if told == "after the ceilings":
        commit(shop, {}, "Keep it so")
    git(shop, "mv", "desk", "counter")
    git(shop, "mv", "api/client.py", "shop/client.py")
    if told != "not yet":
        git(shop, "commit", "-qm", "Call the desk a counter")
    if told == "before them":
        commit(shop, {}, "Keep it so")
    assert ask(shop, "--check")["success"]
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["floods"] == ["counter/dist/", "shop/client.py"]
    commit(shop, {}, "Keep that")
    assert ask(shop, "--check")["success"]
    write(shop, {"counter/dist/chunk3.js": chunk, "shop/server.py": client})  # The folder was the tool's, and the shop is not.
    assert broken(shop) == [("flood", "shop/server.py")]


def test_a_place_that_moved_brings_no_new_file_along(shop):
    chunk = "// remind customers of overdue invoices, reserve only free items\n" * 9 + "var a=1;" * 9000
    commit(shop, {f"desk/dist/chunk{number}.js": chunk for number in range(3)}, "Build the desk")
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    git(shop, "mv", "desk", "counter")
    write(shop, {"counter/dist/chunk3.js": chunk})
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["floods"] == [f"counter/dist/chunk{number}.js" for number in range(3)]
    [flood] = ask(shop, "--check", code=1)["broken"]
    assert flood["path"] == "counter/dist/" and flood["text"].startswith("1 file that a tool wrote")


def test_keeping_again_takes_no_new_place_for_granted(shop):
    ask(shop, "--keep")
    commit(shop, {f"api/client{number}.py": "# Code generated by a tool. DO NOT EDIT.\nzebra = 1\n" for number in range(3)}, "Bring the interface")
    assert ask(shop, "--check")["success"]  # No past change came across them.
    ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["floods"] == []
    code = "# Code generated by a tool. DO NOT EDIT.\n" + "# remind customers of overdue invoices, reserve only free items\n" * 1200
    commit(shop, {f"api/client{number}.py": code for number in range(3)} | {"api/routes.json": '{"routes": ["invoice"]}\n'}, "Bring more of the interface")
    [flood] = ask(shop, "--check", code=1)["broken"]
    assert (flood["path"], flood["line"], flood["others"], flood["but"]) == ("api/", "/api/", ["api/routes.json"], "/api/*, !api/routes.json")
    assert "files that came in before it" in run_raw("agent-ready", "--target-dir", str(shop), "--check", "--pretty").stdout
    assert "Put /api/ into .ignore (/api/*, !api/routes.json leaves one of those in searches)" in flood["text"]


def test_what_a_tool_writes_is_held_against_newer_changes_too(shop):
    ask(shop, "--keep")
    commit(shop, {"shop/customs.py": "# taxes and duties\nbase = 0\n", "shop/till.py": "# coins and notes\nbase = 0\n"}, "Begin with taxes and the till")
    commit(shop, {"shop/customs.py": "# taxes and duties\nbase = 0\nrate_of_import = 20\n"}, "Taxes and duties")
    commit(shop, {"shop/till.py": "# coins and notes\nbase = 0\nlargest_accepted = 50\n"}, "Coins and notes")
    assert ask(shop, "--check")["success"]
    commit(shop, {f"generated/client{number}.py": "# taxes and duties, coins and notes\n" * 1200 for number in range(3)}, "Publish the client")
    assert broken(shop) == [("flood", "generated/")]


def test_sizes_are_those_on_disk(shop):
    commit(shop, {"shop/orders.py": orders(5000)}, "Take orders")
    ask(shop, "--keep")
    (shop / "shop/colors.py").write_bytes('"""Farben für Stoffe."""\n'.encode("latin-1") + ("# " + "é" * 90 + "\n").encode("latin-1") * 400)
    write(shop, {"shop/trips.py": orders(3998) + "# one\n"})
    assert ask(shop, "--check")["success"]  # 37 KB, though it takes twice as many bytes in UTF-8, and 40,000 bytes, which one read shows.
    write(shop, {"shop/orders.py": orders(1_700_000)})  # Too long to be read to its end.
    [grown] = ask(shop, "--check", code=1)["broken"]
    assert grown["path"] == "shop/orders.py" and grown["text"].startswith("17,000,014 bytes; it was kept at 50,014")


def test_programs_are_held_whatever_their_ending_looks_like(shop):
    long = "x = 1\n" * 8000
    write(shop, {f"shop/{name}": long for name in ("ORDERS.PY", "orders.html", "orders.css", "orders.sql", "orders.pl", "test_orders.py")})
    (shop / "shop/trips.py").write_bytes(long.encode("utf-16"))
    kept = ask(shop, "--keep")
    assert json.loads((shop / FILE).read_text())["sizes"] == {"shop/ORDERS.PY": 48_000} and kept["not_looked_at"] == ["shop/trips.py: not text"]
    assert ask(shop, "--check")["not_looked_at"] == kept["not_looked_at"]
    # What has no limits is told, or a team that writes Perl would take a green check for one of its code.
    write(shop, {"shop/dist/pack.pl": long, "shop/trips.pl": "sub trip { }\n"})
    assert ask(shop, "--check")["not_held"] == {".css": 1, ".html": 1, ".pl": 2, ".sql": 1}
    assert "\nNot held: 5 files in .pl, .css, .html, .sql, where no definitions are read.\n" in run_raw("agent-ready", "--target-dir", str(shop), "--check", "--pretty").stdout


@pytest.mark.parametrize(("module", "limit", "why"), [
    ("own_code", {"LONGEST": 1_100_000}, "all past its first 1 MiB"), ("change_snapshot", {"MAX_BYTES": 40_000, "MAX_TEXT": 2 << 20}, "beyond the first 0 MiB of text")])
def test_what_is_not_read_to_its_end_is_held_all_the_same(forge, shop, monkeypatch, module, limit, why):
    """Of more than 16 MiB only the start is read, and past 128 MiB of code nothing is."""
    for name, value in limit.items():
        monkeypatch.setattr(getattr(forge, module), name, value)
    commit(shop, {"shop/orders.py": orders(120_000)}, "Take orders")
    report = forge.ceilings.keep(shop, 300)
    assert json.loads((shop / FILE).read_text())["sizes"] == {"shop/orders.py": 1_200_014} and report["not_looked_at"] == [f"shop/orders.py: {why}"]
    assert forge.ceilings.check(shop, 300)["success"]
    git(shop, "mv", "shop/orders.py", "shop/calls.py")
    assert forge.ceilings.check(shop, 300)["success"]
    # The first is too long, and one read shows the second. A tool wrote the others, as their name or first line says, but for a film.
    write(shop, {"shop/calls.py": orders(130_000).replace("ORDER", "CALLS"), "shop/trips.py": orders(3998) + "# one\n", "shop/dist/pack.py": "zebra = 1\n" * 120_000,
                 "shop/client.py": "# Code generated by a tool. DO NOT EDIT.\n" + "zebra = 1\n" * 120_000, "shop/dump.sql": "INSERT INTO zebras VALUES (1);\n" * 50_000})
    (shop / "shop/clip.ts").write_bytes(b"\0G" * 600_000)
    report = forge.ceilings.check(shop, 300)
    assert [(item["kind"], item["path"], item["text"]) for item in report["broken"]] == [
        ("size", "shop/calls.py", "1,300,014 bytes; one read shows 40,000, and no size is kept for it. Kept for files that are gone or short now: shop/orders.py")]
    assert {f"shop/{name}: {why}" for name in ("calls.py", "client.py", "dist/pack.py", "dump.sql")} <= {*report["not_looked_at"]}
    assert f"Not looked at: shop/calls.py: {why}" in forge.ceilings.text(report)


def test_a_file_of_just_the_longest_that_is_read_is_read_whole(forge, shop, monkeypatch):
    write(shop, {"shop/orders.py": orders(120_000)})
    for longest, gaps in ((1_200_014, []), (1_200_013, ["shop/orders.py: all past its first 1 MiB"])):
        monkeypatch.setattr(forge.own_code, "LONGEST", longest)
        assert forge.own_code.read(shop).not_read == gaps


def test_only_so_much_of_the_long_files_is_read(forge, shop, monkeypatch):
    monkeypatch.setattr(forge.change_snapshot, "MAX_BYTES", 1_200_000)
    write(shop, {f"shop/{name}.py": orders(120_000) for name in ("calls", "orders", "trips")})
    report = forge.ceilings.keep(shop, 300)
    assert report["not_looked_at"] == ["shop/orders.py: after 1 MiB of other long files", "shop/trips.py: after 1 MiB of other long files"]
    assert json.loads((shop / FILE).read_text())["sizes"] == {f"shop/{name}.py": 1_200_014 for name in ("calls", "orders", "trips")}


def test_what_a_tool_writes_floods_a_search_at_any_length(forge, shop, monkeypatch):
    monkeypatch.setattr(forge.own_code, "LONGEST", 1_100_000)
    forge.ceilings.keep(shop, 300)
    write(shop, {"desk/dist/app.js": "// remind customers of overdue invoices, reserve only free items\n" * 9 + "var a=1;" * 150_000})
    assert [(item["kind"], item["path"]) for item in forge.ceilings.check(shop, 300)["broken"]] == [("flood", "desk/dist/app.js")]


def test_changes_that_can_no_longer_be_found_fail_the_check(shop):
    things = ["kettle", "ladder", "mirror", "napkin", "orange", "pillow"]
    sold = {f"shop/{thing}.py": f'"""Weigh every {thing} we have before sending."""\nPRICE = 1\n' for thing in things}
    commit(shop, sold, "Sell things")
    for thing, (path, text) in zip(things, sold.items()):
        commit(shop, {path: f'{text}WEIGHT = measured("{thing}", unit="gram")\n'}, f"Weigh the {thing} before sending")
    kept = ask(shop, "--keep")
    assert ask(shop, "--check")["since_kept"] == {"changes": 9, "then": 8, "now": 8} and kept["written"]

    def bury(*names):
        write(shop, {f"shop/old/{name}{number}.py": f"# weigh the {name} before sending\n" * 1100 for name in names for number in range(3)})

    bury(*things[:3])  # A project that grows loses some.
    report = ask(shop, "--check")
    assert report["success"] and report["since_kept"] == {"changes": 9, "then": 8, "now": 5}
    ask(shop, "--keep")  # They stay on the list, or small losses would add up.
    bury(*things[:4])
    report = ask(shop, "--check", code=1)
    assert [item["kind"] for item in report["broken"]] == ["found"] and "find 4 of 9 kept changes in time; it was 8" in report["broken"][0]["text"]
    # Four lost and two that were not found before may be chance.
    held = json.loads((shop / FILE).read_text())
    write(shop, {FILE: json.dumps(held | {"found": held["found"][2:], "missed": [*held["missed"], *held["found"][:2]]})})
    report = ask(shop, "--check")
    assert report["success"] and report["since_kept"] == {"changes": 9, "then": 6, "now": 4}


@pytest.mark.parametrize(("then", "now", "lost", "worse"), [
    (280, 250, 30, False), (280, 230, 50, True),  # A project that grows loses some.
    (20, 16, 4, True), (20, 16, 6, False), (280, 235, 150, True), (280, 235, 300, False),  # Where others were won, it takes more to be sure.
    (0, 0, 0, False), (3, 3, 1, False), (3, 4, 0, False)])
def test_more_must_be_lost_than_by_growth_or_chance(forge, then, now, lost, worse):
    assert forge.ceilings._worse(then, now, lost) is worse


@pytest.mark.parametrize("renamed", ["here", "there"])
def test_what_two_branches_kept_comes_together(two, renamed):
    git(two, "branch", "other")
    git(two, "switch", "-q", "main" if renamed == "here" else "other")
    git(two, "mv", "shop/desk.py", "shop/till.py")
    commit(two, {"shop/stock.py": STOCK.replace("item.free", "item.free_on_the_shelf")}, "Reserve what stands on the shelf")
    ask(two, "--keep")
    commit(two, {}, "Keep the till")
    git(two, "switch", "-q", "other" if renamed == "here" else "main")
    commit(two, {"shop/desk.py": DESK[:-900], "shop/mail.py": (two / "shop/mail.py").read_text() + "stamp = 1\n"}, "Put stamps on letters to customers")
    ask(two, "--keep")
    commit(two, {}, "Keep a smaller desk")
    git(two, "switch", "-q", "main")
    with pytest.raises(subprocess.CalledProcessError):
        git(two, "merge", "-q", "other")
    for args in ([], ["--check"], ["--keep"]):
        told = ask(two, *args, code=1)["error"]
        assert f"{FILE} holds a merge conflict" in told and told.endswith("Then write in again what was raised or added on the other side.")
    git(two, "checkout", "--ours", FILE)
    ask(two, "--keep")
    git(two, "add", "-A")
    git(two, "commit", "-qm", "Bring both together")
    held = json.loads((two / FILE).read_text())
    assert ask(two, "--check")["success"] and held["sizes"] == {"shop/new_desk.py": len(MAIL), "shop/till.py": len(DESK) - 900}
    # Each change on a line of its own and in one order, so that Git brings most of them together by itself.
    lines = (two / FILE).read_text().split("\n")
    assert held["found"] == sorted(held["found"]) and [sum(sha in line for line in lines) for sha in held["found"]] == [1] * len(held["found"])


@pytest.mark.parametrize(("held", "why"), [
    (b"", "line 1, Expecting value"), (b'{"sizes": {"shop/orders.py": 50000\n"shop/till.py": 60000}}', "line 2, Expecting ',' delimiter"), (b"\xff\xfe{", "it is not UTF-8"), (None, "Not a regular file")])
def test_a_file_of_ceilings_that_cannot_be_read_is_told_with_the_reason(shop, held, why):
    if held is None:
        (shop / FILE).mkdir(parents=True)
    else:
        (shop / FILE).parent.mkdir()
        (shop / FILE).write_bytes(held)
    for args in ([], ["--check"], ["--keep"]):
        assert ask(shop, *args, code=1)["error"] == f"{FILE} cannot be read: {why}. Restore it from Git, or delete it and run agent-ready --keep."


def test_ceilings_that_cannot_be_written_are_told_as_such(shop):
    write(shop, {".nicodeen": "Where the folder should be."})
    told = ask(shop, "--keep", code=1)["error"]
    assert told.startswith(f"{FILE} cannot be written: ") and shop.name not in told.removeprefix(FILE)


def test_keeping_again_needs_what_came_since(forge, shop, tmp_path):
    ask(shop, "--keep")
    commit(shop, {}, "Keep it so")
    commit(shop, {"shop/stock.py": STOCK.replace("item.free", "item.free_on_the_shelf")}, "Reserve what stands on the shelf")
    git(tmp_path, "clone", "-q", "--depth", "2", shop.as_uri(), "clone")
    with pytest.raises(ValueError, match="fetch-depth: 0"):
        forge.ceilings.keep(tmp_path / "clone", 1)
    (tmp_path / "clone" / FILE).unlink()
    assert forge.ceilings.keep(tmp_path / "clone", 1)["written"]  # The one change that it was asked for is there.


def test_a_check_that_cannot_compare_says_why(shop, tmp_path):
    ask(shop, "--keep")
    commit(shop, {}, "Keep it easy to find the way")
    git(tmp_path, "clone", "-q", "--depth", "1", shop.as_uri(), "clone")
    assert "fetch-depth: 0" in ask(tmp_path / "clone", "--check", code=1)["error"]
    file = shop / FILE
    held = json.loads(file.read_text())
    # Where no change was kept, none is missed, but a file may have been renamed.
    write(tmp_path / "clone", {FILE: json.dumps(held | {"found": [], "missed": []})})
    assert "fetch-depth: 0" in ask(tmp_path / "clone", "--check", code=1)["error"]
    file.write_text(json.dumps(held | {"version": 0}))
    report = ask(shop, "--check")
    assert report["success"] and "--keep" in report["note"] and report["since_kept"] is None
    ask(shop, "--keep")
    assert json.loads(file.read_text()) == held
    for wrong in ({"sizes": 3}, {"sizes": {"shop/mail.py": "big"}}, {"sizes": {"shop/mail.py": -1}}, {"sizes": {"shop/mail.py": 10 ** 400}}, {"silent": {".py": True}},
                  {"floods": [1]}, {"found": "a"}, {"missed": [1]}, {"version": "1"}):
        file.write_text(json.dumps(held | wrong))
        assert FILE in ask(shop, "--check", code=1)["error"]
    file.write_text(json.dumps(held | {"found": [], "missed": []}))
    assert "No past change was kept" in ask(shop, "--check")["note"]


@pytest.mark.parametrize("args", [["--keep", "--check"], ["--split", "a.py", "--issues"]])
def test_one_thing_at_a_time(shop, args):
    assert "not allowed with" in run_raw("agent-ready", "--target-dir", str(shop), *args).stderr


def test_the_guide_for_ci_names_a_release_that_has_this_check():
    entries = re.split(r"(?m)^## (\d+\.\d+\.\d+)\b", (ROOT / "docs/releases.md").read_text(encoding="utf-8"))
    first = [version for version, text in zip(entries[1::2], entries[2::2]) if "agent-ready --check" in text][-1]
    named = re.findall(r"--branch v([\d.]+) ", (ROOT / "docs7/ci.mdx").read_text(encoding="utf-8"))
    assert named and all([*map(int, version.split("."))] >= [*map(int, first.split("."))] for version in named)
