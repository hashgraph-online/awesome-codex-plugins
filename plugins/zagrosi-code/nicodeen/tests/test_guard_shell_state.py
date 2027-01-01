"""What the guard knows of folders and variables after commands that may be skipped, fail, loop or run other code."""

from __future__ import annotations

import os
import shlex

import pytest

from guard_support import allow, bash, denied, event, forge, git, guard, repo, root, rules_of, settings, shells, tree


@pytest.mark.parametrize("command, error", [
    ("sudo -R /opt rm -rf build", "sudo --chroot runs the command under another root"),
    ("env -S 'rm -rf $UP'", "env -S text expands more than ${NAME}"),
    ("env -S 'rm -rf \"build'", "env -S text leaves a quote open"),
    ("env -S 'rm -rf \\q'", "env -S text holds an escape env rejects"),
    ("printf '%x' 5 | sh", "printf pipes text into a shell with %x, which the guard does not read; write the command "
                           "directly."),
    ("printf '%q ' rm -rf / | bash", "printf pipes text into a shell with %q"),
    ("printf '%d' 012 | sh", "printf pipes '012' through %d into a shell"),
    ("printf '%u' -1 | sh", "printf pipes '-1' through %u into a shell"),
    ("printf 'x%c' | sh", "printf pipes %c of an empty or non-ASCII argument into a shell"),
    ("printf -v x 'rm -rf ~' | sh", "printf takes -v before text it pipes into a shell"),
    ("printf 'a\\cb' | sh", "echo or printf pipes \\c into a shell"),
    ("echo 'rm\\x20-rf ~' | sh", "echo or printf pipes \\x into a shell, which shells print differently; write the "
                                "command directly."),
    ("printf '%b' 'a\\0' | bash", "a NUL character"),
    ("printf '%99999s' x | sh", "printf pipes text into a shell with %99999s"),
    ("printf '%9999s' " + "a " * 110 + "| sh", "printf pipes over 1048576 characters into a shell"),
])
def test_guard_denies_wrapped_or_piped_text_it_cannot_follow(guard, tree, command, error):
    text = denied(guard, tree, bash(command, tree), host="claude")
    assert rules_of(text) == ["guard-error"] and error in text, command


def test_guard_reads_echo_and_printf_text_only_where_it_feeds_a_shell(guard, tree):
    """Text the guard cannot read denies only when it is piped into a shell, and quotes in it read as written."""
    for command in ("printf '%q \\x41\\n' x", "printf '%q \\x41\\n' x | cat", "echo 'a\\x41\\c' | tr a b",
                    "printf 'echo \"hi\"\\n' | sh"):
        assert guard.decide(bash(command, tree), tree, host="claude") is None, command


@pytest.mark.parametrize("command", [
    "false && cd sub; rm -rf ../victim", "false && cd sub\nrm -rf ../victim", "[ -d sub ] && cd sub; rm -rf ../victim",
    "a && cd sub || rm -rf ../victim", "false || cd sub && true; rm -rf ../victim",
    "cd missing && true; rm -rf ../victim", "if false; then cd sub; fi; rm -rf ../victim",
    "if true; then :; else cd sub; fi; rm -rf ../victim", "if a; then cd sub; else rm -rf ../victim; fi",
    "if a; then :; elif cd sub; then :; fi; rm -rf ../victim", "while false; do cd sub; done; rm -rf ../victim",
    "until true; do cd sub; done; rm -rf ../victim", "for d in $L; do cd sub; done; rm -rf ../victim",
    "case x in y) cd sub;; esac; rm -rf ../victim", "case x in a) cd sub;; b) rm -rf ../victim;; esac",
    "case x in a) cd sub;& b) rm -rf ../victim;; esac", "case x in a) cd sub;;& b) rm -rf ../victim;; esac",
    "f() { cd sub; }; rm -rf ../victim", "function f { cd sub; }; rm -rf ../victim", "cd sub | true; rm -rf ../victim",
    "cd sub & rm -rf ../victim", "coproc cd sub && rm -rf ../victim", "X=~; false && X=build; rm -rf $X",
    "X=build; true || X=~; rm -rf $X", "cd missing && X=build; rm -rf ../$X", "X=$(a) && cd sub; rm -rf ../victim",
    "X+=$(a) && cd sub; rm -rf ../victim",
    "X=build; if a; then X=~; fi; rm -rf $X", 'cmd /c "(if exist x cd ..) & rd /s /q victim"',
    'cmd /c "if exist x cd .. & rd /s /q victim"', 'cmd /c "for %f in (a) do cd .. & rd /s /q victim"',
    'cmd /c "if exist x (echo) else if exist y (cd ..)\nrd /s /q victim"',
])
def test_delete_rule_reads_folders_and_variables_a_skipped_or_failed_command_leaves(guard, tree, command):
    """The guard cannot tell which way a condition goes, so the folder or variable may be either one."""
    assert "- delete-outside-project: it deletes " in denied(guard, tree, bash(command, tree), host="claude"), command


@pytest.mark.parametrize("command", [
    "while true; do rm -rf victim; cd ..; done", "for i in 1 2; do rm -rf victim; cd ..; done",
    "until false; do rm -rf victim; pushd ..; done", "X=build; while true; do rm -rf $X; X=~; done",
    "while true; do if a; then cd ..; fi; done; rm -rf build", "f() { rm -rf victim; }; cd ~; f",
    "f() ( rm -rf victim ); cd ~; f", "function f { rm -rf victim; }; cd ~; f", "function f() { rm -rf $X; }; X=~; f",
    "if a; then f() { X=build; }; fi; X=~; f; rm -rf $X", "f() { cd ..; }; f; rm -rf repo",
])
def test_delete_rule_reads_loop_passes_and_function_calls_where_they_run(guard, tree, command):
    """A loop body runs again from where it ended, and a function body runs wherever it is called."""
    assert "- delete-outside-project: it deletes " in denied(guard, tree, bash(command, tree), host="claude"), command


@pytest.mark.parametrize("command, error", [
    ("f() if true; then rm -rf build; fi", "it declares a function whose body is not { … } or ( … )"),
    ("$(echo f)() { rm -rf build; }", "it declares a function whose name only the shell knows"),
    ("f() { f; }; f", "commands nest deeper than"),
])
def test_guard_denies_functions_it_cannot_follow(guard, tree, command, error):
    text = denied(guard, tree, bash(command, tree), host="claude")
    assert rules_of(text) == ["guard-error"] and error in text, command


@pytest.mark.parametrize("command", [
    "cd sub && rm -rf ../build", "cd sub; rm -rf ../build", "cd sub || exit 1; rm -rf ../build",
    "cd sub && make; rm -rf ../build", "cd missing && rm -rf *", "{ cd sub; }; rm -rf ../build",
    "if [ -d build ]; then cd build && rm -rf *; fi", "if [ ! -d node_modules ]; then\n  npm install\nfi\nrm -rf dist",
    "for d in build dist; do (cd $d && make clean); done; rm -rf dist", "case x in a) cd sub;; b) rm -rf build;; esac",
    "f() { rm -rf build; }; f", 'for f in *.log; do rm -f "$f"; done',
    "cd sub; for x in a b; do :; done; rm -rf ../build", "cd sub && X=build; rm -rf ../$X",
    "X=build && Y=$X && cd sub && make; rm -rf ../$Y", '"$ENV/bin/python" -m pytest -rf; rm -rf build',
    '. ./y.sh; "$PY" -m pytest tests -q -rfE', '. ./y.sh; "$ENV/bin/pytest" tests -rf',
])
def test_delete_rule_passes_deletes_every_outcome_keeps_in_the_project(guard, tree, command):
    assert guard.decide(bash(command, tree), tree, host="claude") is None, command


@pytest.mark.parametrize("tool, command", [
    ("Bash", "eval 'cd ~'; rm -rf victim"), ("Bash", "X=build; eval 'X=~'; rm -rf $X"),
    ("Bash", "f() { X=~; }; eval f; rm -rf $X"), ("Bash", 'eval "$X"; rm -rf build'),
    ("Bash", "builtin eval 'cd ~'; rm -rf victim"), ("Bash", "source y.sh; rm -rf build"),
    ("Bash", ". ./y.sh; X=build; rm -rf $X"), ("Bash", "$CMD; rm -rf build"), ("Bash", "! cd sub && rm -rf ../build"),
    ("Bash", "export TMPDIR=~; bash -c 'rm -rf $TMPDIR/x'"), ("Bash", "TMPDIR=~ bash -c 'rm -rf $TMPDIR/x'"),
    ("Bash", "env TMPDIR=~ bash -c 'rm -rf $TMPDIR/x'"), ("Bash", "(export TMPDIR=~; bash -c 'rm -rf $TMPDIR/x')"),
    ("Bash", "TMPDIR=~ eval 'rm -rf $TMPDIR/x'"), ("Bash", 'env -u HOME bash -c "rm -rf ~/x"'),
    ("Bash", "f() { rm -rf ~; }; export -f f; bash -c f"), ("Bash", 'BASH_ENV=x bash -c "rm -rf build"'),
    ("Bash", "X=build; mapfile -t X <<< ~; rm -rf $X"), ("Bash", "X=build; getopts a: X; rm -rf $X"),
    ("Bash", "X=build; printf -v X ~; rm -rf $X"), ("Bash", "X=build; : ${X::=~}; rm -rf $X"),
    ("Bash", "X=; : ${X:=~}; rm -rf $X"), ("Bash", "X=build; read -r X <<< ~; rm -rf $X"),
    ("Bash", "X=build; typeset X=~; rm -rf $X"), ("Bash", "X=build; readonly X=~; rm -rf $X"),
    ("Bash", "X=build; export X=~; rm -rf $X"), ("Bash", "set -- ~; rm -rf $1"),
    ("Bash", "pushd ~; popd -n; rm -rf victim"), ("Bash", "pushd ~; dirs -c; popd; rm -rf victim"),
    ("Bash", "pushd -n ~; popd; rm -rf victim"), ("Bash", 'pushd ~ && pushd "$PWD" && pushd +1 && rm -rf victim'),
    ("Bash", "cd ~; pushd sub; pushd; rm -rf victim"), ("Bash", "cd -q && rm -rf victim"),
    ("Bash", "cd proj Library && rm -rf victim"), ("Bash", "export CDPATH=~; cd Documents && rm -rf victim"),
    ("Bash", "time cd ~; rm -rf victim"), ("Bash", 'cmd /c "call x.bat & rd /s /q build"'),
    ("PowerShell", "Push-Location -StackName s ~; Pop-Location; Remove-Item -Recurse victim"),
    ("PowerShell", ". ./x.ps1; Remove-Item -Recurse build"), ("PowerShell", "& ./x.ps1; Remove-Item -Recurse build"),
    ("PowerShell", "Invoke-Expression $x; Remove-Item -Recurse build"),
])
def test_delete_rule_reads_state_that_evaluated_sourced_and_nested_code_may_change(guard, tree, tool, command):
    """eval runs in the shell itself, a new shell gets what its caller exports, and code the guard did not read,
    such as a sourced file, may change the folder, any variable or what a command name runs."""
    payload = event(tool, {"command": command}, tree)
    assert "- delete-outside-project: it deletes " in denied(guard, tree, payload, host="claude"), command


@pytest.mark.parametrize("command, error", [
    ("trap 'rm -rf ~' EXIT", "it sets a trap"), ("trap 'cd ~' DEBUG; rm -rf victim", "it sets a trap"),
    ("TRAPEXIT() { rm -rf ~; }", "it declares a zsh trap function"),
    ("alias cd=pushd; cd ~; rm -rf build", "alias changes what later command names run"),
    ("enable -n cd; cd sub; rm -rf ../build", "enable changes what later command names run"),
    ("declare -n R=X; X=~; rm -rf $R", "declare -n declares a name reference"),
    ("mapfile -C cb -c 1 X < f; rm -rf build", "mapfile -C runs a callback"),
    ('read "$N" <<< ~; rm -rf build', "read sets a variable whose name only the shell knows"),
])
def test_guard_denies_shell_features_it_cannot_follow(guard, tree, command, error):
    text = denied(guard, tree, bash(command, tree), host="claude")
    assert rules_of(text) == ["guard-error"] and error in text, command


def test_guard_reads_a_virtual_environment_activate_script_as_setting_only_its_variables(guard, repo):
    """An activate script in `bin` or `Scripts` beside pyvenv.cfg changes PATH and its own variables, not the folder
    or Git's; any other sourced, dot-sourced or called script may change anything."""
    (repo / ".venv/bin").mkdir(parents=True)
    for command in (". .venv/bin/activate && git commit -m x", "source ./env.sh && git commit -m x"):
        assert "Git may run with variables" in denied(guard, repo, bash(command, repo), host="claude"), command
    (repo / ".venv/pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
    for tool, command in (
            ("Bash", "source .venv/bin/activate && pytest && git commit -m x"),
            ("Bash", ". .venv/bin/activate; rm -rf build"), ("Bash", "source .venv/Scripts/activate && rm -rf build"),
            ("PowerShell", ". ./.venv/bin/Activate.ps1; Remove-Item -Recurse build"),
            ("PowerShell", "& ./.venv/Scripts/Activate.ps1; Remove-Item -Recurse build"),
            ("Bash", 'cmd /c "call .venv/Scripts/activate.bat & rd /s /q build"')):
        assert guard.decide(event(tool, {"command": command}, repo), repo, host="claude") is None, command
    for command in ("source ./env.sh && git commit -m x", "source .venv/bin/activate.sh && git commit -m x",
                    "source activate && git commit -m x"):  # A bare name may be found on PATH.
        assert "Git may run with variables" in denied(guard, repo, bash(command, repo), host="claude"), command


def test_guard_reads_the_project_root_git_reports_from_inside_it(guard, repo):
    """`git rev-parse --show-toplevel` names the project root from any folder of it; from a nested repository, or
    with a variable that moves Git, it stays unknown."""
    git(repo / "sub", "init", "-q")
    (repo / "lib").mkdir()
    for command in ('cd "$(git rev-parse --show-toplevel)" && cat README.md', "cd lib && cd `git rev-parse "
                    "--show-toplevel` && rm -rf build", 'rm -rf "$(git rev-parse --show-toplevel)/build"'):
        assert guard.decide(bash(command, repo), repo, host="claude") is None, command
    text = denied(guard, repo, bash('cd sub && cd "$(git rev-parse --show-toplevel)" && cat config.json', repo),
                  host="claude")
    assert "in a folder the guard cannot resolve" in text
    text = denied(guard, repo, bash('cd "$(git rev-parse --show-toplevel)/.." && rm -rf repo', repo), host="claude")
    assert ", the project root." in text


def test_guard_says_how_a_call_it_cannot_read_would_pass(guard, repo):
    """An agent can write out what the shell would fill in; only then does it need the user, or a rule switched off."""
    allow(repo, push_remote=["github.com/acme/app"])
    way = "To allow: run it again with the values, paths and folders written out and Git in a call of its own; otherwise the user "
    for command, said in (('git push --force-with-lease origin "$B"', 'a branch only the shell knows, which may be "main", the default'),
                          ('git checkout "$SHA" -- README.md', "a revision is a value only the shell knows"),
                          ('rm -rf "$X"', "a path the guard cannot resolve"), ('cd "$X" && cat a.json', "in a folder the guard cannot resolve"),
                          ('curl "file://$P"', "a URL only the shell knows"), ('cd "$X" && git commit -m x', "Git could not list what it commits")):
        told = denied(guard, repo, bash(command, repo), host="claude")
        assert said in told and way in told, command
    assert way not in denied(guard, repo, bash("rm -rf ~", repo), host="claude")
    assert "every branch, including" in denied(guard, repo, bash("git push -f --all origin", repo), host="claude")


def test_guard_passes_git_reading_a_folder_only_the_shell_knows(guard, repo):
    """As after a `cd` to one: only what Git writes or sends there needs the folder."""
    for command in ('git -C "$W" status --short; git -C "$W" log --oneline -3; git -C "$W" rev-parse HEAD',
                    'for w in a b; do git -C "../$w" branch --show-current; done',
                    'while read -r w; do git -C "$w" status -sb; git -C "$w" fetch -q; done < list.txt'):
        assert guard.decide(bash(command, repo), repo, host="claude") is None, command
    for command, rule in (('git -C "$W" push origin x', "push-remote"), ('git -C "$W" commit -m x', "binary-commit"),
                          ('git -C "$W" checkout -- .', "guard-error"), ('git -C "$W" show HEAD:.env', "secret-read"),
                          ('git --git-dir "$W" status', "guard-error")):
        assert rules_of(denied(guard, repo, bash(command, repo), host="claude")) == [rule], command


def test_guard_passes_git_that_only_reads_where_variables_may_move_it(guard, settings):
    """After a sourced file, or with a GIT_ variable in the call, only what needs the repository is refused, by its rule."""
    for command in ("source ./env.sh; git status --short; git diff --stat main...HEAD -- sub; git log -3; git stash list",
                    "source ./env.sh && git show HEAD:sub/app.ts && git add -A . && git reset -q --soft HEAD~1",
                    "source ./env.sh; ls -la .claude; cat .claude/run.sh", "GIT_DIR=../x/.git git log -1",
                    "GIT_INDEX_FILE=/tmp/index git add -A; GIT_INDEX_FILE=/tmp/index git write-tree"):
        assert guard.decide(bash(command, settings), settings, host="claude") is None, command
    for command, rule in (("git commit -m x", "binary-commit"), ("git push origin x", "push-remote"), ("git checkout main", "guard-error"),
                          ("git reset --hard", "guard-error"), ("git restore .", "guard-error"), ("git st", "guard-error"),
                          ("git show HEAD:.env", "secret-read"), ("git show HEAD:home/.aws/credentials", "secret-read"),
                          ("git diff --output=.claude/settings.json", "guard-tamper"), ("git rm -rf .", "guard-error")):
        for before, why in (("source ./env.sh; ", "variables the guard does not know"), ("GIT_DIR=../x/.git ", "the command sets GIT_DIR")):
            told = denied(guard, settings, bash(before + command, settings), host="claude")
            assert rule in rules_of(told) and (rule in ("secret-read", "guard-tamper") or why in told), before + command


def test_a_repository_that_the_call_makes_first(guard, settings, tmp_path):
    """It is no part of the project. In a new folder of the project, though, Git finds the project's repository."""
    new = (tmp_path / "work/new").as_posix()
    for command in (f"git clone -q https://github.com/a/b {new} && cd {new} && git checkout -q v1.2",
                    f"git clone -q --no-checkout . {new} && git -C {new} checkout -q --detach v1.2 && git -C {new} reset -q --hard HEAD~1",
                    f"mkdir {new} && cd {new} && git init -q && echo a > a.txt && git add a.txt && git commit -qm a",
                    "mkdir docs && cd docs && echo a > a.md && git add a.md && git commit -qm a"):
        assert guard.decide(bash(command, settings), settings, host="claude") is None, command
    (settings / "shot.png").write_bytes(b"\0")
    git(settings, "add", "shot.png")
    (settings / ".claude/settings.json").write_text("{}\n", encoding="utf-8")
    for command, rule in (("mkdir docs && cd docs && git commit -qm a", "binary-commit"),
                          ("mkdir docs && cd docs && git checkout -- ../.claude", "guard-tamper"), ("mkdir docs && cd docs && git reset --hard", "guard-tamper")):
        assert rules_of(denied(guard, settings, bash(command, settings), host="claude")) == [rule], command
    plain = tmp_path / "plain"
    plain.mkdir()
    for command in ("git init -q && git fetch -q ../x main && git checkout -f FETCH_HEAD", "git clone -q ../x . && git checkout -q v1"):
        assert rules_of(denied(guard, plain, bash(command, plain), host="claude")) == ["guard-error"], command


@pytest.mark.parametrize("command", [
    "X=build; eval 'rm -rf $X'", "export X=build; bash -c 'rm -rf $X'", "trap - EXIT; rm -rf build", "trap -p",
    "alias", "X=build; for i in 1 2; do pushd sub; popd; done; rm -rf $X", "pushd sub && rm -rf ../build && popd",
    "cd sub && pushd .. && popd && rm -rf ../build", "./x.sh; rm -rf build", "bash x.sh; rm -rf build",
    "X=build; : ${X:=dist}; rm -rf $X", 'eval "$X"',
])
def test_delete_rule_passes_project_deletes_after_code_it_follows(guard, tree, command):
    assert guard.decide(bash(command, tree), tree, host="claude") is None, command


def test_reader_walks_nested_shell_text_once(forge, root):
    programs = [shell.program for shell in shells(forge, root, "bash -c \"bash -c 'rm -rf /x'\"")]
    assert programs == ["bash", "bash", "rm"]


def test_delete_rule_never_passes_contents_of_a_temp_folder_holding_the_project(guard, tree, monkeypatch):
    monkeypatch.setenv("TMPDIR", str(tree.parent))
    assert ", a parent of the project root." in denied(guard, tree, bash("find .. -mindepth 1 -delete", tree))


def test_delete_rule_follows_an_rsync_destination_link(guard, tree, tmp_path):
    try:
        (tree / "link").symlink_to(tmp_path / "home", target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks unavailable")
    assert ", the home folder." in denied(guard, tree, bash("rsync -a --delete dist/ link", tree))


def test_delete_rule_follows_a_link_only_with_a_trailing_separator(guard, tree, tmp_path):
    try:
        (tree / "link").symlink_to(tmp_path / "home", target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks unavailable")
    assert guard.decide(bash("rm -rf link", tree), tree) is None
    for command in ("rm -rf link/", "rm -rf link/.", "rm -rf link/*"):
        assert ", the home folder." in denied(guard, tree, bash(command, tree)), command


@pytest.mark.skipif(os.name == "nt", reason="Windows folds `..` before it follows a link")
def test_delete_rule_follows_a_link_in_the_longest_word_a_system_opens(guard, tree):
    """Linux counts the 4,096 characters of the word alone, not those of the folder that it starts from."""
    (tree / "out").symlink_to(tree.parent / "outside", target_is_directory=True)
    assert ", outside the project." in denied(guard, tree, bash("rm -rf out/" + "./" * 2_040 + "../victim", tree))
    # And zsh goes into a longer one piece by piece.
    assert ", outside the project." in denied(guard, tree, bash("cd -P out/" + "./" * 4_100 + "../victim && rm -rf data", tree))


def test_delete_rule_folds_dot_dot_against_the_name_cd_gives_a_folder(guard, tree, monkeypatch):
    """cd folds `..` against the name the shell gives its folder before links resolve, so past `alias`, a link to
    the project's `sub`, `cd ..` leaves the project, while a command's own paths resolve physically."""
    work, sub = tree.parent, tree / "sub"
    try:
        (work / "alias").symlink_to(sub, target_is_directory=True)
        (tree / "out").symlink_to(work / "outside", target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks unavailable")
    (work / "elsewhere").mkdir()
    monkeypatch.setenv("OLDPWD", str(tree / "build"))  # What the host's shell last left, not this call's.
    named = shlex.quote(str(work / "alias"))
    for command in ("cd ../alias && cd .. && rm -rf victim", "cd ../alias; cd ..; rm -rf victim",
                    'cd ../alias && cd "$PWD/.." && rm -rf victim', "cd ../alias && cd $(pwd)/.. && rm -rf victim",
                    "cd ../alias && cd ~+/.. && rm -rf victim",
                    "pushd ../alias && pushd ~ && popd && cd .. && rm -rf victim",
                    "cd ../alias && bash -c 'cd .. && rm -rf victim'", "cd ../alias && (cd .. && rm -rf victim)",
                    "cd out/../elsewhere && rm -rf victim", "cd nonexist/../sub; rm -rf ../victim",
                    f'PWD={shlex.quote(str(tree / "build"))}; cd .. && rm -rf "$PWD"', 'cd ~ && rm -rf "$OLDPWD"',
                    "set -P; cd out/.. && rm -rf victim", "setopt chase_links; cd out/.. && rm -rf victim"):
        assert "- delete-outside-project: it deletes " in denied(guard, tree, bash(command, tree)), command
    for command in ("Set-Location ../alias; Set-Location ..; Remove-Item -Recurse victim",
                    "Set-Location ../alias; Remove-Item -Recurse ../victim"):
        payload = event("PowerShell", {"command": command}, tree)
        assert "- delete-outside-project: it deletes " in denied(guard, tree, payload), command
    # A shell may name the folder it starts in as the host or an inherited PWD does.
    for command in (f"PWD={named} bash -c 'cd .. && rm -rf victim'",
                    f"export PWD={named}; bash -c 'cd .. && rm -rf victim'"):
        assert "- delete-outside-project: it deletes " in denied(guard, tree, bash(command, sub)), command
    started = bash("cd .. && rm -rf victim", work / "alias")
    assert "- delete-outside-project: it deletes " in denied(guard, tree, started)
    assert guard.decide(bash("cd .. && rm -rf victim", sub), tree) is None
    monkeypatch.setenv("PWD", str(work / "alias"))
    assert "- delete-outside-project: it deletes " in denied(guard, tree, bash("cd .. && rm -rf victim", sub))
    monkeypatch.delenv("PWD")
    if os.name == "nt":  # Windows folds `..` in any path against the name, so the rest stay unknown there.
        return
    for command in ("cd ../alias && rm -rf ../victim", "cd ../alias && rm -rf ~+/../victim",
                    "cd sub/../sub; rm -rf ../victim", 'cd sub && rm -rf "$OLDPWD/build"',
                    "cd ../alias && cd -P .. && rm -rf victim", "cd ../alias && bash -c 'rm -rf ../victim'"):
        assert guard.decide(bash(command, tree), tree) is None, command
