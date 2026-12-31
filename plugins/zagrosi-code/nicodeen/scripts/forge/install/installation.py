"""Install nicodeen in Codex, compare what is installed with this source, check a release.

The commands are `install`, `update-check` and `release-check`; `auto-update`, in `automatic_updates`, is the one that looks for new releases.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
from typing import Any
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from ..core import child_process as _child_process
from ..core import command_args as _command_args
from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.throwaway import ThrowawayFolder
from ..plan import gates as _gates
from . import codex_config as _codex_config
from . import hosts as _hosts
from .codex_config import default_codex_config_path, expected_codex_config
from .doctor import SKILL_NAMES
from .plugin_cache import materialize_plugin_cache, plugin_cache_status

DOCTOR_TIMEOUT_SECONDS = 60
SUITE_COMMAND = ["uv", "run", "--with", "pytest", "python", "-m", "pytest"]
# Packages leave out .github/ and most of tools/, which the suite reads, so only a source tree holds this file.
SUITE_INPUT = ".github/workflows/validate.yml"


def release_check(args: argparse.Namespace) -> int:
    with ThrowawayFolder(prefix="forge-release-check-") as directory:
        return _release_check(args, Path(directory) / "config.toml")


def _release_check(args: argparse.Namespace, config_path: Path) -> int:
    plugin_root = _storage.resolve_path(args.plugin_root)
    scripts = _storage.looked_up(plugin_root / "scripts")
    if args.run_tests and not (plugin_root / SUITE_INPUT).is_file():
        return _output.print_json({
            "success": False, "plugin_root": str(plugin_root), "error_code": "run-tests-needs-source-checkout",
            "error": ("release-check --run-tests needs a source checkout: a packaged install ships tests/ only so detached "
                      "mode can verify its bytes, and the suite reads tools/ and .github/ files the package leaves out. "
                      f"Run `{' '.join(SUITE_COMMAND)}` in a source checkout; release-check without --run-tests still "
                      "verifies this package."),
        }, 1)
    modules = sorted(os.path.relpath(os.path.join(folder, name), plugin_root) for folder, _, names in _storage.walk(scripts)
                     for name in names if name.endswith(".py")) if scripts.is_dir() else []
    # The list goes in through stdin: Windows ends a command line at 32,767 characters, fewer than all the names need.
    given = {"compile-cli": "\n".join(modules or [os.path.join("scripts", "zagrosi_skills.py")])}
    checks: list[tuple[str, list[str]]] = [
        ("compile-cli", [sys.executable, "-X", "utf8", "-m", "py_compile", "-"]),
        ("release-version", [sys.executable, str(plugin_root / "tools/sync_release.py"), "--plugin-root", str(plugin_root), "--check"]),
        ("package-doctor", [sys.executable, str(plugin_root / "scripts/zagrosi_skills.py"), "doctor", "--plugin-root", str(plugin_root), "--strict"]),
        ("runtime-manifest", [sys.executable, str(plugin_root / "tools" / "update_runtime_manifest.py"), "--plugin-root", str(plugin_root), "--check"]),
        ("validate-plugin-manifest", [sys.executable, "-m", "json.tool", str(plugin_root / ".codex-plugin" / "plugin.json")]),
        ("validate-marketplace", [sys.executable, "-m", "json.tool", str(plugin_root / ".agents" / "plugins" / "marketplace.json")]),
        ("validate-claude-plugin", [sys.executable, "-m", "json.tool", str(plugin_root / ".claude-plugin" / "plugin.json")]),
        ("validate-claude-marketplace", [sys.executable, "-m", "json.tool", str(plugin_root / ".claude-plugin" / "marketplace.json")]),
        (
            "install-dry-run",
            [
                sys.executable,
                str(plugin_root / "scripts" / "zagrosi_skills.py"),
                "install",
                "--plugin-root",
                str(plugin_root),
                "--config",
                str(config_path),
                "--dry-run",
            ],
        ),
    ]
    examples_dir = plugin_root / "examples"
    if examples_dir.exists():
        checks.extend(
            [
                ("validate-eval-suite", [sys.executable, "-m", "json.tool", str(examples_dir / "evals" / "suite.json")]),
                ("lint-saas-manifest", [sys.executable, str(plugin_root / "scripts" / "zagrosi_skills.py"), "lint-project-manifest", "--planning-dir", str(examples_dir / "saas"), "--strict"]),
                ("lint-typescript-manifest", [sys.executable, str(plugin_root / "scripts" / "zagrosi_skills.py"), "lint-project-manifest", "--planning-dir", str(examples_dir / "typescript-app"), "--strict"]),
                ("eval-suite", [sys.executable, str(plugin_root / "scripts" / "zagrosi_skills.py"), "eval-suite", "--examples-dir", str(examples_dir), "--check-snapshots"]),
            ]
        )
    if args.run_tests:
        checks.append(("tests", SUITE_COMMAND))

    def run(check: tuple[str, list[str]]) -> dict[str, Any]:
        name, command = check
        check_started = time.monotonic()
        try:
            result = subprocess.run(command, cwd=plugin_root, input=given.get(name), capture_output=True, encoding="utf-8",
                                    errors="replace", timeout=300)
            return {
                "name": name,
                "command": " ".join(command),
                "returncode": result.returncode,
                "duration_seconds": round(time.monotonic() - check_started, 3),
                "stdout_tail": result.stdout[-1000:],
                "stderr_tail": result.stderr[-1000:],
            }
        except OSError as exc:
            return {"name": name, "command": " ".join(command), "returncode": 127,
                    "duration_seconds": round(time.monotonic() - check_started, 3),
                    "stdout_tail": "", "stderr_tail": str(exc)}
        except subprocess.TimeoutExpired as exc:
            return {
                "name": name,
                "command": " ".join(command),
                "returncode": 124,
                "duration_seconds": round(time.monotonic() - check_started, 3),
                "stdout_tail": _gates.bounded_output_tail(exc.stdout),
                "stderr_tail": _gates.bounded_output_tail(exc.stderr),
            }

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=min(4, len(checks)), thread_name_prefix="forge-release") as executor:
        results = list(executor.map(run, checks))
    duration_seconds = round(time.monotonic() - started, 3)
    success = all(result["returncode"] == 0 for result in results)
    payload: dict[str, Any] = {
        "success": success,
        "plugin_root": str(plugin_root),
        "check_count": len(checks),
        "checks": [name for name, _ in checks],
        "duration_seconds": duration_seconds,
    }
    if not success:
        payload["failed_checks"] = [result["name"] for result in results if result["returncode"] != 0]
    if not success or getattr(args, "verbose", False):
        payload["results"] = results
    return _output.print_json(payload, 0 if success else 1)


def codex_home_for_config(config_path: Path, explicit_config: bool) -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home and not explicit_config:
        return _storage.expand_home(codex_home)
    return _storage.resolve_path(config_path).parent


def package_manifest(plugin_root: Path) -> dict[str, Any]:
    manifest = _storage.load_json(plugin_root / ".codex-plugin" / "plugin.json")
    if not isinstance(manifest, dict):
        raise ValueError("plugin.json must contain a JSON object")
    return manifest


def plugin_cache_path(codex_home: Path, marketplace: str, plugin_name: str, version: str) -> Path:
    return codex_home / "plugins" / "cache" / marketplace / plugin_name / version


def update_check(args: argparse.Namespace) -> int:
    plugin_root = _storage.resolve_path(args.plugin_root or _storage.current_plugin_root())
    config_path = _storage.absolute_path_no_follow(args.config) if args.config else default_codex_config_path()
    codex_home = codex_home_for_config(config_path, bool(args.config))
    try:
        manifest = package_manifest(plugin_root)
    except (OSError, ValueError) as exc:
        return _output.print_json(
            {
                "success": False,
                "operation": "update-check",
                "plugin_root": str(plugin_root),
                "config_path": str(config_path),
                "error": f"Could not read plugin manifest: {exc}",
            },
            1,
        )

    plugin_name = str(manifest.get("name") or _policy.PLUGIN)
    plugin_version = str(manifest.get("version") or "0.0.0")
    cache_path = plugin_cache_path(codex_home, _policy.MARKETPLACE, plugin_name, plugin_version)
    try:
        cache = plugin_cache_status(plugin_root, cache_path)
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "operation": "update-check",
                                  "error": str(exc), "cache_path": str(cache_path)}, 1)
    cache_exists = cache_path.exists()
    cache_current = cache_exists and not cache["changed"]

    try:
        existing = _codex_config.config_text(_codex_config.read_config(config_path)[0])
        expected_config, config_changes = expected_codex_config(existing, plugin_root)
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "operation": "update-check", "error": _codex_config.error_text(exc)}, 1)
    config_current = expected_config == existing
    codex_current = cache_current and config_current
    host = _hosts.detect_host()
    claude = _hosts.claude_plugin_status(plugin_version)
    restart_required = not codex_current or claude["current"] is False or "legacy" in claude
    next_steps: list[str] = []
    if not codex_current:
        command = _wording.shell_command([
            _command_args.INTERPRETER, str(plugin_root / "scripts/zagrosi_skills.py"), "self-update",
            "--plugin-root", str(plugin_root), "--config", str(config_path),
        ])
        next_steps.append(f"Run {command} to refresh Codex config and plugin cache.")
        next_steps.append("Restart Codex after self-update reports changed cache or config.")
    else:
        next_steps.append(f"Codex config and {_policy.PRODUCT} plugin cache are already current.")
    # Codex steps keep their text and position; each Claude Code step names its host.
    next_steps.extend((["Claude Code: installed plugin is already current."] if claude["current"] else [])
                      + _hosts.claude_plugin_steps(claude))
    next_steps.append("This check is local-only; update the git checkout separately when you want newer remote source.")

    payload = {
        "success": True,
        "operation": "update-check",
        "plugin_root": str(plugin_root),
        "config_path": str(config_path),
        "codex_home": str(codex_home),
        "plugin": _policy.PLUGIN_ID,
        "plugin_name": plugin_name,
        "plugin_version": plugin_version,
        "host": host,
        "network_policy": "local-only",
        "remote_checked": False,
        "cache": {
            **cache,
            "exists": cache_exists,
            "current": cache_current,
        },
        "config": {
            "current": config_current,
            "changed": not config_current,
            "changes": config_changes,
        },
        "claude": claude,
        "restart_required": restart_required,
        "next_steps": next_steps,
    }
    return _output.print_json(payload)


def verify_codex_install(codex_home: Path, require_codex: bool) -> dict[str, Any]:
    required = list(_policy.SKILL_REFS)
    codex = shutil.which("codex")
    if not codex:
        payload = {
            "status": "failed" if require_codex else "skipped",
            "success": not require_codex,
            "reason": "codex executable was not found on PATH",
            "required_skills": required,
        }
        return payload

    command = [codex, "debug", "prompt-input", "List available skills."]
    env = os.environ.copy()
    env["CODEX_HOME"] = str(codex_home)
    try:
        result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", env=env, timeout=45)
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "failed",
            "success": False,
            "command": " ".join(command),
            "codex_home": str(codex_home),
            "reason": f"codex debug prompt-input timed out after {exc.timeout} seconds",
            "required_skills": required,
        }

    output = f"{result.stdout}\n{result.stderr}"
    missing = [skill for skill in required if skill not in output]
    success = result.returncode == 0 and not missing
    return {
        "status": "passed" if success else "failed",
        "success": success,
        "command": " ".join(command),
        "codex_home": str(codex_home),
        "returncode": result.returncode,
        "missing": missing,
        "required_skills": required,
    }


def install_codex(args: argparse.Namespace) -> int:
    plugin_root = _storage.resolve_path(args.plugin_root)
    config_path = _storage.absolute_path_no_follow(args.config) if args.config else default_codex_config_path()
    codex_home = codex_home_for_config(config_path, bool(args.config))
    plugin_id = _policy.PLUGIN_ID
    operation = "self-update" if getattr(args, "command", "") == "self-update" else "install-codex"
    if args.verify_codex and args.no_verify_codex:
        return _output.print_json(
            {
                "success": False,
                "operation": operation,
                "plugin_root": str(plugin_root),
                "config_path": str(config_path),
                "plugin": plugin_id,
                "error": "Use either --verify-codex or --no-verify-codex, not both.",
            },
            2,
        )
    required = [
        plugin_root / ".codex-plugin" / "plugin.json",
        plugin_root / ".agents" / "plugins" / "marketplace.json",
        *(plugin_root / "skills" / name / "SKILL.md" for name in SKILL_NAMES),
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        return _output.print_json(
            {
                "success": False,
                "operation": operation,
                "plugin_root": str(plugin_root),
                "config_path": str(config_path),
                "plugin": plugin_id,
                "missing": missing,
                "error": "Plugin root is missing required package files.",
            },
            1,
        )

    doctor_result = _child_process.execute(
        [sys.executable, str(plugin_root / "scripts" / "zagrosi_skills.py"), "doctor", "--plugin-root", str(plugin_root), "--strict"],
        plugin_root, timeout=DOCTOR_TIMEOUT_SECONDS, output_limit=2 * 1024 * 1024,
    )
    try:
        doctor_payload: Any = json.loads(doctor_result["stdout"]) if doctor_result["stdout"].strip() else {}
    except json.JSONDecodeError:
        doctor_payload = {"stdout": doctor_result["stdout"][-1000:], "stderr": doctor_result["stderr"][-1000:]}
    incomplete = any(doctor_result.get(key) for key in (
        "timed_out", "stdout_truncated", "stderr_truncated", "termination_error"))
    if incomplete:
        doctor_payload = {**doctor_result, "stdout": doctor_result["stdout"][-1000:], "stderr": doctor_result["stderr"][-1000:]}
    if doctor_result["returncode"] != 0 or incomplete:
        return _output.print_json(
            {
                "success": False,
                "operation": operation,
                "plugin_root": str(plugin_root),
                "config_path": str(config_path),
                "plugin": plugin_id,
                "doctor": doctor_payload,
                "error": (f"Package doctor timed out after {DOCTOR_TIMEOUT_SECONDS} seconds; installation was not changed."
                          if doctor_result["timed_out"] else "Package doctor failed; fix the plugin before installing."),
            },
            1,
        )

    try:
        manifest = package_manifest(plugin_root)
    except (json.JSONDecodeError, ValueError) as exc:
        return _output.print_json(
            {
                "success": False,
                "operation": operation,
                "plugin_root": str(plugin_root),
                "config_path": str(config_path),
                "plugin": plugin_id,
                "error": f"Could not read plugin manifest: {exc}",
            },
            1,
        )
    plugin_name = str(manifest.get("name") or _policy.PLUGIN)
    plugin_version = str(manifest.get("version") or "0.0.0")
    cache_path = plugin_cache_path(codex_home, _policy.MARKETPLACE, plugin_name, plugin_version)
    try:
        with nullcontext() if args.dry_run else _storage.file_lock(config_path, timeout_seconds=30):
            original = _codex_config.read_config(config_path)
            existing = _codex_config.config_text(original[0])
            updated, changes = expected_codex_config(existing, plugin_root)
            try:
                cache = materialize_plugin_cache(plugin_root, cache_path, args.dry_run)
            except (OSError, ValueError) as exc:
                return _output.print_json({"success": False, "operation": operation,
                                          "error": str(exc), "cache_path": str(cache_path)}, 1)
            config_changed = updated != existing
            backup_path = None
            if config_changed and not args.dry_run:
                backup_path = _codex_config.publish_config(config_path, original, updated, no_backup=args.no_backup)
    except TimeoutError:
        return _output.print_json({"success": False, "operation": operation, "config_path": str(config_path),
                                  "error": "Another installation is still updating this configuration; retry when it finishes."}, 1)
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "operation": operation,
                                  "error": _codex_config.error_text(exc), "config_path": str(config_path)}, 1)
    changed = config_changed or bool(cache.get("changed"))

    verification: dict[str, Any]
    required_skills = list(_policy.SKILL_REFS)
    if args.dry_run or args.no_verify_codex:
        verification = {
            "status": "skipped",
            "success": True,
            "reason": "dry run" if args.dry_run else "disabled by --no-verify-codex",
            "required_skills": required_skills,
        }
    elif not changed and not args.verify_codex:
        verification = {
            "status": "skipped",
            "success": True,
            "reason": "installation unchanged",
            "required_skills": required_skills,
        }
    else:
        verification = verify_codex_install(codex_home, args.verify_codex)
        if not verification.get("success"):
            return _output.print_json(
                {
                    "success": False,
                    "operation": operation,
                    "changed": changed,
                    "dry_run": args.dry_run,
                    "config_path": str(config_path),
                    "codex_home": str(codex_home),
                    "plugin_root": str(plugin_root),
                    "plugin": plugin_id,
                    "marketplace": _policy.MARKETPLACE,
                    "cache": cache,
                    "backup_path": str(backup_path) if backup_path else None,
                    "changes": changes,
                    "verification": verification,
                    "error": f"Codex did not report the {_policy.PRODUCT} skills after install.",
                },
                1,
            )

    next_steps = []
    if args.dry_run:
        next_steps.append("Run the same command without --dry-run to update Codex config.")
    elif changed:
        next_steps.append("Restart Codex so the plugin cache and marketplace are reloaded.")
    else:
        next_steps.append(f"Codex config and {_policy.PRODUCT} plugin cache are already current.")
    if any(_policy.LEGACY_PLUGIN_ID in change for change in changes):
        next_steps.append(f"The Forge-era {_policy.LEGACY_PLUGIN_ID} entry {'would be' if args.dry_run else 'is'} "
                          "disabled in Codex config, not deleted.")
    next_steps.append("Use " + ", ".join(f"${skill}" for skill in required_skills) + " in Codex.")
    if _hosts.detect_host() == "claude":
        next_steps.append(_hosts.CLAUDE_INSTALL_STEP)

    payload = {
        "success": True,
        "operation": operation,
        "changed": changed,
        "config_changed": config_changed,
        "dry_run": args.dry_run,
        "config_path": str(config_path),
        "codex_home": str(codex_home),
        "plugin_root": str(plugin_root),
        "plugin": plugin_id,
        "plugin_version": plugin_version,
        "marketplace": _policy.MARKETPLACE,
        "cache": cache,
        "backup_path": str(backup_path) if backup_path else None,
        "changes": changes,
        "verification": verification,
        "restart_required": bool(changed and not args.dry_run),
        "next_steps": next_steps,
    }
    if args.dry_run:
        payload["config_preview"] = expected_codex_config("", plugin_root)[0]
    return _output.print_json(payload)
