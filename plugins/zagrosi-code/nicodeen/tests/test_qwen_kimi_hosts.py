"""Qwen and Kimi must retain interactive permissions when starting a workflow."""
import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

from forge_test_helpers import ROOT


LAUNCHER = ROOT / "scripts/run_workflow.py"
TASK = 'Keep quotes, £ and "$(literal)" as user input.\nRun one test.'


@pytest.mark.parametrize("host", ["qwen", "kimi"])
def test_workflow_preview_selects_model_project_and_full_package(tmp_path, host):
    result = subprocess.run([sys.executable, str(LAUNCHER), host, "--model", "configured-model",
                             "--target-dir", str(tmp_path), "--dry-run", TASK],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    preview = json.loads(result.stdout)
    argv = preview["argv"]
    assert preview["cwd"] == str(tmp_path.resolve())
    assert argv[argv.index("--model") + 1] == "configured-model"
    assert not {"--auto", "--yolo", "--prompt", "-p", "--skills-dir"}.intersection(argv)
    if host == "qwen":
        assert argv[argv.index("--include-directories") + 1] == str(ROOT)
        assert argv[argv.index("--fallback-model") + 1] == "configured-model"
        prompt = argv[argv.index("--prompt-interactive") + 1]
    else:
        assert argv[argv.index("--add-dir") + 1] == str(ROOT)
        assert preview["first_turn"].startswith("/skill:nicodeen ")
        assert "nicodeen-request" in preview["first_turn"]
        prompt = preview["request"]
    assert prompt.endswith(TASK)
    assert str(ROOT / "skills/nicodeen/SKILL.md") in prompt
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("exit_code", [0, 7])
def test_kimi_request_is_private_to_one_launch_and_removed_after_native_exit(tmp_path, monkeypatch, exit_code):
    run_kimi = runpy.run_path(str(LAUNCHER))["run_kimi"]
    captured = []

    def native(args, *, cwd):
        directories = [Path(args[i + 1]) for i, arg in enumerate(args) if arg == "--add-dir"]
        assert directories[0] == ROOT
        assert cwd == tmp_path
        assert len(directories) == 2 and directories[1].name == "nicodeen-request"
        request = directories[1] / "request.md"
        assert request.read_bytes() == TASK.encode("utf-8")
        assert not request.is_relative_to(tmp_path)
        assert TASK not in args
        captured.append(request)
        return subprocess.CompletedProcess(args, exit_code)

    monkeypatch.setattr(subprocess, "run", native)
    code = run_kimi(["kimi"], model="selected", target=tmp_path,
                    plugin_root=ROOT, prompt=TASK, dry_run=False)
    assert code == exit_code
    assert len(captured) == 1 and not captured[0].exists()
    assert list(tmp_path.iterdir()) == []


def test_kimi_closes_request_on_interruption(tmp_path, monkeypatch):
    run_kimi = runpy.run_path(str(LAUNCHER))["run_kimi"]
    directories = []

    def interrupt(args, *, cwd):
        directories.append(Path(args[-1]))
        raise KeyboardInterrupt

    monkeypatch.setattr(subprocess, "run", interrupt)
    with pytest.raises(KeyboardInterrupt):
        run_kimi(["kimi"], model="chosen", target=tmp_path, plugin_root=ROOT, prompt=TASK, dry_run=False)
    assert directories and not directories[0].exists()


@pytest.mark.parametrize(("host", "package", "entry"), [
    ("qwen", "@qwen-code/qwen-code", "cli-entry.js"),
    ("copilot", "@github/copilot", "npm-loader.js"),
    ("kimi", "@moonshot-ai/kimi-code", "dist/main.mjs"),
])
def test_official_npm_shim_selects_package_entry(tmp_path, host, package, entry):
    resolve = runpy.run_path(str(LAUNCHER))["npm_entrypoint"]
    pkg_dir = tmp_path / "node_modules" / package
    binary = pkg_dir / entry
    binary.parent.mkdir(parents=True)
    binary.touch()
    (pkg_dir / "package.json").write_text(json.dumps({"bin": {host: entry}}))
    shim = tmp_path / (host + ".cmd")
    target = str(binary.relative_to(tmp_path)).replace("/", "\\")
    shim.write_text(f'@echo off\n"%_prog%" "%dp0%\\{target}" %*\n')
    assert resolve(host, shim) == binary.resolve()
