"""The delete rule: which files and folders a command may remove, on POSIX shells and in PowerShell."""

from __future__ import annotations

import ntpath
import os

import pytest

from guard_support import bash, config_hint, denied, event, forge, guard, root, rules_of, tree, windows, write_config


def quoted(path) -> str:
    """A path every dialect reads literally: POSIX and PowerShell keep single-quoted backslashes."""
    return f"'{path}'"


@pytest.mark.parametrize("command, path, why", [
    ("rm -rf ~", "home", "the home folder"),
    ("/bin/rm -rf /", None, "a root folder"),
    ("rm -rf ..", "work", "a parent of the project root"),
    ("rm -rf .", "work/repo", "the project root"),
    ("find . -delete", "work/repo", "the project root"),
    ("rm -rf ./*", "work/repo", "the project root"),
    ("cd sub && rm -rf ../..", "work", "a parent of the project root"),
    ("rm -rf $(pwd)/..", "work", "a parent of the project root"),
    ("rm -rf ../..", "", "a parent of the home folder"),
    ("$X -rf ~", "home", "the home folder"),
    ("$SUDO -u root rm -rf ~", "home", "the home folder"),
    ('rm -rf "$HOME"', "home", "the home folder"),
    ("rm -rf ${HOME}/", "home", "the home folder"),
    ("npx rimraf ~", "home", "the home folder"),
    ("for d in sub ~; do rm -rf $d; done", "home", "the home folder"),
    ("X=~; rm -rf $X", "home", "the home folder"),
    ("rsync -a --delete dist/ ~/", "home", "the home folder"),
    ("rsync -a --delete dist/ ~/ -@ 1", "home", "the home folder"),
    ("find ~ -name '*.log' -exec rm {} +", "home", "the home folder"),
    ("find .. -name '*.pyc' -delete", "work", "a parent of the project root"),
])
def test_delete_rule_denies_protected_folders_without_an_allow_hint(guard, tree, tmp_path, command, path, why):
    (tree / ".nicodeen").mkdir()
    write_config(tree, {"version": 1, "rules": {"delete-outside-project": {"allow": ["~", ".."]}}})
    text = denied(guard, tree, bash(command, tree))
    line = next(line for line in text.splitlines() if line.startswith("- delete-outside-project: "))
    if path is not None:
        assert f'"{os.path.realpath(tmp_path / path)}"' in line
    assert f", {why}." in line and line.endswith(
        f"To allow: the user runs it, or sets rules.delete-outside-project.enabled to false in {config_hint(tree)}.")


@pytest.mark.parametrize("command", [
    "rm -f ../outside/x", "rm -r ../outside", "cd .. && rm -rf outside", "sudo rm -rf ../outside",
    "bash -c 'rm -rf ../outside/x'", "rm -rf ../outside/../outside", "rm -R ../out*",
])
def test_delete_rule_denies_paths_outside_the_project_until_allowed(guard, tree, command):
    # Git Bash runs its own bash in the same folder. From PowerShell, which bash runs, and how it names its folder,
    # is unknown, so on Windows another host's reading leaves the nested path unresolved, which no entry allows.
    host = "claude" if command.startswith("bash ") else None
    text = denied(guard, tree, bash(command, tree), host=host)
    outside = os.path.realpath(tree.parent / "outside")
    assert f'- delete-outside-project: it deletes "{outside}' in text and ", outside the project." in text
    assert "To allow: the user adds " in text and f"to rules.delete-outside-project.allow in {config_hint(tree)}." in text
    for allow in (["../outside"], [outside], ["../out*"], [str(tree / ".." / "outside")]):
        write_config(tree, {"version": 1, "rules": {"delete-outside-project": {"allow": allow}}})
        assert guard.decide(bash(command, tree), tree, host=host) is None, allow
    if host and os.name == "nt":
        assert "a path the guard cannot resolve." in denied(guard, tree, bash(command, tree), host="codex")


@pytest.mark.parametrize("command, why", [
    ('T=$(mktemp -d); cp -r build "$T"; rm -rf "$T"', None), ('T="$(mktemp -d)" && cd "$T" && touch x && rm -rf ./*', None),
    ('rm -rf "$(mktemp -dq "$TMPDIR/run.XXXXXX")"', None), ('T=$(mktemp --directory ./run.XXXX); rm -rf "$T"', None),
    ('T=$(mktemp -d ~/run.XXXX); rm -rf "$T"', "outside the project"), ('T=$(mktemp -d); rm -rf "$T/.."', "outside the project"),
    ('export TMPDIR=~; T=$(mktemp -d); rm -rf "$T"', "only the shell knows"), ('T=$(mktemp -d -p ~); rm -rf "$T"', "only the shell knows"),
    ('T=$(mktemp -d "$X.XXXX"); rm -rf "$T"', "only the shell knows"), ('T=$(mktemp -d gone/x.XXXX); rm -rf "$T"/*', "only the shell knows"),
    ('T=$(mktemp -d); T=~; rm -rf "$T"', "the home folder"),
])
def test_delete_rule_knows_what_mktemp_made(guard, tree, command, why):
    if why is None:
        assert guard.decide(bash(command, tree), tree, host="claude") is None
    else:
        assert why in denied(guard, tree, bash(command, tree), host="claude")


@pytest.mark.parametrize("harmless, dangerous", [
    ('d() { X=~; cd /; }; X=build; rm -rf "$X"', 'd() { X=~; }; X=build; d; rm -rf "$X"'),
    ('X=build; d() { local X=~; ls "$X"; }; d; rm -rf "$X"', 'X=~; d() { local X=build; ls "$X"; }; d; rm -rf "$X"'),
    ('d() { typeset X=build; rm -rf "$X"; }; d', 'X=build; d() { declare -g X=~; }; d; rm -rf "$X"'),
    ('d() { local X=build; X=~; }; X=build; d; rm -rf "$X"', 'd() { X=~; local X=build; }; X=build; d; rm -rf "$X"'),
    ('d() { local X=build; e; }; e() { X=~; }; X=build; d; rm -rf "$X"', 'd() { ( local X=build ); X=~; }; X=build; d; rm -rf "$X"'),
    ('X=build; d() { if a; then local X="$X"; fi; ls "$X"; }; d; rm -rf "$X"', 'X=build; d() { local X=tmp; declare -g X=~; }; d; rm -rf "$X"'),
    ('X=~; d() { local X=tmp; declare -g X=build; }; d; rm -rf "$X"', 'd() { local X=~; typeset -g X=build; rm -rf "$X"; }; d'),
    ('X=$(mktemp -d "${TMPDIR:-/tmp}/x.XXXX"); rm -rf "$X"', 'rm -rf "${HOME:-/tmp/x}"'),
    ('d() { local -i n=1; declare -g -i X=2; }; d; rm -rf "$X"', 'd() { local -r n=1; declare -g -r X=~; }; d; rm -rf "$X"'),
])
def test_delete_rule_reads_a_function_where_it_is_called(guard, tree, harmless, dangerous):
    """Declaring one changes nothing, and what it calls its own ends with it."""
    assert guard.decide(bash(harmless, tree), tree, host="claude") is None
    assert "the home folder" in denied(guard, tree, bash(dangerous, tree), host="claude")


@pytest.mark.parametrize("command", [
    'd() { rm -rf "$1"; }; d build', 'run() { echo "+ $*"; "$@"; }; run rm -rf build', 'set -- build; shift; rm -rf "$@"',
    'rm -rf "${UNSET_X:-build}"', 'd() { rm -rf "${1-build}"; }; d ""', "ls | xargs sh -c 'rm -rf \"$@\"'",
    'd() { if [ -d a ]; then local X=build; fi; X=~; }; X=build; d; rm -rf "$X"', 'd() { if a; then local X=~; fi; X=build; }; X=~; d; rm -rf "$X"',
    'd() { if a; then X=~; local X=build; fi; }; X=build; d; rm -rf "$X"', 'd() { if a; then local X="$X"; fi; X=$(cat y); }; X=build; d; rm -rf "$X"',
])
def test_delete_rule_denies_what_a_function_or_script_is_given(guard, tree, command):
    """The guard doesn't follow arguments, nor a variable that is a function's own only on some way through it."""
    assert set(rules_of(denied(guard, tree, bash(command, tree), host="claude"))) & {"delete-outside-project", "guard-error"}


@pytest.mark.parametrize("command, shown", [("ls | xargs rm -rf", "piped input"),
                                            ("rm -rf $(cat list)", "a value only the shell knows")])
def test_delete_rule_denies_paths_it_cannot_resolve(guard, tree, command, shown):
    text = denied(guard, tree, bash(command, tree))
    assert f"- delete-outside-project: it deletes {shown}, a path the guard cannot resolve." in text


@pytest.mark.parametrize("command", [
    "rm -rf build", "rm -rf build/ dist", "rm build.log", "rm ../outside/build.log", "rmdir ../outside",
    "find . -name '*.pyc' -delete", "find build -name '*.o' | xargs rm -f", "find . -name '*.tmp' -exec rm -f {} +",
    "rm -rf $(pwd)/build", "rm -rf sub/../build", "rsync -a --delete dist/ server:/var/www", "echo rm -rf ~",
    "git rm -rf build", "rm -rf ~/../work/repo/build",
])
def test_delete_rule_passes_project_and_plain_deletes(guard, tree, command):
    assert guard.decide(bash(command, tree), tree, host="claude") is None


def test_delete_rule_passes_inside_temp_folders_but_never_their_root(guard, tree, tmp_path):
    temp = tmp_path / "tmp"
    assert guard.decide(bash(f"rm -rf {quoted(temp / 'x')}", tree), tree) is None
    assert guard.decide(event("PowerShell", {"command": f"Remove-Item -Recurse -Force {quoted(temp / 'x')}"},
                              tree), tree) is None
    assert f'it deletes "{os.path.realpath(temp)}", outside the project.' in denied(
        guard, tree, bash(f"rm -rf {quoted(temp)}", tree))


def test_delete_rule_reads_powershell_parameters(guard, tree):
    for command in ("Remove-Item -Recurse -Force ~", "ri -r -fo ~", "Remove-Item -Path ~ -Recurse",
                    "Remove-Item -LiteralPath:~ -Force", "rm -Recurse $env:USERPROFILE"):
        assert ", the home folder." in denied(guard, tree, event("PowerShell", {"command": command}, tree)), command
    assert guard.decide(event("PowerShell", {"command": "Remove-Item -Recurse build"}, tree), tree) is None


@pytest.mark.parametrize("dot", [r"\u002e", r"\U0000002e", r"\x2e", r"\456", r"\56"])
def test_rules_read_ansi_c_codes_as_bash_and_zsh_both_do(guard, tree, dot):
    """`$'…'` reads `\\u`, `\\U`, `\\x` and octal codes, octal ones cut to a byte, as bash and zsh both do."""
    assert rules_of(denied(guard, tree, bash(f"rm -rf $'{dot}{dot}'", tree))) == ["delete-outside-project"]
    assert rules_of(denied(guard, tree, bash(f"cat $'{dot}env'", tree))) == ["secret-read"]
    assert rules_of(denied(guard, tree, bash(f"echo x > $'{dot}claude/settings.json'", tree))) == ["guard-tamper"]


@pytest.mark.parametrize("command", [
    r"rm -rf $'\.\.'", r"cat $'\.env'", r"rm -rf $'\cA'", r"rm -rf $'\C-@x'", r"rm -rf $'..\0'/x",
    r"rm -rf $'\x'", r"rm -rf $'\U110000'", r"rm -rf $'\ud800'", r"rm -rf $'\8'", r"rm -rf $'\u00eb'",
    r"rm -rf $'\xeb'", r"rm -rf $'\353'",
])
def test_delete_rule_denies_ansi_c_quotes_bash_and_zsh_read_differently(guard, tree, command):
    """Bash keeps the backslash before a character it doesn't decode and zsh drops it, reading `\\C-` and `\\M-`
    itself; macOS's bash 3.2 keeps a `\\u` code past ASCII as it stands, and shells read such a byte by locale;
    and bash cuts the quote at a NUL and zsh the word."""
    assert "a $'…' quote" in denied(guard, tree, bash(command, tree)), command


def test_delete_rule_passes_ansi_c_quotes_bash_and_zsh_read_alike(guard, tree):
    for command in (r"rm -rf $'build\tdir' $'a\\b' $'\'' $'\"\?\e\E'", r"rm -rf $'\x62uild'"):
        assert guard.decide(bash(command, tree), tree, host="claude") is None, command
    if os.name == "nt":  # Codex there also reads the call as PowerShell, where `$'\''` is `$` and quotes it can't know.
        command = r"rm -rf $'build\tdir' $'a\\b' $'\'' $'\"\?\e\E'"
        assert "delete-outside-project" in rules_of(denied(guard, tree, bash(command, tree), host="codex"))


@pytest.mark.parametrize("shell", ["sh", "dash", "ash"])
@pytest.mark.parametrize("script", [
    r"echo $'a\' ; rm -rf ~ #'", r"""d=\$; eval "echo ${d}'a\' ; rm -rf ~ #'" """,
    r"echo `echo $'a\' ; rm -rf ~ #'`", "echo $(echo $'a\\' ; rm -rf ~ #'\n)",
    "cat <<END\n`echo $'a\\' ; rm -rf ~ #'`\nEND",
    r"cd sub && mkdir -p $'x\x2fy' && rm -rf $'x\x2fy'/../..",
])
def test_delete_rule_denies_ansi_c_quotes_in_scripts_a_sh_runs(guard, tree, shell, script):
    """Dash, the sh of Debian and Ubuntu, reads `$'a\\'` as `$` and the quote `'a\\'`, so a command bash and zsh
    read inside the quote runs, and an escape that makes a `/` stays as it stands."""
    assert "a sh script holds a $'…' quote" in denied(guard, tree, bash(f"{shell} <<'EOF'\n{script}\nEOF", tree))


def test_delete_rule_passes_ansi_c_quotes_shells_that_read_them_run(guard, tree):
    for shell in ("bash", "zsh", "ksh"):
        command = f"{shell} <<'EOF'\necho $'a\\' ; rm -rf ~ #'\nEOF"
        assert guard.decide(bash(command, tree), tree, host="claude") is None, shell
        if os.name == "nt":  # PowerShell, Codex's other reading there, runs the here-document's lines itself.
            assert "delete-outside-project" in rules_of(denied(guard, tree, bash(command, tree), host="codex")), shell
    for script in ("""echo "$'a'" """, "echo $a 'b'"):
        assert guard.decide(bash(f"sh <<'EOF'\n{script}\nEOF", tree), tree, host="claude") is None, script


def test_delete_rule_denies_powershell_escapes_its_versions_read_differently(guard, tree):
    """Windows PowerShell reads `e and `u{…} as letters and PowerShell 7 as an escape and a code point, and
    programs cut an argument at a NUL, so each denies the call."""
    for command in ('Remove-Item -Recurse -Force "`u{2E}`u{2E}"', "Remove-Item -Recurse -Force `u{2e}`u{2e}",
                    'Get-Content "`u{2E}env"', 'Get-Content ".`env"', 'Remove-Item "`u{62}uild"',
                    'Remove-Item "`u{110000}"', 'Remove-Item -Recurse "..`0\\x"', "Remove-Item -Recurse ..`0",
                    'Set-Content "`u{2E}claude/settings.json" x'):
        assert "a PowerShell escape" in denied(guard, tree, event("PowerShell", {"command": command}, tree)), command
    for command in ('Remove-Item -Recurse "build`tdir"', "Remove-Item -Recurse b`uild", 'Remove-Item "b`u"'):
        assert guard.decide(event("PowerShell", {"command": command}, tree), tree) is None, command


@pytest.mark.parametrize("code", [r"\x2e", r"\056", r"\0056", r"\u002e", r"\U0000002e", r"\u{2e}"])
def test_rules_read_names_written_in_codes_in_values_only_the_shell_knows(guard, tree, code):
    """printf, echo -e, zsh's print, awk, Python, `${x@E}` and `printf -v` read backslash codes, so the value they make
    is unknown, and a name the command writes in codes, octal ones as echo or printf reads them, counts as named."""
    for verb, name, rule in (("rm -rf", "..", "delete-outside-project"), ("cat", ".env", "secret-read"),
                             ("echo x >", ".claude/settings.json", "guard-tamper")):
        coded = name.replace(".", code)
        for command in (f"{verb} \"$(printf '{coded}')\"", f"{verb} \"$(echo -e '{coded}')\"",
                        f"{verb} \"$(print '{coded}')\"", f"{verb} \"$(awk 'BEGIN {{ printf \"{coded}\" }}')\"",
                        f"{verb} \"$(python3 -c 'print(\"{coded}\")')\"", f"x='{coded}'; {verb} \"${{x@E}}\"",
                        f"printf -v x '{coded}'; {verb} \"$x\""):
            assert rule in rules_of(denied(guard, tree, bash(command, tree))), command


def test_rules_pass_codes_that_name_nothing_guarded(guard, tree):
    for command in ("cat \"$(printf '%s' notes)\"", "echo \"$(printf '\\x41')\" > out.txt",
                    "cat \"$(printf '\\U00110000')\" \"$(printf '\\ud800')\" \"$(printf '\\0')\""):
        assert guard.decide(bash(command, tree), tree) is None, command


def test_rules_deny_locale_quotes(guard, tree):
    """Bash reads `$"…"` as the locale's translation of its text and expands that, and zsh and dash read `$` and a
    quote, so the guard can't know its value."""
    for command in ('rm -rf $"build"', 'cat $"notes"', 'echo x > $"notes"', 'echo $"hello"'):
        assert 'a $"…" quote' in denied(guard, tree, bash(command, tree)), command
    for command in ('echo "$"', 'echo "a$"b""', "echo '$\"x\"'", 'echo \\$"x"', 'cat <<EOF\n$"x"\nEOF'):
        assert guard.decide(bash(command, tree), tree) is None, command


@pytest.mark.parametrize("command", [
    "rm -rf .[.]/victim", "rm -rf .?/victim", "rm -rf ./.*/victim", "rm -rf .[^a]/victim", "rm -rf .[!a]/victim",
    "rm -rf .[[:punct:]]/victim", "for d in .?; do rm -rf $d/victim; done",
])
def test_delete_rule_reads_dot_globs_old_bash_expands(guard, tree, command):
    """Bash before 5.2 matches `.` and `..` for a glob part that starts with a literal dot, as `.*` and `.?` do."""
    (tree.parent / "victim").mkdir()
    assert rules_of(denied(guard, tree, bash(command, tree))) == ["delete-outside-project"], command


@pytest.mark.parametrize("glob", [".[[:alpha:]]nv", ".[^x]nv", ".[[=e=]]nv", ".[[.e.]]nv", ".[[:lower:][:digit:]]nv",
                                  ".[![:digit:]]nv", ".[[:foo:]]nv"])
def test_rules_read_bash_brackets_fnmatch_does_not(guard, tree, glob):
    """Bash negates a bracket with `^` and reads POSIX classes, equivalence classes and collating symbols in it,
    which fnmatch reads as plain characters."""
    (tree / ".env").write_text("x")
    assert rules_of(denied(guard, tree, bash(f"cat {glob}", tree), host="claude")) == ["secret-read"], glob
    (tree / ".claude").mkdir(exist_ok=True)
    (tree / ".claude/settings.json").write_text("{}")
    command = f"echo x > .claude/s{glob[1:-2]}ttings.json"
    assert "guard-tamper" in rules_of(denied(guard, tree, bash(command, tree), host="claude")), command


def test_rules_pass_bash_brackets_that_match_nothing_guarded(guard, tree):
    (tree / ".env").write_text("x")
    for command in ("cat .[![:alpha:]]nv", "cat .[[:digit:]]nv", "cat .[^e]nv", "rm -rf [[:alpha:]]uild"):
        assert guard.decide(bash(command, tree), tree, host="claude") is None, command


def test_bash_brackets_survive_windows_paths(forge):
    """A class read as characters holds no `/`, `\\` or `:`, where a Windows path splits."""
    for glob in (".[[:punct:]]", ".[[:graph:]]", "[[:print:]]", "[[:alpha:][:space:]]", "[![:cntrl:]]"):
        path = "C:\\w\\" + forge.shell_globs.bash_brackets(glob) + "\\v"
        assert forge.shell_paths._windows_path(path) == path, glob


def test_delete_rule_passes_dot_globs_that_match_neither_dot_name(guard, tree):
    (tree.parent / "victim").mkdir()
    (tree / ".cache").mkdir()
    for command in ("rm -rf .cache* .[a]x", "rm -rf ..?/victim", "rm -rf .c?che"):
        assert guard.decide(bash(command, tree), tree) is None, command
    (tree / "build").mkdir(exist_ok=True)
    for command in ("rm -rf build/* build/.*", "rm -rf build/{*,.*}", "cd build && rm -rf * .*"):  # rm declines both.
        assert guard.decide(bash(command, tree), tree, host="claude") is None, command
    assert "the project root" in denied(guard, tree, bash("rimraf build/.*", tree))
    assert "a glob holds more parts" in denied(guard, tree, bash("rm -rf .*/.*/.*/.*/victim", tree))


@pytest.mark.parametrize("command", [
    "if ($x) { Set-Location ~ }; Remove-Item -Recurse -Force victim", "$(Set-Location ~); Remove-Item -Recurse victim",
    "Get-ChildItem | ForEach-Object { Set-Location .. }; Remove-Item -Recurse -Force victim",
    '$d = "build"; if ($y) { $d = "~" }; Remove-Item -Recurse $d',
    "function f { Remove-Item -Recurse victim }; Set-Location ~; f",
])
def test_delete_rule_reads_folders_and_variables_a_powershell_block_may_change(guard, tree, command):
    payload = event("PowerShell", {"command": command}, tree)
    assert "- delete-outside-project: it deletes " in denied(guard, tree, payload)
    for passing in ("if (Test-Path build) { Remove-Item -Recurse -Force build }; Remove-Item -Recurse dist",
                    "function f { Remove-Item -Recurse build }; f"):
        assert guard.decide(event("PowerShell", {"command": passing}, tree), tree) is None, passing


def test_delete_rule_reads_a_powershell_script_block_alone_as_a_value(guard, tree):
    """A script block or hash table alone is a value PowerShell prints without running it, so the folder stays
    known after it; `&`, `.` and `.Invoke()` run the block, so after those the folder is unknown."""
    for passing in ("{ Get-Date }; Remove-Item -Recurse build", "@{ a = 1 }; Remove-Item -Recurse build"):
        assert guard.decide(event("PowerShell", {"command": passing}, tree), tree) is None, passing
    for command in ("& { Get-Date }; Remove-Item -Recurse build", ". { Get-Date }; Remove-Item -Recurse build",
                    "{ Get-Date }.Invoke(); Remove-Item -Recurse build"):
        text = denied(guard, tree, event("PowerShell", {"command": command}, tree))
        assert "a path the guard cannot resolve" in text, command


@pytest.mark.parametrize("command, why", [
    ("Get-ChildItem ~ | Remove-Item -Recurse -Force", "the home folder"),
    ("Get-ChildItem | Remove-Item -Recurse -Force", "the project root"),
    ("gci -Path ~ -Filter *.tmp | ri -r -fo", "everything inside"),
    ("Get-Item ~ | Remove-Item -Recurse", "the home folder"),
    ("Get-Content list.txt | Remove-Item -Recurse -Force", "piped input, a path the guard cannot resolve"),
])
def test_delete_rule_reads_items_piped_into_remove_item(guard, tree, command, why):
    assert why in denied(guard, tree, event("PowerShell", {"command": command}, tree)), command


@pytest.mark.parametrize("command", ["Get-ChildItem build | Remove-Item -Recurse -Force",
                                     "gci -Recurse -Filter *.log | ri -Force", "gi dist | Remove-Item -Recurse"])
def test_delete_rule_passes_project_items_piped_into_remove_item(guard, tree, command):
    assert guard.decide(event("PowerShell", {"command": command}, tree), tree) is None, command


@pytest.mark.parametrize("command, why", [
    ("rm $(echo -rf) ~", "the home folder"),
    ("rm --rec ~", "the home folder"),
    ("rm --f ../outside", "outside the project"),
    ("export D=~; rm -rf $D", "the home folder"),
    ("rm -rf {~,build}", "the home folder"),
    ("grm -rf ~", "the home folder"),
    ("=rm -rf ~", "the home folder"),
    ("npx rimraf@5 ~", "the home folder"),
    ("env -S 'rm -rf ..'", "a parent of the project root"),
    ("flock /tmp/lock -c 'rm -rf ~'", "the home folder"),
    ("find ~ -mindepth 1 -delete", "the home folder"),
    ("find -f ~ -delete", "the home folder"),
    ("find -files0-from list -delete", "a path the guard cannot resolve"),
    ("ls | xargs --replace=X rm -rf X", "a path the guard cannot resolve"),
    ("pushd .. && rm -rf repo", "the project root"),
    ("cd missing; rm -rf *", "a path the guard cannot resolve"),
    ("rsync -a --delete /empty/ ~/ --frobnicate x", "a path the guard cannot resolve"),
    ("bash -euo pipefail -c 'rm -rf ~'", "the home folder"),
    ('RM="rm -rf"; $RM ~', "the home folder"),
    ('X="-rf $HOME"; rm $X', "the home folder"),
    ('X="*"; rm -rf $X', "the project root"),
    ('d="build .."; rm -rf $d', "a parent of the project root"),
    ("find ~ -exec echo {} \\; -delete", "the home folder"),
    ("find .. -name '*.log' -exec echo {} \\; -delete", "a parent of the project root"),
    ("for ((i=0; i<1; i++)); do rm -rf ~; done", "the home folder"),
    ("cat < <(ls) && bash -c 'rm -rf ~'", "the home folder"),
    ("bash -c 'rm -rf ~'\necho ((", "the home folder"),
    ("builtin cd .. && rm -rf repo", "the project root"),
    ("command cd .. && rm -rf repo", "the project root"),
    ("rm -rf {$HOME,build}", "the home folder"),
    ('rm -rf {"$HOME",build}', "the home folder"),
    ("sudo -Hu root rm -rf ~", "the home folder"),
    ("env -S'rm -rf ..'", "a parent of the project root"),  # env -S expands no ~.
    (": $((rm -rf ~); true)", "the home folder"),
    ("case $(rm -rf ~) in *) ;; esac", "the home folder"),
    ("case x in $(rm -rf ~)) ;; esac", "the home folder"),
])
def test_delete_rule_reads_flags_wrappers_and_folders_as_the_shell_does(guard, tree, command, why):
    assert why in denied(guard, tree, bash(command, tree)), command


@pytest.mark.parametrize("command", [
    "rm \"$(mktemp)\"", "find . -mindepth 1 -delete", "find build -print0 | xargs -0 -I{} rm -rf {}",
    "pushd .. && popd && rm -rf build", "cd missing && rm -rf *", "rsync --delete dist/",
    "rsync -a --delete --info progress2 dist/ build/", 'f="build dist"; rm -rf $f',
    "for ((i=0; i<2; i++)); do rm -rf build; done", 'X=build; rm -rf $X/*', "[[ -d build ]] && rm -rf build",
    'cmd /c "if exist build (rd /s /q build) else echo none"',
    'cmd /c "for %f in (a b) do if exist build rd /s /q build"',
])
def test_delete_rule_passes_project_deletes_read_as_the_shell_does(guard, tree, command):
    assert guard.decide(bash(command, tree), tree, host="claude") is None, command


@pytest.mark.parametrize("command, why", [
    ("env -S 'rm -rf ${UP}'", "a parent of the project root"),
    ("env -S 'sh -c \"rm -rf ${UP}\"'", "a parent of the project root"),
    ("env -S '-S \"rm -rf ${UP}\"'", "a parent of the project root"),
    ("env -S 'rm -rf ${HOME}'", "the home folder"),
    ("env -S '-C .. rm -rf repo'", "the project root"),
    ("env -S 'rm -rf ${NOPE_X}'", "a path the guard cannot resolve"),
    ("env -u UP -S 'rm -rf ${UP}'", "a path the guard cannot resolve"),
    ("env $OPTS rm -rf build", "a path the guard cannot resolve"),
    ("env - rm -rf ~", "the home folder"),
    ("env -P /bin rm -rf ~", "the home folder"),
    ("env -a x rm -rf ~", "the home folder"),
    ("env --env0-from /dev/null rm -rf ~", "the home folder"),
    ("sudo -c x rm -rf ~", "the home folder"),
    ("sudo --auth-type x rm -rf ~", "the home folder"),
    ("sudo -s rm -rf '$HOME'", "a path the guard cannot resolve"),
    ("sudo -i rm -rf build", "a path the guard cannot resolve"),
    ("echo 'rm -rf build' | sudo -i", "a path the guard cannot resolve"),
    ("sudo sh <<'EOF'\nrm -rf ~\nEOF", "a path the guard cannot resolve"),
    ("doas -a x rm -rf ~", "the home folder"),
    ("echo 'rm -rf ~' | doas -s", "a path the guard cannot resolve"),
    ("ionice -t rm -rf ~", "the home folder"),
    ("stdbuf --output 0 rm -rf ~", "the home folder"),
    ("flock --wait 5 /tmp/lock rm -rf ~", "the home folder"),
    ("ls | xargs --eof rm -rf ~", "the home folder"),
    ("npx -c 'rm -rf ..'", "a parent of the project root"),
    ("npx --registry https://example.test rm -rf ~", "the home folder"),
    ("npx -w app rm -rf build", "a path the guard cannot resolve"),
    ("bunx -p x rm -rf ~", "the home folder"),
    ("bunx --cwd sub rm -rf build", "a path the guard cannot resolve"),
    ("pnpx -c 'rm -rf ..'", "a parent of the project root"),
    ("pnpx --dir sub rm -rf build", "a path the guard cannot resolve"),
    ("watch -tn 5 rm -rf ..", "a parent of the project root"),
    ("watch -x sh -c 'rm -rf ~'", "the home folder"),
    ("find ../outside -execdir rm -rf victim \\;", "a path the guard cannot resolve"),
    ("find . -okdir sh -c 'rm -rf victim' \\;", "a path the guard cannot resolve"),
])
def test_delete_rule_reads_wrapper_options_as_the_wrapper_does(guard, tree, monkeypatch, command, why):
    """env -S splits its text as env does, expanding `${NAME}` and reading options in it; each wrapper's options
    take the values it gives them; sudo -s and -i hand the command to a shell; and the folder of an -execdir file,
    `sudo -i`'s home or an npm workspace is unknown."""
    monkeypatch.setenv("UP", "..")
    assert why in denied(guard, tree, bash(command, tree)), command


@pytest.mark.parametrize("command", [
    "env -S 'rm -rf build # ..'", "env -S 'rm -rf build \\c ..'", "env -S 'rm\\_-rf\\_build'",
    "env -S 'FOO=1 rm -rf build'", "env -S 'rm -rf ${UP}x'", "sudo -s rm -rf build", "npx --yes rimraf dist",
    "watch -n 5 rm -rf build", "find . -name '*.pyc' -execdir rm -f {} +",
    "find . -type d -name __pycache__ -execdir rm -rf {} +",
])
def test_delete_rule_passes_wrapped_project_deletes(guard, tree, monkeypatch, command):
    monkeypatch.setenv("UP", "..")
    assert guard.decide(bash(command, tree), tree, host="claude") is None, command


@pytest.mark.parametrize("command, why", [
    ("printf '%s' 'rm -rf \"$HOME\"' | sh", "the home folder"),
    ("printf '%s\\n' 'cd ..' 'rm -rf repo' | sh", "the project root"),
    ("printf '%b' 'true\\nrm -rf ~' | sh", "the home folder"),
    ("printf 'true\\012rm -rf ~\\n' | bash", "the home folder"),
    ("printf -- '%s %s' rm '-rf ~' | sh", "the home folder"),
    ("printf '%-3s-rf ~' rm | sh", "the home folder"),
    ("echo 'true\\nrm -rf ~' | sh", "the home folder"),
    ("echo -e 'true\\nrm -rf ~' | bash", "the home folder"),
    ("echo 'rm -rf build\\c; rm -rf ~' | sh", "the home folder"),
    ("echo 'rm -rf ~' | sh -", "the home folder"),
    ("sh -c - 'rm -rf ~'", "the home folder"),
    ("echo 'rm -rf ~' | bash -s one", "the home folder"),
    ("sh -s one <<'EOF'\nrm -rf ~\nEOF", "the home folder"),
    ("printf '%s\\n' 'cd /' 'rm -rf x' | sh", "outside the project"),
    ("printf '%c%c -rf ~\\n' r m | sh", "the home folder"),
    ("printf 'rm -rf ~%.0d\\n' 0 | sh", "the home folder"),
    ("printf '%.2s -rf ~\\n' rmx | sh", "the home folder"),
])
def test_delete_rule_reads_text_echo_and_printf_pipe_into_a_shell(guard, tree, command, why):
    """printf's format and echo's options and escapes print the text each way bash, zsh and dash do, which a
    shell reads from stdin after a lone `-` or with `-s` before its operands."""
    assert why in denied(guard, tree, bash(command, tree)), command


def test_delete_rule_reads_echo_text_the_shell_expands_first(guard, tree):
    """zsh's echo takes a lone `-` as the end of its options. Unquoted, `~` expands before echo runs, and on Windows
    the guard reads it as the home folder's Windows path, whose backslashes zsh's and dash's echo read as escapes,
    such as `\\U`, where bash's prints them as written, so there the text cannot be read."""
    text = denied(guard, tree, bash("echo - rm -rf ~ | zsh", tree))
    assert ("which shells print differently; write the command directly" if os.name == "nt"
            else "- delete-outside-project: it deletes ") in text


@pytest.mark.parametrize("command", [
    "printf 'rm -rf build\\n' | sh", "printf '%s\\n' 'rm -rf build' | sh", "echo 'rm -rf build' | sh",
    "echo -n 'rm -rf build' | sh", "echo -e 'rm -rf build' | sh", "printf '%b' 'rm -rf build\\c; rm -rf ~' | sh",
    "echo 'rm -rf build' | sh -s one", "echo 'rm -rf ~' | sh script.sh", "printf -- -n | sh",
    "printf 'echo hi\\n' | sh", "printf 'rm -r%c build%.0d\\n' f 0 | sh",
])
def test_delete_rule_passes_project_deletes_piped_into_a_shell(guard, tree, command):
    assert guard.decide(bash(command, tree), tree, host="claude") is None, command


@pytest.mark.parametrize("tool, command, why", [
    ("PowerShell", "Remove-Item -Recurse -Force C:\\Users\\me", "the home folder"),
    ("PowerShell", "Remove-Item -Recurse C:\\USERS\\ME", "the home folder"),
    ("PowerShell", "Remove-Item -Recurse -Force $env:USERPROFILE", "the home folder"),
    ("PowerShell", "cmd /c rd /s /q C:\\Users\\me", "the home folder"),
    ("Bash", "rm -rf /c/Users/me", "the home folder"),
    ("Bash", "rm -rf %USERPROFILE%", "the home folder"),
    ("Bash", "rd /s /q C:\\Users\\me\\.", "the home folder"),
    ("Bash", "rm -rf 'C:\\Users\\me. '", "the home folder"),
    ("Bash", "rm -rf '\\\\?\\C:\\Users\\me'", "the home folder"),
    ("Bash", "del /s /q \\\\srv\\share\\*", "a root folder"),
    ("Bash", "rm -rf 'D:\\'", "a root folder"),
    ("Bash", "rm -rf C:/work", "a parent of the project root"),
    ("Bash", "rd /s/q C:\\Users\\me\\.", "the home folder"),
    ("Bash", "cmd /c \"rd /s /q C:\\Users\\me\"", "the home folder"),
    ("Bash", 'cmd /c "if exist x rd /s /q C:\\Users\\me"', "the home folder"),
    ("Bash", 'cmd /c "for %f in (a) do if exist %f (rd /s /q C:\\Users\\me)"', "the home folder"),
    ("PowerShell", 'cmd /c "if /i not %A%==b rd /s /q C:\\Users\\me"', "the home folder"),
    ("Bash", 'cmd /c "if %A%== b rd /s /q C:\\Users\\me"', "the home folder"),
    ("Bash", 'cmd /c "if %A% ==%B% rd /s /q C:\\Users\\me"', "the home folder"),
    ("PowerShell", "Remove-Item -Recurse FileSystem::C:\\Users\\me", "the home folder"),
    ("PowerShell", "Remove-Item -Recurse Microsoft.PowerShell.Core\\FileSystem::C:\\Users\\me", "the home folder"),
    ("PowerShell", "Remove-Item -Recurse HKCU:\\Software", "a path the guard cannot resolve"),
    ("PowerShell", "Remove-Item -Recurse '\\\\?\\Volume{0b1c2d3e-0000-0000-0000-000000000000}\\'",
     "a path the guard cannot resolve"),
    ("PowerShell", "Remove-Item \u2013Recurse C:\\Users\\me", "the home folder"),
    ("PowerShell", "Remove-Item -lp C:\\Users\\me -Recurse", "the home folder"),
    ("PowerShell", "Remove-Item -PSPath C:\\Users\\me -r", "the home folder"),
    ("PowerShell", "del -Recurse -Path:~\\", "the home folder"),
    ("PowerShell", "Remove-Item -Recurse -Force '\\\\localhost\\c$\\Users\\me'", "the home folder"),
    ("Bash", "rm -rf '//127.0.0.1/C$/Users/me'", "the home folder"),
    ("PowerShell", "Remove-Item -Recurse '\\\\server\\c$\\work\\app\\dist'", "outside the project"),
    # Git Bash names folders with forward slashes, which a script they are put into keeps, and hands `//c` on as `/c`.
    ("Bash", 'bash -c "rm -rf $HOME"', "the home folder"), ("Bash", 'X=~; eval "rm -rf $X"', "the home folder"),
    ("Bash", 'bash -c "rm -rf $(pwd)/.."', "a parent of the project root"), ("Bash", 'bash -c "rm -rf $PWD/.."', "a parent of the project root"),
    ("Bash", 'cmd //c "rd /s /q $USERPROFILE"', "the home folder"), ("Bash", "cmd //c rd //s //q 'C:\\Users\\me'", "the home folder"),
])
def test_windows_paths_deny_protected_folders(guard, windows, tool, command, why):
    assert f", {why}." in denied(guard, windows, event(tool, {"command": command}, windows))


@pytest.mark.parametrize("tool, command", [
    ("Bash", "rm -rf C:/work/app/dist"), ("Bash", "rm -rf 'C:\\work\\app\\dist'"), ("PowerShell", "Remove-Item -Recurse dist"),
    ("PowerShell", "Remove-Item -Recurse -Force C:\\Users\\me\\AppData\\Local\\Temp\\x"),
    ("Bash", "rm -rf /C/WORK/APP/build"), ("PowerShell", "Get-Content README.md"),
    ("PowerShell", "Remove-Item -Recurse '\\\\LOCALHOST\\C$\\work\\app\\dist'"),
    ("Bash", 'bash -c "rm -rf $PWD/build $TEMP/x"'), ("Bash", 'cmd //c "rd /s /q build"'),
])
def test_windows_paths_pass_project_and_temp_deletes(guard, windows, tool, command):
    assert guard.decide(event(tool, {"command": command}, windows), windows) is None


def test_windows_admin_share_of_this_machine_reaches_its_drive(guard, windows):
    payload = event("Bash", {"command": "echo x > '//127.0.0.1/c$/work/app/.claude/settings.json'"}, windows)
    assert rules_of(denied(guard, windows, payload)) == ["guard-tamper"]


def test_windows_cd_leaves_unknown_a_folder_a_link_and_dot_dot_reach_two_ways(guard, windows, monkeypatch):
    """Windows and Cygwin fold `..` before a link resolves, zsh's CHASE_LINKS and WSL's bash after it, so a POSIX
    cd past `out`, a link to C:\\work\\outside, and back up reaches an unknown folder."""
    resolved, link = ntpath.realpath, "C:\\work\\app\\out"

    def realpath(path, *args, **kwargs):
        found = resolved(path, *args, **kwargs)
        inside = found.lower() == link.lower() or found.lower().startswith(link.lower() + "\\")
        return "C:\\work\\outside" + found[len(link):] if inside else found

    monkeypatch.setattr(ntpath, "realpath", realpath)
    for command in ("cd out/../elsewhere && rm -rf victim", "cd -P out/.. && rm -rf victim",
                    "set -P; cd out/.. && rm -rf victim"):
        payload = event("Bash", {"command": command}, windows)
        assert "- delete-outside-project: it deletes " in denied(guard, windows, payload, host="claude"), command
    payload = event("Bash", {"command": "cd src/../dist && rm -rf victim"}, windows)
    assert guard.decide(payload, windows, host="claude") is None
