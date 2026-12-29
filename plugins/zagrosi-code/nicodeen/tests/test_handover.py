"""A note for the next session: what it keeps, what it refuses to pass on, and what it says has changed since."""

import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

from forge_test_helpers import SCRIPT, run_cmd, run_raw
from runtime_support import load_runtime
from test_undo import POSIX, git, write

NOTE = """## Goal
Let a customer cancel an order.

## Did not work
- `refundOrder()` in `src/refunds.js`: it needs an admin.

## Next
Call `cancelOrder()` from `src/orders.js`, then run `npm test`.
"""


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "shop").resolve()
    write(root, {"src/orders.js": "export function cancelOrder() {}\n", "package.json": '{"scripts": {"test": "node --test"}}\n'})
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "Add orders")
    return root


def save(root, note=NOTE, code=0, **options):
    run = subprocess.run([sys.executable, str(SCRIPT), "handover", "save", "--target-dir", str(root), "--note", "-"],
                         input=note.encode(), capture_output=True, check=False, **options)
    assert run.returncode == code, run.stdout + run.stderr
    return json.loads(run.stdout)


def show(root, *args, code=0):
    run = run_raw("handover", "show", "--target-dir", str(root), *args)
    assert run.returncode == code, run.stdout + run.stderr
    return json.loads(run.stdout) if "--pretty" not in args else run.stdout


def commit(root, files, message="change"):
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


def test_a_note_is_kept_for_its_branch_and_out_of_git(repo):
    git(repo, "switch", "-qc", "feature/cancel")
    git(repo, "tag", "feature/cancel")
    write(repo, {"src/orders.js": "export function cancelOrder(id) {}\n"})
    saved = save(repo)
    assert saved["path"] == ".nicodeen/handover/feature/cancel.md" and saved["to_settle"] == [] and saved["uncommitted"] == ["src/orders.js"]
    assert git(repo, "status", "--porcelain") == " M src/orders.js\n"
    text = (repo / saved["path"]).read_text(encoding="utf-8")
    assert text.startswith("# Handover: feature/cancel\n\nSaved 2") and "“Add orders”, with 1 file not committed.\n\n## Goal" in text
    report = show(repo)
    assert report["note"] == NOTE and not any(report[name] for name in ("commits", "changed", "missing", "rewritten"))
    assert report["next_action"].startswith("Take the note's next step.") and "needs a yes" in report["next_action"]
    shown = show(repo, "--pretty")
    assert "Call `cancelOrder()`" in shown and "  Git sees no change since.\n" in shown and "nicodeen-handover" not in shown


def test_what_changed_since_is_told_and_what_was_only_committed_is_not(repo):
    write(repo, {"src/orders.js": "export function cancelOrder(id) {}\n", "draft.txt": "a\n", "keep.txt": "same\n"})
    save(repo)
    commit(repo, {"draft.txt": "b\n"}, "Cancel by id")
    write(repo, {"new.txt": "n\n"})
    report = show(repo)
    assert [line.split(" ", 1)[1] for line in report["commits"]] == ["Cancel by id"] and report["changed"] == ["draft.txt", "new.txt"]
    assert report["missing"] == [] and report["next_action"].startswith("Hold the note against what changed")
    commit(repo, {"src/orders.js": "export function dropOrder(id) {}\n", "package.json": "{}\n"}, "Rename")
    report = show(repo)
    assert [(item["line"], item["text"]) for item in report["missing"]] == [(8, "cancelOrder()"), (8, "npm test")]
    assert report["changed"] == ["draft.txt", "new.txt", "package.json", "src/orders.js"]
    shown = show(repo, "--pretty")
    assert "  Commits (2)\n" in shown and "  No longer in the project (2)\n    line 8: cancelOrder()" in shown


def test_names_that_are_wrong_when_it_is_saved_are_told_then_and_not_again(repo):
    saved = save(repo, NOTE.replace("`cancelOrder()`", "`cancelOrders()`").replace("## Goal\n", "Goal: \n").replace("## Next", "## Later"))
    assert [item["kind"] for item in saved["to_settle"]] == ["no-goal", "no-next", "no-such-name"] and "Correct" in saved["next_action"]
    assert saved["to_settle"][2] == {"kind": "no-such-name", "line": 8, "text": "cancelOrders()"}
    assert show(repo)["missing"] == []
    assert save(repo, NOTE + "word " * 1300)["to_settle"][0]["kind"] == "long"


@pytest.mark.parametrize("heading,looked_up", [("What didn't work", False), ("Failed approaches", False), ("Dead ends", False), ("Fix the failing test", True)])
def test_names_under_a_heading_that_says_what_failed_are_not_looked_up(repo, heading, looked_up):
    saved = load_runtime(SCRIPT).handover.save(repo, NOTE.replace("Did not work", heading))
    assert [item["text"] for item in saved["to_settle"]] == (["refundOrder()", "src/refunds.js"] if looked_up else [])


def test_a_secret_never_reaches_the_file(repo):
    secret, password = "sk-" + "ant-api03-" + "a1B2" * 12, "hunter2-" + "prod-9f3k"
    saved = save(repo, NOTE + f"\nThe key is {secret}.\n- **Password:** `{password}`\n")
    text = (repo / saved["path"]).read_text(encoding="utf-8")
    assert [(item["kind"], item["line"]) for item in saved["to_settle"]] == [("secret", 10), ("secret", 11)]
    assert secret not in text and password not in text and "- **Password:** `[REDACTED]`" in text
    assert "  [secret] line 11: what looks like a secret was taken out. Say where it is kept instead." in load_runtime(SCRIPT).handover._text(saved)
    settled = NOTE + "\nThe key is in `.env.local`.\n- **Password:** kept in 1Password, entry shop-db\n"
    assert save(repo, settled)["to_settle"] == [] and show(repo)["note"] == settled


def test_notes_that_were_replaced_are_kept(repo, monkeypatch):
    handover, older = load_runtime(SCRIPT).handover, repo / ".nicodeen/handover/main~old.md"
    handover.save(repo, NOTE)
    assert handover.save(repo, NOTE)["gaps"] == [] and handover.show(repo, None)["older"] is None  # It says the same.
    for word in ("draft", "final"):  # A session corrects its own note, which may not push out the one of the session before.
        [said] = handover.save(repo, NOTE + f"\nThis is the {word}.\n")["gaps"]
    assert re.fullmatch(r"The note it replaces, saved 2\d{3}-\d\d-\d\d \d\d:\d\d, is kept in \.nicodeen/handover/main~old\.md\.", said)
    kept = older.read_text(encoding="utf-8")
    assert kept.count("# Handover: main\n") == 2 and kept.index("the draft") < kept.rindex("# Handover") and "nicodeen-handover" not in kept
    shown = handover.show(repo, None)
    assert shown["note"].endswith("This is the final.\n") and shown["older"] == ".nicodeen/handover/main~old.md" and f"Older notes: {shown['older']}" in handover._text(shown)
    assert [note["path"] for note in handover.notes(repo)] == [str(repo / shown["path"])]
    monkeypatch.setattr(handover, "KEPT", len(kept) + 100)
    handover.save(repo, NOTE)
    kept = older.read_text(encoding="utf-8")
    assert kept.count("# Handover: main\n") == 2 and "the final" in kept and "the draft" in kept


@POSIX
@pytest.mark.parametrize("link, target", [("handover/feature", ""), ("handover/feature/x.md", "x.md"), ("handover/feature/x~old.md", "x.md"), ("handover", "")])
def test_a_link_that_came_with_the_project_leads_no_note_out_of_it(repo, tmp_path, link, target):
    outside = tmp_path / "outside"
    write(outside, {"x.md": "mine\n"})
    path = repo / ".nicodeen" / link
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(outside / target)
    git(repo, "switch", "-qc", "feature/x")
    for said in (save(repo, code=1), show(repo, code=1)):
        assert "is a symbolic link or junction" in said["error"]
    assert [file.name for file in outside.iterdir()] == ["x.md"] and (outside / "x.md").read_text(encoding="utf-8") == "mine\n"


def test_on_no_branch_a_commit_has_a_note_of_its_own(repo):
    handover = load_runtime(SCRIPT).handover
    git(repo, "switch", "-q", "--detach")
    first = handover.save(repo, NOTE)["path"]
    commit(repo, {"a.txt": "a\n"}, "Go on")
    report = handover.show(repo, None)
    assert report["path"] == first and [line.split(" ", 1)[1] for line in report["commits"]] == ["Go on"] and report["changed"] == ["a.txt"]
    second = handover.save(repo, NOTE)["path"]
    assert first != second and re.fullmatch(r"\.nicodeen/handover/[0-9a-f]{12}\.md", second) and handover.show(repo, None)["path"] == second
    git(repo, "checkout", "-q", "--detach", git(repo, "commit-tree", "-m", "Other work", "HEAD^{tree}").strip())
    missing = handover.show(repo, None)
    assert missing["error"] == "No note is saved for this commit." and {Path(note["path"]).name for note in missing["others"]} == {Path(first).name, Path(second).name}


def test_a_saved_note_can_be_changed_and_saved_again(repo):
    titled = "# Handover: searches\n\nSaved searches must keep working.\n\n" + NOTE  # Not a line that this command wrote.
    path = repo / save(repo, "\ufeff" + titled.replace("\n", "\r\n"))["path"]
    assert show(repo)["note"] == titled and b"\r" not in path.read_bytes()
    path.write_text(path.read_text(encoding="utf-8").replace("Let a customer", "Let any customer"), encoding="utf-8-sig")  # As PowerShell does.
    assert run_cmd("handover", "save", "--target-dir", str(repo), "--note", str(path))["success"]
    text = path.read_text(encoding="utf-8")
    assert text.count("# Handover:") == 2 and text.count("nicodeen-handover") == 1 and show(repo)["note"] == titled.replace("Let a", "Let any")


def test_a_note_from_another_branch_or_checkout_is_found_but_not_compared(repo):
    save(repo)
    git(repo, "worktree", "add", "-q", "-b", "side", str(repo.parent / "side"))
    assert save(repo.parent / "side")["gaps"] == ["This is a linked worktree: removing it deletes the note."]
    (repo.parent / "side/.nicodeen/handover/side.md").unlink()
    missing = show(repo.parent / "side", code=1)
    assert missing["error"] == "No note is saved for side." and [note["branch"] for note in missing["others"]] == ["main"]
    assert Path(missing["others"][0]["path"]) == repo / ".nicodeen/handover/main.md"
    git(repo, "switch", "-qc", "other")
    report = show(repo, "--branch", "main")
    assert report["note"] == NOTE and "changed" not in report and "main, and other is checked out" in report["next_action"]
    assert "Not compared: another branch is checked out." in show(repo, "--branch", "main", "--pretty")
    assert "no name for a branch" in show(repo, "--branch", "../../x", code=1)["error"]


def test_a_history_that_was_rewritten(repo):
    commit(repo, {"a.txt": "a\n"})
    save(repo)
    git(repo, "commit", "--amend", "-qm", "reworded")
    report = show(repo)
    assert report["rewritten"] and report["changed"] == [] and "no longer in this branch's history" in show(repo, "--pretty")


def test_a_repository_inside_this_one_counts_by_its_commit_and_its_files(repo):
    handover, linked, loose = load_runtime(SCRIPT).handover, repo / "libs/pay", repo / "tools/own"
    for inner in (linked, loose):
        write(inner, {"pay.js": "1\n"})
        git(inner, "init", "-q")
        commit(inner, {}, "First")
    git(repo, "add", "libs/pay")
    git(repo, "commit", "-qm", "Use it")
    handover.save(repo, NOTE)
    commit(linked, {"more.js": "1\n"}, "More")
    git(repo, "commit", "-qam", "Use more")
    git(repo, "config", "diff.ignoreSubmodules", "all")  # What hides it from a person may not hide it here.
    assert handover.show(repo, None)["changed"] == ["libs/pay"]
    write(linked, {"pay.js": "2\n"})
    assert handover.save(repo, NOTE)["uncommitted"] == ["libs/pay", "tools/own/"] and handover.show(repo, None)["changed"] == []
    write(linked, {"pay.js": "3\n"})
    assert handover.show(repo, None)["changed"] == ["libs/pay"]
    write(linked, {"pay.js": "2\n"})
    commit(loose, {"more.js": "1\n"})
    assert handover.show(repo, None)["changed"] == ["tools/own/"]
    git(linked, "commit", "-qam", "Second")
    assert handover.show(repo, None)["changed"] == ["libs/pay", "tools/own/"]


@POSIX
def test_a_file_that_can_be_run_and_a_link_that_leads_elsewhere_have_changed(repo):
    write(repo, {"run.sh": "npm test\n"})
    (repo / "latest").symlink_to("releases/1")
    save(repo)
    assert show(repo)["changed"] == []
    (repo / "run.sh").chmod(0o755)
    (repo / "latest").unlink()
    (repo / "latest").symlink_to("releases/2")
    assert show(repo)["changed"] == ["latest", "run.sh"]


def test_what_a_person_has_git_show_stays_out(repo):
    signed = git(repo, "cat-file", "commit", "HEAD").replace("\n\n", "\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n iQ==\n -----END PGP SIGNATURE-----\n\n", 1)
    made = subprocess.run(["git", "hash-object", "-t", "commit", "-w", "--stdin"], cwd=repo, input=signed.encode(), capture_output=True, check=True).stdout.decode().strip()
    save(repo)
    git(repo, "update-ref", "refs/heads/main", git(repo, "commit-tree", "-p", made, "-m", "On top", "HEAD^{tree}").strip())
    git(repo, "config", "log.showSignature", "true")
    git(repo, "config", "gpg.program", sys.executable)  # Any program that says something about a signature.
    assert len(git(repo, "log", "--format=%h", "-2").splitlines()) > 2
    assert [line.split(" ", 1)[1] for line in show(repo)["commits"]] == ["On top", "Add orders"]


def test_a_repository_that_git_refuses_is_no_folder_without_git(tmp_path):
    write(tmp_path / "shop", {".git": "gitdir: nowhere\n", "src/a.js": "1\n"})
    for report in (save(tmp_path / "shop", code=1), show(tmp_path / "shop/src", code=1)):
        assert report["error"].startswith(f"Git can't read the repository at {(tmp_path / 'shop').resolve()}: ")
    assert not list(tmp_path.rglob("*.md"))


def test_before_the_first_commit_and_without_git(tmp_path):
    fresh = tmp_path / "fresh"
    write(fresh, {"src/orders.js": "export function cancelOrder() {}\n", "package.json": '{"scripts": {"test": "x"}}\n'})
    assert save(fresh)["path"] == ".nicodeen/handover/HEAD.md"
    report = show(fresh)
    assert report["note"] == NOTE and "changed" not in report and report["missing"] == []
    assert "Without Git, only names were looked up" in show(fresh, "--pretty")
    git(fresh, "init", "-q", "-b", "main")
    assert save(fresh)["path"] == ".nicodeen/handover/main.md"
    commit(fresh, {"new.txt": "n\n"}, "First")
    report = show(fresh)
    assert [line.split(" ", 1)[1] for line in report["commits"]] == ["First"] and report["changed"] == ["new.txt"]


def test_a_check_that_passed_then_counts_only_for_the_same_files(repo, monkeypatch):
    handover = load_runtime(SCRIPT).handover
    proof = {"commands": ["npm test"], "passed": "2026-12-23 09:00"}
    monkeypatch.setattr(handover._finish_check, "proof", lambda target: proof)
    handover.save(repo, NOTE)
    assert "npm test passed on these files." in (repo / ".nicodeen/handover/main.md").read_text(encoding="utf-8")
    assert "npm test passed then, on the files as they are now." in "\n".join(handover._text(handover.show(repo, None)))
    for now in (None, {"commands": ["npm run lint"], "passed": "2026-12-23 10:00"}):  # The files changed, or another check passed on them.
        monkeypatch.setattr(handover._finish_check, "proof", lambda target, now=now: now)
        assert "npm test passed then. Run it again: nothing shows that it still does." in "\n".join(handover._text(handover.show(repo, None)))


def test_a_check_of_another_checkout_speaks_of_the_files_there(repo, monkeypatch):
    runtime, peer = load_runtime(SCRIPT), repo.parent / "peer"
    git(repo, "worktree", "add", "-qb", "side", str(peer))
    monkeypatch.setattr(runtime.handover._finish_check, "proof", lambda target: {"commands": ["npm test"], "passed": "2026-12-23 09:00"})
    for root in (repo, peer):
        runtime.handover.save(root, NOTE)
    said = {row["branch"]: runtime.workflow_brief._note(row)[-1] for row in runtime.handover.told(repo, ["src/orders.js"], 5, [])[0]}
    assert said == {"main": "  npm test passed then, on the files as they are now.", "side": "  npm test passed then, on the files as they are there now."}


def test_many_and_large_files_are_told_by_size_and_time(repo, monkeypatch):
    handover = load_runtime(SCRIPT).handover
    monkeypatch.setattr(handover, "MANY", 1)
    write(repo, {"a.bin": "a\n", "b.bin": "b\n"})
    handover.save(repo, NOTE)
    assert handover.show(repo, None)["changed"] == []
    write(repo, {"b.bin": "bigger\n"})
    assert handover.show(repo, None)["changed"] == ["b.bin"]


def test_a_new_folder_stands_for_its_many_files(repo, monkeypatch):
    handover = load_runtime(SCRIPT).handover
    monkeypatch.setattr(handover, "MANY", 3)
    write(repo, {"plans/a.txt": "a\n", "plans/b.txt": "b\n"})
    handover.save(repo, NOTE)
    write(repo, {f"data/{part}/{number}.json": "1\n" for part in "ab" for number in range(3)})
    assert handover.show(repo, None)["changed"] == ["data/"]  # What the note knows by name stays so.
    assert handover.save(repo, NOTE)["uncommitted"] == ["data/", "plans/"] and handover.show(repo, None)["changed"] == []
    commit(repo, {}, "Add the data")
    assert handover.show(repo, None)["changed"] == []
    write(repo, {"data/b/1.json": "more\n"})
    assert handover.show(repo, None)["changed"] == ["data/"]


@pytest.mark.parametrize("damage,said", [
    (lambda text: text.split("<!--")[0], "has lost its last line"), (lambda text: text.replace('"saved"', '"when"'), "this version can't read"),
    (lambda text: re.sub(r'"saved": "[^"]+"', '"saved": null', text), "this version can't read"),
    (lambda text: text.replace('"checked": null', '"checked": true'), "this version can't read"),
    (lambda text: text.replace('"checked": null', '"checked": {"commands": [1]}'), "this version can't read")])
def test_a_note_without_its_facts_is_not_guessed_at(repo, damage, said):
    path = repo / save(repo)["path"]
    path.write_text(damage(path.read_text(encoding="utf-8")), encoding="utf-8")
    assert said in show(repo, code=1)["error"]
    assert run_cmd("help", "--target-dir", str(repo))["notes"] == []


def test_an_empty_note_and_a_missing_file_are_refused(repo):
    assert "The note is empty." in save(repo, "## Next\n", code=1)["error"]
    assert run_raw("handover", "save", "--target-dir", str(repo), "--note", str(repo / "none.md")).returncode == 1
    assert show(repo, code=1)["next_action"].startswith("Ask the user where the work stopped.")


def test_help_offers_the_note_when_there_is_no_plan(repo):
    save(repo)
    result = run_cmd("help", "--target-dir", str(repo))
    assert result["topic"] == "resume" and "go on from the note" in result["prompt"] and [note["branch"] for note in result["notes"]] == ["main"]
    assert "Read it with handover show." in run_raw("help", "--target-dir", str(repo), "--pretty").stdout


def test_help_offers_only_the_note_of_what_is_checked_out(repo, monkeypatch):
    handover, side = load_runtime(SCRIPT).handover, repo.parent / "side"

    def offered(folder):
        with monkeypatch.context() as patch:
            patch.setattr(subprocess, "Popen", lambda *_args, **_options: pytest.fail("Help may not run Git."))
            return [Path(note["path"]).name for note in handover.current(folder)]

    handover.save(repo, NOTE)
    assert offered(repo) == offered(repo / "src") == ["main.md"]
    git(repo, "worktree", "add", "-q", "-b", "side", str(side))
    assert offered(side) == []
    handover.save(side, NOTE)
    assert offered(side / "src") == ["side.md"]
    (side / ".git").unlink()  # Windows hides it, and lets nobody write to a hidden file.
    write(side, {".git": "gitdir: ../shop/.git/worktrees/side\n"})
    assert offered(side) == ["side.md"]
    git(repo, "switch", "-qc", "next")
    assert offered(repo) == [] and run_cmd("help", "--target-dir", str(repo))["topic"] == "browse"
    git(repo, "switch", "-q", "--detach")
    assert offered(repo) == [] and handover.save(repo, NOTE) and [len(name) for name in offered(repo)] == [15]
    (repo / ".git/HEAD").unlink()
    assert "HEAD" in run_cmd("help", "--target-dir", str(repo))["warnings"][0]
