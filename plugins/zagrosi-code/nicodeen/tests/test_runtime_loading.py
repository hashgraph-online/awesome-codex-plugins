"""Test fixtures keep fresh verified modules without importing the whole runtime."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path, PureWindowsPath

import pytest

from forge_test_helpers import save_run
from runtime_support import load_entrypoint, load_runtime, loaded_modules

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/zagrosi_skills.py"


def test_runtime_manifest_keys_and_cli_dispatch_ignore_native_path_separators(tmp_path, monkeypatch, capsys):
    class WindowsRelativePath(type(Path())):
        def relative_to(self, *other, **kwargs):
            return PureWindowsPath(super().relative_to(*other, **kwargs))

    entrypoint = load_entrypoint(SCRIPT)
    monkeypatch.setattr(entrypoint, "Path", WindowsRelativePath)
    assert str(WindowsRelativePath(SCRIPT.parent / "forge/cli.py").relative_to(SCRIPT.parent)) == "forge\\cli.py"
    assert entrypoint.main(["status", "--path", str(save_run(tmp_path))]) == 0
    assert json.loads(capsys.readouterr().out)["success"]
    assert set(entrypoint.load_runtime().MODULE_NAMES) == set(entrypoint.RUNTIME_MANIFEST)


def test_small_unit_fixture_loads_only_requested_modules():
    runtime = load_runtime(SCRIPT)
    assert loaded_modules(runtime.package) == ({"old_python"} if sys.version_info < (3, 11, 5) else set())
    assert runtime.markdown.requirement_ids("REQ-1 REQ-10") == ["REQ-1", "REQ-10"]
    loaded = loaded_modules(runtime.package)
    assert "markdown" in loaded
    assert not loaded & {"detached_context", "recovery", "installation", "cli"}


def test_the_command_line_loads_no_command_it_does_not_run():
    """Each command first reads the options of all: they stand in modules that import none of the code that answers them."""
    runtime = load_runtime(SCRIPT)
    pending, handlers = [runtime.cli.build_parser()], set()
    loaded = loaded_modules(runtime.package)
    while pending:
        parser = pending.pop()
        handlers.add(parser.get_default("handler"))
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                pending += action.choices.values()
    answering = {module.rpartition(".")[2] for module, _ in handlers - {None}}
    assert len(answering) > 50 and answering & loaded == {"cli"}


def test_fixture_patches_cannot_leak_between_runtimes(monkeypatch):
    first, second = load_runtime(SCRIPT), load_runtime(SCRIPT)
    monkeypatch.setattr(first.markdown, "requirement_ids", lambda text: ["patched"])
    assert second.markdown.requirement_ids("REQ-1") == ["REQ-1"]


def test_handoff_name_as_option_value_runs_selected_command(tmp_path, monkeypatch, capsys):
    entrypoint = load_entrypoint(SCRIPT)
    monkeypatch.chdir(tmp_path)
    save_run(Path("implement-evidence-handoff"))
    assert entrypoint.main(["status", "--path", "implement-evidence-handoff"]) == 0
    assert json.loads(capsys.readouterr().out)["success"]
    # Global options and `--` still select the privileged handoff, so its exact shape still applies.
    selector = ["--implementation-root", str(tmp_path / "root"), "--section", "S26"]
    runtime = load_runtime(SCRIPT)
    for main in (entrypoint.main, runtime.cli.main):  # the launcher and the runtime each guard the handoff
        for prefix in (["--pretty"], ["--"]):
            assert main([*prefix, "implement-evidence-handoff", *selector]) == 2
            assert capsys.readouterr() == ("", "")
    assert not (tmp_path / "root").exists()
    # selects_handoff skips leading options, so no top-level option may take a value.
    options = [action for action in runtime.cli.build_parser()._actions if action.option_strings]
    assert options and all(action.nargs == 0 for action in options)


# Runs a script as an older Python would, up to the point where the helper asks for its version.
OLD = ("import runpy, sys; sys.version_info, sys.version, sys.argv = (3, 9, 6), '3.9.6 (default)', sys.argv[1:]; "
       "runpy.run_path(sys.argv[0], run_name='__main__')")
INSTALLERS = '["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin")]'


def in_old_python(tmp_path, *args, newer=False, **options):
    """The helper's answer in Python 3.9.6, with a newer Python on PATH or none anywhere it looks."""
    script, places = SCRIPT, tmp_path / "places"
    places.mkdir()
    if newer:
        (places / "python3.13").symlink_to(sys.executable)
    else:  # Leave out this computer's own Pythons.
        text = SCRIPT.read_text(encoding="utf-8")
        assert INSTALLERS in text
        script = places / SCRIPT.name
        script.write_text(text.replace(INSTALLERS, "[]"), encoding="utf-8")
    planted = tmp_path / "python3.20"  # In the project, where an empty or relative PATH entry would find it.
    planted.write_text("#!/bin/sh\necho planted\n", encoding="utf-8")
    planted.chmod(0o755)
    return subprocess.run([sys.executable, "-c", OLD, str(script), *args], capture_output=True, text=True, timeout=60, cwd=tmp_path,
                          env={**os.environ, "PATH": os.pathsep.join(["", ".", str(places)])}, **options)


@pytest.mark.skipif(os.name == "nt", reason="py -3 picks the newest Python on Windows")
def test_an_old_python_hands_over_to_a_newer_one(tmp_path):
    answer = in_old_python(tmp_path, "help", "--topic", "undo", newer=True)
    assert json.loads(answer.stdout)["topic"] == "undo", answer.stderr


@pytest.mark.skipif(os.name == "nt", reason="py -3 picks the newest Python on Windows")
def test_a_hook_that_crashes_after_the_hand_over_still_blocks(tmp_path):
    event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "terraform destroy"}, "cwd": str(tmp_path)})
    guard = ("hooks", "run", "guard", "--host", "claude", "--target-dir", str(tmp_path))
    answer = in_old_python(tmp_path, *guard, newer=True, input=event)
    assert json.loads(answer.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny", answer.stderr
    broken = tmp_path / "broken.py"
    broken.write_text("raise ValueError('half a file')\n", encoding="utf-8")
    relay = load_entrypoint(SCRIPT).RELAY
    for hook, code in (("guard", 2), ("scope", 1)):
        crashed = subprocess.run([sys.executable, "-I", "-c", relay, str(broken), "hooks", "run", hook], input=event, capture_output=True, text=True, timeout=60)
        assert (crashed.returncode, crashed.stderr) == (code, f"nicodeen {hook} hook failed: ValueError: half a file\n")


def test_without_a_newer_python_the_answer_says_what_to_install(tmp_path):
    (tmp_path / "command").mkdir()
    answer = in_old_python(tmp_path / "command", "help")
    said = json.loads(answer.stdout)
    assert answer.returncode == 1 and said["error_code"] == "python-too-old" and "is 3.9.6" in said["message"], answer.stderr
    (tmp_path / "hook").mkdir()
    hook = in_old_python(tmp_path / "hook", "hooks", "run", "guard")
    assert hook.returncode == 1 and "RuntimeError: nicodeen needs Python 3.11 or newer" in hook.stderr
