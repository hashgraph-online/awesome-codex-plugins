"""Keep the official Codex nicodeen marketplace and its enabled installation on a stable release."""

import json
import os
import subprocess
import threading
import tomllib
from pathlib import Path

from .common import (
    PLUGIN_ID,
    PLUGIN_NAME,
    REPO,
    HostResult,
    Release,
    ahead_message,
    is_ahead,
    json_cmd,
    run,
    verify_package,
)


def check_source(source):
    url = source.get("source", "").removesuffix(".git")
    if source.get("source_type") != "git" or url != REPO.removesuffix(".git"):
        raise RuntimeError("Codex nicodeen marketplace is no longer the official Git repository")


def pin_ref(commit, config_path):
    """Change only the registered ref, provided the native user-config revision still matches."""
    process = subprocess.Popen(
        ["codex", "app-server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        encoding="utf-8",
    )
    timeout = threading.Timer(30, process.kill)
    timeout.start()

    def rpc(request_id, method, params):
        request = {"id": request_id, "method": method, "params": params}
        process.stdin.write(json.dumps(request) + "\n")
        process.stdin.flush()
        for line in process.stdout:
            message = json.loads(line)
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError(f"Codex {method}: {message['error'].get('message')}")
                return message["result"]
        raise RuntimeError(f"Codex app-server stopped during {method}")

    try:
        rpc(
            1,
            "initialize",
            {"clientInfo": {"name": "nicodeen-updater", "version": "1"}},
        )
        layers = rpc(2, "config/read", {"includeLayers": True})["layers"]
        user = next(
            (
                layer
                for layer in layers
                if layer["name"].get("type") == "user"
                and Path(layer["name"]["file"]).resolve() == config_path.resolve()
            ),
            None,
        )
        if user is None:
            raise RuntimeError("Codex did not select the configured user layer")
        check_source(user["config"].get("marketplaces", {}).get("zagrosi", {}))
        if not user["config"].get("plugins", {}).get(PLUGIN_ID, {}).get("enabled"):
            raise RuntimeError("nicodeen was disabled during the Codex update")
        result = rpc(
            3,
            "config/value/write",
            {
                "keyPath": "marketplaces.zagrosi.ref",
                "value": commit,
                "mergeStrategy": "replace",
                "expectedVersion": user["version"],
            },
        )
        if result["status"] != "ok":
            raise RuntimeError(f"Codex did not apply the stable pin: {result['status']}")
    finally:
        process.stdin.close()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        timeout.cancel()
        process.stdout.close()


def installed():
    rows = json_cmd("codex", "plugin", "list", "--marketplace", "zagrosi", "--json")["installed"]
    return next(
        (row for row in rows if row["pluginId"] == PLUGIN_ID and row.get("enabled")),
        None,
    )


def update_codex(release: Release) -> HostResult:
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    config_path = home / "config.toml"
    if not config_path.is_file():
        return HostResult(False, ["Codex: nicodeen is not configured, skipped"])
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    source = config.get("marketplaces", {}).get("zagrosi")
    if source is None or not config.get("plugins", {}).get(PLUGIN_ID, {}).get("enabled"):
        return HostResult(False, ["Codex: nicodeen is absent or disabled, skipped"])
    check_source(source)
    row = installed()
    if not row:
        return HostResult(False, ["Codex: nicodeen is absent or disabled, skipped"])
    if is_ahead(row["version"], release.version):
        message = ahead_message("Codex", row["version"], release)
        return HostResult(False, [message], {"Codex": row["version"]})
    snapshot = Path(row["source"]["path"])
    cache = home / "plugins/cache/zagrosi" / PLUGIN_NAME / release.version
    pin_changed = source.get("ref") != release.commit
    if pin_changed:
        pin_ref(release.commit, config_path)
    refresh = pin_changed or row["version"] != release.version or not (snapshot / ".git").exists()
    if refresh or run("git", "-C", str(snapshot), "rev-parse", "HEAD") != release.commit:
        # The explicit request ref also binds this fetch if a concurrent user edit changes the setting.
        override = "marketplaces.zagrosi.ref=" + json.dumps(release.commit)
        outcome = json_cmd(
            "codex",
            "plugin",
            "marketplace",
            "upgrade",
            "zagrosi",
            "--json",
            "-c",
            override,
        )
        if outcome.get("errors") or "zagrosi" not in outcome["selectedMarketplaces"]:
            raise RuntimeError(f"Codex marketplace refresh failed: {outcome}")
        row = installed()
        if not row or row["version"] != release.version:
            raise RuntimeError("Codex did not report the expected enabled nicodeen release")
        snapshot = Path(row["source"]["path"])
        refresh = True
        if run("git", "-C", str(snapshot), "rev-parse", "HEAD") != release.commit:
            raise RuntimeError("Codex marketplace revision does not match the published release")
    try:
        verify_package(cache, release)
    except (FileNotFoundError, ValueError, RuntimeError):
        # A stopped installation can leave a matching version but incomplete package contents.
        active = installed()
        if not active or active["version"] != release.version:
            raise
        result = json_cmd("codex", "plugin", "add", PLUGIN_ID, "--json")
        if result["version"] != release.version or Path(result["installedPath"]).resolve() != cache.resolve():
            raise RuntimeError("Codex selected an unexpected nicodeen package during repair")
        verify_package(cache, release)
        refresh = True
    status = "updated and verified" if refresh else "verified"
    return HostResult(True, [f"Codex: nicodeen {release.version} {status}"])
