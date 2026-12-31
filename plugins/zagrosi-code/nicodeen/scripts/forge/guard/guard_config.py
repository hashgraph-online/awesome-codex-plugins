"""Read the guard's settings: which rules are on, what each allows and how large a committed file may be.

They stand in `guardrails.json` in the project's state folder, which only the user edits."""

from __future__ import annotations

import importlib
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any

from ..core import policy as _policy

RULES = ("delete-outside-project", "push-remote", "force-push-default", "secret-read", "binary-commit",
         "guard-tamper", "wipe-data")
CONFIG_LIMIT = 1024 * 1024
MAX_BYTES = 5 * 1024 * 1024
_HELPER = Path(__file__).resolve().parents[2] / "zagrosi_skills.py"


def runtime(name: str) -> ModuleType:
    """A module, such as `core.storage`, that reads the package's `CLI_PATH`, which the verified entrypoint sets. This
    module is also importable on its own, with `scripts` on `sys.path`; the package then names the same helper file here."""
    package_name = __name__.rpartition(".guard.")[0]
    package = sys.modules[package_name]
    if not hasattr(package, "CLI_PATH"):
        package.CLI_PATH = _HELPER
    return importlib.import_module(f"{package_name}.{name}")


@dataclass(frozen=True)
class Config:
    """`C`: per rule, whether it is on and what it allows. `error` says why an invalid file was ignored whole."""
    path: str
    rules: dict[str, dict[str, Any]] = field(default_factory=dict)
    error: str | None = None

    def enabled(self, rule: str) -> bool:
        return self.rules.get(rule, {}).get("enabled", True)

    def allow(self, rule: str) -> list[str]:
        return self.rules.get(rule, {}).get("allow", [])

    def max_bytes(self) -> int:
        return self.rules.get(RULES[4], {}).get("max_bytes", MAX_BYTES)


def config_path(target_dir: str | os.PathLike[str]) -> str:
    return os.path.join(os.fspath(target_dir), _policy.STATE_DIRS[0], "guardrails.json")


def _validated(document: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(document, dict):
        raise ValueError("the file must hold a JSON object")
    if unknown := sorted(set(document) - {"version", "rules"}):
        raise ValueError(f"unknown key {unknown[0]!r}")
    if type(document.get("version")) is not int or document["version"] != 1:
        raise ValueError('"version" must be 1')
    rules = document.get("rules", {})
    if not isinstance(rules, dict):
        raise ValueError('"rules" must be an object')
    for rule, settings in rules.items():
        if rule not in RULES:
            raise ValueError(f"unknown rule {rule!r}")
        if not isinstance(settings, dict):
            raise ValueError(f"rules.{rule} must be an object")
        keys = {"enabled", "allow", *(("max_bytes",) if rule == RULES[4] else ())}
        if unknown := sorted(set(settings) - keys):
            raise ValueError(f"unknown key rules.{rule}.{unknown[0]}")
        if not isinstance(settings.get("enabled", True), bool):
            raise ValueError(f"rules.{rule}.enabled must be true or false")
        allow = settings.get("allow", [])
        if not isinstance(allow, list) or not all(isinstance(item, str) and item.strip() for item in allow):
            raise ValueError(f"rules.{rule}.allow must be a list of non-empty strings")
        limit = settings.get("max_bytes", 0)
        if type(limit) is not int or limit < 0:
            raise ValueError(f"rules.{rule}.max_bytes must be a whole number of bytes")
    return rules


def load_config(target_dir: str | os.PathLike[str]) -> Config:
    """`C`, read on every call. An invalid file is ignored whole: every rule stays on, with nothing allowed."""
    path = config_path(target_dir)
    try:
        raw = runtime("core.storage").read_no_follow(path, CONFIG_LIMIT)
    except FileNotFoundError:
        return Config(path)
    except (OSError, ValueError) as exc:
        return Config(path, error=str(exc))
    try:
        return Config(path, _validated(json.loads(raw.decode("utf-8-sig"))))
    except RecursionError:  # Python 3.14 words it as a stack overflow, earlier versions as recursion.
        return Config(path, error="its JSON is nested too deep")
    except ValueError as exc:  # Invalid JSON, UTF-8 or settings.
        return Config(path, error=str(exc) or type(exc).__name__)
