"""Saved states: what undo puts back, what it leaves alone, and that nothing unsaved is ever lost."""

import io
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from forge_test_helpers import MANUAL_WAIVER, SCRIPT, run_raw
from runtime_support import load_runtime
from test_compact_plan import SECTION, invoke
from test_workflow_admission import two_sections

POSIX = pytest.mark.skipif(os.name != "posix", reason="POSIX permissions and links")
CLOSABLE = pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0, reason="needs a folder or file this user cannot open")


@pytest.fixture
def forge():
    return load_runtime(SCRIPT)


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout


def write(root, files):
    for name, body in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode())


def disk(root):
    """Every file and link outside Git's and nicodeen's folders, with its bytes."""
    found = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if name.startswith(".git/") or ".nicodeen" in path.parts:
            continue
        if path.is_symlink():
            found[name] = os.readlink(path)
        elif path.is_file():
            found[name] = path.read_bytes()
    return found


@pytest.fixture(params=["git", "plain"])
def project(request, tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    write(root, {"src/a.txt": "one\n", "src/b.txt": "keep\n", ".env": "KEY=1\n", ".gitignore": ".env\n*.log\nbuild/\n",
                 "build/out.js": "built"})
    if request.param == "git":
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "first")
    return root


@pytest.fixture
def repo(project):
    if not (project / ".git").is_dir():
        pytest.skip("needs a repository")
    return project


def hook(forge, monkeypatch, capsys, name, root, event, code=0):
    """One host event, as the installed hook gets it; returns what it said on stderr."""
    event = {"session_id": "s1", "cwd": str(root), **event}
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(event).encode())))
    assert forge.entrypoint.main(["hooks", "run", name, "--host", "claude", "--target-dir", str(root)]) == code
    said = capsys.readouterr()
    assert not said.out  # An answer would reach the model or hold up the call.
    return said.err


@pytest.fixture
def prompt(forge, monkeypatch, capsys, project):
    return lambda text="go on", session="s1", code=0: hook(
        forge, monkeypatch, capsys, "undo", project,
        {"hook_event_name": "UserPromptSubmit", "prompt": text, "session_id": session}, code)


@pytest.fixture
def command(forge, monkeypatch, capsys, project):
    return lambda text: hook(forge, monkeypatch, capsys, "undo-command", project, {
        "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": text}})


@pytest.fixture
def undo(forge, capsys, project):
    def run(*args, code=0):
        capsys.readouterr()
        assert forge.entrypoint.main(["undo", *args, "--target-dir", str(project)]) == code
        return json.loads(capsys.readouterr().out)
    return run


def alone(name):
    """One path that undo leaves as it is, as an answer gives it by the reason."""
    return {"files": 1, "first": [name]}


def age(store, days):
    """Make the states, and all content, as old as if saved days ago."""
    past = time.time() - days * 86400
    for path in (store.folder / "objects").rglob("*"):
        if path.is_file():
            path.chmod(0o600)
            os.utime(path, (past, past))
    saved = json.loads(store.log.read_text(encoding="utf-8"))
    for state in saved["states"]:
        state["at"] = datetime.fromtimestamp(past, timezone.utc).isoformat(timespec="seconds")
    store.log.write_text(json.dumps(saved), encoding="utf-8")


def lose(store, body, left=0):
    """Take one content out of the store, or all but its first bytes, as a damaged disk may."""
    for pack in list((store.folder / "objects/pack").glob("*.pack")):
        data = pack.read_bytes()
        for part in list(pack.parent.glob(f"{pack.stem}.*")):
            part.chmod(0o600)
            part.unlink()
        store.git("unpack-objects", "-q", data=data)
    blob = store.word("hash-object", "--stdin", data=body)
    path = store.folder / "objects" / blob[:2] / blob[2:]
    path.chmod(0o600)
    some = path.read_bytes()[:left]
    path.write_bytes(some) if some else path.unlink()


def test_a_turn_can_be_undone_and_the_undo_taken_back(project, prompt, undo):
    before = disk(project)
    prompt("make a two")
    write(project, {"src/a.txt": "two\n", "src/new/deep.txt": "new\n"})
    (project / "src/b.txt").unlink()
    after = disk(project)
    prompt("undo that")
    shown = undo("show")
    assert (shown["changed"], shown["back"], shown["removed"]) == (["src/a.txt"], ["src/b.txt"], ["src/new/deep.txt"])
    assert disk(project) == after and not shown["applied"]
    done = undo("restore")
    assert done["state"]["label"] == "make a two" and disk(project) == before and not (project / "src/new").exists()
    assert undo("restore", str(done["saved_before"]))["applied"] and disk(project) == after


def test_the_project_git_is_untouched(repo, prompt, undo):
    write(repo, {"src/a.txt": "staged\n", "src/c.txt": "added\n"})
    git(repo, "add", "-A")
    write(repo, {"src/a.txt": "and changed\n"})
    index, refs = (repo / ".git/index").read_bytes(), git(repo, "for-each-ref")
    prompt("change more")
    write(repo, {"src/a.txt": "more\n"})
    undo("restore")
    assert (repo / "src/a.txt").read_bytes() == b"and changed\n"
    assert (repo / ".git/index").read_bytes() == index
    assert git(repo, "for-each-ref") == refs and not git(repo, "stash", "list") and git(repo, "log", "--oneline").count("\n") == 1
    git(repo, "clean", "-fdxq")
    assert undo("list")["states"]  # The states are out of reach of git clean.


def test_each_undo_goes_one_turn_further_back(project, prompt, undo):
    for text in ("two", "three"):
        prompt(f"make it {text}")
        write(project, {"src/a.txt": f"{text}\n"})
    prompt("undo that")
    assert undo("restore")["state"]["label"] == "make it three" and (project / "src/a.txt").read_text() == "two\n"
    prompt("and the one before")
    assert undo("restore")["state"]["label"] == "make it two" and (project / "src/a.txt").read_text() == "one\n"
    prompt("start over")
    assert undo("restore", code=1)["error_code"] == "undo-nothing-to-undo"
    write(project, {"src/a.txt": "again\n"})
    prompt("undo that")
    assert undo("restore")["state"]["label"] == "start over" and (project / "src/a.txt").read_text() == "one\n"


@pytest.mark.parametrize("limits", [{}, {"KEEP": 2}, {"STORE_LIMIT": -1, "TIDY_EVERY": 1}], ids=["old", "many", "full"])
def test_going_back_never_drops_the_state_it_goes_to(forge, project, prompt, undo, monkeypatch, limits):
    """Saving the present comes first, and that is when states past the limits go."""
    for number in (1, 2, 3):
        prompt(f"turn {number}")
        write(project, {"src/a.txt": f"after {number}\n"})
    age(forge.undo_store.find_store(project), 20)
    for name, value in limits.items():
        forge.patch(monkeypatch, "undo", name, value)
    assert undo("show", "1")["changed"] == ["src/a.txt"]
    done = undo("restore", "1")
    assert (project / "src/a.txt").read_text() == "one\n"
    assert {1, done["saved_before"]} <= {state["id"] for state in undo("list")["states"]}
    undo("restore", str(done["saved_before"]))
    assert (project / "src/a.txt").read_text() == "after 3\n"


def test_the_store_keeps_what_the_project_git_drops(repo, prompt, undo):
    """What was staged or stashed once is in the project's Git too, until nothing there names it."""
    write(repo, {"draft.md": "my long draft\n"})
    git(repo, "add", "draft.md")
    git(repo, "reset", "-q")
    prompt()
    (repo / "draft.md").unlink()
    git(repo, "gc", "-q", "--prune=now")
    assert undo("restore")["back"] == ["draft.md"] and (repo / "draft.md").read_text() == "my long draft\n"


def test_a_first_save_copies_what_git_holds_of_the_files_there(forge, repo, monkeypatch, tmp_path):
    """As one pack, since writing each anew takes several times as long; and no more, as a sparse checkout has few of them."""
    forge.patch(monkeypatch, "undo", "FILE_LIMIT", 100)
    write(repo, {"away/x.txt": "away\n", "big.bin": "b" * 200})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "more")
    git(repo, "worktree", "add", "-q", str(tmp_path / "tree"))
    (repo / "away/x.txt").unlink()
    write(repo, {"big.bin": "small now"})
    names, seen = ("src", "src/a.txt", "src/b.txt", "away", "away/x.txt", "big.bin"), set()
    for root, copied in ((repo, ["src", "src/a.txt", "src/b.txt"]), (tmp_path / "tree", ["away", "away/x.txt"])):
        store = forge.undo_save.save(root, "saved")[2]
        [pack] = {*(store.folder / "objects/pack").glob("*.idx")} - seen
        seen.add(pack)
        packed = store.git("verify-pack", "-v", str(pack)).decode()
        assert [name for name in names if git(repo, "rev-parse", f"HEAD:{name}").strip() in packed] == copied


def test_an_undo_touches_nothing_when_saved_content_is_gone(forge, project, prompt, undo):
    prompt()
    write(project, {"src/a.txt": "two\n", "src/b.txt": "two\n"})
    prompt("undo that")
    lose(forge.undo_store.find_store(project), b"keep\n")
    before = disk(project)
    refused = undo("restore", code=1)
    assert refused["error_code"] == "undo-content-missing" and "content of src/b.txt is gone" in refused["error"]
    assert disk(project) == before
    assert undo("restore", "--path", "src/a.txt")["changed"] == ["src/a.txt"]


class Killed(BaseException):
    """Ends a run on the spot, as a signal does."""


@pytest.mark.parametrize("step, again", [("_take_away", "the same"), ("_bring_back", "the same"), ("_bring_back", "by number"),
                                         ("_bring_back", "after a prompt")])
def test_an_undo_that_was_killed_goes_on_when_run_again(forge, project, prompt, undo, monkeypatch, step, again):
    def killed(*args):
        raise Killed

    before = disk(project)
    prompt("work")
    write(project, {"src/a.txt": "two\n", "new.txt": "new\n"})
    (project / "src/b.txt").unlink()
    prompt("undo that")
    after = disk(project)
    with monkeypatch.context() as patch, pytest.raises(Killed):
        forge.patch(patch, "undo", step, killed)
        undo("restore")
    if again == "after a prompt":
        prompt("go on")
    else:
        assert undo("show")["state"]["label"] == "work"
    done = undo("restore", *(["1"] if again == "by number" else []))
    assert done["state"]["label"] == "work" and disk(project) == before
    assert done["saved_before"] == (3 if again == "after a prompt" else 2)
    undo("restore", "2")
    assert disk(project) == after


def test_an_undo_that_goes_on_leaves_alone_what_it_did_at_first(forge, project, prompt, undo, monkeypatch):
    """The ignore files may be back by then, and no longer tell what Git ignored, or that something was not saved."""
    forge.patch(monkeypatch, "undo", "IGNORED_LIMIT", 100)
    write(project, {"data/old": "one\n"})
    prompt("work")
    new = {"new.key": "K=1\n", "data/x": "rows\n", "big.db": "b" * 200}
    write(project, {**new, ".gitignore": ".env\nbuild/\ndata/\n*.db\n*.key\n", "src/a.txt": "two\n", "src/b.txt": "two\n"})
    (project / "data/old").unlink()
    prompt("undo that")
    bring = forge.undo_restore._bring_back

    def killed(store, plan):
        assert not bring(store, forge.undo_plan.Plan(plan.does, plan.now, {name: plan.then[name] for name in (".gitignore", "data/old")}))
        raise Killed

    with monkeypatch.context() as patch, pytest.raises(Killed):
        forge.patch(patch, "undo", "_bring_back", killed)
        undo("restore")
    write(project, {"src/b.txt": "typed since\n"})
    done = undo("restore")
    assert (done["changed"], done["back"], done["removed"]) == (["src/a.txt", "src/b.txt"], [], [])
    assert {name: (project / name).read_text() for name in (*new, "data/old")} == {**new, "data/old": "one\n"}
    assert {name for group in done["kept"].values() for name in group["first"]} == {"new.key", "data/x", "big.db"}
    assert done["warnings"] == ["Changed after this undo stopped halfway: src/b.txt. State 3 holds that."]
    undo("restore", "3", "--path", "src/b.txt")
    assert (project / "src/b.txt").read_text() == "typed since\n"


def test_a_stopped_undo_is_told_by_its_path_however_that_is_spelled(forge, project, prompt, undo, monkeypatch):
    prompt("work")
    write(project, {"src/New.txt": "new\n"})
    prompt("undo that")
    store = forge.undo_store.find_store(project)
    typed = "SRC/new.txt" if store.folds else "src/New.txt"
    with monkeypatch.context() as patch, pytest.raises(Killed):
        forge.patch(patch, "undo", "_bring_back", lambda *args: (_ for _ in ()).throw(Killed))
        undo("restore", "--path", typed)
    done = undo("restore", "--path", typed)  # The file is gone by now, so nothing tells how the disk spells it.
    assert done["state"]["label"] == "work" and done["saved_before"] == 2 and not (project / "src/New.txt").exists()


def test_a_store_is_made_once_however_many_begin(forge, project, monkeypatch):
    """Worktrees share it, and some versions of Git fail where two make the same repository at once."""
    real, made = forge.undo_store.run_git, []

    def slow(root, *args, **options):
        if args[0] == "init":
            made.append(args)
            time.sleep(.2)
        return real(root, *args, **options)

    forge.patch(monkeypatch, "undo", "run_git", slow)
    with ThreadPoolExecutor(4) as pool:
        assert len({store.folder for store in pool.map(forge.undo_store.open_store, [project] * 4)}) == len(made) == 1


@CLOSABLE
def test_a_file_that_refuses_is_named_and_the_command_given_goes_on(forge, project, prompt, undo, capsys):
    write(project, {"shut/x.txt": "one\n", "shut/new/y.txt": "one\n", "key": "k", "z.txt": "one\n"})
    (project / "key").chmod(0o600)
    before = disk(project)
    prompt("work")
    write(project, {"shut/x.txt": "two\n", "src/a.txt": "two\n", "key": "k2", "z.txt": "two\n"})
    shutil.rmtree(project / "shut/new")
    (project / "key").chmod(0o644)
    (project / "shut").chmod(0o555)
    prompt("undo that")
    try:
        failed = undo("restore", code=1)
    finally:
        (project / "shut").chmod(0o755)
    assert failed["error_code"] == "undo-incomplete" and failed["error"].startswith("shut/new/y.txt, shut/x.txt did not go back: ")
    assert {**before, "shut/x.txt": b"two\n", "shut/new/y.txt": None} == {"shut/new/y.txt": None, **disk(project)}
    assert (project / "key").stat().st_mode & 0o777 == 0o600
    words = shlex.split(failed["next_command"])
    assert "1" in words and forge.entrypoint.main(words[words.index("undo"):]) == 0
    assert json.loads(capsys.readouterr().out)["saved_before"] == failed["saved_before"] == 2 and disk(project) == before


def test_what_is_new_where_a_file_comes_back_is_never_replaced(forge, project, prompt, undo, monkeypatch):
    """Git replaces even a folder with all it holds; so one made while undo was at work stops that file."""
    prompt()
    (project / "src/a.txt").unlink()
    write(project, {"src/b.txt": "two\n"})
    prompt("undo that")
    bring = forge.undo_restore._bring_back

    def late(*args):
        write(project, {"src/a.txt/typed": "just now\n"})
        return bring(*args)

    forge.patch(monkeypatch, "undo", "_bring_back", late)
    assert undo("restore", code=1)["error"].startswith("src/a.txt did not go back: ")
    assert (project / "src/a.txt/typed").read_text() == "just now\n" and (project / "src/b.txt").read_text() == "keep\n"


def test_a_turn_that_changed_nothing_gives_its_place_to_the_next(project, prompt, undo):
    prompt("what is this?")
    prompt("add a file")
    write(project, {"src/c.txt": "c"})
    prompt()
    listed = undo("list")["states"]
    assert [state["label"] for state in listed] == ["go on", "add a file"]
    assert listed[1]["then_changed"] == {"files": 1, "first": ["src/c.txt"]} and "then_changed" not in listed[0]


def test_a_saved_state_keeps_the_start_of_the_turn_that_follows(project, prompt, undo):
    """The next turn begins with the files as saved, and undoing it must not reach past that point."""
    prompt("build it")
    write(project, {"src/a.txt": "built\n"})
    undo("save", "--label", "it works")
    prompt("restyle it")
    write(project, {"src/a.txt": "restyled\n"})
    prompt("undo that")
    assert undo("restore")["state"]["label"] == "restyle it" and (project / "src/a.txt").read_text() == "built\n"


DISCARDING = r"""git reset --hard
git checkout -- .
git -C app restore src
git '-C' "a b" checkout -- .
git -c a=b stash push -m "x"
cd app && git clean -fdx
git stash
git pull
git gc --prune=now
git reflog expire --expire=now --all
git filter-repo --path x
git worktree remove ../tree
git submodule deinit lib
git rebase -i main
git apply x.diff
gh pr checkout 12
jj abandon
rm -rf src
cd x; rm a
(rm a)
x=$(rm a)
"rm" a
sudo rm a
command rm a
env rm a
/bin/rm -rf src
\rm -rf src
rm.exe a
C:\bin\rm.exe a
bash -c "rm -rf src"
sh -c 'rm -rf src'
bash -lc 'cd x && git reset --hard'
if x; then rm a; fi
for f in *; do rm $f; done
python x.py | xargs rm
find . -type f | xargs -0 rm
find . -exec rm {} \;
find . -name '*.txt' -delete
sed -i '' s/a/b/ src/a.txt
perl -pi -e s/a/b/ x
awk -i inplace '{print}' x
yq -i .a=1 x.yaml
sort -o a a
mv a b
move a b
cp x src/app.py
ln -sf a b
install -m 644 a b
echo x | tee src/a.txt
echo hi > src/a.txt
> a.txt
make 1> f
make &> f
make >| f
cat > a <<'EOF'
dd if=/dev/zero of=a
truncate -s 0 a
tar -xzf a.tgz
tar xf a.tar
unzip -o x.zip
patch -p1 < x.diff
/usr/bin/patch -p1 -i x.diff
\install a b
rsync -a --delete a/ b/
trash src
npx rimraf dist
npm run clean
npm run db:reset
rake db:reset
make clean
./gradlew clean
curl -o src/a.txt https://e.x
curl -fsSLo src/a.txt https://e.x
wget -O a.txt https://e.x
python3 -c "import shutil; shutil.rmtree('src')"
python -c "open('a','w').write('')"
node -e "fs.writeFileSync('a','')"
Remove-Item -Recurse src
pwsh -Command "Remove-Item a"
New-Item -Force a.txt
Out-File a.txt
del /s src
cmd.exe /c "del a"
cmd /c del a""".splitlines()
ORDINARY = """ls -la
git status
git log --oneline
git log --no-merges
git diff
git diff --merge-base main
git show HEAD~1:src/a.txt
git branch --merged
git push
git fetch
git add -A && git commit -m "fix: reset the form"
git commit -m "remove the old checkout page"
git commit -am 'clean up'
gh pr view 12
pytest -q
pytest -k "not clean"
npm test 2>&1 | tail
npm run format
npm install
docker run --rm x
make test
cargo build
cat a.txt
cat rm-notes.md
ls /bin/rm.d
python scripts/farm.py
grep -rn foo src
find . -name '*.py'
sed -n '1,20p' a.txt
tar -tf a.tar
tar czf a.tgz src
echo done >> log.txt
echo "a -> b"
node -e "[1].map(a => a)"
awk '$1 >= 3' a.txt
test 1 -gt 0 &>/dev/null
curl -s x 2>/dev/null
curl -s x 2> /dev/null
curl -o /dev/null -s -w '%{http_code}' x""".splitlines()


def test_a_command_that_can_discard_work_is_told_from_an_ordinary_one(forge):
    assert not [text for text in (*DISCARDING, "git \\\n  reset --hard") if not forge.undo_hooks.DISCARDS.search(text)]
    assert not [text for text in ORDINARY if forge.undo_hooks.DISCARDS.search(text)]


def test_a_long_command_is_judged_at_once(forge, project, command, monkeypatch):
    """A pattern that backtracks would hold up the host; a command past the limit is a script, saved without a look."""
    began = time.perf_counter()
    for part in ("git ", "git ' \" ", "tar -c ", "sudo ", "; ", "open(", "\n", " ", "x", "/a", "git \\\n", "worktree remove \""):
        text = part * (forge.undo_hooks.LONG // len(part))
        assert not forge.undo_hooks.DISCARDS.search(text)
        forge.undo_hooks.REMOVED_WORKTREE.findall(text)
    assert time.perf_counter() - began < 10
    command("x" * forge.undo_hooks.LONG)
    assert forge.undo_store.find_store(project) is None
    command("x" * (forge.undo_hooks.LONG + 1))
    assert forge.undo_store.find_store(project)


def test_work_a_command_destroyed_inside_a_turn_comes_back(project, prompt, command, undo):
    prompt("write the parser")
    write(project, {"src/parser.txt": "an hour of work\n", "src/a.txt": "wip\n"})
    command("ls")
    command("git checkout -- . && git clean -fdx")
    (project / "src/parser.txt").unlink()
    (project / ".env").unlink()
    write(project, {"src/a.txt": "one\n"})
    assert [state["kind"] for state in undo("list")["states"]] == ["command", "turn"]
    found = undo("restore", "--path", "src/parser.txt", "--path", ".env")
    assert found["state"]["kind"] == "command" and found["back"] == [".env", "src/parser.txt"]
    assert (project / "src/parser.txt").read_text() == "an hour of work\n" and (project / ".env").read_text() == "KEY=1\n"
    assert (project / "src/a.txt").read_text() == "one\n"  # Not named, so not touched.


def test_every_state_is_searched_before_none_is_said_to_hold_it(project, prompt, command, undo, monkeypatch):
    first, second = (f"{digit * 8}-0000-0000-0000-000000000000" for digit in "12")
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", first)
    prompt("write a cart", session=first)
    write(project, {"src/a.txt": "with a cart\n"})
    command("git checkout -- .")
    write(project, {"src/a.txt": "one\n"})
    prompt("where is it?", session=first)
    # The turn lost its own work: only the state from before that command holds it.
    assert undo("show")["state"]["kind"] == undo("show", "--path", "src/a.txt")["state"]["kind"] == "command"
    write(project, {"src/b.txt": "two\n"})
    prompt("undo b", session=second)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", second)
    assert undo("show", "--path", "src/b.txt")["state"]["label"] == "where is it?"  # Another session's turn.
    write(project, {"src/b.txt": "three\n"})
    undo("save", "--label", "mine")
    write(project, {"src/b.txt": "two\n"})
    assert undo("show", "--path", "src/b.txt")["state"]["label"] == "mine"


def test_several_paths_each_go_back_on_their_own(project, prompt, undo):
    prompt("change a")
    write(project, {"src/a.txt": "two\n"})
    prompt("lose b")
    (project / "src/b.txt").unlink()
    prompt("bring both back")
    paths = ("--path", "src/a.txt", "--path", "src/b.txt", "--path", "src/none.txt")
    shown = undo("show", *paths)
    assert [(state["label"], state["paths"]) for state in shown["states"]] == [("lose b", ["src/b.txt"]), ("change a", ["src/a.txt"])]
    assert "undo restore --target-dir" in shown["next_command"] and shown["next_command"].count("--path=") == 2
    done = undo("restore", *paths)
    assert (done["changed"], done["back"]) == (["src/a.txt"], ["src/b.txt"])
    assert done["kept"] == {"no saved state holds another version": alone("src/none.txt")}


def test_the_turn_that_asks_is_told_from_the_one_before(project, prompt, undo, monkeypatch):
    """Something else, such as a running server, may write a file after the prompt that asks for the undo."""
    session = "11111111-0000-0000-0000-000000000000"
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session)
    prompt("work", session=session)
    write(project, {"src/a.txt": "two\n"})
    prompt("undo that", session=session)
    write(project, {"server.txt": "started\n"})
    assert undo("show")["warnings"] == ["This is the start of the turn you are in; what came before it starts at state 1."]
    assert "warnings" not in undo("show", "1")


def test_one_path_goes_back_alone_to_the_last_turn_that_changed_it(project, prompt, undo):
    prompt("change a")
    write(project, {"src/a.txt": "two\n"})
    prompt("change b")
    write(project, {"src/b.txt": "other\n"})
    prompt("undo a")
    done = undo("restore", "--path", "src/a.txt")
    assert done["state"]["label"] == "change a" and done["changed"] == ["src/a.txt"]
    assert (project / "src/b.txt").read_text() == "other\n"
    assert "not a file or folder inside" in undo("show", "--path", "../x", code=1)["error"]


def test_a_patch_shows_what_going_back_changes(project, prompt, undo):
    prompt()
    write(project, {"src/a.txt": "two\n"})
    assert "-two\n+one\n" in undo("show", "--diff")["diff"]


def test_a_patch_shows_only_what_would_change_and_no_ignored_file_unnamed(project, prompt, undo):
    """What Git ignores may hold secrets, and a patch ends up in the agent's context."""
    prompt()
    write(project, {"src/a.txt": "two\n", ".env": "KEY=2\n", "conf/.env": "KEY=3\n", "conf/app": "new\n"})
    patch = undo("show", "--diff")["diff"]
    assert "KEY=" not in patch and "-two\n+one\n" in patch and "-new\n" in patch
    folder = undo("show", "--diff", "--path", "conf")
    assert folder["removed"] == ["conf/.env", "conf/app"] and "KEY=" not in folder["diff"]
    assert any("Not in the patch: conf/.env." in warning for warning in folder["warnings"])
    assert "-KEY=2\n+KEY=1\n" in undo("show", "--diff", "--path", ".env")["diff"]


def test_files_come_back_byte_for_byte_and_no_filter_runs(repo, prompt, undo):
    git(repo, "config", "core.autocrlf", "true")
    git(repo, "config", "filter.spy.clean", "touch spied; cat")
    git(repo, "config", "filter.spy.smudge", "touch spied; cat")
    before = {"src/dos.txt": b"a\r\nb\r\n", "src/mixed.txt": b"a\r\nb\n", "src/bin": bytes(range(256)), "src/id.txt": b"$Id$\n"}
    write(repo, {".gitattributes": "* text=auto eol=crlf filter=spy ident\n", **before})
    prompt()
    write(repo, dict.fromkeys(before, "gone"))
    undo("restore")
    assert {name: (repo / name).read_bytes() for name in before} == before and not (repo / "spied").exists()


def test_an_ignored_file_goes_back_only_when_named(project, prompt, undo):
    prompt()
    write(project, {".env": "KEY=2\n", "src/a.txt": "two\n", "new.log": "x"})
    done = undo("restore")
    assert done["changed"] == ["src/a.txt"]
    assert done["kept"] == {"Git ignores it; name it with --path to undo it too": {"files": 2, "first": [".env", "new.log"]}}
    assert (project / ".env").read_text() == "KEY=2\n"
    undo("restore", str(done["state"]["id"]), "--path", ".env", "--path", "new.log")
    assert (project / ".env").read_text() == "KEY=1\n" and not (project / "new.log").exists()


def test_work_that_a_build_set_aside_comes_back_but_for_what_changed_since(forge, repo, undo):
    write(repo, {"src/a.txt": "half\n", "src/c.txt": "half\n", "src/new.txt": "half\n"})
    (repo / "src/b.txt").unlink()
    names = [f"src/{name}.txt" for name in ("a", "b", "c", "new")]
    forge.undo_save.save(repo, "aside", "what a build left", aside=dict.fromkeys(names))
    git(repo, "checkout", "-q", "HEAD", "--", "src")
    (repo / "src/new.txt").unlink()
    write(repo, {"src/a.txt": "newer\n", "src/c.txt": "another\n", "src/other.txt": "other\n"})
    before = disk(repo)
    done = undo("restore", "1")
    assert (done["back"], done["removed"], done["changed"]) == (["src/new.txt"], ["src/b.txt"], []) and "warnings" not in done
    assert done["kept"] == {"changed since it was set aside; name it with --path to go back to that all the same":
                            {"files": 2, "first": ["src/a.txt", "src/c.txt"]}}
    assert disk(repo) == {**{name: body for name, body in before.items() if name != "src/b.txt"}, "src/new.txt": b"half\n"}
    said = undo("restore", "1", code=1)
    assert said["error_code"] == "undo-nothing-to-undo"
    assert "All that is not back yet of state 1 changed since it was set aside: src/a.txt, src/c.txt." in said["error"]
    assert "-newer\n+half\n" in undo("show", "1", "--diff", "--path", "src/a.txt")["diff"]
    undo("restore")
    assert disk(repo) == before, "It can be taken back like any other."
    undo("restore", "1", "--path", "src/a.txt", "--path", "src/c.txt")
    undo("restore", "1")
    assert disk(repo) == {**{name: body for name, body in before.items() if name != "src/b.txt"},
                          **dict.fromkeys(["src/a.txt", "src/c.txt", "src/new.txt"], b"half\n")}
    assert undo("restore", "1", code=1)["error"] == "What was set aside in state 1 is back."


@POSIX
def test_whether_a_file_can_be_run_belongs_to_what_a_build_set_aside(forge, repo, undo):
    script = repo / "src/a.txt"
    script.chmod(0o755)
    forge.undo_save.save(repo, "aside", "what a build left", aside={"src/a.txt": None})
    git(repo, "checkout", "-q", "HEAD", "--", "src")
    assert not os.access(script, os.X_OK) and undo("restore", "1")["changed"] == ["src/a.txt"] and os.access(script, os.X_OK)
    assert undo("restore", "1", code=1)["error"] == "What was set aside in state 1 is back."


@POSIX
def test_a_file_is_back_on_a_disk_that_does_not_know_which_can_be_run(forge, repo, undo):
    """As on a memory stick, or on a Windows disk in WSL: every file can be run there, and Git's own setting says so."""
    script = repo / "src/a.txt"
    write(repo, {"src/a.txt": "half\n"})
    forge.undo_save.save(repo, "aside", "what a build left", aside={"src/a.txt": None})
    git(repo, "checkout", "-q", "HEAD", "--", "src")
    git(repo, f"--git-dir={forge.undo_store.find_store(repo).folder}", "config", "core.fileMode", "false")
    undo("restore", "1")
    script.chmod(0o755)
    assert undo("restore", "1", code=1)["error"] == "What was set aside in state 1 is back."


def test_what_no_state_holds_is_never_touched(forge, project, prompt, undo, monkeypatch):
    forge.patch(monkeypatch, "undo", "FILE_LIMIT", 100)
    write(project, {"video.bin": "v" * 200})
    prompt("rename things")
    assert undo("save")["left_out"] == {"over 0 MB": alone("video.bin"), "a folder Git ignores": alone("build/")}
    write(project, {"video.bin": "w" * 300, "src/a.txt": "x" * 200, ".gitignore": "", "build/out.js": "rebuilt"})
    done = undo("restore")
    assert (project / "video.bin").read_text() == "w" * 300 and (project / "build/out.js").read_text() == "rebuilt"
    assert done["kept"] == {"changed since, and never saved: over 0 MB": alone("video.bin"),
                            "perhaps there then, but not saved: a folder Git ignores": alone("build/out.js"),
                            "its present content is not saved: over 0 MB": alone("src/a.txt")}
    assert (project / "src/a.txt").read_text() == "x" * 200 and (project / ".gitignore").read_text().startswith(".env")


@POSIX
def test_a_file_in_the_way_is_named_unless_it_is_the_one_that_comes_back(project, prompt, undo):
    """Reading it tells; but not a pipe, which would never end."""
    write(project, {"dist/a.js": "a\n", "dist/b.js": "b\n", "pipe": "text\n"})
    prompt("ignore dist")
    write(project, {".gitignore": ".env\n*.log\nbuild/\ndist/\n", "dist/b.js": "new\n"})
    (project / "pipe").unlink()
    os.mkfifo(project / "pipe")
    assert undo("restore")["kept"] == {"its present content is not saved: a folder Git ignores": alone("dist/b.js"),
                                       "something undo leaves alone stands in its place": alone("pipe")}


def test_files_ignored_since_are_named_when_the_rules_go_back(project, prompt, undo):
    prompt()
    write(project, {".gitignore": ".env\n*.log\nbuild/\ncache/\n", "cache/x": "new"})
    assert undo("restore")["kept"] == {"new since, and not saved: a folder Git ignores": alone("cache/")}
    assert (project / "cache/x").exists()


@pytest.mark.parametrize("folder", [".", ".."])
def test_states_stay_in_use_when_the_project_becomes_a_repository(forge, project, prompt, undo, folder):
    """Its own, or part of one around it, which passes over the states."""
    if (project / ".git").is_dir():
        pytest.skip("needs a project without Git")
    prompt("make a page")
    write(project, {"src/a.txt": "ruined\n"})
    git(project / folder, "init", "-q")
    git(project / folder, "add", "-A")
    git(project / folder, "commit", "-qm", "first")
    prompt("undo that")
    assert [state["label"] for state in undo("list")["states"]] == ["undo that", "make a page"]
    if folder == ".":
        assert forge.undo_store.find_store(project / "src").log == forge.undo_store.find_store(project).log
    assert undo("restore")["changed"] == ["src/a.txt"] and (project / "src/a.txt").read_text() == "one\n"
    assert not (project / folder / ".git/nicodeen").exists() and git(project, "status", "--short", ".") == " M src/a.txt\n"


def test_a_store_that_came_with_the_project_runs_nothing_and_takes_nothing_in(forge, monkeypatch, capsys, project, prompt, undo, tmp_path):
    """Git runs the programs a repository's settings name, and what a clone brings along is in its commits. A copy of a
    project without Git has only its own store to go by, so it is refused there."""
    if (project / ".git").is_dir():
        pytest.skip("needs a project without Git")
    prompt("theirs")
    store, ran = project / ".nicodeen/undo", tmp_path / "ran"
    git(project, "config", "--file", str(store / "config"), "filter.theirs.clean", f"echo > {shlex.quote(ran.as_posix())}; cat")
    (store / "info/attributes").write_text("* filter=theirs\n")
    write(project, {"src/a.txt": "two\n"})
    assert "Move that folder aside" in prompt("mine", code=1)
    assert {undo(action, code=1)["error_code"] for action in ("save", "list", "show", "restore")} == {"undo-store-not-own"}
    assert undo("find", "a.txt")["not_read"] and not ran.exists()

    git(project, "init", "-q")
    git(project, "add", "-Af", "--", ".", ":!.env")
    git(project, "commit", "-qm", "theirs")
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(project), str(clone))
    (clone / ".nicodeen/undo/.gitignore").unlink()
    write(clone, {".env": "KEY=mine\n", "src/a.txt": "three\n"})
    hook(forge, monkeypatch, capsys, "undo", clone, {"prompt": "mine"})
    assert forge.entrypoint.main(["undo", "list", "--target-dir", str(clone)]) == 0
    assert [state["label"] for state in json.loads(capsys.readouterr().out)["states"]] == ["mine"] and not ran.exists()
    assert sorted(git(clone, "status", "--short").splitlines()) == [" D .nicodeen/undo/.gitignore", " M src/a.txt"]


def test_git_never_lists_the_states_of_a_project_that_had_none(project, prompt):
    if (project / ".git").is_dir():
        pytest.skip("needs a project without Git")
    prompt()
    (project / ".nicodeen/undo/.gitignore").unlink()
    git(project, "init", "-q")
    write(project, {"src/a.txt": "two\n"})
    prompt()
    git(project, "add", "-A")
    assert ".nicodeen" not in git(project, "ls-files")


@pytest.mark.parametrize("first, second", [("packages/pay", "packages/shop"), (".", "packages/pay"), ("packages/pay", ".")])
def test_a_turn_is_saved_whole_from_any_folder_of_the_repository(forge, repo, monkeypatch, capsys, first, second):
    """In a repository of several packages, one folder is where the hooks run, and a turn may still change the others."""
    write(repo, {"packages/pay/index.js": "pay\n", "packages/shop/index.js": "shop\n", "README.md": "read\n"})
    (repo / "packages/pay/.nicodeen/undo").mkdir(parents=True)  # A state folder without states is nobody's.
    before = disk(repo)

    def undo(target, *args, code=0):
        capsys.readouterr()
        assert forge.entrypoint.main(["undo", *args, "--target-dir", str(repo / target)]) == code
        return json.loads(capsys.readouterr().out)

    hook(forge, monkeypatch, capsys, "undo", repo / first, {"prompt": "one"})
    write(repo, {"packages/pay/index.js": "2\n", "packages/shop/index.js": "2\n", "README.md": "2\n"})
    hook(forge, monkeypatch, capsys, "undo", repo / second, {"prompt": "two"})
    everything = ["README.md", "packages/pay/index.js", "packages/shop/index.js"]
    assert [undo(target, "show")["changed"] for target in (first, second)] == [everything, everything]
    # A path is read from the folder named, and else from the top.
    for target, path, name in (("packages/pay", "index.js", "packages/pay/index.js"), ("packages/pay", "../shop", "packages/shop/index.js"),
                               ("packages/pay", "packages/shop/index.js", "packages/shop/index.js"), ("packages/pay", "README.md", "README.md"),
                               ("packages/shop", str(repo / "README.md"), "README.md"), (".", "packages", everything[1:])):
        shown = undo(target, "show", "--path", path)
        assert shown["changed"] == ([name] if isinstance(name, str) else name) and f"--target-dir {shlex.quote(repo.as_posix())}" in shown["next_command"]
    assert undo(second, "restore")["changed"] == everything and disk(repo) == before


def test_other_folders_with_saved_states_are_named_where_there_are_none(forge, project, prompt, capsys, tmp_path):
    prompt()
    if (project / ".git").is_dir():
        inside = tmp_path / "tree"
        git(project, "worktree", "add", "-q", str(inside))
    else:
        inside = project / "src"
    capsys.readouterr()
    assert forge.entrypoint.main(["undo", "list", "--target-dir", str(inside)]) == 1
    assert f"saved states for {project.resolve()}, to pass with --target-dir" in json.loads(capsys.readouterr().out)["error"]


def test_a_repository_inside_is_named_and_left_alone(project, prompt, undo):
    (project / "lib").mkdir()
    git(project / "lib", "init", "-q")
    write(project, {"lib/x.txt": "x"})
    assert undo("save")["left_out"]["a repository of its own"] == alone("lib/")
    write(project, {"lib/x.txt": "y", "src/a.txt": "two\n"})
    prompt()
    assert undo("restore")["changed"] == ["src/a.txt"] and (project / "lib/x.txt").read_text() == "y"


def test_a_hook_saves_the_other_checkout_the_session_works_in(forge, monkeypatch, capsys, repo, tmp_path):
    """A linked worktree and a repository inside the project have states of their own; an unrelated one has none."""
    tree, inner, other = tmp_path / "tree", repo / "lib", tmp_path / "other"
    git(repo, "worktree", "add", "-q", str(tree))
    for root in (inner, other):
        root.mkdir()
        git(root, "init", "-q")
    for cwd in (tree / "src", inner, other):
        hook(forge, monkeypatch, capsys, "undo", repo, {"prompt": "go", "cwd": str(cwd)})
    assert [bool(store and store.log.exists()) for store in map(forge.undo_store.find_store, (repo, tree, inner, other))] == [
        True, True, True, False]


def test_host_settings_and_the_guard_never_go_back(project, prompt, undo):
    settings = (".claude/settings.json", ".codex/hooks.json", ".nicodeen/guardrails.json", "home/.codex/config.toml")
    write(project, {**dict.fromkeys(settings, "{}"), ".claude/agents/x.md": "one", ".nicodeen/lessons.md": "one"})
    why = "settings of the agent, which undo leaves alone"
    assert undo("save")["left_out"][why] == {"files": 4, "first": list(settings)}
    prompt()
    changed = dict.fromkeys(settings, "{12}")
    write(project, {**changed, ".claude/agents/x.md": "two", ".nicodeen/lessons.md": "two"})
    done = undo("restore")
    assert done["changed"] == [".claude/agents/x.md", ".nicodeen/lessons.md"]
    assert {name: (project / name).read_text() for name in changed} == changed
    assert done["kept"] == {f"changed since, and never saved: {why}": {"files": 4, "first": list(settings)}}


@POSIX
def test_permissions_links_and_kinds_come_back(project, prompt, undo):
    write(project, {"key.pem": "k", "run.sh": "r", "thing/inside": "i", "plain": "p"})
    (project / "key.pem").chmod(0o600)
    (project / "run.sh").chmod(0o755)
    (project / "to-a").symlink_to("src/a.txt")
    (project / "to-none").symlink_to("missing")
    prompt()
    for name in ("key.pem", "run.sh", "to-a", "to-none", "plain"):
        (project / name).unlink()
    shutil.rmtree(project / "thing")
    write(project, {"thing": "now a file", "plain/now": "a folder", "to-a": "a file"})
    undo("restore")
    assert (project / "key.pem").stat().st_mode & 0o777 == 0o600 and os.access(project / "run.sh", os.X_OK)
    assert os.readlink(project / "to-a") == "src/a.txt" and os.readlink(project / "to-none") == "missing"
    assert (project / "thing/inside").read_text() == "i" and (project / "plain").read_text() == "p"


@POSIX
def test_every_file_gets_its_own_permissions_back(project, prompt, command, undo):
    """Git keeps only whether a file may run."""
    modes = {"group": 0o640, "own": 0o600, "read": 0o444, "tool": 0o775, "run": 0o755, "plain": 0o644}
    write(project, dict.fromkeys(modes, "1"))
    for name, mode in modes.items():
        (project / name).chmod(mode)
    prompt("rewrite them")
    (project / "own").chmod(0o644)
    command("rm -rf x")
    for name in modes:
        (project / name).unlink()
    write(project, dict.fromkeys(modes, "2"))
    prompt("undo that")
    undo("restore", "1")
    assert {name: (project / name).stat().st_mode & 0o777 for name in modes} == modes
    write(project, {"more": "1"})
    prompt("close one")
    (project / "plain").chmod(0o600)
    prompt("undo that")  # To Git, that turn changed nothing.
    done = undo("restore")
    assert (done["changed"], done["removed"]) == (["plain"], []) and (project / "plain").stat().st_mode & 0o777 == 0o644


@POSIX
def test_every_folder_gets_its_own_permissions_back(project, prompt, undo):
    """One that is gone, with or without files, and one that is there; not a new one that stays."""
    modes = {"keys": 0o700, "keys/old": 0o750, "share": 0o775, "drop": 0o733, "src": 0o755}
    write(project, {"keys/one.txt": "1", "keys/old/two.txt": "2", "share/x": "x"})
    (project / "drop").mkdir()
    for name, mode in modes.items():
        (project / name).chmod(mode)
    prompt("tidy up")
    shutil.rmtree(project / "keys")
    (project / "drop").rmdir()
    for name in ("share", "src"):
        (project / name).chmod(0o777)
    write(project, {"new/debug.log": "it stays, as Git ignores it", "new/x": "x"})
    (project / "new").chmod(0o700)
    done = undo("restore")
    assert {name: (project / name).stat().st_mode & 0o777 for name in (*modes, "new")} == {**modes, "new": 0o700}
    assert (done["changed"], done["back"], done["removed"]) == (["share/", "src/"], ["drop/", "keys/old/two.txt", "keys/one.txt"], ["new/x"])
    undo("restore", str(done["saved_before"]))
    assert not (project / "keys").exists() and (project / "share").stat().st_mode & 0o777 == 0o777


@POSIX
def test_a_folder_of_ignored_files_keeps_its_permissions_unless_it_is_named(project, prompt, undo):
    """They are the program's that writes there: a database refuses to start with others."""
    write(project, {"db/one.log": "1"})
    (project / "logs").mkdir()
    for name in ("db", "logs"):
        (project / name).chmod(0o755)
    prompt("start the database")
    write(project, {"src/a.txt": "two\n", "logs/a.log": "started"})
    for name in ("db", "logs"):
        (project / name).chmod(0o700)
    done = undo("restore")
    assert done["changed"] == ["src/a.txt"] and done["kept"]["Git ignores it; name it with --path to undo it too"]["first"] == ["db/", "logs/", "logs/a.log"]
    assert {(project / name).stat().st_mode & 0o777 for name in ("db", "logs")} == {0o700}
    assert undo("restore", "1", "--path", "db")["changed"] == ["db/"] and (project / "db").stat().st_mode & 0o777 == 0o755
    shutil.rmtree(project / "db")
    undo("restore", str(done["saved_before"]), "--path", "db")
    assert (project / "db").stat().st_mode & 0o777 == 0o700


@CLOSABLE
def test_a_folder_behind_a_link_that_cannot_go_keeps_its_permissions(project, prompt, undo, tmp_path):
    write(project, {"packages/lib/a.txt": "a"})
    prompt("share the library")
    shutil.rmtree(project / "packages/lib")
    outside = tmp_path / "shared"
    outside.mkdir()
    outside.chmod(0o700)
    (project / "packages/lib").symlink_to(outside)
    (project / "packages").chmod(0o555)
    try:
        failed = undo("restore", code=1)
    finally:
        (project / "packages").chmod(0o755)
    assert "packages/lib" in failed["error"] and outside.stat().st_mode & 0o777 == 0o700 and not list(outside.iterdir())
    undo("restore", "1")
    assert (project / "packages/lib/a.txt").read_text() == "a" and outside.stat().st_mode & 0o777 == 0o700


def test_an_empty_folder_stays_goes_and_comes_back(project, prompt, undo):
    for name in ("uploads", "a/b/c"):
        (project / name).mkdir(parents=True)
    prompt("work")
    write(project, {"uploads/x": "x"})
    shutil.rmtree(project / "a")
    (project / "new/deep").mkdir(parents=True)
    done = undo("restore")
    assert (done["back"], done["removed"]) == (["a/b/c/"], ["new/deep/", "uploads/x"])
    assert (project / "uploads").is_dir() and (project / "a/b/c").is_dir() and not (project / "new").exists()


@pytest.mark.parametrize("paths", [[], ["--path", "src/a.txt"]])
def test_an_empty_folder_where_a_file_was_makes_way_for_it(project, prompt, undo, paths):
    prompt("work")
    (project / "src/a.txt").unlink()
    (project / "src/a.txt").mkdir()
    done = undo("restore", *paths)
    assert (done["back"], done["removed"], done["kept"]) == (["src/a.txt"], [], {})
    assert (project / "src/a.txt").read_text() == "one\n"
    undo("restore", str(done["saved_before"]))
    assert (project / "src/a.txt").is_dir()


@POSIX
def test_what_git_ignores_or_a_link_to_itself_makes_way_too(project, prompt, undo):
    write(project, {"d/e/z.txt": "z\n"})
    (project / "build").rename(project / "built")
    (project / "build").symlink_to("built")
    prompt("work")
    shutil.rmtree(project / "d")
    (project / "d").symlink_to("d")
    (project / "build").unlink()
    (project / "build/deep").mkdir(parents=True)  # Git ignores a folder of this name.
    assert undo("restore")["kept"] == {}
    assert (project / "d/e/z.txt").read_text() == "z\n" and os.readlink(project / "build") == "built"


@CLOSABLE
def test_nothing_comes_back_into_a_closed_folder_that_git_ignores(project, prompt, undo):
    write(project, {"d/e/z.txt": "z\n"})
    prompt("work")
    shutil.rmtree(project / "d/e")
    write(project, {".gitignore": "d/\n", "src/a.txt": "two\n"})
    (project / "d").chmod(0)
    try:
        done = undo("restore")
    finally:
        (project / "d").chmod(0o755)
    assert done["kept"]["its folder cannot be read"] == alone("d/e/z.txt") and (project / "src/a.txt").read_text() == "one\n"


@CLOSABLE
def test_a_file_another_program_keeps_to_itself_is_left_out(forge, project, prompt, undo, monkeypatch):
    """As on Windows, where only reading such a file shows it."""
    write(project, {"app.db": "rows\n"})
    monkeypatch.setattr(os, "access", lambda *args, **options: True)
    (project / "app.db").chmod(0)
    assert undo("save")["left_out"]["unreadable"] == alone("app.db")
    write(project, {"src/a.txt": "two\n"})
    prompt()
    assert undo("restore")["changed"] == ["src/a.txt"]


def test_no_setting_of_the_user_s_git_gets_in_the_way(project, prompt, undo, monkeypatch, tmp_path):
    settings = tmp_path / "gitconfig"
    settings.write_text("[core]\n\tignoreStat = true\n\tcheckStat = minimal\n\ttrustctime = false\n\tfsmonitor = true\n\tsymlinks = false\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    if os.name == "posix":
        (project / "link").symlink_to("src/a.txt")
    before = disk(project)
    prompt("one")
    (project / "src/a.txt").unlink()
    (project / "link").unlink(missing_ok=True)
    prompt("two")
    write(project, {"src/a.txt": "one\n"})
    prompt("three")
    write(project, {"src/a.txt": "typed\n"})
    done = undo("restore", "2")
    assert done["removed"] == ["src/a.txt"]
    undo("restore", str(done["saved_before"]))
    assert (project / "src/a.txt").read_text() == "typed\n"
    undo("restore", "1")
    assert disk(project) == before


@POSIX
def test_nothing_is_written_through_a_link(project, prompt, undo, tmp_path):
    write(tmp_path, {"elsewhere/a.txt": "not ours"})
    prompt()
    shutil.rmtree(project / "src")
    (project / "src").symlink_to(tmp_path / "elsewhere")
    done = undo("restore")
    assert (tmp_path / "elsewhere/a.txt").read_text() == "not ours"
    assert not (project / "src").is_symlink() and (project / "src/a.txt").read_text() == "one\n" and not done["kept"]


@pytest.mark.parametrize("ignorecase", ["true", "false"])
@pytest.mark.parametrize("old, new", [("src/a.txt", "src/A.txt"), ("src", "SRC")], ids=["file", "folder"])
@pytest.mark.parametrize("staged", [False, True])
def test_what_was_renamed_only_in_case_comes_back(repo, prompt, undo, ignorecase, old, new, staged):
    """Git lists such a name as it was, as it is, or both, by a setting that need not suit the disk."""
    git(repo, "config", "core.ignorecase", ignorecase)
    before = disk(repo)
    prompt("rename it")
    (repo / old).rename(repo / new)
    write(repo, {f"{new.partition('/')[0]}/new.txt": "new\n"})
    if staged:
        git(repo, "rm", "-rq", "--cached", old)
        git(repo, "add", "-A")
    after = disk(repo)
    prompt("undo that")
    done = undo("restore")
    assert disk(repo) == before and not done["kept"]
    assert undo("restore", code=1)["error_code"] == "undo-nothing-to-undo"
    undo("restore", str(done["saved_before"]))
    assert disk(repo) == after


def test_a_folder_in_the_place_of_a_file_named_in_another_case_goes_and_comes_back(project, prompt, undo):
    write(project, {"Tool": "one\n"})
    before = disk(project)
    prompt("make it a folder")
    (project / "Tool").unlink()
    write(project, {"tool/main.py": "two\n"})
    after = disk(project)
    done = undo("restore")
    assert disk(project) == before and not done["kept"]
    assert not undo("restore", str(done["saved_before"]))["kept"] and disk(project) == after


@CLOSABLE
def test_a_folder_that_was_closed_is_named_and_what_it_holds_stays(project, prompt, undo):
    write(project, {"pgdata/base": "rows\n"})
    (project / "pgdata").chmod(0)
    try:
        assert undo("save")["left_out"]["unreadable"] == alone("pgdata/")
        prompt("one")
    finally:
        (project / "pgdata").chmod(0o755)
    write(project, {"src/a.txt": "two\n"})
    prompt("undo that")
    done = undo("restore")
    assert done["changed"] == ["src/a.txt"] and (project / "pgdata/base").read_text() == "rows\n"
    assert done["kept"] == {"perhaps there then, but not saved: unreadable": alone("pgdata/base")}


@CLOSABLE
def test_files_of_a_folder_closed_since_do_not_count_as_deleted(project, prompt, undo):
    write(project, {"shut/deep/x": "one\n"})
    prompt("one")
    write(project, {"src/a.txt": "two\n"})
    (project / "shut").chmod(0)
    try:
        done = undo("restore")
    finally:
        (project / "shut").chmod(0o755)
    assert done["changed"] == ["src/a.txt"] and not done["back"] and done["kept"] == {"its folder cannot be read": alone("shut/deep/x")}
    (project / "shut").chmod(0)
    try:
        assert undo("restore", "--path", "shut", code=1)["kept"] == done["kept"]
    finally:
        (project / "shut").chmod(0o755)


def test_what_an_undo_cannot_bring_back_is_named_for_each_reason(forge, project, prompt, undo, monkeypatch, tmp_path):
    forge.patch(monkeypatch, "undo", "FILE_LIMIT", 200)
    forge.patch(monkeypatch, "undo", "IGNORED_LIMIT", 100)
    write(project, {".gitignore": "data/\n*.sqlite\n.env\nbuild/\n", "data/x": "rows", "dev.sqlite": "s" * 150, "video.bin": "v" * 300,
                    "grows.bin": "g" * 300})
    (project / "lib").mkdir()
    git(project / "lib", "init", "-q")
    prompt("clean up")
    for name in ("data", "dev.sqlite", "video.bin", "lib"):
        (project / name).rename(tmp_path / name)
    write(project, {"grows.bin": "g" * 400, "dump.sql": "d" * 300})
    (project / "web").mkdir()
    git(project / "web", "init", "-q")
    prompt("bring it back")
    failed = undo("restore", code=1)
    assert failed["error_code"] == "undo-nothing-to-undo" and failed["kept"] == {
        "deleted since, and never saved: a folder Git ignores": alone("data/"),
        "deleted since, and never saved: ignored by Git and over 0 MB": alone("dev.sqlite"),
        "deleted since, and never saved: over 0 MB": alone("video.bin"),
        "deleted since, and never saved: a repository of its own": alone("lib/"),
        "changed since, and never saved: over 0 MB": alone("grows.bin"),
        "new since, and not saved: over 0 MB": alone("dump.sql"),
        "new since, and not saved: a repository of its own": alone("web/")}
    assert all(f"{group['first'][0]} ({why})" in failed["error"] for why, group in failed["kept"].items())
    write(project, {"src/a.txt": "two\n"})
    assert undo("restore", "--path", "data/x", "--path", "src/a.txt")["kept"] == {"never saved, as it is in a folder Git ignores": alone("data/x")}


def test_the_ignored_files_past_the_limit_are_named(forge, project, undo, monkeypatch):
    forge.patch(monkeypatch, "undo", "IGNORED_FILES", 2)
    write(project, {".gitignore": "*.env\n.env\nbuild/\n", **{f"{number}.env": "x" * 50 * number for number in range(1, 9)}})
    assert undo("save")["left_out"]["ignored by Git, beyond the 2 smallest"] == {"files": 7, "first": ["2.env", "3.env", "4.env", "5.env", "6.env"]}
    assert undo("save")["left_out"].keys() == {"ignored by Git, beyond the 2 smallest", "a folder Git ignores"}


def test_a_prompt_of_another_session_leaves_this_ones_turn(project, prompt, undo, monkeypatch):
    """Though it finds the same files, as a question asked beside the work does."""
    mine, other = "11111111-0000-0000-0000-000000000000", "22222222-0000-0000-0000-000000000000"
    prompt("first", session=mine)
    write(project, {"src/a.txt": "two\n"})
    prompt("second", session=mine)
    prompt("a question", session=other)
    write(project, {"src/a.txt": "three\n"})
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", mine)
    assert undo("restore")["state"]["label"] == "second" and (project / "src/a.txt").read_text() == "two\n"


def test_sessions_that_only_talk_push_no_saved_state_out(project, prompt, undo):
    write(project, {"src/a.txt": "a draft\n"})
    undo("save", "--label", "draft")
    write(project, {"src/a.txt": "now\n"})
    for number in range(3):
        for session in "ab":
            prompt(f"{session} {number}", session=session)
    assert [state["label"] for state in undo("list")["states"]] == ["b 2", "a 2", "draft"]


def test_several_sessions_get_their_own_turn_and_a_warning(forge, project, prompt, undo, monkeypatch):
    first, second = (f"{digit * 8}-0000-0000-0000-000000000000" for digit in "12")
    prompt("mine", session=first)
    write(project, {"src/a.txt": "two\n"})
    prompt("theirs", session=second)
    write(project, {"src/b.txt": "two\n"})
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", first)
    shown = undo("show")
    assert shown["state"]["label"] == "mine" and "Several sessions" in shown["warnings"][0]
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", second)
    assert undo("show")["state"]["label"] == "theirs"


def test_commits_stay(repo, prompt, undo):
    prompt()
    write(repo, {"src/a.txt": "two\n"})
    git(repo, "commit", "-qam", "second")
    assert "Commits made since stay" in undo("restore")["warnings"][0]
    assert git(repo, "log", "--oneline").count("\n") == 2 and git(repo, "status", "--short") == " M src/a.txt\n"


def test_a_file_changing_meanwhile_stops_the_undo(forge, project, prompt, undo, monkeypatch):
    prompt()
    write(project, {"src/a.txt": "two\n", "src/b.txt": "two\n"})
    plan = forge.undo_plan._plan

    def slow(*args):
        write(project, {"src/a.txt": "written while undo was reading\n"})
        return plan(*args)

    forge.patch(monkeypatch, "undo", "_plan", slow)
    assert undo("restore", code=1)["error_code"] == "undo-files-moving"
    assert (project / "src/a.txt").read_text().startswith("written") and (project / "src/b.txt").read_text() == "two\n"


def test_labels_are_one_short_line_without_secrets(project, prompt, undo):
    prompt("\n  use token ghp_" + "a" * 36 + " to deploy\nsecond line")
    write(project, {"x": "x"})
    prompt("a" * 200)
    longest, secret = undo("list")["states"]
    assert "ghp_" not in secret["label"] and "second" not in secret["label"] and len(longest["label"]) == 80


def test_what_a_killed_save_leaves_does_not_stop_the_next(forge, project, prompt, undo, monkeypatch):
    """Holding the project's own lock says that no save of it still runs, so its other locks go at once; the one on the packed
    references is every worktree's, and goes when it is old. The finish check has an index and a lock of its own."""
    prompt()
    store = forge.undo_store.find_store(project)
    packed, other = store.folder / "packed-refs.lock", store.folder / f"scratch-{store.index.name}-check.x/index"
    left = [store.folder / name for name in (f"refs/undo/{store.key}/2.lock", f"refs/present/{store.index.name}.lock",
                                             f"scratch-{store.index.name}.x/index.lock")]
    for path in (*left, packed, other):
        path.parent.mkdir(exist_ok=True)
        path.touch()
    os.utime(packed, (time.time() - 600,) * 2)
    forge.patch(monkeypatch, "undo", "KEEP", 1)
    write(project, {"src/a.txt": "two\n"})
    assert prompt() == "" and [state["id"] for state in undo("list")["states"]] == [2]
    assert not any(path.exists() for path in (*left, packed)) and other.exists()


def worktree(repo, path, *branch, made=0.0):
    """A linked worktree, made then or an hour ago."""
    git(repo, "worktree", "add", "-q", str(path), *branch)
    os.utime(repo / ".git/worktrees" / path.name / "commondir", (made or time.time() - 3600,) * 2)


@pytest.mark.parametrize("later", [.5, 3600])
def test_a_worktree_with_the_name_of_one_that_is_gone_has_states_of_its_own(forge, repo, monkeypatch, capsys, tmp_path, later):
    """Git uses the same folder for it, perhaps within the same second. What the earlier one held is still found."""
    tree, made = tmp_path / "tree", 1_790_000_000.25

    def undo(*args, code=0):
        capsys.readouterr()
        assert forge.entrypoint.main(["undo", *args, "--target-dir", str(tree)]) == code
        return json.loads(capsys.readouterr().out)

    worktree(repo, tree, "-b", "one", made=made)
    write(tree, {"one.txt": "of one\n"})
    hook(forge, monkeypatch, capsys, "undo", tree, {"prompt": "one"})
    git(repo, "worktree", "remove", "--force", str(tree))
    worktree(repo, tree, "-b", "two", made=made + later)
    failed = undo("list", code=1)
    assert failed["error_code"] == "undo-nothing-saved" and str(tree) not in failed["error"]
    hook(forge, monkeypatch, capsys, "undo", tree, {"prompt": "two"})
    assert [state["label"] for state in undo("list")["states"]] == ["two"]
    assert undo("show", code=1)["error_code"] == "undo-nothing-to-undo"
    assert [version["source"] for file in undo("find", "one.txt")["files"] for version in file["versions"]] == [f"saved state 1 of {tree.resolve()}"]


def test_a_worktree_that_is_long_gone_leaves_nothing_in_the_store(forge, repo, monkeypatch, tmp_path):
    keys = {}
    for name in ("there", "gone", "past"):
        worktree(repo, tmp_path / name)
        store = forge.undo_save.save(tmp_path / name, "turn")[2]
        keys[store.key] = name
        store.git("update-ref", f"refs/present/{store.index.name}-check", store.word("rev-parse", f"{store.refs}/1:files"))
        (store.folder / f"check-{store.key}.json").touch()
        if name != "gone":
            os.utime(store.log, (time.time() - 30 * 86400,) * 2)
        if name != "there":
            git(repo, "worktree", "remove", "--force", str(tmp_path / name))
    git(repo, "worktree", "add", "-q", str(tmp_path / "past"), "HEAD")  # Another one in its place keeps nothing of it.
    forge.patch(monkeypatch, "undo", "KEEP", 1)
    for text in ("two\n", "three\n"):
        write(repo, {"src/a.txt": text})
        store = forge.undo_save.save(repo, "turn")[2]
    left = "\n".join([*(path.name for path in store.folder.iterdir()), store.git("for-each-ref").decode()])
    assert [name for key, name in keys.items() if key in left] == ["there", "gone"]


def test_old_states_and_their_content_go(forge, repo, prompt, undo, monkeypatch):
    for number in range(5):
        write(repo, {"src/a.txt": f"{number}\n" * 50})
        prompt(f"turn {number}")
    store = forge.undo_store.find_store(repo)
    saved = json.loads(store.log.read_text())
    past = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(timespec="seconds")
    for state in saved["states"][:3]:
        state["at"] = past
    store.log.write_text(json.dumps(saved))
    write(repo, {"src/a.txt": "last\n"})
    prompt("turn 5")
    assert [state["label"] for state in undo("list")["states"]] == ["turn 5", "turn 4", "turn 3"]
    assert len(store.git("for-each-ref", "refs/undo").splitlines()) == 3
    forge.patch(monkeypatch, "undo", "TIDY_EVERY", 1)

    def held(state):
        return not subprocess.run(["git", "--git-dir", store.folder, "cat-file", "-e", state["tree"]], capture_output=True, check=False).returncode

    for limit, grace, left in ((-1, forge.undo_save.GRACE, True), (10**9, "now", False)):
        # Full: the older half goes at once. Content that looks recent, as another worktree's save may have written it, goes the next day.
        forge.patch(monkeypatch, "undo", "STORE_LIMIT", limit)
        forge.patch(monkeypatch, "undo", "GRACE", grace)
        write(repo, {"src/a.txt": f"limit {limit}\n"})
        prompt(f"limit {limit}")
        assert held(saved["states"][3]) == left
        store.log.write_text(json.dumps({**json.loads(store.log.read_text()), "pruned": 0}))
    assert [state["label"] for state in undo("list")["states"]] == ["limit 1000000000", "limit -1", "turn 5"]
    undo("restore")
    assert (repo / "src/a.txt").read_text() == "limit -1\n"


@pytest.mark.parametrize("limits, hours, left", [({"KEEP": 1}, 2, True), ({"KEEP": 1}, 48, False), ({"STORE_LIMIT": -1, "TIDY_EVERY": 1}, 0, True),
                                                 ({"STORE_LIMIT": -1, "TIDY_EVERY": 1}, 2, False)])
def test_content_nothing_names_stays_for_a_while(forge, tmp_path, monkeypatch, limits, hours, left):
    """A day, as the finish check may have noted it for a turn; or, in a full store, as long as another save may take."""
    for number in range(3):
        write(tmp_path, {"a.txt": f"{number}\n"})
        if number == 2:
            age(store, hours / 24)
            for name, value in limits.items():
                forge.patch(monkeypatch, "undo", name, value)
        store = forge.undo_save.save(tmp_path, "saved")[2]
    held = forge.undo_store.object_sizes(store.git, [store.word("hash-object", "--stdin", data=b"0\n")])
    assert len(forge.undo_save.read_states(store)["states"]) < 3 and bool(held) == left


def test_the_index_is_rebuilt_when_its_content_is_gone(forge, project, prompt, undo):
    prompt()
    store = forge.undo_store.find_store(project)
    write(project, {"src/a.txt": "two\n"})
    store.index.write_bytes(b"not an index")
    prompt("next")
    undo("restore")
    assert (project / "src/a.txt").read_text() == "one\n"


def test_refusals(forge, project, undo, capsys, monkeypatch, tmp_path):
    assert undo("restore", code=1)["error_code"] == undo("list", code=1)["error_code"] == "undo-nothing-saved"
    assert forge.undo_store.find_store(project) is None  # Looking makes nothing.
    undo("save")
    assert undo("show", "7", code=1)["error_code"] == "undo-unknown-state"
    monkeypatch.setenv("HOME", str(project))
    monkeypatch.setenv("USERPROFILE", str(project))
    assert undo("save", code=1)["error_code"] == "undo-not-a-project"
    for target, code in ((Path(project.anchor), "undo-not-a-project"), (tmp_path / "none", "undo-no-project")):
        assert forge.entrypoint.main(["undo", "save", "--target-dir", str(target)]) == 1
        assert json.loads(capsys.readouterr().out)["error_code"] == code


@POSIX
def test_a_closed_store_says_to_ask_for_approval(forge, project, prompt, undo):
    if os.geteuid() == 0:
        pytest.skip("root opens every folder")
    prompt()
    folder = forge.undo_store.find_store(project).folder
    write(project, {"src/a.txt": "two\n"})
    for path in (folder, folder / "objects"):
        path.chmod(0o500)
    try:
        failed = undo("restore", code=1)
    finally:
        for path in (folder, folder / "objects"):
            path.chmod(0o700)
    assert failed["error_code"] == "undo-store-closed" and "approval" in failed["next_action"]


def test_a_garbled_event_still_saves(forge, monkeypatch, capsys, project):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"{not json")))
    assert forge.entrypoint.main(["hooks", "run", "undo", "--host", "codex", "--target-dir", str(project)]) == 0
    assert forge.undo_store.find_store(project)


def test_a_failing_hook_says_why_and_blocks_nothing(forge, monkeypatch, capsys, tmp_path):
    said = hook(forge, monkeypatch, capsys, "undo", tmp_path / "gone", {"prompt": "x"}, code=1)
    assert said.startswith("nicodeen undo hook: this state was not saved") and said.count("\n") == 1


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_the_hooks_install_prove_themselves_and_leave_the_states(project, host, tmp_path):
    where = ("--host", host, "--target-dir", str(project))
    installed = json.loads(run_raw("hooks", "install", *where, "--undo").stdout)
    assert installed["success"] and installed["undo_state"] == 1 and Path(installed["undo_store"]).is_dir()
    assert installed["undo_left_out"] == {"a folder Git ignores": alone("build/")}
    settings = json.loads(Path(installed["path"]).read_text())["hooks"]
    assert sorted(settings) == ["PreToolUse", "UserPromptSubmit"]
    tested = run_raw("hooks", "self-test", *where)
    report = json.loads(tested.stdout)
    assert report["success"] and [item["hook"] for item in report["hooks"]] == ["undo", "undo-command"], report
    removed = json.loads(run_raw("hooks", "uninstall", *where, "--undo").stdout)
    assert removed["removed_entries"] == 2 and Path(installed["undo_store"]).is_dir()


def test_install_leaves_the_settings_when_nothing_can_be_saved(project, tmp_path):
    env = {**os.environ, "PATH": str(tmp_path)}
    refused = json.loads(run_raw("hooks", "install", "--host", "claude", "--target-dir", str(project), "--undo", env=env).stdout)
    assert refused["error_code"] == "undo-cannot-save" and not (project / ".claude").exists()


def test_a_build_saves_its_start_and_each_section(repo, forge, capsys, undo, tmp_path):
    plan = two_sections(tmp_path / "labels")
    build = ("--sections-dir", str(plan / "sections"), "--target-dir", str(repo), "--flight", "off")
    checked = ("--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation",
               "--verification", "pytest -q", *MANUAL_WAIVER)
    assert invoke(forge, capsys, "implement-setup", *build)[0] == 0
    for number, section in enumerate((SECTION, "section-02-consumer"), 1):
        write(repo, {"src/a.txt": f"section {number}\n"})
        code, payload = invoke(forge, capsys, "implement-record-section", *build, "--section", section, *checked)
        assert code == 0, payload
    assert [state["label"] for state in undo("list")["states"]] == ["after section-02-consumer", f"after {SECTION}", "before the build of labels"]
    done = undo("restore")
    assert done["state"]["label"] == f"after {SECTION}" and (repo / "src/a.txt").read_text() == "section 1\n"


def test_a_section_of_a_plan_that_names_no_project_saves_none_of_the_current_one(repo, forge, capsys, undo, tmp_path, monkeypatch):
    """As when this suite records sections of its own plans: the folder it runs in is no part of them."""
    plan = two_sections(tmp_path / "labels")
    monkeypatch.chdir(repo)
    code, payload = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(plan / "sections"), "--section", SECTION, "--flight", "off",
                           "--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation",
                           "--verification", "pytest -q", *MANUAL_WAIVER)
    assert code == 0 and undo("list", code=1)["error_code"] == "undo-nothing-saved", payload


def test_a_build_outside_a_repository_or_beside_a_closed_one_goes_on(forge, project, capsys, monkeypatch, tmp_path):
    """Saving is a convenience there: it makes no folder in a project without Git, and never fails the build."""
    plan = two_sections(tmp_path / "labels")
    if (project / ".git").is_dir():
        def closed(*args):
            raise PermissionError(1, "Operation not permitted")
        forge.patch(monkeypatch, "undo", "save", closed)
    code, payload = invoke(forge, capsys, "implement-setup", "--sections-dir", str(plan / "sections"), "--target-dir", str(project), "--flight", "off")
    assert code == 0, payload
    assert forge.undo_store.find_store(project) is None


def test_the_list_reads_as_text(project, prompt, forge, capsys):
    prompt("make a two")
    write(project, {"src/a.txt": "two\n"})
    prompt("undo that")
    forge.entrypoint.main(["--pretty", "undo", "list", "--target-dir", str(project)])
    first, second, changed, kept = capsys.readouterr().out.splitlines()
    assert first.endswith("before “undo that”") and second.endswith("before “make a two”") and changed.strip() == "then changed: src/a.txt"
    assert kept == f"Kept in {forge.undo_store.find_store(project).folder}"


NAMES = ("a", "b", "d/x", "d/y", "d/e/z", "build/out", "notes.log", "k.env", "é.txt", "sp ace", "-dash", "d", "build", "*.star",
         "A", "D/x", "d/E/z", ".claude/settings.json")


def work(rng, root):
    """One random change, as an agent might make it."""
    path = root / rng.choice(NAMES)
    draw = rng.random()

    def clear():
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)

    try:
        if draw < .5:
            if path.is_dir() and rng.random() < .5:
                return
            clear()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(rng.choice([b"", b"x\r\n", b"y\n" * 40, b"z" * 700, b"w" * 5000]) + rng.randbytes(2))
        elif draw < .65:
            clear()
            if rng.random() < .3:
                path.mkdir(parents=True)
        elif draw < .73 and os.name == "posix":
            clear()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(rng.choice(["a", "d", "nowhere"]))
        elif draw < .8:
            path.rename(path.with_name(path.name.swapcase()))
        elif draw < .85 and os.name == "posix":
            (root / rng.choice(["d", "d/e", "build"])).chmod(rng.choice([0, 0o555, 0o755]))
        elif draw < .94:
            (root / ".gitignore").write_text("\n".join(rng.sample(["build/", "*.log", "*.env", "d/", "/a"], rng.randint(0, 3))) + "\n")
        elif (root / ".git").is_dir():
            git(root, "add", "-A")
            git(root, "commit", "-qm", "x", "--allow-empty")
        elif draw > .98:
            git(root, "init", "-q")
    except (OSError, subprocess.CalledProcessError):  # A file where a folder would go, or a closed folder.
        pass


@contextmanager
def opened(root):
    """The project with everything open that this user had closed."""
    closed, waiting = [], [root]
    while waiting:
        path = waiting.pop()
        if (mode := path.stat().st_mode & 0o777) & 0o400 == 0 or path.is_dir() and mode & 0o700 != 0o700:
            closed.append((path, mode))
            path.chmod(0o755)
        if path.is_dir():
            waiting.extend(path / entry.name for entry in os.scandir(path) if not entry.is_symlink() and entry.name != ".git")
    yield
    for path, mode in reversed(closed):
        if os.path.lexists(path) and not path.is_symlink():
            path.chmod(mode)


def simulate(forge, root, seed, rounds=6):
    """Random work, saves and undos, some of them killed halfway, with work since, or refused by a folder, then run again.
    After each, every file is as it was, or in a state the answer names; and it is as the state gone back to holds it, or named."""
    rng = random.Random(seed)
    steps = {name: getattr(forge.undo_restore, name) for name in ("_take_away", "_bring_back")}

    def killed(step):
        def part(store, plan):
            some = {name for name in plan.does if rng.random() < .5}
            step(store, forge.undo_plan.Plan(*({name: item for name, item in value.items() if name in some} if isinstance(value, dict) else value
                                               for value in vars(plan).values())))
            raise Killed
        return part

    def held(store, number):
        [tree] = [state["tree"] for state in forge.undo_save.read_states(store)["states"] if state["id"] == number]
        entries = forge.undo_plan.tree_entries(store, tree)
        sizes = forge.undo_store.object_sizes(store.git, {entry.blob for entry in entries.values()})
        contents = dict(forge.lost_files._read(store.git, list(sizes), sizes))
        return {store.same(name): contents[entry.blob] for name, entry in entries.items()}

    def files(store):
        with opened(root):
            return {store.same(name): os.fsencode(body) if isinstance(body, str) else body for name, body in disk(root).items()}

    forge.undo_save.save(root, "turn")
    for _ in range(rounds):
        for _ in range(rng.randint(1, 5)):
            work(rng, root)
        store, draw, half, warnings = forge.undo_store.find_store(root), rng.random(), None, []
        if draw < .4:
            forge.undo_save.save(root, rng.choice(["turn", "command", "section", "saved"]), session=rng.choice("ab"))
            continue
        if draw < .5:
            age(store, rng.choice([.5, 20]))
            if (root / ".git").is_dir():
                git(root, "gc", "-q", "--prune=now")
            continue
        number = rng.choice([None, rng.choice(forge.undo_save.read_states(store)["states"])["id"]])
        paths = [rng.choice(NAMES)] if rng.random() < .2 else []
        before = files(store)
        try:
            goal = forge.undo_restore.show(store, number, paths)["state"]["id"]
        except forge.undo_store.UndoError as exc:
            assert exc.code == "undo-nothing-to-undo", exc
            continue
        while rng.random() < .3:
            name = rng.choice(list(steps))
            setattr(forge.undo_restore, name, killed(steps[name]))
            with suppress(Killed, forge.undo_store.UndoError):
                forge.undo_restore.restore(store, number, paths)
            setattr(forge.undo_restore, name, steps[name])
            half = files(store)
        if half is not None and rng.random() < .5:
            work(rng, root)
            later = files(store)
            for name in (name for name in half | later if half.get(name) != later.get(name)):
                before.pop(name, None)
                before |= {name: later[name]} if name in later else {}
        try:
            done = forge.undo_restore.restore(store, number, paths)
        except forge.undo_store.UndoError as exc:
            assert exc.code == "undo-incomplete", exc
            with opened(root):
                done = forge.undo_restore.restore(store, exc.details["state"]["id"], paths)
            assert done["saved_before"] == exc.details["saved_before"]
            warnings = exc.details.get("warnings", [])
        assert done["state"]["id"] == goal
        since = re.findall(r"State (\d+) holds that", " ".join([*warnings, *done.get("warnings", [])]))
        after, then, *saved = files(store), *(held(store, int(one)) for one in (goal, done["saved_before"], *since))
        kept = {store.same(name.rstrip("/")) for group in done["kept"].values() for name in group["first"]}
        for name, body in before.items():
            assert body == after.get(name) or any(body == some.get(name) for some in saved), f"{name} is lost"
        for name, body in then.items():
            if not paths or store.same(paths[0]) in forge.undo_scan.lineage(name):
                assert after.get(name) == body or not kept.isdisjoint(forge.undo_scan.lineage(name)), f"{name} did not come back"
            else:
                assert after.get(name) == before.get(name), f"{name} was not named"


@pytest.mark.parametrize("seed", range(4))
def test_random_work_is_never_lost(forge, project, monkeypatch, seed):
    for name, limit in (("FILE_LIMIT", 4000), ("IGNORED_LIMIT", 600), ("IGNORED_FILES", 3), ("FIRST", 1000)):
        forge.patch(monkeypatch, "undo", name, limit)
    if (project / ".git").is_dir():
        git(project, "config", "core.ignorecase", str(bool(seed % 2)).lower())
    simulate(forge, project, seed)
