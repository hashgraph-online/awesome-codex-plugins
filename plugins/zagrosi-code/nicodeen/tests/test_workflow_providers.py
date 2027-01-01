"""Public workflow entry points and native interactive argument boundaries."""
import json
from pathlib import Path, PureWindowsPath
import runpy
import subprocess
import sys
from unittest.mock import patch

import pytest

from forge_test_helpers import ROOT


LAUNCHER = ROOT / "scripts/run_workflow.py"
TASK = 'Fix handling of "quotes", & pipes | and $(literal).\nRun the tests.'


def launch(*args):
    return subprocess.run([sys.executable, str(LAUNCHER), *map(str, args)],
                          capture_output=True, text=True, check=False)


@pytest.mark.parametrize(("host", "model", "prompt_flag"), [
    ("gemini", "my-gemini-model", "--prompt-interactive"),
    ("grok", "my-grok-model", "--"),
])
def test_dry_run_preserves_selection_and_task_as_one_interactive_argument(tmp_path, host, model, prompt_flag):
    target = tmp_path / "separate project"
    target.mkdir()
    result = launch(host, "--model", model, "--target-dir", target, "--dry-run", TASK)
    assert result.returncode == 0, result.stderr
    preview = json.loads(result.stdout)
    prompt = preview["argv"][-1]
    workspace_args = ["--include-directories", str(ROOT)] if host == "gemini" else []
    assert preview["argv"] == [host, *workspace_args, "--model", model, prompt_flag, prompt]
    assert sys.executable in prompt
    assert preview["cwd"] == str(target.resolve())
    assert prompt.endswith(TASK)
    assert str(ROOT / "skills/nicodeen/SKILL.md") in prompt
    assert str(ROOT / "scripts/zagrosi_skills.py") in prompt
    assert "skill" in prompt.lower()
    assert list(target.iterdir()) == []


@pytest.mark.parametrize(("model", "message"), [
    ("provider", "provider/model"), ("provider/", "provider/model"), ("/model", "provider/model"),
    ("  ", "model"), ("--yolo", "model"),
])
def test_rejects_invalid_model_before_launch(tmp_path, model, message):
    result = launch("opencode", f"--model={model}", "--target-dir", tmp_path, "--dry-run", TASK)
    assert result.returncode != 0
    assert message in result.stderr


def test_requires_target_directory_and_nonempty_task(tmp_path):
    invalid = launch("gemini", "--model", "chosen", "--target-dir", tmp_path / "absent", TASK)
    assert "directory" in invalid.stderr
    blank = launch("grok", "--model", "chosen", "--target-dir", tmp_path, " \n")
    assert "task" in blank.stderr


def test_native_exit_status_and_existing_host_configuration_reach_the_caller(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "gemini", "--model", "gemini-chosen", TASK])
    with patch("shutil.which", return_value=str(tmp_path / "gemini")), patch("subprocess.run") as host:
        host.return_value.returncode = 43
        with pytest.raises(SystemExit) as exit_status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert exit_status.value.code == 43
    host.assert_called_once()
    assert Path(host.call_args.kwargs["cwd"]) == tmp_path.resolve()
    assert not host.call_args.kwargs.get("shell")
    assert host.call_args.kwargs.get("env") is None
    assert host.call_args.args[0][1:-1] == ["--include-directories", str(ROOT), "--model", "gemini-chosen", "--prompt-interactive"]


def test_missing_host_reports_which_command_to_install(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    result = launch("gemini", "--model", "chosen", "--target-dir", tmp_path, TASK)
    assert result.returncode == 127
    assert "gemini" in result.stderr
    assert "Traceback" not in result.stderr


def test_windows_npm_shim_uses_node_directly_with_literal_task(tmp_path, monkeypatch):
    shim = tmp_path / "npm tools/gemini.cmd"
    package = shim.parent / "node_modules/@google/gemini-cli"
    script = package / "dist/index.js"
    script.parent.mkdir(parents=True)
    script.touch()
    shim.write_text(r'@IF EXIST "%dp0%\node.exe" (echo found)' + "\n"
                   + r'endLocal & "%_prog%" "%dp0%\node_modules\@google\gemini-cli\dist\index.js" %*')
    (package / "package.json").write_text(json.dumps({"bin": {"gemini": "dist/index.js"}}))
    node = tmp_path / "node.exe"
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "gemini", "--model", "chosen", TASK])
    with patch("shutil.which", side_effect=[str(shim), str(node)]), patch("subprocess.run") as host:
        host.return_value.returncode = 0
        with pytest.raises(SystemExit) as exit_status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert exit_status.value.code == 0
    argv = host.call_args.args[0]
    assert argv[:-1] == [str(node), str(script), "--include-directories", str(ROOT), "--model", "chosen", "--prompt-interactive"]
    assert argv[-1].endswith(TASK)
    assert not host.call_args.kwargs.get("shell")


def test_unknown_windows_batch_wrapper_fails_before_launch(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "grok", "--model", "chosen", TASK])
    with patch("shutil.which", return_value=str(tmp_path / "grok.cmd")), patch("subprocess.run") as host:
        with pytest.raises(SystemExit) as exit_status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert exit_status.value.code != 0
    assert "executable" in capsys.readouterr().err
    host.assert_not_called()


@pytest.mark.parametrize(("version", "mode"), [("1.17.3", []), ("opencode v2.4.4", ["mini"])])
def test_opencode_selects_interactive_model_flag_for_its_installed_version(tmp_path, monkeypatch, capsys, version, mode):
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "opencode", "--target-dir", str(tmp_path),
                                     "--model", "provider/team/model", "--dry-run", TASK])
    with patch("shutil.which", return_value=str(tmp_path / "opencode")), patch("subprocess.run") as native:
        native.return_value = subprocess.CompletedProcess([], 0, stdout=version)
        with pytest.raises(SystemExit) as exit_status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert exit_status.value.code == 0
    native.assert_called_once()
    assert native.call_args.args[0] == [str(tmp_path / "opencode"), "--version"]
    preview = json.loads(capsys.readouterr().out)
    assert preview["argv"][:-1] == ["opencode", *mode, "--model", "provider/team/model", "--prompt"]
    assert preview["argv"][-1].endswith(TASK)
    assert preview["cwd"] == str(tmp_path.resolve())


def test_unknown_opencode_major_is_rejected_before_a_task_is_sent(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "opencode", "--model", "vendor/model", TASK])
    with patch("shutil.which", return_value=str(tmp_path / "opencode")), patch("subprocess.run") as native:
        native.return_value = subprocess.CompletedProcess([], 0, stdout="opencode v3.0.0")
        with pytest.raises(SystemExit) as exit_status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert exit_status.value.code != 0
    assert "version" in capsys.readouterr().err
    native.assert_called_once()


def test_relative_path_hit_cannot_select_a_binary_inside_the_target(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "target"
    target.mkdir()
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "grok", "--target-dir", str(target), "--model", "grok", TASK])
    with patch("shutil.which", return_value=str(Path("bin") / "grok")), patch("subprocess.run") as native:
        native.return_value.returncode = 0
        with pytest.raises(SystemExit):
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert Path(native.call_args.args[0][0]) == (tmp_path / "bin/grok").absolute()


@pytest.mark.parametrize(("selected_package", "packages"), [
    ("opencode-ai", ["opencode-ai"]), ("@opencode/cli", ["@opencode/cli"]),
    ("@opencode/cli", ["opencode-ai", "@opencode/cli"]), ("opencode-ai", ["opencode-ai", "@opencode/cli"]),
])
def test_windows_npm_runs_the_opencode_package_selected_by_the_shim(tmp_path, monkeypatch, selected_package, packages):
    modules = tmp_path / "node_modules"
    shim = modules / ".bin/opencode.cmd"
    shim.parent.mkdir(parents=True)
    relative_target = PureWindowsPath("..", selected_package, "bin", "opencode.exe")
    shim.write_text('@ECHO off\n' + fr'"%dp0%\{relative_target}"   %*' + '\n')
    for name in packages:
        package = modules / name
        binary = package / "bin/opencode.exe"
        binary.parent.mkdir(parents=True)
        binary.touch()
        (package / "package.json").write_text(json.dumps({"bin": {"opencode": "bin/opencode.exe"}}))
    binary = modules / selected_package / "bin/opencode.exe"
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "opencode", "--model", "provider/model", TASK])
    with patch("shutil.which", return_value=str(shim)) as locate, patch("subprocess.run") as native:
        native.side_effect = [subprocess.CompletedProcess([], 0, stdout="opencode v2.4.4"),
                              subprocess.CompletedProcess([], 0)]
        with pytest.raises(SystemExit) as exit_status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert exit_status.value.code == 0
    locate.assert_called_once_with("opencode")
    assert native.call_args.args[0][:-1] == [str(binary), "mini", "--model", "provider/model", "--prompt"]


def test_ambiguous_or_non_npm_windows_shim_never_selects_a_neighboring_package(tmp_path, monkeypatch):
    shim = tmp_path / "opencode.cmd"
    shim.write_text("@echo dispatch using a custom shell function")
    for name in ("opencode-ai", "@opencode/cli"):
        package = tmp_path / "node_modules" / name
        package.mkdir(parents=True)
        (package / "opencode.exe").touch()
        (package / "package.json").write_text(json.dumps({"bin": {"opencode": "opencode.exe"}}))
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "opencode", "--model", "provider/model", TASK])
    with patch("shutil.which", return_value=str(shim)), patch("subprocess.run") as native:
        with pytest.raises(SystemExit) as status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert status.value.code != 0
    native.assert_not_called()


def test_older_launcher_python_stops_before_it_sends_a_task(monkeypatch, capsys):
    monkeypatch.setattr(sys, "version_info", (3, 10, 9))
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "gemini", "--model", "chosen", TASK])
    with patch("subprocess.run") as native:
        with pytest.raises(SystemExit) as status:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
    assert status.value.code != 0
    assert "Python 3.11" in capsys.readouterr().err
    native.assert_not_called()
