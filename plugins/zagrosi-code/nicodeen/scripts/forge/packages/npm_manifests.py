"""What package.json files ask for: the packages of npm, pnpm, yarn and bun, with workspaces, catalogs, aliases and overrides."""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any
from urllib.parse import unquote

from . import package_rows as _rows
from . import version_ranges as _ranges

SECTIONS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")
CONFIG = "configDependencies"  # pnpm installs these before everything else, and its lockfile does not hold them.
FILES = re.compile(r"(?:file|link|portal):|\.{0,2}/|~/|[A-Za-z]:[\\/]")
HOSTED = re.compile(r"git[+:@]|(?:github|gitlab|bitbucket|gist):|[^/\s@:]+/[^/\s]+$|(?:https?|ssh)://[^#\s]+\.git(?:#|$)")
OTHER_REGISTRY = re.compile(r"[a-z][a-z0-9+.-]*:", re.I)
RUNTIMES = {"node", "deno", "bun"}  # What pnpm fetches from its makers for `"node": "runtime:^24"`. That is no package.
# The tables of the root's package.json that each tool goes by. From its version 11 on, pnpm goes by pnpm-workspace.yaml alone.
FORCING = {"npm": {"overrides"}, "yarn": {"resolutions"}, "bun": {"overrides", "resolutions"}, "pnpm": {"resolutions", "pnpm.overrides"}, "rush": set()}


def catalogs(*sources: object) -> dict[str, dict[str, Any]]:
    """The named version lists of pnpm-workspace.yaml, .yarnrc.yml or package.json's `workspaces`; `default` is the unnamed one."""
    found: dict[str, dict[str, Any]] = {}
    for source in sources:
        if not isinstance(source, dict):
            continue
        named = source.get("catalogs")
        for name, entries in [("default", source.get("catalog")), *(named.items() if isinstance(named, dict) else ())]:
            if isinstance(entries, dict):
                found.setdefault(name, {}).update(entries)
    return found


def entry(name: str, spec: str, lists: dict[str, dict[str, Any]]) -> tuple[str, str, str]:
    """The registry's name, the range, and why no registry supplies it, for one line such as `"left": "npm:left-pad@^1"`."""
    text = spec.strip()
    if text.startswith("catalog:"):
        found = lists.get(text[8:].strip() or "default", {}).get(name)
        return entry(name, found, {}) if isinstance(found, str) and not found.startswith("catalog:") else (name, "", "catalog")
    if text.startswith("patch:"):  # yarn: patch:left-pad@npm%3A1.3.0#~/.yarn/patches/left-pad.patch
        text = unquote(text[6:].partition("#")[0])
        text = text[text.find("@", 1) + 1:]
    if text.startswith("workspace:"):
        return name, text, "workspace"
    if text.startswith("npm:"):
        text = text[4:]
        if not _ranges.readable("npm", text):
            split = text.find("@", 1)
            name, text = (text, "*") if split < 0 else (text[:split], text[split + 1:])
    if _ranges.readable("npm", text):
        return name, text or "*", ""
    for pattern, word in ((FILES, "archive" if _rows.ARCHIVE.search(text) else "file"), (HOSTED, "git"), (re.compile("https?:|ssh:"), "url"), (OTHER_REGISTRY, "another registry")):
        if pattern.match(text):
            return name, "", word
    # What is left is a tag such as `latest`, unless it is no word at all.
    return (name, text, "") if re.fullmatch(r"[A-Za-z][\w.-]*", text) else (name, "", "unreadable")


def _pinned(key: str) -> tuple[str, str, bool]:
    """What the key of an override pins: the name `b` in `a>b@2`, `**/b` and `b@npm:^1`, the range after it, and whether it is only for the dependencies of `a`."""
    *parents, last = re.split(r"(?<=[^ |@])>", key)
    match = re.fullmatch(r"(.*?/)??((?:@[^/@]+/)?[^/@]+)(?:@(.+))?", last)
    return (match[2], (match[3] or "").removeprefix("npm:"), bool(parents or (match[1] or "").replace("**/", ""))) if match else ("", "", False)


def _overrides(data: dict[str, Any]) -> Iterator[tuple[str, str, str, str]]:
    """Every pin of `overrides` and `resolutions`, nested ones too: its kind, its name, what it forces, and which ranges it replaces."""
    pnpm = data.get("pnpm")
    waiting = [("overrides", data.get("overrides"), False), ("resolutions", data.get("resolutions"), False), ("pnpm.overrides", pnpm.get("overrides") if isinstance(pnpm, dict) else None, False)]
    while waiting:
        table, level, below = waiting.pop(0)
        for key, value in level.items() if isinstance(level, dict) else ():
            name, only, nested = _pinned(key) if len(key) < 1_000 else ("", "", False)
            if isinstance(value, dict):
                waiting += [(table, {key: value["."]}, below)] if "." in value else []
                waiting.append((table, {inner: spec for inner, spec in value.items() if inner != "."}, True))
            elif isinstance(value, str) and not value.startswith("$") and value != "-":  # `$react` repeats what the project asks for itself, and `-` takes a package out.
                yield f"nested {table}" if nested or below else table, name, value, only


def rows(file: str, data: dict[str, Any], lists: dict[str, dict[str, Any]], listed: str = "") -> list[_rows.Wanted]:
    """What one package.json, or one pnpm-workspace.yaml, asks for; `listed` is the file that the lists stand in."""
    soft, pnpm = data.get("peerDependenciesMeta"), data.get("pnpm")
    tables = [(kind, data.get(kind)) for kind in (*SECTIONS, CONFIG)] + [(CONFIG, pnpm.get(CONFIG) if isinstance(pnpm, dict) else None)]
    asked = [(kind, name, spec, "") for kind, table in tables for name, spec in (table.items() if isinstance(table, dict) else ())]
    found = []
    for kind, alias, spec, only in [*asked, *_overrides(data)]:
        if kind == CONFIG:  # `1.2.3+sha512-...`, or a map that holds the same.
            spec = spec.get("integrity") if isinstance(spec, dict) else spec
            spec = spec.partition("+")[0] if isinstance(spec, str) else spec
        if not isinstance(spec, str) or not _rows.valid("npm", alias) or alias in RUNTIMES and spec.strip().startswith("runtime:"):
            continue
        name, wanted, local = entry(alias, spec, lists)
        if not _rows.valid("npm", name):
            continue
        meta = soft.get(alias) if isinstance(soft, dict) and kind == "peerDependencies" else None
        text = spec.strip()
        from_list = text.startswith("catalog:")
        if from_list:
            text = str(lists.get(text[8:].strip() or "default", {}).get(alias, "")).strip()
        found.append(_rows.Wanted("npm", name, wanted, "npm", file, kind, alias if alias != name else "", local=local,
                                  optional=kind == "optionalDependencies" or isinstance(meta, dict) and meta.get("optional") is True,
                                  catalog=listed if from_list else "", listed=spec.strip()[8:].strip() if from_list else "", only=only,
                                  spec=text if not local and text != wanted else "", mark=_rows.mark(text) if local else ""))
    return found


def managers(file: str, data: dict[str, Any]) -> Iterator[_rows.Wanted]:
    """The package manager that a package.json pins, as the package of npm that corepack, or pnpm itself, fetches it from."""
    engines = data.get("devEngines")
    others = engines.get("packageManager") if isinstance(engines, dict) else None
    told = [text.partition("@")[::2]] if isinstance(text := data.get("packageManager"), str) else [
        (item.get("name"), item.get("version")) for item in (others if isinstance(others, list) else [others]) if isinstance(item, dict)]
    for name, version in told:
        if name not in ("npm", "pnpm", "yarn", "bun") or not isinstance(version, str) or not version:
            continue
        wanted, address = version.partition("+")[0].strip(), "://" in version
        old = name != "yarn" or _ranges.allows("npm", "<2", _ranges.lowest("npm", wanted) or "2.0.0")  # From its version 2 on, yarn is another package.
        yield _rows.Wanted("npm", name if old else "@yarnpkg/cli-dist", "" if address else wanted, "npm", file, "packageManager", local="url" if address else "",
                           mark=_rows.mark(version) if address else "")


def patches(data: dict[str, Any]) -> Iterator[str]:
    """The names of the packages that pnpm, bun or yarn patches after it fetched them."""
    pnpm = data.get("pnpm")
    for table in (data.get("patchedDependencies"), pnpm.get("patchedDependencies") if isinstance(pnpm, dict) else None):
        for key in table if isinstance(table, dict) else ():
            yield key[: key.find("@", 1)] if key.find("@", 1) > 0 else key
    for table in (data.get(kind) for kind in (*SECTIONS, "resolutions")):
        for name, spec in table.items() if isinstance(table, dict) else ():
            if isinstance(spec, str) and spec.startswith("patch:"):
                yield _pinned(name)[0] if "/" in name or "@" in name[1:] else name


def workspaces(data: dict[str, Any]) -> list[str]:
    """The patterns of the folders that belong to a workspace: `packages/*`, or `!packages/old` for one that does not."""
    listed = data.get("workspaces")
    listed = listed.get("packages") if isinstance(listed, dict) else listed
    return [text for text in (listed if isinstance(listed, list) else []) if isinstance(text, str)]
