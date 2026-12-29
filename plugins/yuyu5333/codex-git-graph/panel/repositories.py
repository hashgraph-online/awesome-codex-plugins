"""Discover the thread workspace, or read the separate standalone selection."""
import argparse
import json
import os
import subprocess
from pathlib import Path
import tempfile
import stat
import threading
import time
from collections import OrderedDict

CONFIG = Path.home() / "Library/Application Support/Codex Git Graph/repositories.json"


def repositories(paths):
    if not isinstance(paths, list) or not paths:
        raise ValueError("No repository configured. Configure local repositories for the Git Graph panel first.")
    result = {}
    for item in paths:
        path = Path(item).resolve(strict=True)
        if not (path / ".git").exists():
            raise ValueError(f"Select a repository root containing .git: {path}")
        if path.name in result and result[path.name] != path:
            raise ValueError(f"Duplicate repository name: {path.name}")
        result[path.name] = path
    return result


# Only exact directory names are excluded. Data, task runs and results are scanned.
SKIP_DIRECTORIES = frozenset({
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".cache", "cache",
    "caches", "build", "dist", ".tox", ".nox", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", ".next", ".nuxt", ".parcel-cache", ".yarn", ".pnpm-store",
})
SCAN_MAX_DEPTH = 5
SCAN_TTL_SECONDS = 2.0
SCAN_MAX_SECONDS = 5.0
SCAN_MAX_DIRECTORIES = 50_000
CACHE_MAX_WORKSPACES = 16
_CACHE = OrderedDict()
_CACHE_LOCK = threading.RLock()


def _check_budget(deadline, count=0):
    if time.monotonic() >= deadline:
        raise ValueError("Git repository discovery time budget exceeded; narrow the workspace or increase SCAN_MAX_SECONDS.")
    if count > SCAN_MAX_DIRECTORIES:
        raise ValueError("Git repository discovery directory limit exceeded; narrow the workspace or increase SCAN_MAX_DIRECTORIES.")


def _signature(path):
    info = path.lstat()
    return (info.st_mode, info.st_dev, info.st_ino, info.st_mtime_ns,
            info.st_ctime_ns, info.st_size)


def _git_root(path, deadline):
    _check_budget(deadline)
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1",
               GIT_ALLOW_PROTOCOL="", LC_ALL="C")
    try:
        result = subprocess.run(
            ["/usr/bin/git", "-C", str(path), "-c", "core.fsmonitor=false",
             "rev-parse", "--show-toplevel"], stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, check=False, env=env,
            timeout=max(0.001, deadline - time.monotonic()))
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"Git repository discovery time budget exceeded at {path}") from exc
    _check_budget(deadline)
    if result.returncode:
        raise ValueError(f"Cannot validate Git repository at {path}: {result.stderr.strip()}")
    return Path(result.stdout.strip()).resolve(strict=True)


def _scan(workspace, deadline):
    """Return a complete result and metadata; failures never produce partial cache entries."""
    seen = {}
    roots = set()
    # Ancestor markers allow cwd to be inside a repository. Track absent markers
    # too, without treating unrelated changes in shared ancestors as invalidation.
    for ancestor in (workspace, *workspace.parents):
        _check_budget(deadline)
        marker = ancestor / ".git"
        try:
            signature = _signature(marker)
        except FileNotFoundError:
            seen[marker] = None
            continue
        if stat.S_ISLNK(signature[0]):
            raise ValueError(f"Symlink Git marker is not supported: {marker}")
        seen[marker] = signature
        root = _git_root(ancestor, deadline)
        if root != ancestor:
            raise ValueError(f"Git marker does not identify its directory: {marker}")
        roots.add(root)
        break

    pending = [(workspace, 0)]
    count = 0
    while pending:
        directory, depth = pending.pop()
        count += 1
        _check_budget(deadline, count)
        before = _signature(directory)
        if not stat.S_ISDIR(before[0]):
            raise ValueError(f"Directory changed during Git discovery: {directory}")
        seen[directory] = before
        children = []
        with os.scandir(directory) as entries:
            for entry in entries:
                _check_budget(deadline, count)
                if entry.name == ".git":
                    marker = directory / entry.name
                    signature = _signature(marker)
                    if stat.S_ISLNK(signature[0]):
                        raise ValueError(f"Symlink Git marker is not supported: {marker}")
                    if marker in seen and seen[marker] != signature:
                        raise ValueError(f"Git marker changed during discovery; retry: {marker}")
                    seen[marker] = signature
                    # The containing root may already have been validated above.
                    if directory not in roots:
                        root = _git_root(directory, deadline)
                        if root != directory:
                            raise ValueError(f"Git marker does not identify its directory: {marker}")
                        roots.add(root)
                elif depth < SCAN_MAX_DEPTH and entry.name not in SKIP_DIRECTORIES and not entry.is_symlink():
                    if entry.is_dir(follow_symlinks=False):
                        children.append(directory / entry.name)
        if _signature(directory) != before:
            raise ValueError(f"Directory changed during Git discovery; retry: {directory}")
        pending.extend((child, depth + 1) for child in sorted(children, reverse=True))
    _check_budget(deadline, count)
    result = {}
    for root in sorted(roots):
        label = root.name if root == workspace or root in workspace.parents else root.relative_to(workspace).as_posix()
        if label in result and result[label] != root:
            # Ancestors sort first; preserve their basename and distinguish the
            # immediate child with an explicit workspace-relative prefix.
            label = "./" + label
        result[label] = root
    if not _unchanged(seen, deadline):
        raise ValueError("Workspace changed during Git discovery; retry the complete scan.")
    return result, seen


def _unchanged(seen, deadline):
    for path, signature in seen.items():
        _check_budget(deadline)
        try:
            if _signature(path) != signature:
                return False
        except FileNotFoundError:
            if signature is not None:
                return False
    return True


def discover(workspace):
    """Discover repositories through depth 5, caching complete policy-limited scans only.

    Symlink directories are never traversed. Refresh checks all scanned directory
    and marker metadata; directory creation/removal and .git file edits invalidate
    the cache. SCAN_* constants bound each refresh, including Git subprocesses.
    """
    try:
        workspace = Path(workspace).resolve(strict=True)
        deadline = time.monotonic() + SCAN_MAX_SECONDS
        if not _CACHE_LOCK.acquire(timeout=max(0, SCAN_MAX_SECONDS)):
            raise ValueError("Git repository discovery time budget exceeded waiting for cache lock.")
        try:
            _check_budget(deadline)
            entry = _CACHE.get(workspace)
            now = time.monotonic()
            if entry and now - entry[0] < SCAN_TTL_SECONDS:
                _CACHE.move_to_end(workspace)
                return dict(entry[1])
            try:
                if entry and _unchanged(entry[2], deadline):
                    result, seen = entry[1:]
                else:
                    result, seen = _scan(workspace, deadline)
                if not result:
                    raise ValueError(f"No Git repository found in the current workspace: {workspace}. Select a repository directory or a project containing repositories.")
                _CACHE[workspace] = (time.monotonic(), result, seen)
                _CACHE.move_to_end(workspace)
                while len(_CACHE) > CACHE_MAX_WORKSPACES:
                    _CACHE.popitem(last=False)
                return dict(result)
            except Exception:
                _CACHE.pop(workspace, None)
                raise
        finally:
            _CACHE_LOCK.release()
    except OSError as exc:
        raise ValueError(f"Cannot scan Git workspace {workspace}: {exc}") from exc


def load():
    if not CONFIG.is_file():
        raise ValueError("Run install.sh and specify repositories for the panel.")
    return repositories(json.loads(CONFIG.read_text()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--if-missing", action="store_true")
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()
    if args.if_missing and CONFIG.exists():
        return
    resolved = repositories(args.paths)
    CONFIG.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", dir=CONFIG.parent, delete=False) as temp:
        json.dump([str(path) for path in resolved.values()], temp, ensure_ascii=False)
        temp.write("\n")
    os.replace(temp.name, CONFIG)
    print(f"Git Graph panel repositories: {', '.join(resolved)}")


if __name__ == "__main__":
    main()
