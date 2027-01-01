"""Select a published nicodeen release and verify files against its Git tree."""

import hashlib
import json
import os
import re
import stat
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

PLUGIN_NAME = "nicodeen"
PLUGIN_ID = f"{PLUGIN_NAME}@zagrosi"
REPOSITORY = "zagrosi-code/nicodeen"
REPO = f"https://github.com/{REPOSITORY}.git"
LATEST = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def run(*args, cwd=None) -> str:
    proc = subprocess.run(args, cwd=cwd, capture_output=True, encoding="utf-8", timeout=150, check=False)
    if proc.returncode:
        detail = (proc.stderr.strip() or proc.stdout.strip())[-1500:]
        raise RuntimeError(f"{Path(args[0]).name} exited {proc.returncode}. {detail}")
    return proc.stdout.strip()


def json_cmd(*args, cwd=None):
    return json.loads(run(*args, cwd=cwd))


def version_tuple(version: str) -> tuple[int, ...]:
    match = VERSION.fullmatch(version) if isinstance(version, str) else None
    if not match:
        raise ValueError(f"Expected a stable version, got {version!r}")
    return tuple(map(int, match.groups()))


def is_ahead(installed: str, released: str) -> bool:
    """A copy installed from main can be newer than the latest release. It is never downgraded."""
    return version_tuple(installed) > version_tuple(released)


def ahead_message(label, installed, release):
    return f"{label}: nicodeen {installed} is ahead of the latest release {release.version}, left unchanged"


def update_json(path, mutate):
    """Keep unrelated settings and fail for a retry if the file changed during editing."""
    path = Path(path)
    if path.is_symlink():
        raise RuntimeError(f"Refusing to replace a symlink: {path}")

    def snapshot():
        try:
            return path.read_bytes()
        except FileNotFoundError:
            return None

    original = snapshot()
    data = {} if original is None else json.loads(original)
    before = json.dumps(data)
    mutate(data)
    if before == json.dumps(data):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / path.name
        with staged.open("wb") as stream:
            stream.write((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
            stream.flush()
            os.fsync(stream.fileno())
        staged.chmod(stat.S_IMODE(path.stat().st_mode) if original is not None else 0o600)
        if snapshot() != original:
            raise RuntimeError(f"{path} changed concurrently. Retry the update.")
        os.replace(staged, path)


@dataclass(frozen=True)
class HostResult:
    verified: bool
    messages: list[str]
    ahead: dict[str, str] = field(default_factory=dict)  # The version of each copy that is_ahead, by label.


@dataclass(frozen=True)
class Release:
    tag: str
    version: str
    commit: str
    hashes: dict[str, bytes]


def release_files(commit, git_dir):
    with tempfile.TemporaryFile() as payload:
        subprocess.run(
            ["git", "-C", git_dir, "archive", "--format=tar", commit],
            stdout=payload,
            stderr=subprocess.PIPE,
            check=True,
            timeout=60,
        )
        payload.seek(0)
        with tarfile.open(fileobj=payload, mode="r:") as archive:

            def read(name):
                member = archive.getmember(name)
                if not member.isfile() or Path(name).is_absolute() or ".." in Path(name).parts:
                    raise ValueError(f"Unexpected package member {name!r}")
                return archive.extractfile(member).read()

            inventory = ".codex-plugin/package-files.json"
            plugins = (".codex-plugin/plugin.json", ".claude-plugin/plugin.json")
            members = json.loads(read(inventory))
            if not isinstance(members, list) or not {inventory, *plugins}.issubset(members):
                raise ValueError("Incomplete nicodeen package inventory")
            manifests = [json.loads(read(path)) for path in plugins]
            if any(manifest.get("name") != PLUGIN_NAME for manifest in manifests):
                raise ValueError(f"Expected both release manifests to name {PLUGIN_NAME}")
            versions = {manifest["version"] for manifest in manifests}
            hashes = {name: hashlib.sha256(read(name)).digest() for name in members}
            return versions, hashes


def latest_release() -> Release:
    info = json_cmd(
        "curl",
        "--disable",
        "--fail",
        "--silent",
        "--show-error",
        "--max-time",
        "30",
        "--retry",
        "2",
        LATEST,
    )
    tag = info["tag_name"]
    if info["draft"] or info["prerelease"] or not info.get("published_at") or not tag.startswith("v"):
        raise ValueError(f"GitHub did not return a published stable nicodeen tag: {tag!r}")
    version = tag[1:]
    version_tuple(version)
    ref = f"refs/tags/{tag}"
    output = run("git", "ls-remote", "--tags", REPO, ref, ref + "^{}")
    refs = {name: sha for sha, name in (line.split() for line in output.splitlines())}
    commit = refs.get(ref + "^{}", refs.get(ref, ""))
    if not re.fullmatch("[a-f0-9]{40}", commit):
        raise ValueError(f"Cannot resolve {tag} in the official nicodeen repository")
    # Reuse the managed catalog's Git objects when this release is already installed.
    codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    checkout = codex_home / ".tmp/marketplaces/zagrosi"
    available = (checkout / ".git").exists() and subprocess.run(
        ["git", "-C", checkout, "cat-file", "-e", commit + "^{commit}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10,
        check=False,
    ).returncode == 0
    with tempfile.TemporaryDirectory(prefix="nicodeen-release-check-") as temp:
        if not available:
            checkout = Path(temp)
            run("git", "init", "--bare", "--quiet", str(checkout))
            run("git", "-C", str(checkout), "fetch", "--quiet", "--depth=1", REPO, ref)
            if run("git", "-C", str(checkout), "rev-parse", "FETCH_HEAD^{commit}") != commit:
                raise ValueError(f"{tag} moved during the update")
        versions, hashes = release_files(commit, checkout)
    if versions != {version}:
        raise ValueError(f"Plugin manifest versions {versions} disagree with {tag}")
    return Release(tag, version, commit, hashes)


def verify_package(path: Path, release: Release) -> None:
    root = Path(path).resolve(strict=True)
    for relative, digest in release.hashes.items():
        file = (root / relative).resolve(strict=True)
        if not file.is_relative_to(root) or hashlib.sha256(file.read_bytes()).digest() != digest:
            raise ValueError(f"{relative} in {root} differs from {release.tag}")
