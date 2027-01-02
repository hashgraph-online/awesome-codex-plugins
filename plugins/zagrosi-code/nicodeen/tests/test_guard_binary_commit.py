"""The binary-commit rule: media and large files that a commit would hold, as Git settles its options and index."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from guard_support import allow, bash, denied, forge, git, guard, media, repo, root, rules_of, tree, write_config


def test_binary_commit_denies_new_media_staged_or_added_in_the_command(guard, repo):
    shot = repo / "shots/Screenshot 1.png"
    media(shot)
    for command in ("git add -A && git commit -m x", "git add shots; git commit -m x", "git add . && git commit -qm x",
                    "git stage 'shots/Screenshot 1.png' && git commit -m x"):
        text = denied(guard, repo, bash(command, repo))
        assert rules_of(text) == ["binary-commit"] and "shots/Screenshot 1.png" in text, command
    # Nothing is staged yet, and a pathspec commits only files Git already tracks.
    for passing in ("git commit -m x", "git commit -m x shots"):
        assert guard.decide(bash(passing, repo), repo) is None, passing
    git(repo, "add", "shots")
    for command in ("git commit -m x", "git commit -m x shots"):
        assert rules_of(denied(guard, repo, bash(command, repo))) == ["binary-commit"], command
    for passing in ("git commit --dry-run -m x", "git status", "git commit -m x README.md"):
        assert guard.decide(bash(passing, repo), repo) is None, passing
    assert rules_of(denied(guard, repo, bash("git commit -i -m x README.md", repo))) == ["binary-commit"]
    allow(repo, binary_commit=["shots/*.png"])
    assert guard.decide(bash("git commit -m x", repo), repo) is None


def test_binary_commit_denies_large_binaries_up_to_max_bytes(guard, repo):
    (repo / "small.bin").write_bytes(b"\0" * 1024)
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    (repo / "big.txt").write_text("hello\n" * 1_100_000, encoding="utf-8")
    git(repo, "add", "small.bin", "big.txt")
    assert guard.decide(bash("git commit -m x", repo), repo) is None
    git(repo, "commit", "-qm", "small")
    git(repo, "add", "big.bin")
    assert "big.bin" in denied(guard, repo, bash("git commit -m x", repo))
    write_config(repo, {"version": 1, "rules": {"binary-commit": {"max_bytes": 10 * 1024 * 1024}}})
    assert guard.decide(bash("git commit -m x", repo), repo) is None
    write_config(repo, {"version": 1, "rules": {"binary-commit": {"max_bytes": 512}}})
    assert "big.bin" in denied(guard, repo, bash("git commit -m x", repo))


def test_binary_commit_reads_tracked_edits_only_with_all(guard, repo):
    (repo / "data.bin").write_bytes(b"\0" * 1024)
    git(repo, "add", "data.bin")
    git(repo, "commit", "-qm", "data")
    (repo / "data.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    assert guard.decide(bash("git commit -m x", repo), repo) is None
    for command in ("git commit -am x", "git commit -a -m x", "git commit --all -m x", "git commit -m x data.bin"):
        assert "data.bin" in denied(guard, repo, bash(command, repo)), command


def test_binary_commit_reads_optional_values_prefixes_and_relative_paths(guard, repo):
    (repo / "data.bin").write_bytes(b"\0" * 1024)
    git(repo, "add", "data.bin")
    git(repo, "commit", "-qm", "data")
    (repo / "data.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    for command in ("git commit -S -m x data.bin", "git commit -uno -m x data.bin", "git commit --mess x data.bin",
                    "git commit --dry-run --no-dry-run -am x"):
        assert "data.bin" in denied(guard, repo, bash(command, repo)), command
    assert guard.decide(bash("git commit --dry -am x", repo), repo) is None
    git(repo, "checkout", "--", "data.bin")
    media(repo / "shots/new.png")
    git(repo, "add", "shots")
    git(repo, "config", "diff.relative", "true")
    assert "shots/new.png" in denied(guard, repo, bash("git commit -m x", repo / "sub"))


@pytest.mark.parametrize("command", [
    *(f"{add} && git commit -m x" for add in (
        "git add --refresh data.bin", "git add --refresh -A", "git add --ignore-missing data.bin",
        "git add -n data.bin", "git add -N -A", "git add -p data.bin", "git add -e data.bin", "git add -i")),
    "false && git add data.bin; git commit -m x", "true || git add data.bin; git commit -m x",
    "true && git add data.bin; git commit -m x",  # The guard does not read what true does, so either may hold.
    "if [ -e none ]; then git add data.bin; fi; git commit -m x",
    "for f in; do git add data.bin; done; git commit -m x", "while false; do git add data.bin; done; git commit -m x",
    "case x in y) git add data.bin;; esac; git commit -m x", "f() { git add data.bin; }; git commit -m x",
    "git add data.bin & git commit -m x", "(false && git add data.bin); git commit -m x",
    "bash -c 'false && git add data.bin'; git commit -m x",
    "find . -name none -exec git add data.bin \\;; git commit -m x",
    "echo $(false && git add data.bin); git commit -m x",
    "git add --no-dry-run --dry-run data.bin && git commit -m x", "git commit -a --no-all -m x",
    "git add data.bin typo; git commit -m x", "git add -u data.bin typo || git commit -m x",
])
def test_binary_commit_keeps_a_staged_binary_an_add_may_leave(guard, repo, command):
    """A dry run, a refresh, `--ignore-missing` without --dry-run and `-N` stage no content, an interactive add may
    stage none, an add naming a path that matches nothing stops before it stages any, and the call may skip an
    add."""
    (repo / "data.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "data.bin")
    (repo / "data.bin").write_text("small\n", encoding="utf-8")
    grouped = command.startswith("(")  # PowerShell reads `( … )` otherwise, so on Windows another host is denied
    # for another reason.
    assert "data.bin" in denied(guard, repo, bash(command, repo), host="claude" if grouped else None), command
    if grouped and os.name == "nt":
        assert denied(guard, repo, bash(command, repo), host="codex"), command
    for passing in ("git add data.bin && git commit -m x", "git add data.bin; git commit -m x",
                    "git commit --no-all -a -m x"):
        assert guard.decide(bash(passing, repo), repo) is None, passing
    # A POSIX shell runs the group, and Git Bash its own bash in the same folder. PowerShell reads `{ … }` as a
    # script block, which it never runs, so the add may not run; from it, which bash runs, and where, is unknown.
    braced, nested = "{ git add data.bin; } && git commit -m x", "bash -c 'git add data.bin'; git commit -m x"
    for passing in (braced, nested):
        assert guard.decide(bash(passing, repo), repo, host="claude") is None, passing
    if os.name == "nt":
        assert "data.bin" in denied(guard, repo, bash(braced, repo), host="codex")
        assert "Git could not list what it commits" in denied(guard, repo, bash(nested, repo), host="codex")


def test_binary_commit_reads_each_reading_of_the_call_apart(forge, guard, repo, monkeypatch):
    """Codex reads a Bash call on Windows as a POSIX shell and as PowerShell, and an add one reading runs never
    counts for a commit in the other. Both readings are forced here, so this holds on every system."""
    (repo / "data.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "data.bin")
    (repo / "data.bin").write_text("small\n", encoding="utf-8")
    monkeypatch.setattr(forge.guard_context.Context, "dialects", property(lambda self: ("posix", "pwsh")))
    # PowerShell reads `{ … }` as a script block it never runs, so there the commit takes the staged binary.
    assert "data.bin" in denied(guard, repo, bash("{ git add data.bin; } && git commit -m x", repo))
    assert guard.decide(bash("git add data.bin; git commit -m x", repo), repo) is None


@pytest.mark.parametrize("on, off", [
    ("--dry-run", "--no-dry-run"), ("-n", "--no-dry"), ("-nv", "--no-dry-run"), ("--refresh", "--no-refresh"),
    ("-N", "--no-intent-to-add"), ("--intent-to-add", "--no-intent"), ("-u", "--no-update"),
    ("--ignore-missing", "--no-ignore-missing"),
])
def test_binary_commit_reads_add_options_as_git_settles_them(guard, repo, on, off):
    """Git reads an add's options in order, so the last of an option and its --no- form, short or cut short, wins:
    turned off, the add stages the new binary; turned on last, it stages none."""
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    assert "big.bin" in denied(guard, repo, bash(f"git add {on} {off} big.bin && git commit -m x", repo))
    assert guard.decide(bash(f"git add {off} {on} big.bin && git commit -m x", repo), repo) is None


def test_binary_commit_reads_adds_into_their_own_index_only(guard, repo):
    """An add stages into the index of the repository it runs in: one into another index leaves what this commit
    records as it is, and one staging another work tree's files into this index is denied."""
    (repo / "data.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "data.bin")
    (repo / "data.bin").write_text("small\n", encoding="utf-8")
    other = repo.parent / "b"
    other.mkdir()
    git(other, "init", "-q")
    (other / "data.bin").write_text("small\n", encoding="utf-8")
    for command in ("git -C ../b add data.bin; git commit -m x", "git -C ../b add data.bin && git commit -m x",
                    "git --git-dir=../b/.git --work-tree=../b add data.bin; git commit -m x",
                    "cd ../b && git add data.bin; cd ../repo && git commit -m x"):
        assert "data.bin" in denied(guard, repo, bash(command, repo)), command
    assert "another work tree" in denied(guard, repo, bash("git --work-tree=../b add data.bin; git commit -m x", repo))
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))  # A folder the call makes may lie in this repository.
    assert "binary-commit" in rules_of(denied(guard, repo, bash(
        "mkdir new && cd new && git add ../big.bin; cd .. && git commit -m x", repo)))
    for command in ("git -C ../b add data.bin; git add data.bin; git commit -m x",
                    "git -C ../b add data.bin && git -C ../b commit -m x",
                    "cd ../b && git add data.bin && git commit -m x"):
        assert guard.decide(bash(command, repo), repo) is None, command


def test_binary_commit_reads_intent_to_add_entries_as_empty(guard, repo):
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    media(repo / "shot.png")
    assert guard.decide(bash("git add -N big.bin shot.png && git commit -m x", repo), repo) is None
    assert guard.decide(bash("git add --renormalize . && git commit -m x", repo), repo) is None  # Tracked files only.
    for command in ("git add -N big.bin && git commit -am x", "git add -N big.bin && git commit -m x big.bin",
                    "git add --intent-to-add shot.png && git commit -a -m x"):
        assert "it commits " in denied(guard, repo, bash(command, repo)), command


def test_binary_commit_reads_new_files_an_add_n_hands_a_later_tracked_add(guard, repo):
    """A new file `git add -N` records counts as tracked for a later -u, -p or -e, which may stage its content."""
    media(repo / "shot.png")
    for command in ("git add -N shot.png && git add -u && git commit -m x",
                    "git add -N shot.png; git add -p; git commit -m x",
                    "git add -N . && git add -e shot.png && git commit -m x"):
        assert '"shot.png"' in denied(guard, repo, bash(command, repo)), command
    assert guard.decide(bash("git add -N shot.png && git add -u README.md && git commit -m x", repo), repo) is None


def test_binary_commit_reads_changes_an_interactive_commit_may_pick(guard, repo):
    (repo / "README.md").write_bytes(b"\0" * (6 * 1024 * 1024))
    media(repo / "shot.png")
    assert '"README.md"' in denied(guard, repo, bash("git commit -p -m x", repo))
    assert '"shot.png"' in denied(guard, repo, bash("git commit --interactive -m x", repo))


def test_binary_commit_reads_what_an_interactive_add_naming_no_path_may_pick(guard, repo):
    """`git add -i` naming no path may stage any change or untracked file in the work tree, wherever it runs, and -p
    or -e any tracked change. -i and -p ignore --refresh, --ignore-missing and -N and refuse -n; -e ignores -n."""
    media(repo / "shot.png")
    (repo / "nested").mkdir()
    for command in ("printf '4\\n*\\n\\n7\\n' | git add -i; git commit -m x",
                    "git add --interactive && git commit -m x", "git add -i --refresh && git commit -m x",
                    "git add -i -N && git commit -m x"):
        assert '"shot.png"' in denied(guard, repo, bash(command, repo)), command
    assert '"shot.png"' in denied(guard, repo, bash("git add -i && git commit -m x", repo / "nested"))
    for passing in ("git add -p && git commit -m x", "git add -e && git commit -m x", "git add -i -n; git commit -m x"):
        assert guard.decide(bash(passing, repo), repo) is None, passing
    (repo / "README.md").write_bytes(b"\0" * (6 * 1024 * 1024))
    for command in ("git add -p && git commit -m x", "git add --patch --ignore-missing && git commit -m x",
                    "git add -e && git commit -m x", "git add -e -n && git commit -m x"):
        assert '"README.md"' in denied(guard, repo, bash(command, repo / "nested")), command


def branch_with_a_binary(repo: Path) -> None:
    """Branch `other`: main with a 6 MiB big.bin, and ../big.patch adding it."""
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "checkout", "-qb", "other")
    git(repo, "add", "big.bin")
    git(repo, "commit", "-qm", "big")
    git(repo, "checkout", "-q", "main")
    (repo.parent / "big.patch").write_text(git(repo, "diff", "--binary", "main", "other"), encoding="utf-8")


@pytest.mark.parametrize("command", [
    "git apply --cached ../big.patch", "git apply --cach ../big.patch", "git apply --index ../big.patch",
    "git apply -v3 ../big.patch", "git apply -N ../big.patch", "git apply --stat --app --cached ../big.patch",
    'git apply "$patch"', "git update-index --add big.bin", "git update-index README.md",
    "git update-index --chmod=+x README.md", "git update-index --index-info",
    "git update-index --cacheinfo 100644,$(git rev-parse other:big.bin),big.bin",
    "git update-index --assume-unchanged README.md --add big.bin", "git read-tree other",
    "git restore --staged --source=other big.bin", "git restore -S -s other big.bin", "git restore -SW --sou=other .",
    "git checkout other -- big.bin", "git checkout other big.bin", "git checkout -p other",
    "git checkout --pathspec-from-file=list other", 'git restore --staged --source="$rev" big.bin', "git reset other -- big.bin",
    "git reset other big.bin", "git reset -p other", "git merge --squash other", "git merge --no-commit other",
    "git merge other", "git pull --ff-only", "git cherry-pick -n other", "git cherry-pick --continue",
    "git revert -n HEAD", "git rebase other", "git am ../patches.mbox", "git mergetool", "git stash apply --index",
    "git stash apply", "git stash pop", "git stash branch b", 'git stash "$verb"',
])
def test_binary_commit_denies_a_commit_after_git_staging_it_does_not_read(guard, repo, command):
    """A Git command that may stage content the guard doesn't read into the commit's index, from a patch, a blob, a
    tree other than HEAD's or a stash, or a merge, pick, revert, rebase or am that may stop with its result staged,
    denies a commit after it in the call."""
    branch_with_a_binary(repo)
    for joined in (f"{command} && git commit -m x", f"{command}; git commit -am x"):
        text = denied(guard, repo, bash(joined, repo))
        assert f"it commits after `git {command.split()[1]}`, which may stage content the guard" in text, joined
    assert guard.decide(bash(f"git commit -m x; {command}", repo), repo) is None  # Only what comes before counts.


@pytest.mark.parametrize("command", [
    "git apply ../big.patch", "git apply -p1 ../big.patch", "git apply --check --cached ../big.patch",
    "git update-index --assume-unchanged README.md", "git update-index --refresh -q",
    "git update-index --skip-worktree -- README.md", "git update-index --force-remove README.md",
    "git read-tree -n other", "git restore --staged README.md", "git restore --source=other README.md",
    "git checkout -- README.md", "git checkout HEAD -- README.md", "git checkout README.md", "git checkout other",
    "git checkout -b new other", "git reset -- README.md", "git reset README.md", "git reset --soft other",
    "git merge --abort", "git rebase --quit", "git stash", "git stash -u", "git stash push -m wip", "git stash list",
    "git mv README.md moved.md", "git rm --cached README.md", "git switch other", "git status",
    "git -C ../outside apply --cached ../big.patch", "git -C ../second read-tree other",
])
def test_binary_commit_passes_git_commands_that_stage_nothing_new(guard, repo, command):
    """Unstaging, a switch, `git mv`, `git rm --cached`, index marks, a patch applied to the work tree alone, a
    stash saved, and staging into another index or after the commit stage nothing the commit adds."""
    branch_with_a_binary(repo)
    git(repo.parent, "init", "-q", "second")  # Another repository, whose index the commit doesn't use.
    for joined in (f"{command} && git commit -m x", f"{command}; git commit -am x", f"git commit -m x; {command}"):
        assert guard.decide(bash(joined, repo), repo) is None, joined


def test_binary_commit_passes_exact_renames(guard, repo):
    media(repo / "a.png")
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "a.png", "big.bin")
    git(repo, "commit", "-qm", "media")
    git(repo, "mv", "a.png", "b.png")
    git(repo, "mv", "big.bin", "moved.bin")
    assert guard.decide(bash("git commit -m x", repo), repo) is None


@pytest.mark.parametrize("unstage", [
    ("rm", "--cached", "shot.png"), ("restore", "--staged", "--", "shot.png"),
    ("reset", "HEAD", "shot.png"), ("reset", "--", "shot.png"),
])
def test_binary_commit_reads_the_index_after_a_required_unstage(guard, repo, unstage):
    media(repo / "shot.png")
    (repo / "README.md").write_text("docs\n", encoding="utf-8")
    git(repo, "add", "README.md", "shot.png")
    command = f"git {' '.join(unstage)} && git commit -m docs"
    assert guard.decide(bash(command, repo), repo) is None
    git(repo, *unstage)
    git(repo, "commit", "-qm", "docs")
    assert git(repo, "diff", "--name-only", "HEAD^", "HEAD").splitlines() == ["README.md"]
    assert (repo / "shot.png").is_file()


def test_binary_commit_reads_consecutive_unstages_from_the_same_index(guard, repo):
    for name in ("first.png", "second.png"):
        media(repo / name)
    git(repo, "add", "first.png", "second.png")
    command = "git rm --cached first.png && git status --short && git restore --staged second.png && git commit -m docs"
    assert guard.decide(bash(command, repo), repo) is None
    assert '"second.png"' in denied(guard, repo, bash("git rm --cached first.png && git status && git commit -m docs", repo))


def test_binary_commit_drops_a_file_added_then_unstaged_in_the_same_call(guard, repo):
    media(repo / "new.png")
    command = "git add new.png && git rm --cached new.png && git commit --allow-empty -m docs"
    assert guard.decide(bash(command, repo), repo) is None


def test_binary_commit_path_can_take_worktree_contents_after_unstaging(guard, repo):
    (repo / "notes.txt").write_text("original\n", encoding="utf-8")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-qm", "notes")
    (repo / "notes.txt").write_bytes(b"abc\0")
    git(repo, "add", "notes.txt")
    write_config(repo, {"version": 1, "rules": {"binary-commit": {"max_bytes": 4}}})
    command = "git reset HEAD -- notes.txt && git commit -m docs -- notes.txt"
    assert '"notes.txt"' in denied(guard, repo, bash(command, repo))


@pytest.mark.parametrize("command", [
    "git rm --cached shot.png missing; git commit -m docs",
    "git rm --cached shot.png || git commit -m docs",
    "git rm -n --cached shot.png && git commit -m docs",
    "git restore --staged --patch shot.png && git commit -m docs",
    "git rm --cached shot.png && git add shot.png && git commit -m docs",
    "git rm --cached shot.png && git commit --interactive -m docs",
    "git -C ../other rm --cached shot.png && git commit -m docs",
])
def test_binary_commit_keeps_media_when_unstaging_is_uncertain(guard, repo, command):
    media(repo / "shot.png")
    git(repo, "add", "shot.png")
    git(repo.parent, "init", "-q", "other")
    assert '"shot.png"' in denied(guard, repo, bash(command, repo))


def test_binary_commit_drops_a_staged_file_whose_deletion_is_surely_staged(guard, repo):
    """A staged file deleted from the work tree leaves the commit where `add -u`, `-A`, a path or `commit -a` surely
    stages its deletion; where the add may not run or may stop, or the file is still there, the staged file counts."""
    media(repo / "shot.png")
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "shot.png", "big.bin")
    (repo / "shot.png").unlink()
    (repo / "big.bin").unlink()
    (repo / "README.md").write_text("docs\n", encoding="utf-8")
    for passing in ("git add -u; git commit -m cleanup", "git commit -am cleanup", "git add -A && git commit -m x",
                    "git add shot.png big.bin && git commit -m x", "git add shot.png big.bin; git commit -m x",
                    "git commit -m x shot.png big.bin README.md", "git add --no-all -A; git commit -m x",
                    "git add --ignore-removal -u; git commit -m x"):
        assert guard.decide(bash(passing, repo), repo) is None, passing
    # Git keeps a deleted file staged with --no-all or --ignore-removal, and stages nothing where a path matches
    # nothing, --renormalize finds a file deleted, or -A meets -u.
    for command in ("false && git add -u; git commit -m x", "git add -n -u && git commit -m x", "git commit -m x",
                    "git add -u shot.png big.bin typo; git commit -m x",
                    "git add --no-all shot.png big.bin; git commit -m x", "git add --ignore-removal .; git commit -m x",
                    "git add --renormalize .; git commit -m x", "git add -A -u; git commit -m x"):
        assert rules_of(denied(guard, repo, bash(command, repo))) == ["binary-commit"], command
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    text = denied(guard, repo, bash("git add -u; git commit -m x", repo))
    assert '"big.bin"' in text and '"shot.png"' not in text


def test_binary_commit_reads_pathspecs_in_the_modes_git_reads_them(guard, repo):
    """Git's global pathspec options set how an add or commit matches its paths, and the guard matches them alike;
    an add naming no path stages the whole tree in any mode."""
    media(repo / "shot.png")
    for command in ("git --icase-pathspecs add '*.PNG'; git commit -m x",
                    "git add ':(icase)*.PNG'; git commit -m x",
                    "git --literal-pathspecs --no-literal-pathspecs add '*.png'; git commit -m x",
                    "git --literal-pathspecs add -A; git commit -m x",
                    "git add shot.png; git --icase-pathspecs commit -m x '*.PNG'"):
        assert '"shot.png"' in denied(guard, repo, bash(command, repo)), command
    for passing in ("git --literal-pathspecs add '*.png'; git commit -m x",
                    "git --literal-pathspecs add '*.PNG'; git commit -m x",
                    "git --noglob-pathspecs add '*.png'; git commit -m x",
                    "git add shot.png; git --literal-pathspecs commit -m x '*.png'"):
        assert guard.decide(bash(passing, repo), repo) is None, passing
    for command, name in (("GIT_ICASE_PATHSPECS=1 git add '*.PNG'; git commit -m x", "GIT_ICASE_PATHSPECS"),
                          ("export GIT_LITERAL_PATHSPECS=1; git add -A; git commit -m x", "GIT_LITERAL_PATHSPECS"),
                          ("env GIT_GLOB_PATHSPECS=1 git add '*.png'; git commit -m x", "GIT_GLOB_PATHSPECS"),
                          ("env -u GIT_NOGLOB_PATHSPECS git commit -m x", "GIT_NOGLOB_PATHSPECS")):
        text = denied(guard, repo, bash(command, repo))
        assert rules_of(text) == ["binary-commit"] and name in text, command


def test_binary_commit_reads_the_pathspec_variables_git_inherits(guard, repo, monkeypatch):
    """The pathspec variables the hook inherits set how Git matches paths, as their options do; a value the guard
    does not read as a boolean is a guard error."""
    media(repo / "shot.png")
    monkeypatch.setenv("GIT_ICASE_PATHSPECS", "yes")
    assert '"shot.png"' in denied(guard, repo, bash("git add '*.PNG'; git commit -m x", repo))
    monkeypatch.delenv("GIT_ICASE_PATHSPECS")
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")
    for command in ("git add -A; git commit -m x", "git --no-literal-pathspecs add '*.png'; git commit -m x"):
        assert '"shot.png"' in denied(guard, repo, bash(command, repo)), command
    assert guard.decide(bash("git add '*.png'; git commit -m x", repo), repo) is None
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "2")
    text = denied(guard, repo, bash("git commit -m x", repo))
    assert "guard-error" in rules_of(text) and "Git inherits GIT_LITERAL_PATHSPECS" in text


def test_binary_commit_reads_attribute_pathspecs_from_the_attribute_source(guard, repo):
    """`:(attr:…)` pathspecs match the attributes of the tree --attr-source names, which do not decide what counts as
    binary; GIT_ATTR_SOURCE set in the command is a guard error."""
    if subprocess.run(["git", "--attr-source=HEAD", "version"], capture_output=True).returncode:
        pytest.skip("Git before 2.41 refuses --attr-source, whatever the guard says.")
    (repo / ".gitattributes").write_text("*.png shot\n*.bin diff\n", encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attributes")
    git(repo, "rm", "-q", ".gitattributes")
    git(repo, "commit", "-qm", "none")
    media(repo / "shot.png")
    command = "git --attr-source=HEAD~1 add ':(attr:shot)'; git commit -m x"
    assert '"shot.png"' in denied(guard, repo, bash(command, repo))
    assert guard.decide(bash("git add ':(attr:shot)'; git commit -m x", repo), repo) is None
    for command, name in (("GIT_ATTR_SOURCE=HEAD~1 git add ':(attr:shot)'; git commit -m x", "GIT_ATTR_SOURCE"),
                          ("GIT_ATTR_NOSYSTEM=1 git commit -m x", "GIT_ATTR_NOSYSTEM")):
        text = denied(guard, repo, bash(command, repo))
        assert rules_of(text) == ["binary-commit"] and name in text, command
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "big.bin")
    assert "6.0 MiB binary" in denied(guard, repo, bash("git --attr-source=HEAD~1 commit -m x", repo))


def test_binary_commit_denies_settings_that_change_what_an_add_matches(guard, repo, tmp_path):
    """Attribute and ignore settings given with -c change which files an add takes, so they deny."""
    ignore = tmp_path / "ignore"
    ignore.write_text("*.png\n", encoding="utf-8")
    git(repo, "config", "core.excludesFile", str(ignore))
    media(repo / "shot.png")
    assert guard.decide(bash("git add .; git commit -m x", repo), repo) is None
    for command, key in (("git -c core.excludesFile=none add .; git commit -m x", "core.excludesFile"),
                         ("git --config-env=core.attributesFile=X add .; git commit -m x", "core.attributesFile"),
                         ("git -c core.ignoreCase add .; git commit -m x", "core.ignoreCase")):
        assert f"sets {key} for Git" in denied(guard, repo, bash(command, repo)), command


def test_binary_commit_reads_an_interactive_pick_from_a_subfolder_over_the_whole_tree(guard, repo):
    """`commit --interactive` naming no path offers every untracked file, wherever in the work tree it runs."""
    media(repo / "shot.png")
    (repo / "nested").mkdir()
    assert '"shot.png"' in denied(guard, repo, bash("git commit --interactive -m x", repo / "nested"))


def test_binary_commit_reads_objects_as_stored_whatever_replaces_them(guard, repo):
    """`git replace` changes what Git shows for an object, and a `diff` attribute whether Git's diff reads it as text,
    not what a commit stores."""
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "big.bin")
    blob = git(repo, "rev-parse", ":big.bin").strip()
    git(repo, "replace", blob, git(repo, "rev-parse", "HEAD:README.md").strip())
    assert "6.0 MiB binary" in denied(guard, repo, bash("git commit -m x", repo))
    git(repo, "replace", "-d", blob)
    (repo / ".gitattributes").write_text("*.bin diff\n", encoding="utf-8")
    assert "6.0 MiB binary" in denied(guard, repo, bash("git commit -m x", repo))


@pytest.mark.skipif(os.name == "nt", reason="Windows file names hold no newline")
def test_binary_commit_reads_staged_sizes_whatever_the_name(guard, repo):
    """Git's batch reads one name per line, so the guard asks for each staged file's size by its object."""
    name = "data\n.bin"
    (repo / name).write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", name)
    assert "6.0 MiB binary" in denied(guard, repo, bash("git commit -m x", repo))


def test_binary_commit_denies_a_staged_size_git_cannot_read(forge, guard, repo, monkeypatch):
    """A missing object, or a size Git's answer does not hold as a number, denies rather than counting as none."""
    git(repo, "update-index", "--add", "--cacheinfo", f"100644,{'1' * 40},ghost.bin")
    text = denied(guard, repo, bash("git commit -m x", repo))
    assert rules_of(text) == ["binary-commit"] and 'Git could not read the size of "ghost.bin"' in text
    git(repo, "update-index", "--force-remove", "ghost.bin")
    (repo / "data.bin").write_bytes(b"\0" * 1024)
    git(repo, "add", "data.bin")
    assert guard.decide(bash("git commit -m x", repo), repo) is None
    read = forge.guard_context.Context.git_text

    def garbled(self, call, *args, data=None):
        text = read(self, call, *args, data=data)
        return text.replace(" blob ", " blob x") if args[0] == "cat-file" else text

    monkeypatch.setattr(forge.guard_context.Context, "git_text", garbled)
    assert 'Git could not read the size of "data.bin"' in denied(guard, repo, bash("git commit -m x", repo))


@pytest.mark.parametrize("failure", ["short", "empty", "missing"])
def test_binary_commit_denies_a_large_staged_object_git_cannot_read(forge, guard, repo, monkeypatch, failure):
    """The guard reads the start of each staged object at or above max_bytes; a read that returns less, fails or
    cannot start denies, in every reading of the call."""
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "big.bin")
    popen = subprocess.Popen

    def broken(argv, **options):
        if not ("cat-file" in argv and "blob" in argv):
            return popen(argv, **options)
        if failure == "missing":
            raise OSError("git is missing")
        return popen([sys.executable, "-c", "print('x')" if failure == "short" else "raise SystemExit(1)"], **options)

    monkeypatch.setattr(subprocess, "Popen", broken)
    for dialects in (("posix",), ("posix", "pwsh")):
        monkeypatch.setattr(forge.guard_context.Context, "dialects", property(lambda self, found=dialects: found))
        assert "Git could not" in denied(guard, repo, bash("git commit -m x", repo)), dialects


def test_binary_commit_reads_earlier_adds_through_the_commit_pathspecs(guard, repo):
    """A commit naming paths, or with --only, records HEAD with what the work tree holds for those of them the index
    lists by then, so an earlier add counts only where it matches them; --include records all that is staged."""
    (repo / "README.md").write_text("docs\n", encoding="utf-8")
    media(repo / "shots/shot.png")
    (repo / ".gitignore").write_text("ignored.png\n", encoding="utf-8")
    media(repo / "ignored.png")
    for passing in ("git add shots; git commit --only README.md -m docs", "git add shots && git commit -m x README.md",
                    "git add shots; git commit -m x '*.md'", "git add shots; cd shots && git commit -m x ../README.md",
                    "git add -N shots && git commit -m x README.md", "git add -N shots && git commit -i -m x README.md",
                    "git add shots; git commit --only --amend -m x", "git add -f ignored.png; git commit -m x shots"):
        assert guard.decide(bash(passing, repo), repo) is None, passing
    for command in ("git add shots; git commit -m x", "git add shots; git commit -m x shots",
                    "git add shots; git commit -m x '*.png'",
                    "git add shots; cd shots && git commit -m x shot.png",
                    "git add shots && git commit -i -m x README.md",
                    "git add -N shots && git commit -m x shots/shot.png",
                    "git add -f ignored.png; git commit -m x '*.png'"):
        assert rules_of(denied(guard, repo, bash(command, repo))) == ["binary-commit"], command


def test_binary_commit_reads_all_that_is_staged_around_an_interactive_pick(guard, repo):
    """`commit -p` or `--interactive` naming paths picks only among them, then records all that is staged, and for a
    path it names may keep what is staged rather than what the work tree holds."""
    (repo / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
    git(repo, "add", "big.bin")
    (repo / "README.md").write_text("docs\n", encoding="utf-8")
    for command in ("git commit -p -m x README.md", "git commit --interactive -m x README.md"):
        assert '"big.bin"' in denied(guard, repo, bash(command, repo)), command
    (repo / "big.bin").write_text("small\n", encoding="utf-8")
    assert '"big.bin"' in denied(guard, repo, bash("git commit -p -m x big.bin", repo))


@pytest.mark.skipif(os.name == "nt", reason="Windows drops the spaces that end a folder name")
def test_git_rules_read_a_top_folder_whose_name_ends_in_a_space(guard, repo):
    """Git prints the top folder with the spaces that end its name, so a work tree beside the project named as it is
    plus a space is not the project, and its files are found."""
    spaced = repo.parent / f"{repo.name} "
    spaced.mkdir()
    git(spaced, "init", "-q")
    (spaced / "victim").mkdir()
    text = denied(guard, repo, bash('rm -rf "$(git rev-parse --show-toplevel)/victim"', spaced), host="claude")
    assert rules_of(text) == ["delete-outside-project"]
    media(spaced / "shot.png")
    assert '"shot.png"' in denied(guard, repo, bash("git add shot.png && git commit -m x", spaced))


def test_binary_commit_needs_a_work_tree_and_denies_git_errors(guard, repo, tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    assert guard.decide(bash("git commit -m x", plain), repo) is None
    with (repo / ".git/config").open("a", encoding="utf-8") as config:
        config.write("[broken\n")
    text = denied(guard, repo, bash("git commit -m x", repo))
    assert rules_of(text) == ["binary-commit"] and "bad config" in text
