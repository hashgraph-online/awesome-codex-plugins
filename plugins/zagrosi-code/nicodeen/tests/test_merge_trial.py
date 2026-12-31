"""What is said of a merge before it is made, held against what `git merge` then does: every way in which it stops, and histories drawn at random."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
import os
from pathlib import Path
import random
import shlex
import subprocess

import pytest

from forge_test_helpers import load_zagrosi_module

A, B, C, D = ("".join(f"{word} {number}\n" for number in range(12)) for word in "abcd")
LINK, PROGRAM, NESTED = "120000", "100755", "160000"
Held = str | bytes | tuple[str, str]  # A file, or a mode and what is in it: a text, where a link leads, or the commit of a nested repository.
Files = Mapping[str, Held]


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


@pytest.fixture(autouse=True)
def only_gits_own_settings(monkeypatch):
    for name, value in {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                        "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.invalid"}.items():
        monkeypatch.setenv(name, value)


def git(root: Path, *args: str, stdin: bytes | None = None, code: int | None = 0) -> str:
    ran = subprocess.run(["git", *args], cwd=root, input=stdin, capture_output=True)
    assert code is None or ran.returncode == code, ran.stderr.decode()
    return (ran.stdout + ran.stderr).decode()


def commits(root: Path, *cases: tuple[Files, Files, Files]) -> None:
    """For each case, where two sides part and what each made of it, on the branches `ours-0` and `in/theirs-0`."""
    git(root.parent, "init", "-q", root.name)
    feed: list[bytes] = []
    for number, case in enumerate(cases):
        for which, (branch, files) in enumerate(zip((f"start-{number}", f"ours-{number}", f"in/theirs-{number}"), case)):
            feed.append(f"commit refs/heads/{branch}\nmark :{3 * number + which + 1}\ncommitter T <t@example.invalid> {1700000000 + which} +0000\n".encode()
                        + f"data {len(branch)}\n{branch}\n".encode() + (f"from :{3 * number + 1}\n" if which else "").encode() + b"deleteall\n")
            for name, held in files.items():
                mode, text = held if isinstance(held, tuple) else ("100644", held)
                body = text if isinstance(text, bytes) else text.encode()
                feed.append(f'M {mode} {text} "{name}"\n'.encode() if mode == NESTED else f'M {mode} inline "{name}"\ndata {len(body)}\n'.encode() + body + b"\n")
    git(root, "fast-import", "--quiet", stdin=b"".join(feed))


def clean(root: Path, number: int) -> None:
    git(root, "checkout", "-q", "-f", f"ours-{number}")
    git(root, "clean", "-qffdx")


def tried(forge, own, number: int):
    """The trial of a merge, by the names that people use."""
    return forge.merge_trial.run(own, forge.merge_case.Case("", (("HEAD", "HEAD"), (f"in/theirs-{number}",) * 2), planned=True))


def merged(root: Path, number: int, needs: tuple[str, ...]) -> tuple[bool, list[str], set[str]]:
    """What `git merge` does: whether it stops, what it says of each clash and which files it leaves unmerged. It has to get to its end, with what it
    `needs` for that where Git itself has a fault."""
    said = git(root, *needs, "merge", "--no-edit", f"in/theirs-{number}", code=None)
    stops = "Automatic merge failed" in said
    assert stops or "Merge made by" in said or "Already up to date" in said, said
    return stops, [" ".join(line.split()) for line in said.splitlines() if line.startswith("CONFLICT")], {*unmerged(root)}


def unmerged(root: Path) -> list[str]:
    return [name for name in git(root, "diff", "--name-only", "--diff-filter=U", "-z").split("\0") if name]


def wrong(trial, stops: bool, said: list[str], left: set[str]) -> list[str]:
    """Where a trial tells of another merge than Git makes."""
    told = " ".join(stop.text for stop in (*trial.stops, *filter(None, [trial.fails])))
    # A file that goes for good stood in the way of a folder only until then. Two versions of a text are shown, not told.
    unsaid = [line for line in said if line not in told and "CONFLICT (content)" not in line and "CONFLICT (add/add)" not in line and "CONFLICT (submodule)" not in line
              and not ("CONFLICT (file/directory)" in line and line.rpartition(" moving it to ")[2].removesuffix(" instead.") not in left)]
    expected = trial.unmerged if trial.needs else trial.stops and trial.fails not in trial.stops  # Told to move no file after its folder, Git says nothing of those.
    return [*(["whether it stops"] if stops != bool(expected) else []), *(["what stays unmerged"] if left != {*trial.unmerged} else []),
            *(["a file without a word"] if left - {name for stop in trial.stops for name in stop.names} else []), *unsaid]


# Every way in which Git stops. Each case is what stands where the sides part and what either makes of it; then what is said of the merge before it is made: the
# file, Git's words, if it isn't about lines, and what ours and theirs did; and what is said of the open merge: the files that clash, and what stands aside.

SPLIT = "CONFLICT (directory rename split): Unclear where to rename old to; it was renamed to multiple other directories"
WAY = "CONFLICT (implicit dir rename): Existing file/dir at new/n.txt in the way of implicit directory rename(s) putting the following path(s) there: old/n.txt."
NAME = "CONFLICT (implicit dir rename): Cannot map more than one path to r/n.txt; implicit directory renames tried to put these paths there: p/n.txt, q/n.txt"
LINELESS = "Both sides changed it, and it has no lines to merge, so only one version can stay."
FAILS = "Git itself fails at that: its merge breaks off halfway, unless each file stays where it is when its folder moves."
COLLIDES = "CONFLICT (rename involved in collision): rename of old -> new has content conflicts AND collides with another path; this may result in nested conflict markers."
PASSES = "Git calls it settled all the same, though the result can lack one side's work or hold conflict markers."
OURS, THEIRS, ONE = A.replace("a 3\n", "ours\n"), A.replace("a 3\n", "theirs\n"), {".gitattributes": "old -merge\nnew -merge\n"}
LOCK, LONG = "package-lock.json", "".join(f"a line that is long {number}\n" for number in range(4))
Said = tuple[str, str, list[str], list[str]]
CASES: dict[str, tuple[tuple[Files, Files, Files], list[Said], list[str], dict[str, list[str]]]] = {
    "a folder that went two ways": (
        ({"old/a": A, "old/b": B}, {"old/a": A, "old/b": B, "old/n": "1\n"}, {"one/a": A, "other/b": B}),
        [("old", SPLIT, ["added old/n"], ["old/a is now one/a", "old/b is now other/b"])], [], {"old": ["old/n"]}),
    "a folder that went two ways and holds nothing now": (
        ({"up/old/a": A, "up/old/b": B}, {"up/old/a": A, "up/old/b": B, "up/n": "1\n"}, {"one/a": A, "other/b": B}),
        [("up/old", SPLIT.replace(" old ", " up/old "), ["added up/n"], ["up/old/a is now one/a", "up/old/b is now other/b"])], [], {}),
    "a file where another one would go": (
        ({"old/a": A}, {"old/a": A, "old/n.txt": "1\n", "new/n.txt": "2\n"}, {"new/a": A}),
        [("new/n.txt", WAY, ["added new/n.txt", "added old/n.txt"], ["old/a is now new/a"])], [], {"new/n.txt": ["old/n.txt"]}),
    "two files that would get one name": (
        ({"p/c": C, "q/d": D}, {"p/c": C, "q/d": D, "p/n.txt": "1\n", "q/n.txt": "2\n"}, {"r/c": C, "r/d": D}),
        [("r/n.txt", NAME, ["added p/n.txt", "added q/n.txt"], ["p/c is now r/c", "q/d is now r/d"])], [], {"r/n.txt": ["p/n.txt", "q/n.txt"]}),
    "a new file in a folder that moved": (
        ({"old/a": A}, {"old/a": A, "old/n": "1\n"}, {"new/a": A}),
        [("new/n", "CONFLICT (file location): old/n added in ours-4 inside a directory that was renamed in in/theirs-4, suggesting it should", [], [])], ["new/n"], {}),
    "one program and one file": (
        ({}, {"run": A}, {"run": (PROGRAM, A)}), [("run", "Both sides added it, and only in/theirs-5 made it executable.", [], [])], ["run"], {}),
    "long marks": (
        ({".gitattributes": "a conflict-marker-size=12\n", "a": "1\n2\n3\n"}, {".gitattributes": "a conflict-marker-size=12\n", "a": "1\nours\n3\n"},
         {".gitattributes": "a conflict-marker-size=12\n", "a": "1\ntheirs\n3\n"}), [("a", "", ["ours"], ["theirs"])], ["a"], {}),
    "marks too short to know": (
        ({".gitattributes": "a conflict-marker-size=4\n", "a": "1\n2\n3\n"}, {".gitattributes": "a conflict-marker-size=4\n", "a": "1\nours\n3\n"},
         {".gitattributes": "a conflict-marker-size=4\n", "a": "1\ntheirs\n3\n"}), [("a", "CONFLICT (content): Merge conflict in a", [], [])], ["a"], {}),
    "two names for one file, with other lines": (
        ({"a": A}, {"b": A.replace("a 3\n", "ours\n")}, {"c": A.replace("a 3\n", "theirs\n")}),
        [("a", "CONFLICT (rename/rename): a renamed to b in ours-8 and to c in in/theirs-8.", [], []), ("b", "", ["ours"], ["theirs"]), ("c", "", ["ours"], ["theirs"])],
        ["a", "b", "c"], {}),
    "another name, and gone": (
        ({"a": A}, {"k": "k\n"}, {"b": f"{A}more\n"}),
        [("b", "CONFLICT (rename/delete): a renamed to b in in/theirs-9, but deleted in ours-9.", [], []),
         ("b", "CONFLICT (modify/delete): b deleted in ours-9 and modified in in/theirs-9. Version in/theirs-9 of b left in tree.", [], [])], ["b", "b"], {}),
    "a file and a folder": (
        ({"x": A}, {"x": f"{A}more\n"}, {"x/in": "1\n"}),
        [("x~HEAD", "CONFLICT (file/directory): directory in the way of x from ours-10; moving it to x~HEAD instead.", [], []),
         ("x~HEAD", "CONFLICT (modify/delete): x~HEAD deleted in in/theirs-10 and modified in ours-10. Version ours-10 of x~HEAD left in tree.", [], [])],
        ["x~HEAD", "x~HEAD"], {}),
    "another name that is a folder now, and gone": (
        ({"a": A, "b/in": "1\n"}, {"b/in": "1\n", "b/n": "2\n"}, {"b": A}),
        [("b~in_theirs-11", "CONFLICT (rename/delete): a renamed to b in in/theirs-11, but deleted in ours-11.", [], []),
         ("b~in_theirs-11", "CONFLICT (file/directory): directory in the way of b from in/theirs-11; moving it to b~in_theirs-11 instead.", [], [])],
        ["b~in_theirs-11", "b~in_theirs-11"], {}),
    "a file and a link": (
        ({}, {"x": "file\n"}, {"x": (LINK, "k")}),
        [("x", "CONFLICT (distinct types): x had different types on each side; renamed one of them so each can be recorded somewhere. See also x~HEAD.", [], [])], ["x"], {}),
    "two links": (({"x": (LINK, "a")}, {"x": (LINK, "b")}, {"x": (LINK, "c")}), [("x", LINELESS, [], [])], ["x"], {}),
    "two pictures": (({"x": b"\0a"}, {"x": b"\0b"}, {"x": b"\0c"}), [("x", LINELESS, [], [])], ["x"], {}),
    "a nested repository": (
        ({"lib": (NESTED, "1" * 40)}, {"lib": (NESTED, "2" * 40)}, {"lib": (NESTED, "3" * 40)}), [("lib", "Failed to merge submodule lib", [], [])], ["lib"], {}),
    "a list that a tool writes, and gone": (
        ({LOCK: "{\n1\n}\n"}, {"k": "k\n"}, {LOCK: "{\n2\n}\n"}),
        [(LOCK, f"CONFLICT (modify/delete): {LOCK} deleted in ours-16 and modified in in/theirs-16. Version in/theirs-16 of {LOCK} left in tree.", [], [])], [LOCK], {}),
    "a file that would follow its folder to where a file stands": (
        ({"a/x": A}, {"x": A}, {"a/x/y/in": "1\n", "a/y": "2\n"}),
        [("x/y/in", f"CONFLICT (file location): a/x/y/in added in in/theirs-17 inside a directory that was renamed in ours-17, suggesting it should perhaps be moved to "
          f"x/y/in. {FAILS}", [], ["added a/x/y/in"]),
         ("y", "CONFLICT (file location): a/y added in in/theirs-17 inside a directory that was renamed in ours-17, suggesting it should perhaps be moved to y.",
          ["a/x is now x"], ["added a/y"]),
         ("x", "CONFLICT (rename/delete): a/x renamed to x in ours-17, but deleted in in/theirs-17.", [], [])], ["x"], {"x/y/in": ["a/x/y/in"], "y": ["a/y"]}),
    "a file that would follow its folder and is gone": (
        ({"a/f": A, "a/x/x": B}, {"a/x": B, "new/f": (LINK, "k")}, {"new/f": A}),
        [("new/x", f"CONFLICT (file location): a/x/x renamed to a/x in ours-18, inside a directory that was renamed in in/theirs-18, suggesting it should perhaps be moved to "
          f"new/x. {FAILS}", ["a/x/x is now a/x"], ["deleted a/x/x", "a/f is now new/f"]),
         ("a/x", "CONFLICT (rename/delete): a/x/x renamed to a/x in ours-18, but deleted in in/theirs-18.", [], []),
         ("new/f", "CONFLICT (rename/delete): a/f renamed to new/f in in/theirs-18, but deleted in ours-18.", [], []),
         ("new/f", "CONFLICT (distinct types): new/f had different types on each side; renamed one of them so each can be recorded somewhere. See also "
          "new/f~in_theirs-18.", [], [])], ["a/x", "new/f", "new/f"], {}),
    "nothing, though Git speaks of a clash": (({"x": A, "m": B}, {"x/m": B}, {"x": A, "m": f"{B}more\n"}), [], [], {}),
    "nothing": (({"a": A, "k": "k\n"}, {"a": A, "k": "2\n"}, {"a": f"{A}more\n", "k": "k\n"}), [], [], {}),
    "a file that would follow its folder to where a folder stands": (
        ({"a/n": A, "a/x/f": B}, {"a/n": A, "a/x": "1\n"}, {"b/n": A, "b/x/f": B}),
        [("b/x~HEAD", f"CONFLICT (file location): a/x added in ours-21 inside a directory that was renamed in in/theirs-21, suggesting it should perhaps be moved to b/x. {FAILS}",
          ["added a/x", "deleted a/x/f"], ["a/x/f is now b/x/f", "a/n is now b/n"]),
         ("b/x/f", "CONFLICT (rename/delete): a/x/f renamed to b/x/f in in/theirs-21, but deleted in ours-21.", [], [])], ["b/x/f"], {"b/x~HEAD": ["a/x"]}),
    "a clash that Git calls settled, beside one that it leaves": (
        ({**ONE, "old": A, "k": "k\n"}, {**ONE, "new": OURS, "k": "1\n"}, {**ONE, "old": THEIRS, "new": OURS, "k": "2\n"}),
        [("new", f"{COLLIDES} {PASSES}", ["old is now new"], ["added new", "changed old"]), ("old", f"{LINELESS} {PASSES}", ["old is now new"], ["changed old"]),
         ("k", "", ["1"], ["2"])], ["k"], {"new": ["new"]}),
    "a folder that went two ways, beside a file with its name": (
        ({"old/a": A, "old/b": B}, {"old/a": A, "old/b": B, "old/n": "1\n"}, {"one/a": A, "other/b": B, "old": "2\n"}),
        [("old", SPLIT, ["added old/n"], ["added old", "old/a is now one/a", "old/b is now other/b"]),
         ("old~in_theirs-23", "CONFLICT (file/directory): directory in the way of old from in/theirs-23; moving it to old~in_theirs-23 instead.", [], [])],
        ["old~in_theirs-23"], {"old": ["old/n"]}),
    "a folder that went two ways in another one, and a file that got a name in it": (
        ({"up/old/a": A, "up/old/b": B, "up/k": "k\n", "x": C}, {"up/old/a": A, "up/old/b": B, "up/old/x": C, "up/k": "1\n"},
         {"up/one/a": A, "up/other/b": B, "up/k": "k\n", "up/m": "2\n", "x": C}),
        [("up/old", SPLIT.replace(" old ", " up/old "), ["x is now up/old/x"], ["up/old/a is now up/one/a", "up/old/b is now up/other/b"])], [], {"up/old": ["up/old/x"]}),
    "a picture and a folder": (
        ({"x": b"\0a"}, {"x": b"\0b"}, {"x/in": "1\n"}),
        [("x~HEAD", "CONFLICT (file/directory): directory in the way of x from ours-25; moving it to x~HEAD instead.", [], []),
         ("x~HEAD", "CONFLICT (modify/delete): x~HEAD deleted in in/theirs-25 and modified in ours-25. Version ours-25 of x~HEAD left in tree.", [], [])],
        ["x~HEAD", "x~HEAD"], {}),
    "a link and a folder": (
        ({"y": (LINK, "to/k")}, {"x": (LINK, "to/k")}, {"x/in": "1\n"}),
        [("x~HEAD", "CONFLICT (rename/delete): y renamed to x in ours-26, but deleted in in/theirs-26.", [], []),
         ("x~HEAD", "CONFLICT (file/directory): directory in the way of x from ours-26; moving it to x~HEAD instead.", [], [])], ["x~HEAD", "x~HEAD"], {}),
    "a file that Git writes otherwise than it keeps it, and gone": (
        ({".gitattributes": "x ident\n", "x": f"$Id$\n{A}"}, {".gitattributes": "x ident\n", "x": f"$Id$\n{A}more\n"}, {".gitattributes": "x ident\n"}),
        [("x", "CONFLICT (modify/delete): x deleted in in/theirs-27 and modified in ours-27. Version ours-27 of x left in tree.", [], [])], ["x"], {}),
    "two files that get one name": (
        ({"a": LONG, "b": "1\n2\n"}, {"a": LONG, "x": "1\n2\n"}, {"b": "1\n2\n", "x": LONG}), [("x", "", ["1", "2"], [*LONG.splitlines()])], ["x"], {}),
}


@pytest.fixture(scope="module")
def shop(tmp_path_factory):
    root = tmp_path_factory.mktemp("trial").resolve() / "shop"
    commits(root, *(case for case, *_ in CASES.values()))
    return root


@pytest.fixture(scope="module")
def copy(forge, shop):
    """The copy in which merges are rehearsed."""
    with forge.rehearsal.scratch(shop, os.environ) as opened:
        yield opened


def rehearsed(forge, root: Path, copy, number: int) -> list[str]:
    ours, theirs = git(root, "rev-parse", f"ours-{number}", f"in/theirs-{number}").split()
    forge.rehearsal._git(*copy, "checkout", "--force", "--detach", ours)
    return forge.rehearsal.merge(*copy, theirs)


@pytest.mark.parametrize("number", range(len(CASES)), ids=CASES)
def test_every_way_in_which_git_stops(forge, shop, copy, number):
    _, before, clashing, aside = [*CASES.values()][number]
    clean(shop, number)
    planned = forge.pr_conflicts.check(shop, f"in/theirs-{number}")
    with forge.merge_case.opened(shop) as own:
        trial = tried(forge, own, number)
    stops, said, left = merged(shop, number, trial.needs)
    if any(FAILS in text for _, text, *_ in before) and not trial.fails:
        pytest.skip("This Git gets to the end of that merge by itself.")
    assert not wrong(trial, stops, said, left) and planned["clashing"] == trial.over()
    told = [(clash["path"], clash["text"], *(side["lines"] for side in clash["sides"])) for clash in planned["clashes"]]
    assert [(path, text[:len(start)], *lines) for (path, text, *lines), (_, start, *_) in zip(told, before)] == before and len(told) == len(before), told
    for clash in planned["clashes"]:  # Of the file in x/y ours never knew: it only moved what is two folders above it.
        ours, theirs = ([line.split(" ", 1)[1] for line in side["commits"]] for side in clash["sides"])
        assert theirs == [f"in/theirs-{number}"] and ours == ([] if clash["path"] == "x/y/in" else [f"ours-{number}"])
    ahead = rehearsed(forge, shop, copy, number)
    assert left | aside.keys() <= {*planned["clashing"]} and stops == bool(planned["clashing"]) == bool(ahead) and "~" not in "".join(ahead)
    assert planned["next_action"].startswith(f"Run `{shlex.join(['git', *trial.needs, 'merge', '--no-commit', f'in/theirs-{number}'])}`" if stops else "It merges without a clash.")
    if not stops:
        return
    found = forge.pr_conflicts.check(shop)
    assert found["state"] == ("open" if clashing else "settled") and sorted(clash["path"] for clash in found["clashes"]) == clashing
    assert {finding["path"]: finding["quoted"] for finding in found["findings"]} == aside and not found["strays"], "of a clash nothing else is told as long as it is one"
    assert {*forge.merge_trial.stopped(shop, f"in/theirs-{number}")} == {*trial.over(trial.unmerged)}
    if "lib" not in trial.unmerged:  # Nothing is checked out there that could be added.
        git(shop, "add", "-A")
        git(shop, "commit", "-qm", "as it is")
        assert forge.merge_trial.by_hand(shop, "HEAD"), "somebody let it stand"


def test_a_checkout_that_keeps_no_modes(forge, tmp_path):
    """On Windows nobody had a hand in a file that one side took away and the other only made executable."""
    root, files = tmp_path / "shop", {"empty.txt": "", "logo.png": b"\0a", "run": A}
    commits(root, ({**files, "k": "k\n"}, {"k": "k\n"}, {"k": "k\n", **{name: (PROGRAM, held) for name, held in files.items()}}))
    clean(root, 0)
    git(root, "config", "core.fileMode", "false")
    assert merged(root, 0, ())[2] == files.keys()
    found = forge.pr_conflicts.check(root)
    assert [clash["path"] for clash in found["clashes"]] == [*files] and not found["findings"]
    (root / "logo.png").write_bytes(b"\0b")
    assert {finding["path"] for finding in forge.pr_conflicts.check(root)["findings"]} == {"logo.png"}, "but in this one"


@pytest.mark.parametrize(("theirs", "state", "says", "then"), (
    ({"old": THEIRS, "new": ""}, "open", [], ["in/theirs-0 added it, and another file has its name now"]),
    ({**ONE, "old": THEIRS, "new": OURS}, "settled", [f"{COLLIDES} {PASSES} Still as Git left it"], [])), ids=("conflict markers in the commit", "a version less"))
def test_a_clash_that_git_goes_through(forge, tmp_path, theirs, state, says, then):
    """It is named before the merge and after it, until somebody changes what Git made of it, and none of nicodeen's own merges goes through it."""
    root, more = tmp_path / "shop", {name: held for name, held in theirs.items() if name in ONE}
    commits(root, ({**more, "old": A}, {**more, "new": OURS}, theirs))
    clean(root, 0)
    planned = forge.pr_conflicts.check(root, "in/theirs-0")
    assert planned["clashing"] == ["new", "old"] and planned["clashes"][0]["text"] == f"{COLLIDES} {PASSES}"
    assert planned["next_action"].startswith("Run `git merge --no-commit in/theirs-0`")
    with forge.rehearsal.scratch(root, os.environ) as copy, pytest.raises(ValueError) as refused:
        rehearsed(forge, root, copy, 0)
    assert str(refused.value) == f"Git can't be trusted with that merge: {COLLIDES} {PASSES} Merge it by hand."
    assert merged(root, 0, ()) == (False, [COLLIDES], set())
    found = forge.pr_conflicts.check(root)
    assert found["state"] == state and [finding["text"] for finding in found["findings"]] == says
    (root / "new").write_bytes(A.replace("a 3\n", "ours\ntheirs\n").encode())
    found = forge.pr_conflicts.check(root)
    assert found["state"] == "settled" and [finding["text"] for finding in found["findings"]] == then


def test_what_is_still_at_the_old_place_is_named_until_it_moves(forge, tmp_path):
    """Also when somebody writes in it, which would do for a clash that Git calls settled."""
    root = tmp_path / "shop"
    commits(root, ({**ONE, "old": A, "up/a": B, "up/b": C}, {**ONE, "new": OURS, "up/a": B, "up/b": C, "up/n": "1\n"},
                   {**ONE, "old": THEIRS, "new": OURS, "one/a": B, "other/b": C}))
    clean(root, 0)
    assert merged(root, 0, ())[0]
    for left in ({"new": ["new"], "up": ["up/n"]}, {"up": ["up/n"]}, {}):
        assert {finding["path"]: finding["quoted"] for finding in forge.pr_conflicts.check(root)["findings"] if finding["kind"] == "left"} == left
        if "new" in left:
            for name in ("new", "up/n"):
                (root / name).write_text("ours, theirs\n")
        elif left:
            (root / "up/n").rename(root / "one/n")
        git(root, "add", "-A")


def test_a_file_that_an_older_git_loses(forge, tmp_path):
    """It says so and goes through; the one of today stops. Either way it is named, and what nicodeen merges by itself holds what both sides wrote."""
    root = tmp_path / "shop"
    commits(root, ({"a/x": C, "b/f": A, "b/k": B}, {"b/x": C, "b/f": OURS, "b/k": B}, {"a/x": C, "a/f": A.replace("a 9\n", "theirs\n"), "b/k": B}))
    clean(root, 0)
    planned = forge.pr_conflicts.check(root, "in/theirs-0")
    assert "b/f" in planned["clashing"] and planned["clashes"][0]["text"].startswith("CONFLICT (file location): b/f renamed to a/f in in/theirs-0")
    with forge.rehearsal.scratch(root, os.environ) as copy:
        assert rehearsed(forge, root, copy, 0) or {"ours", "theirs"} <= {*git(copy[0], "grep", "-h", "", "HEAD").splitlines()}
    stops = merged(root, 0, ())[0]
    assert stops != ("-c merge.directoryRenames=false" in planned["next_action"])


def test_a_trial_that_looks_clean_and_a_merge_that_breaks_off(forge, tmp_path):
    """Git moves a file after its folder to where a folder stood, and has no version of it then."""
    root = tmp_path / "shop"
    commits(root, ({"b/k": A, "b/y/f": B}, {"b/k": A, "b/y": "mine\n"}, {"a/k": A}))
    git(root, "config", "merge.directoryRenames", "true")
    clean(root, 0)
    planned = forge.pr_conflicts.check(root, "in/theirs-0")
    if not planned["clashing"]:
        assert not merged(root, 0, ())[0]
        pytest.skip("This Git gets to the end of that merge by itself.")
    assert planned["clashing"] == ["a/y", "b/y"] and [clash["text"] for clash in planned["clashes"]] == [
        f"Path updated: b/y added in ours-0 inside a directory that was renamed in in/theirs-0; moving it to a/y. {FAILS}"]
    assert [side["lines"] for side in planned["clashes"][0]["sides"]] == [["added b/y", "deleted b/y/f"], ["deleted b/y/f", "b/k is now a/k"]]
    assert planned["next_action"].startswith("Run `git -c merge.directoryRenames=false merge --no-commit in/theirs-0`")
    with forge.rehearsal.scratch(root, os.environ) as copy:
        assert rehearsed(forge, root, copy, 0) == ["a/y", "b/y"], "Git says nothing of it then"
    assert not merged(root, 0, ("-c", "merge.directoryRenames=false"))[0]
    assert [(finding["path"], finding["quoted"]) for finding in forge.pr_conflicts.check(root)["findings"]] == [("a/y", ["b/y"])]


def test_a_merge_at_which_git_breaks_off_by_itself(forge, tmp_path, monkeypatch):
    """The trial breaks off as the merge would. What gets Git through is tried and named, and where nothing does, no command merges."""
    root = tmp_path / "shop"
    commits(root, MOVED, tuple({**files, "k": f"{number}\n"} for number, files in enumerate(MOVED)))
    clean(root, 0)
    run, stay, works = forge.merge_case.Git.run, ("-c", "merge.directoryRenames=false"), [True]
    broken = subprocess.CompletedProcess((), -6, b"", b"git: merge-ort.c:3989: process_entry: Assertion `ci' failed.")
    monkeypatch.setattr(forge.merge_case.Git, "run", lambda self, *args, **rest: broken if "merge-tree" in args and not (works[0] and args[:2] == stay) else run(self, *args, **rest))
    planned = forge.pr_conflicts.check(root, "in/theirs-0")
    assert planned["clashing"] == ["."] and planned["next_action"].startswith("Run `git -c merge.directoryRenames=false merge --no-commit in/theirs-0`")
    assert [clash["text"] for clash in planned["clashes"]] == [f"git: merge-ort.c:3989: process_entry: Assertion `ci' failed. {FAILS}"]
    assert forge.merge_trial.ahead(root, "in/theirs-0", "main") == ["."]
    with pytest.raises(ValueError, match=r"halfway, unless each file stays where it is when its folder moves\. Merge it by hand\.$"):
        forge.merge_trial.needs(root, "in/theirs-0")  # Nobody knows which files that leaves behind.
    clean(root, 1)
    planned = forge.pr_conflicts.check(root, "in/theirs-1")
    assert planned["clashing"] == ["k"] and [clash["path"] for clash in planned["clashes"]] == [".", "k"]
    clean(root, 0)
    works[0] = False
    with pytest.raises(ValueError, match=r"Git could not try the merge: git: merge-ort.c:3989: .* its merge breaks off halfway\.$"):
        forge.pr_conflicts.check(root, "in/theirs-0")
    with pytest.raises(ValueError, match=r"can't be trusted with that merge: git: merge-ort.c:3989: .* halfway\. Merge it by hand\."):
        forge.merge_trial.needs(root, "in/theirs-0")
    works[0] = True
    assert not merged(root, 0, stay)[0] and not forge.merge_trial.by_hand(root, "HEAD")


# Histories drawn at random

FOLDERS, NAMES, FEW = ("", "a/", "b/", "c/", "a/x/", "b/y/"), ("f1", "f2", "n", "x", "y", "p.png"), ("", "x", "y", "}", "z = 1")


def drawn(seed: int) -> tuple[Files, Files, Files]:
    """Where two sides part and what each makes of it: files that change, come, go, get another name or mode, and folders that move as one, in parts or together."""
    chance = random.Random(seed)

    def text() -> str:
        if chance.random() < .3:  # Few kinds of lines, so that many places look alike.
            return "".join(f"{chance.choice(FEW)}\n" for _ in range(chance.randrange(10)))
        word = f"{chance.choice('klmnopqr')}{chance.randrange(40)}"  # Lines of its own, so that Git finds it under another name.
        return "".join(f"{word} {number}\n" for number in range(chance.choice((6, 14))))

    def held(name: str) -> Held:
        return b"\0" + chance.randbytes(40) if name.endswith(".png") else (LINK, chance.choice("km")) if chance.random() < .05 else text()

    def edited(held: Held) -> Held:
        if isinstance(held, bytes):
            return held[:-1] + chance.randbytes(1)
        mode, body = held if isinstance(held, tuple) else ("100644", held)
        if mode == LINK:
            return LINK, chance.choice("kmn")
        lines = body.splitlines(True)
        for _ in range(chance.randrange(1, 4)):
            at = chance.randrange(len(lines) + 1)
            lines[at:at + chance.randrange(2)] = [f"{chance.choice(FEW)}\n" for _ in range(chance.randrange(3))]
        return mode, "".join(lines)

    def put(files: dict[str, Held], name: str, held: Held) -> None:
        """A file under a name, which takes away what stands in its way."""
        for other in [other for other in files if other.startswith(f"{name}/") or name.startswith(f"{other}/")]:
            del files[other]
        files[name] = held

    def spot() -> str:
        return chance.choice(FOLDERS) + chance.choice(NAMES)

    def move(files: dict[str, Held]) -> None:
        folders = sorted({f"{name.rpartition('/')[0]}/" for name in files if "/" in name}) or [""]
        old = chance.sample(folders, min(len(folders), chance.choice((1, 1, 2))))
        new = [chance.choice((*FOLDERS, "one/", "two/")) for _ in range(chance.choice((1, 1, 2, 3)))]
        for number, name in enumerate(name for name in sorted(files) if name.startswith(tuple(old))):
            if name in files:
                put(files, new[number % len(new)] + name.removeprefix(next(folder for folder in old if name.startswith(folder))), files.pop(name))

    def side() -> dict[str, Held]:
        files = dict(start)
        for _ in range(chance.randrange(1, 5)):
            how, name = chance.choices(("edit", "add", "rename", "mode", "delete", "move", "into"), (6, 6, 4, 1, 2, 9, 1))[0], chance.choice(sorted(files))
            if how == "move":
                move(files)
            elif how == "edit":
                files[name] = edited(files[name])
            elif how == "rename":
                put(files, spot(), files.pop(name))
            elif how == "mode" and isinstance(files[name], str):
                files[name] = PROGRAM, files[name]
            elif how == "into":
                put(files, f"{name}/in", text())
            elif how == "delete" and len(files) > 1:
                del files[name]
            else:
                put(files, name := spot(), held(name))
        return files

    start: dict[str, Held] = {}
    for _ in range(chance.randrange(2, 7)):
        put(start, name := spot(), held(name))
    return start, side(), side()


def test_histories_drawn_at_random(forge, tmp_path):
    """Git goes through wherever nothing is named, and stops over just what is named, before the merge and while it is open."""
    root, count = tmp_path / "shop", 60
    commits(root, *map(drawn, range(count)))
    found, seen = {}, Counter()
    with forge.merge_case.opened(root) as own:
        for number in range(count):
            clean(root, number)
            trial = tried(forge, own, number)
            real = merged(root, number, trial.needs)
            seen.update([real[0], *(["aside"] if any(stop.stays is not None for stop in trial.stops) else []), *(["fails"] if trial.fails else [])])
            if faults := wrong(trial, *real):
                found[number] = faults
            elif not real[0] and forge.merge_trial.by_hand(root, "HEAD") != bool(trial.over(())):
                found[number] = ["whether somebody had a hand in it"]
            elif real[0] and {*forge.merge_trial.stopped(root, f"in/theirs-{number}")} != {*trial.over(trial.unmerged)}:
                found[number] = ["what the open merge stopped over"]
    assert not found and min(seen[True], seen[False]) > count // 5 and seen["aside"] > 1, (found, seen)


# What people set, and what Git can't say

# With `diff.algorithm=patience`, two changes of these lines overlap, which else stand apart.
LINES = """} } { a(); } b(); if(x){ } return; if(x){ if(x){ if(x){ if(x){
} } if(x){ a(); } if(x){ } return; if(x){ if(x){ if(x){ if(x){ return; { a(); }
return; } { a(); a(); } b(); if(x){ } return; if(x){ return; if(x){ if(x){ if(x){"""
MOVED = {"old/a": A}, {"old/a": A, "old/n": "1\n"}, {"new/a": A}
ENDS, BOTH = {"g": "g\n", ".gitattributes": "f text\n"}, ({"a": "1\n"}, {"a": "1\nours\n"}, {"a": "1\ntheirs\n"})
SETTINGS = {
    # What stands where the sides part and what either makes of it, whether Git's merge stops there, what somebody set, and whether it stops with that.
    "a new file follows its folder": (MOVED, True, "[merge]\ndirectoryRenames = true", False),
    "a new file stays": (MOVED, True, "[merge]\ndirectoryRenames = false", False),
    "no other names": (({"a": A}, {"b": A}, {"a": f"{A}more\n"}), False, "[merge]\nrenames = false", True),
    "other names of a few files": (
        ({"a": A, "b": B}, {"x": f"{A}1\n", "y": f"{B}1\n"}, {"a": f"0\n{A}", "b": f"0\n{B}"}), False, "[merge]\nrenameLimit = 1", True),
    "other ends of lines": (
        ({**ENDS, "f": b"1\r\n2\r\n3\r\n"}, {**ENDS, "f": "1\n2\n3\n"}, {**ENDS, "f": b"1\r\ntwo\r\n3\r\n"}), True, "[merge]\nrenormalize", False),
    "both versions": (BOTH, True, "[merge]\ndefault = union", False),
    "what stood there before": (tuple({"f": "".join(f"{word}\n" for word in words)} for words in ("b}aa", "bb}}a", "}b}a")), False, "[merge]\nconflictStyle = diff3", True),
    "a way to compare": (tuple({"f": "".join(f"{word}\n" for word in line.split())} for line in LINES.splitlines()), False, "[diff]\nalgorithm = patience", True),
}


@pytest.mark.parametrize("which", SETTINGS)
def test_what_people_set_decides_where_a_merge_stops(forge, tmp_path, which):
    """Also in the copy where merges are rehearsed, which knows nothing else that they set."""
    case, usually, setting, then = SETTINGS[which]
    root = tmp_path / "shop"
    commits(root, case, case)
    for number, expected in enumerate((usually, then)):
        if number:
            with (root / ".git/config").open("a") as config:
                config.write(f"{setting}\n")
        clean(root, number)
        with forge.rehearsal.scratch(root, os.environ) as copy:
            said = forge.pr_conflicts.check(root, f"in/theirs-{number}")["clashing"], rehearsed(forge, root, copy, number)
        stops = merged(root, number, ())[0]
        assert [bool(names) for names in said] == [stops] * 2, said
        if stops != expected:
            assert number
            pytest.skip("This Git's own merge doesn't follow that.")


@pytest.mark.parametrize(("name", "value", "named"), (
    ("branch.ours-0.mergeOptions", "--no-ff -Xno-renames", True), ("branch.ours-0.mergeOptions", "--no-ff", False), ("branch.other.mergeOptions", "-s ours", False),
    ("pull.twohead", "resolve", True), ("pull.twohead", "ort", False)))
def test_a_setting_that_no_trial_follows_is_named(forge, tmp_path, name, value, named):
    root = tmp_path / "shop"
    commits(root, ({"a": A, "k": "k\n"}, {"a": A, "k": "1\n"}, {"b": A, "k": "k\n"}))
    clean(root, 0)
    git(root, "config", name, value)
    unless = f", unless your setting `{name.replace('O', 'o')} = {value}` changes that, which was not tried" if named else ""
    assert forge.pr_conflicts.check(root, "in/theirs-0")["next_action"].startswith(f"It merges without a clash{unless}. Merge in/theirs-0, then run")


@pytest.mark.parametrize("where", ("shop/.git/info/attributes", "attributes", "shop/.git/more"))
def test_attributes_that_no_commit_holds(forge, tmp_path, where):
    """A merge goes by them, and so does the copy where merges are rehearsed."""
    root = tmp_path / "shop"
    commits(root, BOTH)
    clean(root, 0)
    git(root, "config", "core.attributesFile", ".git/more" if where.endswith("more") else (tmp_path / "attributes").as_posix())
    (tmp_path / where).write_text("* merge=union\n")
    with forge.rehearsal.scratch(root, os.environ) as copy:
        assert not forge.pr_conflicts.check(root, "in/theirs-0")["clashing"] and not rehearsed(forge, root, copy, 0) and not merged(root, 0, ())[0]


def test_what_git_says_of_older_merges_is_no_clash_of_this_one(forge, tmp_path, monkeypatch):
    """Where each side took the other in before, Git first joins the points where they part. Told to say everything, it speaks of that too."""
    def text(line: str, *more: str) -> str:
        return A.replace("a 4\n", f"{line}\n") + "".join(more)

    root = tmp_path / "shop"
    commits(root, ({"a": A, "k": "k\n"}, {"a": text("one"), "k": "k\n"}, {"a": text("other"), "k": "k\n"}))
    was = {name: git(root, "rev-parse", name).strip() for name in ("ours-0", "in/theirs-0")}
    for name, parents, files in (("ours-0", [*was.values()], {"a": text("both"), "k": "ours\n"}), ("in/theirs-0", [*was.values()][::-1], {"a": text("both", "more\n"), "k": "theirs\n"})):
        for file, body in files.items():
            (root / file).write_bytes(body.encode())
        git(root, "add", "-A")
        tree = git(root, "write-tree").strip()
        git(root, "update-ref", f"refs/heads/{name}", git(root, "commit-tree", tree, *(word for parent in parents for word in ("-p", parent)), "-m", name).strip())
    git(root, "config", "merge.verbosity", "5")
    monkeypatch.setenv("GIT_MERGE_VERBOSITY", "5")
    clean(root, 0)
    planned = forge.pr_conflicts.check(root, "in/theirs-0")
    assert planned["clashing"] == ["k"] == [clash["path"] for clash in planned["clashes"]]
    assert merged(root, 0, ())[2] == {"k"} and [clash["path"] for clash in forge.pr_conflicts.check(root)["clashes"]] == ["k"]


def test_a_git_that_cannot_say(forge, tmp_path, monkeypatch):
    """One from before 2.38 tries no merge, and one to come may stop over something that it has no words for."""
    root = tmp_path / "shop"
    commits(root, *(CASES[name][0] for name in ("a folder that went two ways", "marks too short to know", "two pictures", "another name, and gone")))
    clean(root, 2)
    merged(root, 2, ())
    pictures = forge.pr_conflicts.check(root)
    clean(root, 1)
    assert merged(root, 1, ())[0]
    run, answers = forge.merge_case.Git.run, {"code": 129, "out": b"", "err": b"usage: git merge-tree <base>"}
    monkeypatch.setattr(forge.merge_case.Git, "run", lambda self, *args, **rest: subprocess.CompletedProcess(args, answers["code"], answers["out"], answers["err"])
                        if "merge-tree" in args else run(self, *args, **rest))
    assert forge.merge_trial.stopped(root, "in/theirs-1") == ["a"] and forge.merge_trial.needs(root, "in/theirs-1") == ((), [])
    with pytest.raises(ValueError, match=r"needs Git 2.38. Run `git merge --no-commit --no-ff main`, then this again"):
        forge.merge_trial.ahead(root, "in/theirs-0", "main")
    assert forge.merge_trial.by_hand(root, "HEAD"), "it may be"
    clean(root, 2)
    merged(root, 2, ())
    assert [clash["path"] for clash in pictures["clashes"]] == ["x"] and not pictures["findings"] and not (found := forge.pr_conflicts.check(root))["clashes"]
    assert [finding["text"] for finding in found["findings"]] == ["both sides changed it, and the version from in/theirs-2 is out"]
    clean(root, 3)
    assert merged(root, 3, ())[2] == {"b"} and not (found := forge.pr_conflicts.check(root))["findings"]
    assert found["state"] == "open" and [(clash["path"], clash["text"]) for clash in found["clashes"]] == [("b", "Git leaves it unmerged.")]
    (root / "b").write_text("something else\n")
    assert forge.pr_conflicts.check(root)["findings"] and not forge.pr_conflicts.check(root)["clashes"]
    clean(root, 2)
    merged(root, 2, ())
    answers.update(code=1, out=git(root, "rev-parse", "HEAD^{tree}").strip().encode() + b"\0\0")
    with pytest.raises(ValueError, match="Git would stop this merge, and doesn't say over what"):
        forge.merge_trial.ahead(root, "in/theirs-0", "main")
    answers["out"] += b"1\0lib\0CONFLICT (of a new kind)\0CONFLICT (new): lib is odd\0Recursive merging with submodules currently only supports trivial cases.\n"
    assert forge.merge_trial.ahead(root, "in/theirs-0", "main") == ["lib"]

    def breaks(self, *args, **rest):
        raise forge.integrity.IntegrityError("timeout", "Git needs too long")
    monkeypatch.setattr(forge.merge_case.Git, "run", breaks)
    with pytest.raises(ValueError, match="Git needs too long"):
        forge.merge_trial.ahead(root, "in/theirs-0", "main")
