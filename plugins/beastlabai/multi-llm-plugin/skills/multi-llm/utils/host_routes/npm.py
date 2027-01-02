"""The npm route resolver: a package declared in the host's JSON config, then its files.

Config first, cache second (see :func:`_npm_route`). Used by
``host_install.package_route`` through its ``_ROUTE_RESOLVERS`` table.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit
from urllib.request import url2pathname

from . import PackageRoute

from .. import host_capabilities as caps
from ..host_paths import (
    SCOPE_GLOBAL,
    SCOPE_PROJECT,
    Refused,
    _is_user_rooted,
    _join,
    checked_entry,
    expand_path_tokens,
    user_home,
)
from ..json_extractor import strip_jsonc as _strip_jsonc


def _package_name(spec: str) -> str:
    """A spec's package name: strip a trailing ``@<range>``, keep a leading scope."""
    if spec.startswith("@"):
        scope, _, rest = spec.partition("/")
        return f"{scope}/{rest.split('@', 1)[0]}" if rest else spec
    return spec.split("@", 1)[0]


def _global_config_dirs(
    entry: Dict[str, Any], *, env: Optional[Dict[str, str]] = None
) -> List[Path]:
    """The per-user config directories the global command directories imply.

    Derived from ``install_paths`` rather than restated: a command directory's
    *parent* is the config directory. That keeps this probe out of the business
    of knowing where a given host keeps its config, which would be a second
    table of the same fact.
    """
    dirs: List[Path] = []
    for raw in entry["install_paths"].get(SCOPE_GLOBAL) or []:
        try:
            parent = expand_path_tokens(raw, env=env).parent
        except Refused:
            continue
        if parent not in dirs:
            dirs.append(parent)
    return dirs


def _config_env_names(host_id: str) -> Tuple[str, str]:
    """``($<HOST>_CONFIG, $<HOST>_CONFIG_DIR)`` — the redirect pair, derived.

    A convention rather than a per-host table: the host id upper-cased with
    non-alphanumerics folded to ``_``. Deriving the names is what keeps a second
    "where does this host keep its config" map out of this file, and a wrong
    guess costs nothing — an unset variable contributes no candidate and the
    derived directories still answer. OpenCode's pair is exactly this pair.
    """
    stem = re.sub(r"[^A-Z0-9]+", "_", host_id.upper()).strip("_")
    return f"{stem}_CONFIG", f"{stem}_CONFIG_DIR"


def _expanded(value: str, environment: Dict[str, str], base: Path) -> Path:
    """*value* as an absolute path, relative to *base*.

    ``~`` resolves against the *injected* home, never the interpreter's: this
    probe is called with a temp ``env`` in tests and under a redirected
    ``$HOME`` in the container.
    """
    if value == "~" or value[:2] in ("~/", "~\\"):
        return _join(user_home(environment), value[1:].lstrip("/\\"))
    return Path(os.path.abspath(base / value))


def _config_dir_override(host_id: str, environment: Dict[str, str]) -> str:
    """What ``$<HOST>_CONFIG_DIR`` holds, or ""."""
    return (environment.get(_config_env_names(host_id)[1]) or "").strip()


def _user_config_dirs(
    host_id: str, entry: Dict[str, Any], environment: Dict[str, str]
) -> List[Path]:
    """The per-user config directories in force: ``$<HOST>_CONFIG_DIR`` REPLACES
    the global one (measured on opencode 2.6.7)."""
    redirected = _config_dir_override(host_id, environment)
    if redirected:
        return [_expanded(redirected, environment, Path.cwd())]
    return _global_config_dirs(entry, env=environment)


def _project_switch(host_id: str) -> str:
    """``$<HOST>_DISABLE_PROJECT_CONFIG``, by the convention of the redirect pair."""
    stem = _config_env_names(host_id)[0].rsplit("_", 1)[0]
    return f"{stem}_DISABLE_PROJECT_CONFIG"


def project_disabled(
    host_id: str, *, env: Optional[Dict[str, str]] = None
) -> bool:
    """Whether the host reads nothing of the project: its config files, its
    ``.<host>`` directories and the commands in them.

    ``1`` or ``true`` in any case, and nothing else, a value with a space
    around it included (measured on opencode 2.6.7).
    """
    environment = os.environ if env is None else env
    return (environment.get(_project_switch(host_id)) or "").lower() in ("1", "true")


def _inline_config(host_id: str, environment: Dict[str, str]) -> Tuple[str, str]:
    """``(name, text)`` of ``$<HOST>_CONFIG_CONTENT``, a whole config document the
    host merges after every file."""
    name = f"{_config_env_names(host_id)[0]}_CONTENT"
    return name, environment.get(name) or ""


def _project_chain(project_root: Optional[Path]) -> List[Path]:
    """The project directory and its ancestors, farthest first."""
    start = Path(os.path.abspath(
        str(project_root) if project_root is not None else os.getcwd()
    ))
    return [*reversed(start.parents), start]


def _project_own_dirs(
    entry: Dict[str, Any], *, project_root: Optional[Path] = None
) -> List[Path]:
    """The host's own directory (``.opencode``) in each directory of the walk."""
    names = _own_dir_names(entry)
    return [ancestor / name for ancestor in _project_chain(project_root) for name in names]


def _project_config_dirs(
    entry: Dict[str, Any], *, project_root: Optional[Path] = None
) -> List[Path]:
    """The project's config directories, lowest precedence first.

    Every ancestor of *project_root*, farthest first, then the host's own
    directory (``.opencode``) in each, in the same order: the host merges every
    direct file before any file in such a directory.

    The walk goes to the filesystem root, past the worktree root, because the
    host's does (measured on opencode 2.6.7).
    """
    own = _project_own_dirs(entry, project_root=project_root)
    return [*_project_chain(project_root), *own] if own else []


def _own_dir_names(entry: Dict[str, Any]) -> List[str]:
    """The first segment of each project-scope ``install_paths`` entry."""
    names: List[str] = []
    for raw in entry["install_paths"].get(SCOPE_PROJECT) or []:
        if _is_user_rooted(raw):
            continue
        try:
            text = checked_entry(raw)
        except Refused:
            continue
        head = next(
            (segment for segment in re.split(r"[/\\]", text) if segment), ""
        )
        if head and head not in names:
            names.append(head)
    return names


def _config_files(
    host_id: str,
    entry: Dict[str, Any],
    *,
    env: Optional[Dict[str, str]] = None,
    project_root: Optional[Path] = None,
) -> List[Path]:
    """Every file a declaration could live in, in the order the host reads them.

    Lowest precedence first, measured on opencode 2.6.7 (`GET /api/command` over
    one marker command per file):

    1. the per-user directory, or ``$<HOST>_CONFIG_DIR`` instead of it;
    2. ``$<HOST>_CONFIG``, an explicit file read IN ADDITION to the first;
    3. ``<host>.json[c]`` in every directory from the root down to the project;
    4. the same files inside each ``.<host>`` directory on that walk.

    ``$<HOST>_DISABLE_PROJECT_CONFIG`` drops 3 and 4; ``$<HOST>_CONFIG_CONTENT``
    comes after all of them and is no file (:func:`_inline_config`).

    A probe that misses one of them answers "no route" for a user who has one,
    and row 1 then tells them to install the file shim, whose command hides the
    package's. The managed system config is not read: it is an administrator's.
    """
    environment = dict(os.environ if env is None else env)
    file_var, _ = _config_env_names(host_id)
    files: List[Path] = []

    def add_directory(directory: Path) -> None:
        for suffix in (".json", ".jsonc"):
            files.append(directory / f"{host_id}{suffix}")

    for directory in _user_config_dirs(host_id, entry, environment):
        add_directory(directory)
    explicit = (environment.get(file_var) or "").strip()
    if explicit:
        # A file, named by the user: its basename is theirs, not the host id's.
        files.append(_expanded(explicit, environment, Path.cwd()))
    if not project_disabled(host_id, env=environment):
        for directory in _project_config_dirs(entry, project_root=project_root):
            add_directory(directory)
    return list(dict.fromkeys(files))


def redirected_commands(
    host_id: str, *, env: Optional[Dict[str, str]] = None
) -> str:
    """A sentence for a machine where ``$<HOST>_CONFIG_DIR`` is set, or "".

    The variable replaces the global directory, its commands included, so a shim
    installed there is not loaded by a host started with it (measured on
    opencode 2.6.7). ``install-host`` writes the default directory either way: a
    shell variable is not a reason to put a machine-wide file somewhere else.
    """
    environment = dict(os.environ if env is None else env)
    value = _config_dir_override(host_id, environment)
    if not value:
        return ""
    directory = _expanded(value, environment, Path.cwd()) / "commands"
    return (
        f"${_config_env_names(host_id)[1]} is set: a {host_id} started with it reads its global commands "
        f"from {directory} and not from the default directory, so a global shim "
        "is not loaded there. Unset it, or install with --project."
    )


def unread_project_shims(
    host_id: str, paths: Sequence[Path], *, env: Optional[Dict[str, str]] = None
) -> str:
    """A sentence about the project shims *paths* while the project is switched
    off (:func:`project_disabled`), or ""."""
    if not paths or not project_disabled(host_id, env=env):
        return ""
    return (
        f"${_project_switch(host_id)} is set: a {host_id} started with it reads "
        "nothing of the project, so it does not load "
        f"{', '.join(str(path) for path in paths)}."
    )


def ignored_config(host_id: str, *, env: Optional[Dict[str, str]] = None) -> str:
    """A sentence about a per-user ``config.json`` the host does not read, or "".

    OpenCode 1.x read ``config.json`` in its config directory; 2.x reads only
    ``opencode.json`` and ``opencode.jsonc`` and says nothing about the other, so
    a user whose whole config is in it loses providers and models at the
    upgrade. Reported only while neither of the two exists. Never renamed here:
    it is the user's file.
    """
    environment = dict(os.environ if env is None else env)
    for directory in _user_config_dirs(host_id, caps.entry(host_id), environment):
        if any(
            (directory / f"{host_id}{suffix}").exists() for suffix in (".json", ".jsonc")
        ):
            return ""
        old = directory / "config.json"
        if old.is_file():
            return (
                f"{old} is ignored: {host_id} 2 reads only {host_id}.json and "
                f"{host_id}.jsonc, so nothing in that file is in force. Rename it "
                f"to {directory / (host_id + '.json')}."
            )
    return ""


def _cache_root(
    host_id: str, *, env: Optional[Dict[str, str]] = None
) -> Optional[Path]:
    """Where the host's package installer extracts to.

    ``$XDG_CACHE_HOME/<host>`` when set, else ``~/.cache/<host>``. **This is the
    POSIX formula and it is the only one computed** — whether a host roots its
    cache under ``%LOCALAPPDATA%`` on Windows is unverified, so name the
    consequence rather than discover it: on a Windows machine whose cache lives
    elsewhere, a genuinely installed package route stats as missing and is
    reported as *declared but not resolved*. That is the wrong posture but the
    safe one — the note still warns about a declaration the user really has, and
    it never invents a live route or a repair line.
    """
    environment = os.environ if env is None else env
    xdg = environment.get("XDG_CACHE_HOME")
    if xdg:
        return Path(xdg) / host_id
    home = environment.get("HOME") or environment.get("USERPROFILE")
    if not home:
        return None
    return Path(home) / ".cache" / host_id


def _npm_payload_path(
    host_id: str, spec: str, *, env: Optional[Dict[str, str]] = None
) -> Optional[Path]:
    """``<cache>/npm/<normalized spec>/<stamp>/node_modules/<name>``.

    Measured on opencode 2.6.7. The directory is the **normalized** spec: a bare
    name caches at ``<name>@latest``, any other spec under its own text, and a
    scoped name nests. Each install gets its own ``<stamp>`` (milliseconds), so
    after a ``plugin update`` the newest one is the copy in use.

    **The innermost component is load-bearing.** The spec directory is created
    before resolution is attempted and survives every failure empty, so stopping
    there would report a live route for a package the registry does not have.
    With no install under the spec, the path returned is the one that is missing.
    """
    root = _cache_root(host_id, env=env)
    if root is None:
        return None
    normalized = spec if "@" in spec.lstrip("@") else f"{spec}@latest"
    parent = root / "npm" / normalized
    inside = Path("node_modules") / _package_name(spec)
    try:
        stamps = [child for child in parent.iterdir() if (child / inside).is_dir()]
    except OSError:
        stamps = []
    if not stamps:
        return parent / "<install>" / inside
    newest = max(
        stamps, key=lambda child: (int(child.name) if child.name.isdigit() else -1, child.name)
    )
    return newest / inside


def _install_directory(payload: Path, spec: str) -> Path:
    """The spec's own cache directory, every ``<stamp>`` of it, from the
    *payload* path :func:`_npm_payload_path` gave."""
    return payload.parents[len(Path(_package_name(spec)).parts) + 1]


#: One probe per registry. Keyed on the ``package.registry`` discriminator so a
#: second host on a second registry adds a row rather than a branch — and
#: :func:`package_route` refuses an unkeyed registry rather than probing ``None``,
#: which is what makes the row mandatory instead of merely conventional.
_PAYLOAD_PROBES: Dict[str, Any] = {"npm": _npm_payload_path}


#: The id the plugin registers under, which a ``-<id>`` entry switches off.
_PLUGIN_ID = "multi-llm"

#: The 1.x name of the config key, still read; its entries are processed before
#: those of ``plugins`` in the same file (measured on opencode 2.6.7).
_LEGACY_KEY = "plugin"

_LOCAL_SPEC = re.compile(r"^(?:\.{1,2}(?:[/\\]|$)|~(?:[/\\]|$)|[/\\]|[A-Za-z]:[/\\]|file:)")

#: What the entry file of a plugin for the current host API carries: it exports
#: ``{id, setup}``. No version published for OpenCode 1.x has the word.
_SETUP = re.compile(r"\bsetup\b")


def _parse_json(text: str) -> Any:
    """*text* as JSON or JSONC, or ``None``: a ``--check`` that died on someone's
    broken config would be worse than one that stays quiet about it."""
    try:
        return json.loads(_strip_jsonc(text))
    except (ValueError, TypeError):
        return None


def _read_json(path: Path) -> Any:
    """The file *path* through :func:`_parse_json`, or ``None``."""
    try:
        return _parse_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _entry_file(payload: Path, manifest: Any) -> Path:
    """The file the package's manifest names as its entry point."""
    exports = manifest.get("exports") if isinstance(manifest, dict) else None
    if isinstance(exports, dict):
        exports = exports.get(".", exports)
        if isinstance(exports, dict):
            exports = exports.get("import") or exports.get("default")
    main = exports if isinstance(exports, str) else (manifest or {}).get("main")
    return payload / (main if isinstance(main, str) else "index.js")


def _payload_facts(
    payload: Optional[Path],
) -> Tuple[Optional[str], bool, Optional[Path]]:
    """``(version, outdated, missing_entry)`` of an installed package.

    ``outdated`` is True only for an entry file that was read and has no
    ``setup``; ``missing_entry`` is the entry file the manifest names when it
    cannot be read, which is a package directory that was never built.
    """
    manifest = _read_json(payload / "package.json") if payload else None
    if not isinstance(manifest, dict):
        return None, False, None
    raw = manifest.get("version")
    version = raw if isinstance(raw, str) else None
    entry_file = _entry_file(payload, manifest)
    try:
        text = entry_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return version, False, entry_file
    return version, not _SETUP.search(text), None


def _local_directory(spec: str, base: Path, environment: Dict[str, str]) -> Path:
    """The directory a local spec names, relative to *base*."""
    if spec.startswith("file:"):
        parsed = urlsplit(spec)
        return Path(url2pathname(parsed.path))
    return _expanded(spec, environment, base)


def _is_wanted_package(directory: Path, wanted: str) -> bool:
    manifest = _read_json(directory / "package.json")
    return isinstance(manifest, dict) and manifest.get("name") == wanted


def _declared_entries(document: Any, key: str) -> List[str]:
    """The entries of a config document's plugin lists, as specs, in processing order.

    An entry is a string, ``{"package": ..., "options": ...}``, or under the 1.x
    key a ``[package, options]`` pair.
    """
    if not isinstance(document, dict):
        return []
    found: List[str] = []
    for name in dict.fromkeys((_LEGACY_KEY, key)):
        listed = document.get(name)
        for item in listed if isinstance(listed, list) else ():
            if isinstance(item, dict):
                item = item.get("package")
            elif isinstance(item, list) and name == _LEGACY_KEY:
                item = item[0] if item else None
            if isinstance(item, str) and item.strip():
                found.append(item.strip())
    return found


def _discovered_packages(config: Path, wanted: str) -> List[Path]:
    """Package directories under the ``plugins/`` beside *config*, which the host
    loads with no entry at all. Not beside a project-root config: it only looks
    inside its own config directories."""
    return [
        manifest.parent
        for folder in ("plugin", "plugins")
        for manifest in sorted((config.parent / folder).glob("*/package.json"))
        if _is_wanted_package(manifest.parent, wanted)
    ]


def _selects_plugin(selector: str) -> bool:
    """Whether an id or wildcard entry (without its ``-``) covers our plugin."""
    return selector in ("*", _PLUGIN_ID) or (
        selector.endswith(".*") and f"{_PLUGIN_ID}.".startswith(selector[:-1])
    )


def _npm_route(
    host_id: str,
    entry: Dict[str, Any],
    package: Dict[str, Any],
    *,
    env: Optional[Dict[str, str]] = None,
    project_root: Optional[Path] = None,
) -> Optional[PackageRoute]:
    """Is a package route *declared*, and did it resolve? Config first, cache second.

    **Detection order matters, and a cache glob would get it backwards.** An
    extracted cache tree is not evidence of an install: removing the config line
    leaves the tree behind, and a package can be extracted for a different
    project's config. So the declaration is found first, in every config file the
    host merges; no entry, no route, and nothing else is stat-ed.

    A local directory that holds the package counts like a registry spec. Every
    declaration is loaded in turn and a second plugin with the same id is
    refused, so the first one that can load is the route (measured on opencode
    2.6.7: "Duplicate plugin ID"); with none, the first declared is reported.
    """
    environment = dict(os.environ if env is None else env)
    wanted = package["name"]
    routes: List[PackageRoute] = []
    enabled = True

    def add(
        spec: str, payload: Optional[Path], config: Path,
        installed_copy: Optional[Path] = None,
    ) -> None:
        version, outdated, missing_entry = _payload_facts(payload)
        routes.append(PackageRoute(
            spec=spec, name=wanted, payload=payload,
            resolved=bool(payload and payload.is_dir()) and missing_entry is None,
            declared_in=config, version=version, outdated=outdated,
            missing_entry=missing_entry, installed_copy=installed_copy,
        ))

    files = _config_files(host_id, entry, env=environment, project_root=project_root)
    own_dirs = {
        *_user_config_dirs(host_id, entry, environment),
        *_project_own_dirs(entry, project_root=project_root),
    }
    seen_dirs: set = set()
    # Each with the directory its relative specs start from.
    documents = [
        (config, config.parent, _read_json(config) if config.is_file() else None)
        for config in files
    ]
    inline_name, inline_text = _inline_config(host_id, environment)
    if inline_text:
        # No file, so it is named by its variable, and its relative specs start
        # from the directory the host works in, not the worktree root (measured
        # on opencode 2.6.7).
        start = os.path.abspath(project_root if project_root is not None else os.getcwd())
        documents.append((Path(f"${inline_name}"), Path(start), _parse_json(inline_text)))
    for config, base, document in documents:
        if config.parent in own_dirs and config.parent not in seen_dirs:
            seen_dirs.add(config.parent)
            for directory in _discovered_packages(config, wanted):
                add(str(directory), directory, directory.parent)
        for spec in _declared_entries(document, package["config_key"]):
            if spec.startswith("-"):
                enabled = enabled and not _selects_plugin(spec[1:])
            elif _selects_plugin(spec):
                enabled = True
            elif _LOCAL_SPEC.match(spec):
                directory = _local_directory(spec, base, environment)
                if _is_wanted_package(directory, wanted):
                    add(spec, directory, config)
            elif _package_name(spec) == wanted:
                payload = _PAYLOAD_PROBES["npm"](host_id, spec, env=environment)
                add(spec, payload, config, payload and _install_directory(payload, spec))
    if not routes:
        return None
    route = next((r for r in routes if r.resolved and not r.outdated), routes[0])
    route.enabled = enabled
    return route
