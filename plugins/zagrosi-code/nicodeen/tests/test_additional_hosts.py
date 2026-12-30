"""Interactive Copilot CLI and Vibe workflow entrypoints."""

import json
import runpy
import subprocess
import sys
from unittest.mock import patch

import pytest

from forge_test_helpers import ROOT


LAUNCHER = ROOT / "scripts/run_workflow.py"


@pytest.mark.parametrize(("host", "native_flags"), [
    ("copilot", ["--plugin-dir", str(ROOT), "--add-dir", str(ROOT), "--model", "chosen", "--interactive"]),
    ("vibe", ["--add-dir", str(ROOT), "--model", "chosen", "--"]),
])
def test_host_launches_interactively_with_selected_package_and_model(tmp_path, host, native_flags):
    target = tmp_path / "separate project"
    target.mkdir()
    task = 'Fix the caller & keep "quoted" names.'
    result = subprocess.run(
        [sys.executable, str(LAUNCHER), host, "--model", "chosen", "--target-dir", str(target), "--dry-run", task],
        capture_output=True, text=True, check=True,
    )
    preview = json.loads(result.stdout)
    assert preview["cwd"] == str(target.resolve())
    assert preview["argv"][:-1] == [host, *native_flags]
    prompt = preview["argv"][-1]
    assert prompt.endswith(task)
    assert str(ROOT / "skills/nicodeen/SKILL.md") in prompt
    assert str(ROOT / "scripts/zagrosi_skills.py") in prompt


@pytest.mark.parametrize("model", ["auto", "Fusion"])
def test_copilot_refuses_automatic_routing(model):
    result = subprocess.run([sys.executable, str(LAUNCHER), "copilot", "--model", model,
                             "--dry-run", "review the change"], capture_output=True, text=True)
    assert result.returncode == 2
    assert "specific Copilot model" in result.stderr


def test_copilot_session_pins_inherited_wire_model(tmp_path, monkeypatch):
    monkeypatch.setenv("COPILOT_PROVIDER_WIRE_MODEL", "another-model")
    monkeypatch.setenv("COPILOT_PROVIDER_BASE_URL", "http://localhost")
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "copilot", "--model", "chosen",
                                     "--target-dir", str(tmp_path), "review the change"])
    with patch("shutil.which", return_value=str(tmp_path / "copilot")), patch("subprocess.run") as host:
        host.return_value.returncode = 0
        assert runpy.run_path(str(LAUNCHER))["main"]() == 0
    env = host.call_args.kwargs["env"]
    assert env["COPILOT_PROVIDER_WIRE_MODEL"] == "chosen"
    assert env["COPILOT_PROVIDER_BASE_URL"] == "http://localhost"
