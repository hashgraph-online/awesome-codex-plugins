"""Resolve StrykerJS beside the project or in an approved, disposable npm prefix."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from ..core.child_process import execute
from . import mutation_plan as plan
from .linked_packages import stage
from .sealed import SealError


def _read(argv: list[str], cwd: Path, env: dict[str, str], timeout: float) -> str:
    result = execute(argv, cwd, env={**env, "PWD": str(cwd)}, timeout=timeout,
                     inherit_env=False, output_limit=1 << 20)
    if result["timed_out"] or result["returncode"] or result["stdout_truncated"]:
        raise SealError("mutation-tool-setup", "Could not resolve compatible mutation tools in the temporary folder.",
                        command=argv, exit_code=result["returncode"], stderr_tail=result["stderr"][-2000:])
    return result["stdout"].strip()


def _releases(npm: str, name: str, prefix: Path, env: dict[str, str], timeout: float) -> list[dict]:
    # x.x.x requests every stable version without shell redirection characters on npm.cmd.
    raw = _read([npm, "view", name + "@x.x.x", "version", "engines", "peerDependencies", "--json"],
                prefix, env, timeout)
    try:
        entries = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise SealError("mutation-tool-setup", f"Invalid npm metadata for {name}.") from exc
    rows = entries if isinstance(entries, list) else [entries]
    return sorted((row for row in rows if isinstance(row, dict) and plan.version(row.get("version"))),
                  key=lambda row: plan.version(row["version"]), reverse=True)


def _download(prefix: Path, env: dict[str, str], timeout: float, node: str, vitest: str) -> tuple[Path, str]:
    # npm must never read a project's .npmrc, write its lockfile or run install scripts.
    npm = shutil.which("npm")
    if not npm:
        raise SealError("mutation-tool-setup", "Install npm for approved temporary downloads.")
    prefix.mkdir()
    cores = _releases(npm, plan.CORE, prefix, env, timeout)
    runners = _releases(npm, plan.RUNNER, prefix, env, timeout)
    for runner in runners:
        for core in cores:
            if not plan.compatible(core, runner, vitest, node):
                continue
            _read([npm, "install", "--prefix", str(prefix), "--no-save", "--package-lock=false", "--global=false",
                   "--ignore-scripts", "--no-audit", "--no-fund", "--engine-strict", "--strict-peer-deps",
                   f"{plan.CORE}@{core['version']}", f"{plan.RUNNER}@{runner['version']}", f"vitest@{vitest}"],
                  prefix, env, timeout)
            installed = plan.local_install(prefix, ".", vitest, node)
            if (not installed or installed[1] != core["version"]
                    or plan._manifest(installed[0] / plan.RUNNER).get("version") != runner["version"]):
                raise SealError("mutation-tool-setup", "The temporary Stryker installation did not match the selected pair.")
            return installed
    raise SealError("mutation-tools-incompatible", f"No stable Stryker pair supports Node {node} and Vitest {vitest}.")


def prepare(copy: Path, packages: list[dict], env: dict[str, str], timeout: float, allow_download: bool) -> list[dict]:
    """Check all packages before any network activity. The caller owns and removes copy.parent."""
    blocked = [row for row in packages if row["status"] in {"unavailable", "unsupported"}]
    if blocked:
        raise SealError("mutation-tools-unavailable", blocked[0]["action"], packages=packages)
    if not allow_download and any(row["status"] == "needs-approval" for row in packages):
        raise SealError("mutation-download-required", plan.DOWNLOAD, packages=packages)
    node = shutil.which("node")
    if not node:
        raise SealError("mutation-tools-unavailable", "Install Node.js before running Vitest.")
    version = _read([node, "--version"], copy.parent, env, timeout).removeprefix("v")
    if not plan.version(version):
        raise SealError("mutation-tool-setup", "Cannot determine the Node.js version.")
    downloads = {}
    prepared = []
    for row in packages:
        vitest = row["vitest_version"]
        local = plan.local_install(copy, row["package"], vitest, version)
        if not local:
            if not allow_download:
                raise SealError("mutation-download-required", f"No local pair for Node {version}. {plan.DOWNLOAD}",
                                packages=packages)
            if vitest not in downloads:
                downloads[vitest] = _download(copy.parent / f"tools-{vitest}", env, timeout, version, vitest)
        modules, core = local or downloads[vitest]
        prepared.append({**row, "status": "ready", "action": "Run Stryker with Vitest.",
                         "node_version": version, "stryker_version": core, "source": "project" if local else "npm",
                         "runner_version": plan._manifest(modules / plan.RUNNER)["version"],
                         "command": [node, str(modules / plan.CORE / plan.PROGRAM), "run"]})
    return prepared


def link_packages(target: Path, copy: Path, packages: list[dict]) -> None:
    """Expose installed dependencies in workspace packages as the gate already does at the root."""
    for row in packages:
        for folder in plan._ancestors(target, target / row["package"]):
            dependency = folder / "node_modules"
            destination = copy / dependency.relative_to(target)
            if os.path.isdir(dependency) and not os.path.lexists(destination):
                try:
                    stage(dependency, destination, target, copy)
                except OSError:  # Windows can prohibit directory symlinks.
                    shutil.rmtree(destination, ignore_errors=True)
                    try:
                        stage(dependency, destination, target, copy, copying=True)
                    except OSError as exc:
                        raise SealError("mutation-tools-unavailable", f"Cannot stage {dependency} in the copy: {exc}") from exc


def command(folder: Path, argv: list[str], ranges: list[str]) -> tuple[list[str], str]:
    """Use a fresh config and output name. No report or config from the checkout can be mistaken for this run."""
    if any(any(c in name for c in "*?!{}\\") or name.count(":") != 1 for name in ranges):
        raise SealError("mutation-range-invalid", "Stryker reserves glob and range syntax. Use --report for these paths.")
    # A route like app/[id]/page.tsx is one literal filename, never a character class.
    ranges = [item.translate(str.maketrans({"[": "[[]", "]": "[]]"})) for item in ranges]
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", dir=folder, delete=False) as config:
        path = Path(config.name)
        report = path.stem + ".report.json"
        json.dump({"mutate": ranges, "testRunner": "vitest", "plugins": [plan.RUNNER], "reporters": ["json"],
                   "jsonReporter": {"fileName": report}, "concurrency": 2}, config)
    return [*argv, path.name], report
