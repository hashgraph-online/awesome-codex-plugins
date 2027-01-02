"""Launch the native Antigravity CLI in the target project with an explicit model."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch

import pytest

from forge_test_helpers import ROOT


LAUNCHER = ROOT / "scripts/run_workflow.py"
TASK = 'Plan the change for "£ & |".\nRun its tests.'
MODEL = "gemini-selected-high"


def test_antigravity_preview_uses_public_name_and_native_executable(tmp_path):
    result = subprocess.run([sys.executable, str(LAUNCHER), "antigravity", "--model", MODEL,
                             "--target-dir", str(tmp_path), "--dry-run", TASK],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    preview = json.loads(result.stdout)
    assert preview["cwd"] == str(tmp_path.resolve())
    assert preview["argv"][:-1] == ["agy", "--add-dir", str(tmp_path.resolve()), "--model", MODEL, "--prompt-interactive"]
    prompt = preview["argv"][-1]
    assert prompt.endswith(TASK)
    assert str(tmp_path.resolve() / ".agents/skills/nicodeen/SKILL.md") in prompt
    assert str(ROOT / "skills/nicodeen/SKILL.md") in prompt
    assert str(ROOT / "scripts/zagrosi_skills.py") in prompt


def register_router(project, source):
    link = project / ".agents/skills/nicodeen"
    link.parent.mkdir(parents=True)
    if os.name == "nt":
        subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(link), str(source)],
                       check=True, capture_output=True)
    else:
        link.symlink_to(source, target_is_directory=True)


@pytest.mark.parametrize("registration", ["missing", "broken", "other-installation"])
def test_antigravity_requires_its_project_router_before_calling_agy(tmp_path, monkeypatch, capsys, registration):
    if registration != "missing":
        other = tmp_path / "other-router"
        other.mkdir()
        register_router(tmp_path, other)
        if registration == "broken":
            other.rmdir()
        else:
            (other / "SKILL.md").write_text("Another installation", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "antigravity", "--model", MODEL,
                                     "--target-dir", str(tmp_path), TASK])
    with patch("subprocess.run") as native, pytest.raises(SystemExit) as error:
        runpy.run_path(str(LAUNCHER))["main"]()
    native.assert_not_called()
    assert error.value.code == 2 and "Register" in capsys.readouterr().err


@pytest.mark.parametrize(("catalog", "status", "expected_calls"), [
    (MODEL + "\tSelected model\n", 0, 2),
    ("other-slug\t" + MODEL + "\n", 0, 1),
    (MODEL + "\tSelected model\n", 1, 1),
])
def test_antigravity_verifies_selected_slug_before_submitting_task(tmp_path, monkeypatch, catalog, status,
                                                                  expected_calls):
    register_router(tmp_path, ROOT / "skills/nicodeen")
    native = str(tmp_path / "agy")
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), "antigravity", "--model", MODEL,
                                     "--target-dir", str(tmp_path), TASK])
    runs = [subprocess.CompletedProcess([], status, stdout=catalog, stderr="")]
    if expected_calls == 2:
        runs.append(subprocess.CompletedProcess([], 31))
    with patch("shutil.which", return_value=native) as locate, patch("subprocess.run", side_effect=runs) as host:
        result = runpy.run_path(str(LAUNCHER))["main"]()
    locate.assert_called_once_with("agy")
    assert host.call_count == expected_calls
    first_call = host.call_args_list[0]
    assert first_call.args[0] == [native, "models"]
    assert Path(first_call.kwargs["cwd"]) == tmp_path.resolve()
    if expected_calls == 1:
        assert result != 0
    else:
        assert result == 31
        call = host.call_args_list[-1]
        assert call.args[0][:-1] == [native, "--add-dir", str(tmp_path.resolve()), "--model", MODEL, "--prompt-interactive"]
        assert call.args[0][-1].endswith(TASK)
        assert Path(call.kwargs["cwd"]) == tmp_path.resolve()
