"""What the guard's shell reader finds in a command: programs, words, redirections, folders and nested scripts."""

from __future__ import annotations

import os

import pytest

from guard_support import forge, programs, root, shells


@pytest.mark.parametrize("command, expected", [
    ("a; b && c || d | e & f", ["a", "b", "c", "d", "e", "f"]),
    ("a\nb\n\nc", ["a", "b", "c"]),
    ("(a; b) && { c; }", ["a", "b", "c"]),
    ("echo $(rm -rf x) `ls y`", ["rm", "ls", "echo"]),
    ("diff <(sort a) b", ["sort", "diff"]),
    ("bash <<'EOF'\nrm -rf ~\nEOF", ["bash", "rm"]),
    ("cat <<'EOF' | sh\nrm -rf ~\nEOF", ["cat", "sh", "rm"]),
    ("printf '%s;' a 'b c' | sh -", ["printf", "sh", "a", "b"]),
    # %c prints the first character, and as with C's printf each shell prints no digit of 0 at precision 0, turns
    # the 0 flag off with a precision and gives %u no sign.
    ("printf '%c%c\\n' ls x | sh", ["printf", "sh", "lx"]), ("printf 'echo%.0d\\n' 0 | sh", ["printf", "sh", "echo"]),
    ("printf 'x%05.2d\\n' 5 | sh", ["printf", "sh", "x"]), ("printf '%+u%-3dz\\n' 5 7 | sh", ["printf", "sh", "57"]),
    ("echo -e 'a\\nb' | sh -s x", ["echo", "sh", "a", "b", "-e", "b"]),
    ("cat <<'EOF'\nrm -rf ~\nEOF\necho done", ["cat", "echo"]),
    ("sudo -u root env X=1 timeout 5 rm -rf build", ["sudo", "env", "timeout", "rm"]),
    ("bash -c 'rm -rf ~/x'", ["bash", "rm"]),
    ("/bin/RM.exe -rf x # rm -rf ~", ["rm"]),
    ("rm -rf \\\n  build", ["rm"]),
])
def test_shell_lexer_finds_every_command(forge, root, command, expected):
    assert programs(forge, root, command) == expected


def test_shell_lexer_reads_each_way_shells_print_echo_text(forge, root):
    """bash prints echo's text as given, and zsh, dash or a POSIX sh with its escapes read; when the two differ,
    neither reading is sure to run."""
    readings = shells(forge, root, "echo 'a\\nb' | sh")[2:]
    assert [(shell.program, shell.sure) for shell in readings] == [("anb", False), ("a", False), ("b", False)]
    *_, only = shells(forge, root, "echo a | sh")
    assert only.program == "a" and only.sure


def test_shell_lexer_expands_words_redirections_and_folders(forge, root):
    (root / "sub").mkdir()
    rm, = shells(forge, root, "rm -rf \"a b\" 'c'd $'e\\tf' 2>/dev/null")
    assert rm.texts() == ["-rf", "a b", "cd", "e\tf"]
    # The descriptor number is dropped: a redirection, never an argument.
    assert [(operator, [value.text for value in values]) for operator, values in rm.redirects] == [(">", ["/dev/null"])]
    *_, rm = shells(forge, root, "X=/opt; cd sub && rm -rf $X/y ${X}z")
    assert rm.texts() == ["-rf", "/opt/y", "/optz"] and rm.cwd == os.path.realpath(root / "sub")
    *_, rm = shells(forge, root, "(cd sub); rm x")
    assert rm.cwd == str(root)
    # An unterminated quote still splits word by word.
    assert [shell.texts() for shell in shells(forge, root, 'rm -rf "build')] == [None]  # Quotes left open.


@pytest.mark.parametrize("command, program", [
    ("cat <<EOF\n$(rm -rf ~)\nEOF", "rm"),
    ("echo ${x:-$(rm -rf ~)}", "rm"),
    ("echo $(( $(rm -rf ~) ))", "rm"),
    ("time -p rm -rf x", "rm"),
    ("function f { rm -rf x; }", "rm"),
    ("x=$(case a in a) rm -rf x;; esac)", "rm"),
    ("bash -c -e 'rm -rf x'", "rm"),
    ("env -S 'rm -rf x'", "rm"),
    ("flock /tmp/lock -c 'rm -rf x'", "rm"),
    ("setsid rm -rf x", "rm"),
    ("watch -n 1 rm -rf x", "rm"),
    ("npx rimraf@5 x", "rimraf"),
    ("grm -rf x", "rm"),
    ("=rm -rf x", "rm"),
    ("bash -euo pipefail -c 'rm -rf x'", "rm"),
    ("sh -eo pipefail -O extglob -c 'rm -rf x'", "rm"),
    ("sudo -Hu root rm -rf x", "rm"),
    ("env -iu HOME rm -rf x", "rm"),
    ("env -S'rm -rf x'", "rm"),
    ("ls | xargs -tI {} rm -rf {}", "rm"),
    ("declare -a x=($(rm -rf x))", "rm"),
    ("((i++)); bash -c 'rm -rf x'", "rm"),
    ("while read -r l; do :; done < <(ls); bash -c 'rm -rf x'", "rm"),
    (": $((rm -rf x); true)", "rm"),
    ("echo $(( (1 + $(rm -rf x)) * 2 ))", "rm"),
    ("bash -c 'rm -rf x'\necho ((", "rm"),
    ("echo ((\nbash -c 'rm -rf x'", "rm"),
    ('RM="rm -rf"; $RM x', "rm"),
])
def test_shell_lexer_finds_nested_and_wrapped_commands(forge, root, command, program):
    assert program in programs(forge, root, command), command


def test_shell_lexer_splits_env_strings_as_env_does(forge, root, monkeypatch):
    """GNU and BSD env -S: quotes, escapes, `\\_` between words, `#` and `\\c` ending the text, `${NAME}` from the
    environment env gets, and options read on in the words."""
    monkeypatch.setenv("X", "valx")
    *_, inner = shells(forge, root, r"""env -S "printf a\${X}b \"q\${X}\" 's\${X}' \\_x y\\_z #c d" tail""")
    assert inner.texts() == ["avalxb", "qvalx", "s${X}", "x", "y", "z", "tail"]
    *_, inner = shells(forge, root, r"""env -S "printf \"a\\_b\" a\\tb '' a#b \\c c" tail""")
    assert inner.texts() == ["a b", "a\tb", "", "a#b", "tail"]
    *_, inner = shells(forge, root, "env -S '-C .. -u X printf ${X}z' tail")  # It splits before it unsets.
    assert inner.cwd == os.path.realpath(root.parent) and inner.texts() == ["valxz", "tail"]
    *_, inner = shells(forge, root, "env -u X -S 'printf ${X}z ${NOPE_X}' tail")
    assert inner.argv[1:3] == [None, None] and inner.texts(3) == ["tail"]


def test_shell_lexer_skips_keywords_and_reads_redirections_in_text_it_cannot_parse(forge, root):
    *_, rm = shells(forge, root, "echo ((\nif true; then rm -rf x >log; fi")
    assert rm.program == "rm" and [(operator, [value.text for value in values]) for operator, values in rm.redirects] \
        == [(">", ["log"])]


def test_shell_lexer_splits_and_globs_unquoted_expansions_as_the_shell_does(forge, root):
    for name in ("a", "b"):
        (root / f"{name}.log").write_text("x", encoding="utf-8")
    *_, rm = shells(forge, root, 'f="x y"; rm -rf $f "$f" ${f}z')
    assert rm.texts() == ["-rf", "x", "y", "x y", "x", "yz"]
    *_, rm = shells(forge, root, 'p="*.log"; rm $p "$p"')
    assert [value.text for value in rm.argv[1]] == ["*.log"] and rm.argv[1][0].pattern == "*.log"
    assert rm.argv[2][0].pattern is None
    *_, rm = shells(forge, root, 'e=""; rm $e x')
    assert rm.texts() == ["x"]
    *_, rm = shells(forge, root, 'IFS=:; f="x:y"; rm $f')
    assert rm.argv[1] is None
    *_, rm = shells(forge, root, 'X=/opt; rm {$X,y} {"$X",z}')
    assert [[value.text for value in values] for values in rm.argv[1:]] == [["/opt", "y"], ["/opt", "z"]]
    *_, rm = shells(forge, root, "rm {'a,b',c}")
    assert [value.text for value in rm.argv[1]] == ["a,b", "c"]


@pytest.mark.parametrize("command", ["builtin cd sub && rm x", "command cd sub; rm x"])
def test_shell_lexer_follows_folders_builtin_and_command_change(forge, root, command):
    (root / "sub").mkdir()
    *_, rm = shells(forge, root, command)
    assert rm.program == "rm" and rm.cwd == os.path.realpath(root / "sub"), command


def test_shell_lexer_expands_braces_only_as_far_as_it_reads_them(forge, root, monkeypatch):
    """A short word can stand for more words than fit in a computer, and a host does not wait for a guard that takes so long."""
    globs, calls = forge.shell_globs, []
    split = globs._split_top
    monkeypatch.setattr(globs, "_split_top", lambda *given: calls.append(given) or split(*given))
    assert len(globs.braces("{a,b}" * 16)) == globs.CANDIDATES + 1 and len(calls) < 1000
    assert globs.braces("x{a,{b,c}d}{1,2}") == ["xa1", "xa2", "xbd1", "xbd2", "xcd1", "xcd2"]
    assert "rm" in programs(forge, root, f"echo {'{a,b}' * 40}; rm -rf ~")


def test_shell_lexer_reads_an_array_as_a_value_whose_words_may_run(forge, root):
    (root / "sub").mkdir()
    for command in ("F=(); cd sub; rm x", "F=(a 'b c' # it's d\n e); F+=($X); cd sub; rm x", "declare -a F=(); cd sub; rm x",
                    "f() { local F=(a); echo; }; cd sub; F=(b)\nrm x"):
        *_, rm = shells(forge, root, command)
        assert rm.texts() == ["x"] and rm.sure and rm.cwd == os.path.realpath(root / "sub"), command
    assert [(shell.program, shell.sure) for shell in shells(forge, root, 'CMD=(rm -rf x); "${CMD[@]}"')] == [
        ("rm", False), (None, True)]
    assert programs(forge, root, "F=(a)rm -rf x") == ["a", "rm"]  # In zsh.


def test_shell_lexer_knows_a_command_by_the_file_its_path_ends_with(forge, root):
    """Its folder may be unknown, but a path names a program, which leaves the shell's folder and variables alone."""
    for command in ('"$ENV/bin/python" x', '"$(dirname "$PY")"/python x', '"$ENV/bin/python.exe" x'):
        shell = shells(forge, root, command)[-1]
        assert shell.program == "python" and shell.text(0) is None, command
    for command in ('"$PY" x', '$ENV/bin/python x', '"$ENV/$PY" x', '"$ENV/" x'):  # An unquoted folder may hold a blank.
        assert shells(forge, root, command)[-1].program is None, command
    assert programs(forge, root, '& "$env:VENV\\Scripts\\python.exe" x', "PowerShell") == ["python"]


def test_shell_lexer_reads_powershell_nesting_and_splats(forge, root):
    assert "remove-item" in programs(forge, root, 'Write-Output @"\n$(Remove-Item -Recurse x)\n"@', "PowerShell")
    assert programs(forge, root, "Write-Output @'\n$(Remove-Item -Recurse x)\n'@", "PowerShell") == ["write-output"]
    splat, = shells(forge, root, "Remove-Item @options", "PowerShell")
    assert splat.texts() is None
    dash, = shells(forge, root, "Remove-Item \u2013Recurse x", "PowerShell")
    assert dash.texts() == ["-Recurse", "x"]


def test_shell_lexer_reads_powershell(forge, root):
    commands = shells(forge, root, "$x = 'a'; Remove-Item -Recurse -Force \"$x\"; Get-Content $env:HOME\\.env",
                      tool="PowerShell")
    assert [shell.program for shell in commands] == ["remove-item", "get-content"]
    assert commands[0].texts() == ["-Recurse", "-Force", "a"]
    assert commands[1].texts() == [os.environ["HOME"] + "\\.env"]
