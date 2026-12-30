"""`undo find` brings back lost versions of a file from wherever this computer still holds them, and touches nothing."""

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_undo import disk, git, lose, write

NOW = datetime.now(timezone.utc).isoformat()
SESSION = "0aa1b2c3-0000-0000-0000-000000000000"


@pytest.fixture
def forge(monkeypatch, tmp_path):
    """The home folder, with the hosts' and editors' records, is the test's own."""
    home = tmp_path / "home"
    home.mkdir()
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(home))
    monkeypatch.setenv("APPDATA", str(home / "AppData"))
    for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "XDG_CONFIG_HOME"):
        monkeypatch.delenv(name, raising=False)
    return load_runtime(SCRIPT)


@pytest.fixture
def root(tmp_path):
    root = (tmp_path / "app").resolve()
    write(root, {"src/a.txt": "one\n", "other.txt": "x\n"})
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    return root


@pytest.fixture
def find(forge, root, tmp_path, capsys):
    def run(*names, code=0, out="found", target=root):
        capsys.readouterr()
        before = disk(root)
        assert forge.entrypoint.main(["undo", "find", *names, "--target-dir", str(target), "--out", str(tmp_path / out)]) == code
        payload = json.loads(capsys.readouterr().out)
        assert disk(root) == before
        return payload
    return run


def bodies(payload):
    """Each file's versions, newest first, as the source and the text of its copy."""
    return {file["path"]: [(version["source"], Path(version["copy"]).read_text(encoding="utf-8")) for version in file["versions"]]
            for file in payload["files"]}


def records(path, *rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows) + '{"cut off', encoding="utf-8")


def claude(root, *rows, folder=None):
    records(Path.home() / ".claude/projects" / (folder or slug(root)) / f"{SESSION}.jsonl",
            *({"sessionId": SESSION, "timestamp": NOW, "cwd": str(root), **row} for row in rows))


def slug(folder):
    """Claude Code's name for the records of a folder."""
    return "".join(letter if letter.isalnum() and letter.isascii() else "-" for letter in str(folder))


def editor(name, file, *versions, folder="1a2b"):
    """An editor's local history of a file: the text and the time of each version."""
    base = {"darwin": "Library/Application Support", "win32": "AppData"}.get(sys.platform, ".config")
    entries = [{"id": f"{number}.txt", "timestamp": at * 1000} for number, (_, at) in enumerate(versions)]
    write(Path.home() / base / name / "User/History" / folder, {
        **{entry["id"]: text for entry, (text, _) in zip(entries, versions)},
        "entries.json": json.dumps({"version": 1, "resource": file.as_uri(), "entries": [*entries, {"id": "gone.txt"}]})})


def test_git_still_holds_a_dropped_stash_a_discarded_commit_and_its_untracked_files(root, find):
    write(root, {"src/a.txt": "stashed\n", "src/new.txt": "untracked\n"})
    git(root, "stash", "-u")
    git(root, "stash", "drop")
    write(root, {"src/a.txt": "committed, then reset\n"})
    git(root, "commit", "-qam", "second")
    git(root, "reset", "-q", "--hard", "HEAD~")
    found = bodies(find("src"))
    assert {text for _, text in found["src/a.txt"]} == {"one\n", "stashed\n", "committed, then reset\n"}
    assert [(source.partition(" ")[0], text) for source, text in found["src/new.txt"]] == [("Git", "untracked\n")]


def test_content_staged_and_never_committed_is_offered_without_a_name(root, find):
    write(root, {"src/plan.txt": "only ever staged\n"})
    git(root, "add", "-A")
    git(root, "reset", "-q", "--hard")
    lost = find("src/plan.txt")
    assert not lost["files"] and lost["unnamed"]["count"] == 1
    assert [path.read_text() for path in Path(lost["unnamed"]["folder"]).iterdir()] == ["only ever staged\n"]
    older = find("src/a.txt", out="older")  # What a commit holds of a file is not all that was staged.
    assert len(bodies(older)["src/a.txt"]) == 1 and older["unnamed"]["count"] == 1


def test_a_saved_state_is_found_by_a_bare_name_and_a_glob(forge, root, find):
    write(root, {".env": "KEY=1\n"})
    forge.undo_save.save(root, "turn", "x")
    (root / ".env").unlink()
    assert bodies(find(".env")) == {".env": [("saved state 1", "KEY=1\n")]}
    assert list(bodies(find("*.txt", out="globbed"))) == ["other.txt", "src/a.txt"]


def test_claude_code_sessions_give_what_was_written_edited_and_read(root, find):
    lost, name = str(root / "src/lost.txt"), "src/lost.txt"
    claude(root, {"toolUseResult": {"type": "create", "filePath": lost, "content": "first\n", "originalFile": None}, "timestamp": "2026-12-01T10:00:00Z"},
           {"toolUseResult": {"filePath": lost, "originalFile": "first, by hand\n", "oldString": "hand", "newString": "tool", "replaceAll": False},
            "timestamp": "2026-12-01T11:00:00Z"},
           {"toolUseResult": {"type": "text", "file": {"filePath": lost, "content": "whole\n", "startLine": 1, "numLines": 1, "totalLines": 1}},
            "timestamp": "2026-12-01T12:00:00Z"},
           {"toolUseResult": {"type": "text", "file": {"filePath": lost, "content": "a part\n", "startLine": 1, "numLines": 1, "totalLines": 9}}},
           {"toolUseResult": {"filePath": str(root.parent / "elsewhere/lost.txt"), "content": "not ours"}},
           {"toolUseResult": ["odd"]}, {"snapshot": {"trackedFileBackups": {name: None, "src/x": {"backupFileName": "../../lost.txt"}}}})
    found = bodies(find(name))[name]
    assert [text for _, text in found] == ["whole\n", "first, by tool\n", "first, by hand\n", "first\n"]
    assert found[0][0] == f"read in Claude Code session {SESSION[:8]}"


def test_claude_code_checkpoints_and_a_session_started_in_a_folder_above(root, find):
    config = Path.home() / ".claude"
    copy = config / "file-history" / SESSION / "abc123@v2"
    copy.parent.mkdir(parents=True)
    copy.write_text("checkpointed\n")
    claude(root.parent, {"snapshot": {"trackedFileBackups": {"app/src/lost.txt": {"backupFileName": "abc123@v2", "backupTime": NOW}}}})
    assert bodies(find("lost.txt")) == {"src/lost.txt": [("Claude Code's checkpoint", "checkpointed\n")]}


def test_a_checkpoint_is_read_from_its_own_session_and_placed_by_its_folder(root, find):
    """Its row says neither the session nor the folder that began it, and each session numbers its own copies of a file."""
    for session, text, at in (("1" * 36, "the older\n", "2026-12-01T10:00:00Z"), ("2" * 36, "the newer\n", "2026-12-02T10:00:00Z")):
        write(Path.home() / ".claude/file-history" / session, {"abc123@v1": text})
        records(Path.home() / ".claude/projects" / slug(root / "src") / f"{session}.jsonl", {"type": "file-history-snapshot", "snapshot": {
            "trackedFileBackups": {"lost.txt": {"backupFileName": "abc123@v1", "version": 1, "backupTime": at, "realParentDir": str(root / "src")}}}})
    found = find("src/lost.txt")["files"][0]["versions"]
    assert [(version["at"][:10], Path(version["copy"]).read_text()) for version in found] == [("2026-12-02", "the newer\n"), ("2026-12-01", "the older\n")]


def test_codex_sessions_give_added_and_deleted_files(root, find):
    patch = "*** Begin Patch\n*** Add File: src/lost.txt\n+one\n+two\n*** Update File: src/a.txt\n@@\n-one\n+1\n*** End Patch"
    records(Path.home() / ".codex/sessions/2026/12/01/rollout-2026-12-01T10-00-00-x.jsonl",
            {"timestamp": NOW, "type": "session_meta", "payload": {"cwd": str(root)}},
            {"timestamp": "2026-12-01T10:00:00Z", "type": "response_item", "payload": {"type": "custom_tool_call", "name": "apply_patch", "input": patch}},
            {"timestamp": "2026-12-01T11:00:00Z", "type": "event_msg", "payload": {"type": "patch_apply_end", "changes": {
                "src/lost.txt": {"type": "delete", "content": "as it was deleted\n"}, "src/a.txt": {"type": "update", "unified_diff": "@@"}}}})
    assert bodies(find("src/lost.txt"))["src/lost.txt"] == [
        ("delete in Codex session 2026-12-01T10-00-00", "as it was deleted\n"), ("added in Codex session 2026-12-01T10-00-00", "one\ntwo\n")]


def test_an_editor_s_local_history_is_read(root, find):
    editor("Cursor", root / "src/lost.txt", ("typed by hand\n", time.time()))
    assert bodies(find("src/lost.txt")) == {"src/lost.txt": [("Cursor local history", "typed by hand\n")]}


def test_one_bad_record_ends_no_place(root, find, forge):
    """An empty file, an odd shape or a lost content hides only itself; a submodule is no file."""
    editor("Code", root / "src/lost.txt", ("hidden\n", 1), folder="empty")
    [record] = Path.home().rglob("empty/entries.json")
    record.write_text("")
    editor("Code", root / "src/lost.txt", ("no such time\n", 1e40))
    editor("Cursor", root / "src/lost.txt", ("typed by hand\n", time.time()))
    git(root, "update-index", "--add", "--cacheinfo", f"160000,{git(root, 'rev-parse', 'HEAD').strip()},src/module")
    git(root, "commit", "-qm", "a submodule")
    long = "".join(map(str, range(4000)))
    for text in ("one\n", "two\n", long, "three\n"):
        write(root, {"src/lost.txt": text})
        store = forge.undo_save.save(root, "turn")[2]
    lose(store, b"two\n")
    lose(store, long.encode(), left=2000)
    found = find("src")
    assert list(bodies(found)) == ["src/a.txt", "src/lost.txt"]
    assert sorted(text for _, text in bodies(found)["src/lost.txt"]) == ["no such time\n", "one\n", "three\n", "typed by hand\n"]
    assert found["not_read"].keys() == {"editor history"} and f"{record}: " in found["not_read"]["editor history"]
    assert "editor history" in found["looked_in"] and found["notes"] == ["2 versions not copied: Git lost the content."]


def test_a_busy_day_hides_neither_yesterday_nor_what_one_place_holds(root, find, forge, monkeypatch):
    yesterday = datetime.now().astimezone() - timedelta(days=1)
    for hour, text in ((9, "morning\n"), (18, "evening\n")):
        monkeypatch.setenv("GIT_COMMITTER_DATE", yesterday.replace(hour=hour).isoformat(timespec="seconds"))
        write(root, {"src/a.txt": text})
        git(root, "commit", "-qam", text)
    editor("Code", root / "src/a.txt", ("typed by hand\n", (yesterday - timedelta(days=50)).timestamp()))
    for number in range(4):
        forge.undo_save.save(root, "saved")
        write(root, {"src/a.txt": f"today {number}\n"})
    forge.undo_save.save(root, "saved")
    [file] = find("src/a.txt", "--limit", "2")["files"]
    # The newest two, then the newest of yesterday, of Git and of the editor.
    assert [Path(version["copy"]).read_text() for version in file["versions"]] == ["today 3\n", "today 2\n", "evening\n", "one\n", "typed by hand\n"]
    # Today's first state still held it, so its time alone would not tell that it is yesterday's.
    assert datetime.fromisoformat(file["versions"][2]["since"]).astimezone().hour == 18 and "since" not in file["versions"][0]
    assert file["left_out"] == 3
    [file] = find("src/a.txt", "--limit", "0", out="all")["files"]
    assert len(file["versions"]) == 8 and "left_out" not in file


def test_what_the_limits_cut_is_told(root, find, forge, monkeypatch, capsys, tmp_path):
    for number in range(3):
        monkeypatch.setenv("GIT_COMMITTER_DATE", (datetime.now(timezone.utc) + timedelta(minutes=number + 1)).isoformat(timespec="seconds"))
        write(root, {"src/a.txt": f"{number}\n" * (number * 20 + 1)})
        git(root, "commit", "-qam", "x")
    claude(root, {"toolUseResult": {"filePath": str(root / "src/a.txt"), "content": "long ago\n"}})
    for path in Path.home().rglob("*.jsonl"):
        os.utime(path, (time.time() - 90 * 86400,) * 2)
    monkeypatch.setattr(forge.lost_files, "COMMITS", 2)
    monkeypatch.setattr(forge.lost_files, "SIZE", 60)
    found = find("src/a.txt")
    assert [text for _, text in bodies(found)["src/a.txt"]] == ["1\n" * 21]
    assert found["notes"] == ["Of the commits with these files, only the newest 2 were read; --limit 0 reads all.",
                              "1 older session record not read; --days N reads those of the last N days.", "1 version over 0 MB not copied."]
    assert len(bodies(find("src/a.txt", "--limit", "0", "--days", "100", out="all"))["src/a.txt"]) == 4
    assert forge.entrypoint.main(["--pretty", "undo", "find", "src/a.txt", "--limit", "1", "--target-dir", str(root), "--out", str(tmp_path / "text")]) == 0
    assert "Note: Of the commits with these files, only the newest 2 were read" in capsys.readouterr().out


def test_a_project_that_is_gone_is_still_searched(root, find, forge, tmp_path):
    """The records of its sessions name it, and the repository of a worktree keeps that one's saved states."""
    inside, beside, gone = root / ".claude/worktrees/one", tmp_path / "two", tmp_path / "gone"
    write(root, {".git/info/exclude": ".claude/worktrees/\n"})
    for tree in (inside, beside):
        git(root, "worktree", "add", "-q", str(tree))
        write(tree, {"src/draft.txt": f"in {tree.name}\n"})
        forge.undo_save.save(tree, "command", "git worktree remove")
        git(root, "worktree", "remove", "--force", str(tree))
    found = bodies(find("src/draft.txt", target=inside))
    assert found[".claude/worktrees/one/src/draft.txt"] == [(f"saved state 1 of {inside}", "in one\n")]
    assert bodies(find("src/draft.txt", out="beside")) == {"src/draft.txt": [(f"saved state 1 of {beside.resolve()}", "in two\n")]}
    claude(gone.resolve(), {"toolUseResult": {"filePath": str(gone.resolve() / "lost.txt"), "content": "back\n"}})
    found = find("lost.txt", target=gone, out="from records")
    assert [text for _, text in bodies(found)["lost.txt"]] == ["back\n"] and found["notes"] == [f"There is no folder {gone.resolve()} now."]


def test_a_name_is_read_from_the_folder_named_and_else_from_the_top(root, find):
    write(root, {"packages/pay/index.js": "pay\n", "packages/shop/index.js": "shop\n", "app/[id]/page.tsx": "by id\n", "app/i/page.tsx": "of i\n",
                 "app/[slug].tsx": "by slug\n"})
    git(root, "add", "-A")
    git(root, "commit", "-qm", "packages")
    pay, shop = "packages/pay/index.js", "packages/shop/index.js"
    for number, (target, wanted, names) in enumerate(((root, "index.js", [pay, shop]), (root / "packages/pay", "index.js", [pay]),
                                                      (root / "packages/pay", "../shop", [shop]), (root / "packages/pay", shop, [shop]),
                                                      (root / "packages/pay", "OTHER.txt", ["other.txt"]), (root / "packages", ".", [pay, shop]),
                                                      (root, "app/[id]/page.tsx", ["app/[id]/page.tsx", "app/i/page.tsx"]),
                                                      (root, "[slug].tsx", ["app/[slug].tsx"]))):
        assert list(bodies(find(wanted, target=target, out=str(number)))) == names, wanted
    assert find("../outside", code=1, out="none")["error_code"] == "undo-path-outside"


def test_many_files_and_states_take_little_work(root, find, forge, monkeypatch):
    write(root, {f"src/{number}.txt": f"{number}\n" for number in range(30)})
    for number in range(6):
        write(root, {"src/a.txt": f"{number}\n"})
        forge.undo_save.save(root, "turn")
    real, ran = forge.undo_store.run_git, []
    forge.patch(monkeypatch, "undo", "run_git", lambda *args, **options: ran.append(args) or real(*args, **options))
    states, rows = forge.lost_files._states, []
    monkeypatch.setitem(forge.lost_files.PLACES, "undo's saved states", lambda search: (rows.append(row) or row for row in states(search)))
    assert len(find("src")["files"]) == 31
    assert len(ran) < 25 and len(rows) == 2 * (30 + 6)  # Each content as first and as last seen, not in every state.


def test_the_copy_equal_to_the_present_file_is_marked_and_old_records_are_left(root, find, forge, capsys):
    claude(root, {"toolUseResult": {"filePath": str(root / "src/a.txt"), "content": "from a session\n"}, "timestamp": "2100-01-01T00:00:00Z"})
    [file] = find("src/a.txt")["files"]
    assert file["present"] and [version.get("same_as_present", False) for version in file["versions"]] == [False, True]
    for path in Path.home().rglob("*.jsonl"):
        os.utime(path, (time.time() - 90 * 86400,) * 2)
    assert len(find("src/a.txt", out="again")["files"][0]["versions"]) == 1
    assert "not a new or empty folder" in find("src/a.txt", code=1)["error"]


def test_a_place_that_cannot_be_read_is_named_and_the_others_still_count(root, find, forge, monkeypatch):
    def broken(search):
        raise ValueError("no such luck")
        yield

    monkeypatch.setitem(forge.lost_files.PLACES, "Codex sessions", broken)
    found = find("src/a.txt")
    assert found["not_read"] == {"Codex sessions": "no such luck"} and found["files"] and "Codex sessions" not in found["looked_in"]


def test_a_project_without_git_is_searched_too(forge, tmp_path, capsys):
    root = tmp_path / "plain"
    write(root, {"keep.txt": "x"})
    claude(root.resolve(), {"toolUseResult": {"filePath": str(root.resolve() / "lost.txt"), "content": "back\n"}})
    assert forge.entrypoint.main(["--pretty", "undo", "find", "lost.txt", "none.txt", "--target-dir", str(root)]) == 0
    text = capsys.readouterr().out
    copy = next(line.strip() for line in text.splitlines() if line.strip().endswith(".txt"))
    assert text.startswith("lost.txt (missing)\n") and Path(copy).read_text() == "back\n"
    if os.name == "posix":
        assert Path(copy).parents[1].stat().st_mode & 0o077 == 0
    assert subprocess.run(["git", "status"], cwd=root, capture_output=True, check=False).returncode  # Still no repository.
