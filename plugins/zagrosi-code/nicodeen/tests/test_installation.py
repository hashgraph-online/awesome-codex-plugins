from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import tomllib

import pytest

from forge_test_helpers import (
    PLUGIN_VERSION,
    ROOT,
    home_env,
    load_zagrosi_module,
    run_cmd,
    run_raw,
    run_script_raw,
)
from test_installation_contract import SKILLS


def test_install_codex_updates_config(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text('[plugins."other@example"]\nenabled = true\n')

    dry_run = run_cmd(
        "install",
        "--plugin-root",
        str(ROOT),
        "--config",
        str(config),
        "--dry-run",
        "--no-verify-codex",
    )
    assert dry_run["success"] is True
    assert dry_run["changed"] is True
    assert "[marketplaces.zagrosi]" in dry_run["config_preview"]
    assert "[marketplaces.zagrosi]" not in config.read_text()
    assert dry_run["cache"]["changed"] is True
    assert not Path(dry_run["cache"]["path"]).exists()
    assert dry_run["verification"]["required_skills"] == SKILLS
    assert all(f"${skill}" in " ".join(dry_run["next_steps"]) for skill in SKILLS)

    installed = run_cmd(
        "install",
        "--plugin-root",
        str(ROOT),
        "--config",
        str(config),
        "--no-verify-codex",
    )
    assert installed["success"] is True
    assert installed["changed"] is True
    assert installed["config_changed"] is True
    assert installed["backup_path"]
    updated = config.read_text()
    assert "[marketplaces.zagrosi]" in updated
    assert tomllib.loads(updated)["marketplaces"]["zagrosi"]["source"] == str(ROOT)
    assert '[plugins."nicodeen@zagrosi"]' in updated
    assert "enabled = true" in updated
    assert Path(installed["backup_path"]).exists()
    cache_path = Path(installed["cache"]["path"])
    assert cache_path == tmp_path / "plugins" / "cache" / "zagrosi" / "nicodeen" / PLUGIN_VERSION
    assert (cache_path / ".codex-plugin" / "plugin.json").exists()
    assert installed["verification"]["required_skills"] == SKILLS
    for skill in SKILLS:
        assert (cache_path / "skills" / skill.split(":")[1] / "SKILL.md").exists()

    repeated = run_cmd(
        "install",
        "--plugin-root",
        str(ROOT),
        "--config",
        str(config),
        "--no-verify-codex",
    )
    assert repeated["success"] is True
    assert repeated["changed"] is False
    assert repeated["cache"]["changed"] is False
    assert repeated["backup_path"] is None
    assert repeated["verification"]["required_skills"] == SKILLS


def test_update_check_reports_cache_and_config_status(tmp_path: Path) -> None:
    config = tmp_path / "codex" / "config.toml"

    status = run_cmd("update-check", "--plugin-root", str(ROOT), "--config", str(config))

    assert status["success"] is True
    assert status["operation"] == "update-check"
    assert status["network_policy"] == "local-only"
    assert status["remote_checked"] is False
    assert status["cache"]["current"] is False
    assert status["cache"]["exists"] is False
    assert status["cache"]["changed"] is True
    assert Path(status["cache"]["path"]) == tmp_path / "codex" / "plugins" / "cache" / "zagrosi" / "nicodeen" / PLUGIN_VERSION
    assert status["config"]["current"] is False
    assert status["restart_required"] is True
    assert any("self-update" in item for item in status["next_steps"])
    assert not config.exists()


def test_update_check_reads_its_own_package_from_any_folder(tmp_path: Path) -> None:
    status = run_cmd("update-check", "--config", str(tmp_path / "config.toml"), cwd=tmp_path)

    assert Path(status["plugin_root"]) == ROOT
    assert status["plugin_version"] == PLUGIN_VERSION


def test_update_check_names_a_root_that_holds_no_plugin(tmp_path: Path) -> None:
    result = run_raw("update-check", "--plugin-root", str(tmp_path), "--config", str(tmp_path / "config.toml"))

    assert result.returncode == 1 and "Traceback" not in result.stderr
    payload = json.loads(result.stdout)
    assert payload["operation"] == "update-check" and Path(payload["plugin_root"]) == tmp_path.resolve()
    assert payload["error"].startswith("Could not read plugin manifest: ")


def test_update_check_renders_the_self_update_command_for_the_host_shell(tmp_path: Path) -> None:
    config = tmp_path / "codex" / "config.toml"

    status = run_cmd("update-check", "--plugin-root", str(ROOT), "--config", str(config))

    # The launcher keeps the documented quoted form that host pre-approvals match; POSIX quoting is not used.
    interpreter = "python" if os.name == "nt" else "python3"
    launcher = ROOT / "scripts" / "zagrosi_skills.py"
    step = status["next_steps"][0]
    assert step.startswith(f'Run {interpreter} "{launcher}" self-update --plugin-root ')
    assert step.endswith(" to refresh Codex config and plugin cache.")


@pytest.mark.parametrize("use_codex_home", [True, False], ids=["codex-home", "home-fallback"])
def test_update_check_resolves_default_codex_config_path(tmp_path: Path, use_codex_home: bool) -> None:
    home = tmp_path / "home"
    codex_home = tmp_path / "codex" if use_codex_home else home / ".codex"

    status = run_cmd("update-check", "--plugin-root", str(ROOT),
                     env=home_env(home, codex_home if use_codex_home else None))

    assert Path(status["config_path"]) == codex_home / "config.toml"
    assert Path(status["codex_home"]) == codex_home
    assert not (codex_home / "config.toml").exists()


@pytest.mark.parametrize("manifest_text", [
    None,
    "{",
    "{}",
    '[".codex-plugin/package-files.json", "../escape.txt"]',
    '[".codex-plugin/package-files.json", {}]',
    '[".codex-plugin/package-files.json", "missing.txt"]',
], ids=["missing", "invalid-json", "wrong-shape", "unsafe-entry", "non-string-entry", "missing-member"])
@pytest.mark.parametrize("existing_setup", [False, True], ids=["absent-setup", "existing-setup"])
def test_update_check_invalid_package_returns_json_without_mutation(tmp_path, manifest_text, existing_setup):
    plugin = tmp_path / "plugin"
    manifest_name = ".codex-plugin/package-files.json"
    for name in json.loads((ROOT / manifest_name).read_text(encoding="utf-8")):
        destination = plugin / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, destination)
    manifest = plugin / manifest_name
    if manifest_text is None:
        manifest.unlink()
    else:
        manifest.write_text(manifest_text)

    codex_dir = tmp_path / "codex"
    cache = codex_dir / "plugins/cache/zagrosi/nicodeen" / PLUGIN_VERSION
    config = codex_dir / "config.toml"
    if existing_setup:
        cache.mkdir(parents=True)
        (cache / "keep.txt").write_bytes(b"existing cached plugin\n")
        config.write_bytes(b'# preserve config bytes\r\n[plugins."other@example"]\r\nenabled = true\r\n')

    def snapshot():
        return codex_dir.exists(), {
            path.relative_to(codex_dir): path.read_bytes() if path.is_file() else None
            for path in codex_dir.rglob("*")
        }

    before = snapshot()
    result = run_script_raw(plugin / "scripts/zagrosi_skills.py", "update-check",
                            "--plugin-root", str(plugin), "--config", str(config))
    assert snapshot() == before
    assert result.returncode == 1
    assert "Traceback" not in result.stdout + result.stderr
    payload = json.loads(result.stdout)
    assert payload["success"] is False
    assert payload["operation"] == "update-check"
    assert isinstance(payload["error"], str) and payload["error"]


def test_self_update_materializes_cache_and_update_check_passes(tmp_path: Path) -> None:
    config = tmp_path / "codex" / "config.toml"

    updated = run_cmd("self-update", "--plugin-root", str(ROOT), "--config", str(config), "--no-verify-codex")

    assert updated["success"] is True
    assert updated["operation"] == "self-update"
    assert updated["changed"] is True
    cache_path = Path(updated["cache"]["path"])
    assert cache_path == tmp_path / "codex" / "plugins" / "cache" / "zagrosi" / "nicodeen" / PLUGIN_VERSION
    assert not (cache_path / "planning").exists()
    assert config.exists()

    status = run_cmd("update-check", "--plugin-root", str(ROOT), "--config", str(config))

    assert status["success"] is True
    assert status["cache"]["current"] is True
    assert status["cache"]["changed"] is False
    assert status["config"]["current"] is True
    assert status["restart_required"] is False
    assert any("already current" in item.lower() for item in status["next_steps"])


@pytest.mark.skipif(os.name != "posix", reason="The fake codex executable is a POSIX shell script")
def test_install_codex_verifies_prompt_input_with_cached_plugin(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_codex = fake_bin / "codex"
    fake_codex.write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" = \"debug\" ] && [ \"$2\" = \"prompt-input\" ]; then\n"
        f"  printf '%s\\n' {' '.join(SKILLS)}\n"
        "  exit 0\n"
        "fi\n"
        "exit 2\n",
        encoding="utf-8",
    )
    fake_codex.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = f"{fake_bin}{os.pathsep}{env.get('PATH', '')}"

    installed = run_cmd(
        "install",
        "--plugin-root",
        str(ROOT),
        "--config",
        str(config),
        "--verify-codex",
        env=env,
    )

    assert installed["success"] is True
    assert installed["verification"]["status"] == "passed"
    assert installed["verification"]["missing"] == []

    fake_codex.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")
    unchanged = run_cmd(
        "install",
        "--plugin-root",
        str(ROOT),
        "--config",
        str(config),
        env=env,
    )
    assert unchanged["success"] is True
    assert unchanged["changed"] is False
    assert unchanged["verification"]["status"] == "skipped"
    assert unchanged["verification"]["reason"] == "installation unchanged"
    assert unchanged["verification"]["required_skills"] == installed["verification"]["required_skills"]


LEGACY_COMMANDS = ["claude plugin marketplace update zagrosi", "claude plugin uninstall zagrosi-forge@zagrosi",
                   "claude plugin install nicodeen@zagrosi"]


def legacy_install(scope: str = "user", version: str = "0.7.9", plugin: str = "zagrosi-forge", **extra) -> dict:
    return {"scope": scope, "version": version, "installPath": f"/cache/zagrosi/{plugin}/{version}",
            "installedAt": "2026-11-20T11:22:28.554Z", **extra}


def claude_registry(root: Path, plugins: dict) -> dict[str, str]:
    """An environment whose scratch Claude Code plugins root lists `plugins`, without host markers."""
    root.mkdir(parents=True)
    (root / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": plugins}))
    env = {key: value for key, value in os.environ.items() if key not in ("CLAUDECODE", "CODEX_THREAD_ID")}
    return {**env, "CLAUDE_CODE_PLUGIN_CACHE_DIR": str(root)}


def test_legacy_claude_install_is_reported_with_exact_commands(tmp_path: Path) -> None:
    env = claude_registry(tmp_path / "claude", {"zagrosi-forge@zagrosi": [legacy_install()]})
    baseline = run_cmd("doctor", "--plugin-root", str(ROOT), env=claude_registry(tmp_path / "none", {}))
    doctor = run_cmd("doctor", "--plugin-root", str(ROOT), env=env)
    status = run_cmd("update-check", "--plugin-root", str(ROOT), "--config", str(tmp_path / "codex/config.toml"),
                     env=env)

    for key in ("success", "score", "finding_count", "findings"):  # Host state stays informational.
        assert doctor[key] == baseline[key], key
    assert "legacy" not in baseline["claude_plugin"] and baseline["next_steps"] == []
    for claude, steps in ((doctor["claude_plugin"], doctor["next_steps"]), (status["claude"], status["next_steps"])):
        assert claude["installed"] is False and claude["legacy"]["code"] == "legacy-plugin-installed"
        assert claude["legacy"]["commands"] == LEGACY_COMMANDS
        step = next(step for step in steps if "zagrosi-forge@zagrosi" in step)
        positions = [step.index(f"`{command}`") for command in LEGACY_COMMANDS]
        assert positions == sorted(positions) and step.startswith("Claude Code:") and "restart Claude Code" in step
    assert status["restart_required"] is True


def legacy_status(tmp_path: Path, monkeypatch, plugins: dict) -> tuple[dict, list[str]]:
    hosts = load_zagrosi_module().hosts
    env = claude_registry(tmp_path / "claude", plugins)
    monkeypatch.setenv("CLAUDE_CODE_PLUGIN_CACHE_DIR", env["CLAUDE_CODE_PLUGIN_CACHE_DIR"])
    status = hosts.claude_plugin_status(PLUGIN_VERSION)
    return status, hosts.claude_plugin_steps(status)


def test_legacy_project_installs_are_replaced_from_their_own_projects(tmp_path: Path, monkeypatch) -> None:
    project = tmp_path / "my app"
    (project / "nested/src").mkdir(parents=True)
    monkeypatch.chdir(project / "nested/src")
    status, steps = legacy_status(tmp_path, monkeypatch, {
        "nicodeen@zagrosi": [legacy_install(version=PLUGIN_VERSION, plugin="nicodeen")],
        "zagrosi-forge@zagrosi": [legacy_install("project", projectPath=str(project)),
                                  legacy_install("local", projectPath=str(project / "nested")),
                                  legacy_install("local", projectPath=str(tmp_path / "elsewhere"))],
    })

    assert status["installed"] is True and status["current"] is True
    # Another project's Forge-era install does not apply here.
    assert [row["scope"] for row in status["legacy"]["installs"]] == ["project", "local"]
    outer, inner = (f"cd {shlex.quote(str(path))} && claude plugin" for path in (project, project / "nested"))
    assert status["legacy"]["commands"] == ["claude plugin marketplace update zagrosi",
                                            f"{outer} uninstall zagrosi-forge@zagrosi --scope project",
                                            f"{outer} install nicodeen@zagrosi --scope project",
                                            f"{inner} uninstall zagrosi-forge@zagrosi --scope local",
                                            f"{inner} install nicodeen@zagrosi --scope local"]
    assert len(steps) == 1 and "zagrosi-forge@zagrosi is still installed" in steps[0]


def test_legacy_managed_install_is_named_not_commanded(tmp_path: Path, monkeypatch) -> None:
    status, steps = legacy_status(tmp_path, monkeypatch, {"zagrosi-forge@zagrosi": [legacy_install("managed")]})
    assert status["legacy"]["commands"] == [] and status["legacy"]["manual_scopes"] == ["managed"]
    assert len(steps) == 1 and "managed scope" in steps[0] and "nicodeen@zagrosi" in steps[0]
    assert "claude plugin" not in steps[0]


def test_legacy_rows_with_an_unknown_scope_shape_are_an_unknown_format(tmp_path: Path, monkeypatch) -> None:
    status, steps = legacy_status(tmp_path, monkeypatch, {"zagrosi-forge@zagrosi": [legacy_install(["user"])]})
    assert status["registry_error"] and "legacy" not in status
    assert steps == [f"Claude Code: {status['registry_error']}"]


def test_legacy_install_beside_a_current_one_still_needs_its_steps(tmp_path: Path) -> None:
    config = tmp_path / "codex/config.toml"
    env = claude_registry(tmp_path / "claude", {
        "nicodeen@zagrosi": [legacy_install(version=PLUGIN_VERSION, plugin="nicodeen")],
        "zagrosi-forge@zagrosi": [legacy_install()],
    })
    run_cmd("self-update", "--plugin-root", str(ROOT), "--config", str(config), "--no-verify-codex", env=env)

    status = run_cmd("update-check", "--plugin-root", str(ROOT), "--config", str(config), env=env)

    assert status["cache"]["current"] and status["config"]["current"] and status["claude"]["current"] is True
    assert status["restart_required"] is True  # Only the Forge-era install is left to replace.
    assert status["claude"]["legacy"]["commands"] == LEGACY_COMMANDS[:2]  # nicodeen is already installed there.
    assert "Claude Code: installed plugin is already current." in status["next_steps"]
    assert any("zagrosi-forge@zagrosi is still installed" in step for step in status["next_steps"])


def test_legacy_marketplace_renames_the_forge_era_plugin() -> None:
    # Claude Code moves an enabled zagrosi-forge@zagrosi to the current name when the marketplace updates.
    marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    assert marketplace["renames"] == {"zagrosi-forge": marketplace["plugins"][0]["name"]}


def test_legacy_codex_entry_is_disabled_not_deleted(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    original = ('# Kept comment\nmodel = "gpt-6.2-astra"\n\n[plugins."zagrosi-forge@zagrosi"]\nenabled = true\n\n'
                '[plugins."other@example"]\nenabled = true # keep me\n')
    config.write_text(original)
    disabled = original.replace("@zagrosi\"]\nenabled = true", "@zagrosi\"]\nenabled = false")
    change = 'updated [plugins."zagrosi-forge@zagrosi"].enabled'
    install = ("install", "--plugin-root", str(ROOT), "--config", str(config), "--no-verify-codex")

    dry_run = run_cmd(*install, "--dry-run")
    assert change in dry_run["changes"] and config.read_text() == original
    assert "The Forge-era zagrosi-forge@zagrosi entry would be disabled in Codex config, not deleted." in dry_run["next_steps"]

    installed = run_cmd(*install)
    updated = config.read_text()
    assert change in installed["changes"] and updated.startswith(disabled)
    plugins = tomllib.loads(updated)["plugins"]
    assert plugins == {"zagrosi-forge@zagrosi": {"enabled": False}, "other@example": {"enabled": True},
                       "nicodeen@zagrosi": {"enabled": True}}
    assert "The Forge-era zagrosi-forge@zagrosi entry is disabled in Codex config, not deleted." in installed["next_steps"]
    repeated = run_cmd(*install)
    assert repeated["config_changed"] is False and not any("Forge-era" in step for step in repeated["next_steps"])


def test_legacy_codex_entry_the_writer_cannot_edit_is_named(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    original = '[plugins]\n"zagrosi-forge@zagrosi".enabled = true\n'
    config.write_text(original)
    result = run_raw("install", "--plugin-root", str(ROOT), "--config", str(config), "--no-verify-codex")
    assert result.returncode == 1 and '[plugins."zagrosi-forge@zagrosi"]' in json.loads(result.stdout)["error"]
    assert config.read_text() == original
