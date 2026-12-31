"""What lockfiles hold: every package that npm, pnpm, yarn, bun, uv, Poetry, PDM or Pipenv chose, with its version and supplier."""

from __future__ import annotations

import base64
import codecs
import json
import posixpath
import re
import tomllib
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import unquote, urlsplit

from . import npm_manifests as _manifests
from . import package_rows as _rows
from . import package_yaml as _yaml
from . import version_ranges as _ranges

LARGEST = 64 * 1024 * 1024
# In the order in which a folder with several of them is read; a package.json that names its manager overrules it.
LOCKFILES = {
    "pnpm-lock.yaml": ("pnpm", "npm"), "yarn.lock": ("yarn", "npm"), "bun.lock": ("bun", "npm"), "bun.lockb": ("bun", "npm"),
    "npm-shrinkwrap.json": ("npm", "npm"), "package-lock.json": ("npm", "npm"),
    "uv.lock": ("uv", "pypi"), "poetry.lock": ("poetry", "pypi"), "pdm.lock": ("pdm", "pypi"), "pylock.toml": ("pip", "pypi"),
    "Pipfile.lock": ("pipenv", "pypi")}
# pnpm can keep a lockfile for each branch, and Python's standard one may have a name in its middle.
NAMED = {re.compile(r"pnpm-lock\..+\.yaml"): "pnpm-lock.yaml", re.compile(r"pylock\.[^.]+\.toml"): "pylock.toml"}
FOREIGN = "another package"  # The address of an entry leads to an archive of something else.
# Rush copies its lockfiles into its `temp` folder, and the folders that they name are seen from there.
RUSH = re.compile(r"((?:.*/)?common)/config/(?:rush|subspaces(/[^/]+))")
BOMS = {codecs.BOM_UTF32_LE: "utf-32", codecs.BOM_UTF32_BE: "utf-32", codecs.BOM_UTF16_LE: "utf-16", codecs.BOM_UTF16_BE: "utf-16"}
ASKING = ("dependencies", "optionalDependencies", "peerDependencies")
PACKED = re.compile(r"\.(?:whl|zip|tgz|tbz2?|tar\.\w+)$")
# Where pnpm fetches Node, Deno and Bun from for a project that asks it to. They are no packages.
RUNTIMES = re.compile(r"https://(?:(?:unofficial-builds\.)?nodejs\.org/download|github\.com/(?:denoland/deno|oven-sh/bun)/releases/download)(?:/[\w-][\w.-]*)+")


def usual(file: str) -> str:
    """The name that a lockfile usually has, `pnpm-lock.yaml` for the `pnpm-lock.fix.yaml` of a branch; nothing for any other file."""
    name = posixpath.basename(file)
    return name if name in LOCKFILES else next((known for pattern, known in NAMED.items() if pattern.fullmatch(name)), "")


def decoded(data: bytes) -> str:
    """The text of a file, whose first bytes may say that PowerShell wrote it as UTF-16."""
    return data.decode(next((name for mark, name in BOMS.items() if data.startswith(mark)), "utf-8-sig")).replace("\r\n", "\n")


def _word(reference: str) -> str:
    """Why no registry supplies what a lockfile of yarn's or an old one of npm's refers to. `acme/tool#0123abc` is short for a repository on GitHub."""
    word = _rows.supplier(reference)[1]
    return "git" if word == "file" and not _manifests.FILES.match(reference) else word


def _split(text: str) -> tuple[str, str]:
    """`@types/ms@0.7.34` as its name and what stands behind the second `@`."""
    at = text.find("@", 1)
    return (text, "") if at < 0 else (text[:at], text[at + 1:])


def _maps(value: object) -> Iterator[tuple[str, dict[str, Any]]]:
    """The entries of a map that are maps themselves."""
    return ((key, item) for key, item in value.items() if isinstance(item, dict)) if isinstance(value, dict) else iter(())


@dataclass
class _Found:
    """What one lockfile says, entry by entry."""

    file: str
    held: list[_rows.Held] = field(default_factory=list)
    picks: dict[tuple[str, str], str] = field(default_factory=dict)  # From a folder and a name, or a name and a range, to the version.
    members: set[str] = field(default_factory=set)  # The folders of the projects in it.
    odd: list[str] = field(default_factory=list)  # Entries that nobody can take apart.
    peers: bool = True  # Whether the tool adds peers by itself.
    lists: frozenset[str] = frozenset()  # The groups that PDM names.
    asks: list[_rows.Asked] = field(default_factory=list)

    def at(self, folder: str) -> str:
        """A folder that the lockfile names, seen from the project's own folder."""
        place = posixpath.normpath(posixpath.join(RUSH.sub(r"\1/temp\2", posixpath.dirname(self.file)), folder))
        return "" if place == "." else place

    def npm(self, name: str, version: object, address: object = None, local: str = "", seal: object = "", *, bundled: bool = False) -> _rows.Held | None:
        """Keep one npm package. An entry without a version may still have an address; one that says neither is odd."""
        origin, word = _rows.supplier(address)
        word = "git" if word == "file" and not _manifests.FILES.match(str(address)) else word  # `acme/tool#0123abc` is short for a repository on GitHub.
        text, place = version if isinstance(version, str) else "", ""
        if text.startswith("npm:"):  # The first lockfile format writes an alias into the version.
            name, text = _split(text[4:])
        if not _rows.valid("npm", name) or not (text or origin or word or local):
            self.odd.append(name)
            return None
        if _ranges.parse("npm", text) is None:
            said = _rows.supplier(text)[1]  # Of old pnpm, `code.example/acme/tool/0123abc` is an address, and no folder.
            local = local or word or (said if not origin and (said != "file" or _manifests.FILES.match(text)) else "") or "url"
        if origin and not local:
            local, place = _stands(name, text, str(address))
        local = local or word
        held = _rows.Held("npm", name, text if not local else "", self.file, "" if local else origin, local, _rows.mark(str(address if origin or word else text)) if local else "",
                          () if local == "git" else _sums(seal), place, bundled=bundled)  # A commit is what it is, and each tool packs it in its own way.
        self.held.append(held)
        return held

    def ask(self, row: _rows.Held | None, entry: object) -> None:
        """Keep what a package of npm's kin asks of others."""
        for key, listed in _maps(entry) if row and not row.local else ():
            for alias, wanted in listed.items() if key in ASKING else ():
                name, text, elsewhere = _manifests.entry(alias, wanted, {}) if isinstance(wanted, str) else ("", "", "unreadable")
                if row and not elsewhere:
                    self.asks.append(_rows.Asked(row.name, row.version, name, text, key == "peerDependencies"))

    def python(self, name: str, version: object, origin: str, local: str, *address: object, seal: object = "", place: str = "", hosts: tuple[str, ...] = ()) -> None:
        text = version if isinstance(version, str) and not local else ""
        self.held.append(_rows.Held("pypi", _rows.python_name(name), text, self.file, "" if local else origin, local, _rows.mark(" ".join(map(str, address))) if local else "",
                                    () if local == "git" else _sums(seal), "" if local else place, hosts if place and not local else ()))


def _sums(seal: object) -> tuple[str, ...]:
    """The checksums in an entry, each behind the name of its algorithm: a text holds one or more, a list or a map too."""
    listed = [f"{name}:{value}" for name, value in seal.items()] if isinstance(seal, dict) else seal.split() if isinstance(seal, str) else seal if isinstance(seal, list) else ()
    return tuple(sorted({text for text in listed if isinstance(text, str) and text}))


def _stands(name: str, version: str, address: str) -> tuple[str, str]:
    """Why an address of an archive is none that a registry gives for this package and version, or else a sign of the registry that it stands in."""
    parts, (scope, _, short) = urlsplit(address), name.rpartition("/")
    path, public = unquote(parts.path), parts.hostname in _rows.PUBLIC["npm"]
    registry, inside, archive = path.rpartition("/-/")
    if inside and not registry.endswith(f"/{name}"):
        return FOREIGN, ""
    registry = registry.removesuffix(f"/{name}")
    if not inside:  # Only GitHub and jsr leave this out, and they have scoped packages alone.
        registry, inside, archive = path.partition(f"/{name}/")
        if not scope or not inside:
            return "url", ""
    if public and (registry or archive != f"{short}-{version}.tgz") or not scope and re.search(r"/@[^/]+$", registry):
        return FOREIGN, ""
    # The other ones have ways of their own: `@acme/ui-1.0.0.tgz`, `1.0.0/ui-1.0.0.tgz`, `acme-ui-1.0.0.tgz`, `1.0.0/0123abc`, `0123abc.tgz`.
    for part in archive.split("/"):
        said = re.fullmatch(r"(?:(.+?)-)?(\d+\.\d+\.\d+.*?)(?:\.tgz|\.tar\.gz)?", part)
        if said and (said[1] not in (None, short, f"{scope[1:]}-{short}") or _ranges.public(said[2]) != _ranges.public(version)):
            return FOREIGN, ""
    return "", "" if public else _rows.place(address, registry)


def _package_lock(found: _Found, text: str) -> None:
    data = json.loads(text)
    packages = data.get("packages")
    for place, entry in _maps(packages):
        folder, inside, alias = place.rpartition("node_modules/")
        if not inside:
            found.members.add(found.at(place))
            continue
        name = entry["name"] if isinstance(entry.get("name"), str) else alias
        # What the project itself bundles is marked in the same way, and stands in no other package.
        outer = packages.get("".join(re.split(r"(?<=node_modules/)((?:@[^/]+/)?[^/]+)", place)[:2]))
        bundled = entry.get("inBundle") is True and not (isinstance(outer, dict) and outer.get("inBundle"))
        row = found.npm(name, "", local="workspace") if entry.get("link") else found.npm(
            name, entry.get("version"), entry.get("resolved"), seal=entry.get("integrity"), bundled=bundled)
        found.ask(row, entry)
        if row and not row.local and "node_modules/" not in folder:
            found.picks[found.at(folder), alias] = row.version
    old = _Found(found.file) if found.held else found  # npm 6 goes by this part, and npm 7 and 8 write both.
    waiting = [("", data.get("dependencies"), False)]
    while waiting:
        parent, level, ours = waiting.pop()
        for alias, entry in _maps(level):
            mine = ours or not parent and entry.get("bundled") is True
            row = old.npm(alias, entry.get("version"), entry.get("resolved"), seal=entry.get("integrity"), bundled=entry.get("bundled") is True and not mine)
            if row and not row.local and not parent:
                old.picks[old.at(""), alias] = row.version
            waiting.append((alias, entry.get("dependencies"), mine))
    if old is not found:
        def sign(row: _rows.Held) -> tuple[object, ...]:
            return row.name, row.version, row.origin, row.place, row.sums

        known, placed = {sign(row) for row in found.held}, {row.name for row in found.held if row.local}
        found.held += [row for row in old.held if (row.name not in placed if row.local else sign(row) not in known)]


def _pnpm_version(text: str) -> tuple[str, str]:
    """The name, where it is an alias, and the version in `1.0.0(react@19.0.0)`, `/left-pad@1.1.3` or `/left-pad/1.1.3_react@19`."""
    text = text.partition("(")[0].lstrip("/")
    if match := re.fullmatch(r"((?:@[^/]+/)?[^/@]+)/([0-9][^/]*)", text):  # Formats before 6 put a slash before the version.
        return match[1], match[2].partition("_")[0]
    name, version = _split(text)
    named = version and _ranges.parse("npm", name.partition("_")[0]) is None  # `7zip-bin@5.2.0` has a name, `1.0.0_react@17.0.0` has none.
    return (name, version) if named else ("", text.partition("_")[0])


def _runtime(version: str, resolution: dict[str, Any]) -> bool:
    """Whether an entry is Node, Deno or Bun itself, and every address in it leads to those who make it."""
    builds = resolution.get("variants")
    if not version.startswith("runtime:") or not isinstance(builds, list) or not builds:
        return False
    places = [build.get("resolution") if isinstance(build, dict) else None for build in builds]
    return all(isinstance(place, dict) and RUNTIMES.fullmatch(str(place.get("url"))) for place in places)


def _pnpm_entries(data: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    """Every package as pnpm puts it together: it goes by `snapshots`, and `packages` only fills in what an entry there says."""
    packages = dict(_maps(data.get("packages")))
    yield from packages.items()
    for key, entry in _maps(data.get("snapshots")):
        known = packages.get(key.partition("(")[0])
        if known is None or entry.keys() & {"name", "version", "resolution", "tarball", "integrity"}:
            yield key, {**entry, **(known or {})}


def _pnpm(found: _Found, text: str) -> None:
    data = _yaml.load(text)
    for key, entry in _pnpm_entries(data):
        name, version = _pnpm_version(key)
        resolution = entry["resolution"] if isinstance(entry.get("resolution"), dict) else {}
        if _runtime(version, resolution):
            continue
        kind, address, local = resolution.get("type"), resolution.get("tarball") or entry.get("tarball"), ""
        said, called = (value if isinstance(value, str) else "" for value in (entry.get("version"), entry.get("name")))
        if kind == "git":
            address, local = " ".join(str(resolution.get(part, "")) for part in ("repo", "commit", "path")), "git"
        elif kind == "directory":
            address, local = f"file:{resolution.get('directory')}", "file"
        elif kind or "url" in resolution:  # A program that pnpm unpacks from anywhere, or what a hook of the project's fetches.
            address, local = json.dumps(resolution, sort_keys=True, default=str), "url"
        elif _ranges.parse("npm", version) and (said not in ("", version) or name and called not in ("", name)):  # pnpm takes these before those in the key.
            address, local = f"{called or name}@{said or version} {address}", FOREIGN
        row = found.npm(name or called, version, address, local, resolution.get("integrity") or entry.get("integrity"))
        found.ask(row, {"peerDependencies": entry.get("peerDependencies")})  # Of the others it keeps the version that it chose.
    found.peers = _table_of(data, "settings").get("autoInstallPeers") != "false"
    lists = _yaml_catalogs(data)
    projects = [*_maps(data.get("importers")), *_maps(data.get("projects"))]  # A file may hold a part in each format.
    for folder, project in projects or [(".", data)]:
        found.members.add(found.at(folder))
        for section in ("dependencies", "devDependencies", "optionalDependencies"):
            entries = project.get(section)
            for alias, chosen in entries.items() if isinstance(entries, dict) else ():
                if isinstance(chosen, str) and chosen.startswith("catalog:"):
                    chosen = lists.get((chosen[8:] or "default", alias))
                version = chosen.get("version") if isinstance(chosen, dict) else chosen
                if isinstance(version, str) and version.startswith("link:") and _rows.valid("npm", alias):
                    found.npm(alias, "", local="workspace")
                elif isinstance(version, str) and not re.match(r"(?:file|workspace):", version):
                    found.picks[found.at(folder), alias] = _pnpm_version(version.removeprefix("npm:"))[1]


def _yaml_catalogs(data: dict[str, Any]) -> dict[tuple[str, str], Any]:
    """The versions that pnpm's newest format keeps once for every folder that asks for `catalog:`."""
    settings = data.get("settings")
    return {(name, alias): chosen for name, entries in _maps(settings.get("catalogs") if isinstance(settings, dict) else None)
            for alias, chosen in entries.items()}


def _yarn_classic(found: _Found, text: str) -> None:
    for block in re.split(r"\n(?=[^\s#])", "\n" + text):
        head, _, body = block.strip("\n").partition("\n")
        if not head or head.startswith("#"):
            continue
        said = {key: value for key, value in re.findall(r'^  "?(version|resolved|integrity)"? +"?([^"\n]+?)"?\s*$', body, re.M)}
        if hexed := re.search(r"#([0-9a-f]{40})$", said.get("resolved", "")):  # The one checksum of old lockfiles, which npm writes in another way.
            said["integrity"] = f"{said.get('integrity', '')} sha1-{base64.b64encode(bytes.fromhex(hexed[1])).decode()}"
        specs = [quoted or plain for quoted, plain in re.findall(r'"([^"]*)"|([^",\s][^",]*)', re.sub(r":\s*(?:#.*)?$", "", head))]
        row = None
        for alias, wanted in map(_split, specs):
            name, _, local = _manifests.entry(alias, wanted, {})
            local = local if local in ("file", "archive") else ""
            row = found.npm(name, said.get("version"), said.get("resolved") or (wanted if local else None), local, said.get("integrity"))
            if row and not row.local:
                found.picks[alias, wanted.removeprefix("npm:") or "*"] = row.version
        found.ask(row, {"dependencies": dict(re.findall(r'^    "?([^"\s]+)"? +"?([^"\n]+?)"?\s*$', body, re.M))})


def _yarn(found: _Found, text: str) -> None:
    if not re.search(r"(?m)^__metadata:", text):
        _yarn_classic(found, text)
        return
    data = _yaml.load(text)
    about = data.get("__metadata")
    way = about.get("cacheKey") if isinstance(about, dict) else ""  # How yarn packs its archives; until version 4 it did not say so before each checksum.
    for key, entry in _maps(data):
        if key == "__metadata":
            continue
        name, reference = _split(str(entry.get("resolution", "")))
        address, seal = re.search(r"__archiveUrl=([^&]+)", reference), str(entry.get("checksum") or "")
        while reference.startswith("patch:"):  # `helper@patch:helper@npm%3A1.0.3#~/.yarn/patches/helper.patch`: what lies under the patch is what yarn fetches.
            name, reference = _split(unquote(reference[6:].partition("#")[0]))
            address, seal = re.search(r"__archiveUrl=([^&]+)", reference), ""  # The checksum is that of what the project's own patch makes of it.
        kind, _, place = reference.partition(":")
        if kind == "workspace":
            found.members.add(found.at(place))
        local = {"npm": ""}.get(kind, _word(reference) or "url") if reference else ""
        version = place.partition("::")[0] if kind == "npm" else entry.get("version") if reference else None
        row = found.npm(name or key, version, unquote(address[1]) if address else reference if local else None, local, seal if "/" in seal or not seal else f"{way}/{seal}")
        found.ask(row, entry)
        if row is None or row.local:
            continue
        for spec in key.split(", "):
            alias, wanted = _split(spec)
            found.picks[alias, wanted.removeprefix("npm:") or "*"] = row.version


def _bun(found: _Found, text: str) -> None:
    data = _yaml.load_json(text)
    folders = {entry.get("name"): found.at(folder) for folder, entry in _maps(data.get("workspaces"))}
    found.members |= set(folders.values())
    packages = data.get("packages")
    for key, entry in packages.items() if isinstance(packages, dict) else ():
        if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
            found.odd.append(key)
            continue
        name, version = _split(entry[0])
        address = entry[1] if len(entry) > 1 and isinstance(entry[1], str) and _ranges.parse("npm", version) else None  # Of a package from Git, the second part is a map.
        row = found.npm(name, version, address, seal=entry[-1] if isinstance(entry[-1], str) else "")
        if not row or row.local:
            continue
        found.ask(row, next((part for part in entry[1:] if isinstance(part, dict)), None))
        parent, _, alias = key.rpartition("/")
        if parent.startswith("@") and "/" not in parent and parent not in folders:
            parent, alias = "", key  # `@types/ms` is one name.
        elif "/@" in parent:
            parent, scope = parent.rsplit("/", 1)
            alias = f"{scope}/{alias}"
        if not parent or parent in folders:
            found.picks[folders.get(parent, found.at("")), alias] = row.version


def _artifacts(entry: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """The files that a Python package is downloaded as, with their addresses and checksums, as far as its lockfile keeps them."""
    for key in ("sdist", "wheels", "archive", "files"):
        for item in entry[key] if isinstance(entry.get(key), list) else [entry.get(key)]:
            if isinstance(item, dict):
                yield item


def _is(name: str, version: str, file: str) -> bool:
    """Whether a file is one of this Python package and version: `requests-2.31.0-py3-none-any.whl` or `requests-2.31.0.tar.gz`."""
    def same(text: str) -> bool:
        one, other = (_ranges.parse("pypi", _ranges.public(each)) for each in (text, version))
        return text == version or not version or one is not None and other is not None and one.key == other.key

    parts = PACKED.sub("", file).split("-")
    if not PACKED.search(file):  # Of an installer or an egg nobody here takes anything.
        return True
    if file.endswith(".whl"):
        return len(parts) > 1 and _rows.python_name(parts[0]) == name and same(parts[1])
    return any(_rows.python_name("-".join(parts[:at])) == name and same("-".join(parts[at:])) for at in range(1, len(parts)))


# What the entry of a Python package says about where it comes from, where that is no registry. PDM calls a repository `editable` too, so that comes last.
KINDS = {"virtual": "workspace", "git": "git", "vcs": "git", "url": "url", "directory": "file", "path": "file", "archive": "url", "editable": "workspace"}
TYPES = {"git": "git", "url": "url", "file": "archive", "directory": "file"}  # Poetry's words for the same.


def _table_of(data: dict[str, Any], *path: str) -> dict[str, Any]:
    for key in path:
        data = data[key] if isinstance(data.get(key), dict) else {}
    return data


def _python(found: _Found, text: str) -> None:
    """uv.lock, poetry.lock, pdm.lock and pylock.toml, which all list their packages in tables."""
    data = tomllib.loads(text)
    found.members.add(found.at(""))
    listed = data.get("package") or data.get("packages")
    listed_apart = _table_of(data, "metadata", "files")  # Where Poetry kept the checksums until version 1.3.
    groups = _table_of(data, "metadata").get("groups")
    found.lists = frozenset(name for name in groups if isinstance(name, str)) if isinstance(groups, list) else frozenset()
    for entry in listed if isinstance(listed, list) else ():
        named = entry.get("name") if isinstance(entry, dict) else None
        if not isinstance(named, str) or not _rows.valid("pypi", named):
            found.odd.append(str(named))
            continue
        source, version = entry["source"] if isinstance(entry.get("source"), dict) else {}, entry.get("version")
        address = source.get("registry") or entry.get("index") or (source.get("url") if source.get("type") == "legacy" else None)
        where = {**entry, **source}
        key = next((key for key in KINDS if key in (source if not address else {}) or key in entry), "")
        local = TYPES.get(str(source.get("type")), "") or KINDS.get(key, "")
        if source.get("type") in TYPES:
            key = "url"
        place = where.get(key)
        place = place.get("path") or place.get("url") if isinstance(place, dict) else place
        if local == "file" and _rows.ARCHIVE.search(str(place)) or key == "archive" and isinstance(where[key], dict) and where[key].get("path"):
            local = "archive"
        if local in ("workspace", "file") and isinstance(place, str):
            found.members.add(found.at(place))
        files = list(_artifacts(entry))
        links = [item["url"] for item in files if isinstance(item.get("url"), str)] if not local else []
        origin, word = _rows.supplier(address)
        by = [_rows.supplier(link) for link in links]
        hosts = tuple(sorted({host for host, _ in by if host}))
        stands = _rows.place(str(address)) if origin and origin not in _rows.PUBLIC["pypi"] else ""
        if not stands:  # PyPI has one place for its files; another one stands for whoever is behind it.
            origin = next((host for host in hosts if host not in _rows.PUBLIC["pypi"]), origin or next(iter(hosts), ""))
        if not isinstance(version, str) and not local:
            found.odd.append(named)
            continue
        if not local:  # An index may be a folder with archives too.
            foreign = any(not _is(_rows.python_name(named), str(version), unquote(urlsplit(link).path).rpartition("/")[2]) for link in links)
            local = "archive" if word in ("file", "archive") else word or (FOREIGN if foreign else "url" if any(odd == "url" for _, odd in by) else "")
        sums = [text for item in files or listed_apart.get(named, ()) if isinstance(item, dict) for text in _sums(item.get("hash") or item.get("hashes"))]
        parts = [str(part.get(kind, "")) for part in (source, entry) for kind in (key, "resolved_reference", "ref", "revision")]
        found.python(named, version, origin, local, address or "", version if address or local else "", *parts, seal=sums, place=stands, hosts=hosts)


def _pipenv(found: _Found, text: str) -> None:
    data = json.loads(text)
    found.members.add(found.at(""))
    meta = data.get("_meta")
    listed = meta.get("sources") if isinstance(meta, dict) else None
    addresses = {source.get("name"): str(source.get("url")) for source in (listed if isinstance(listed, list) else ()) if isinstance(source, dict)}
    first = next(iter(addresses.values()), "")  # It supplies whatever names no other one.
    for section, entries in _maps(data):  # `default`, `develop` and whatever other lists the Pipfile has.
        for name, entry in _maps(entries) if section != "_meta" else ():
            local, version = next((word for key, word in (("git", "git"), ("path", "file"), ("file", "url")) if key in entry), ""), str(entry.get("version", ""))
            if not _rows.valid("pypi", name) or not local and not version.startswith("=="):
                found.odd.append(name)
                continue
            if local == "file" and _rows.ARCHIVE.search(str(entry["path"])):
                local = "archive"
            address = addresses.get(entry["index"], "") if "index" in entry else first
            host = _rows.supplier(address)[0]
            found.python(name, version.removeprefix("=="), host, local, *(entry.get(key, "") for key in ("git", "ref", "path", "file")),
                         seal=entry.get("hashes"), place=_rows.place(address) if host and host not in _rows.PUBLIC["pypi"] else "")


READERS: dict[str, Callable[[_Found, str], None]] = {
    "pnpm-lock.yaml": _pnpm, "yarn.lock": _yarn, "bun.lock": _bun, "package-lock.json": _package_lock, "npm-shrinkwrap.json": _package_lock,
    "uv.lock": _python, "poetry.lock": _python, "pdm.lock": _python, "pylock.toml": _python, "Pipfile.lock": _pipenv}


def read_lock(file: str, data: bytes) -> _rows.Lock:
    """One lockfile, from the disk or from a commit; ValueError with the reason when it cannot be read."""
    name, found = usual(file), _Found(file, peers=usual(file) != "yarn.lock")
    if name not in READERS:
        raise ValueError("is binary: `bun install --save-text-lockfile` writes one that can be read")
    if data.startswith(b"<<<<<<< ") or b"\n<<<<<<< " in data:
        raise ValueError("holds the markers of a merge that is not finished")
    try:
        READERS[name](found, decoded(data))
    except (AttributeError, TypeError, RecursionError, UnicodeDecodeError) as exc:
        raise ValueError(f"is no lockfile that can be read ({type(exc).__name__})") from None
    except (json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ValueError(f"cannot be read: {exc}") from None
    berry = name == "yarn.lock" and re.search(rb"(?m)^__metadata:", data) is not None
    if name == "yarn.lock" and not (berry or found.held or found.picks) and re.search(rb"(?m)^\s*[^#\s]", data):  # An empty one only marks a project of its own.
        raise ValueError("is no lockfile that can be read")
    old = name == "yarn.lock" and not berry and (bool(found.held) or b"yarn lockfile v1" in data) or name == "poetry.lock" and re.match(rb"[^\n]*by Poetry 1\.", data) is not None
    tool, ecosystem = LOCKFILES[name]
    return _rows.Lock(file, "rush" if RUSH.fullmatch(posixpath.dirname(file)) else tool, ecosystem, list(dict.fromkeys(found.held)), found.picks, old, frozenset(found.members),
                      odd=tuple(dict.fromkeys(found.odd)), peers=found.peers, lists=found.lists, asks=tuple(dict.fromkeys(found.asks)))
