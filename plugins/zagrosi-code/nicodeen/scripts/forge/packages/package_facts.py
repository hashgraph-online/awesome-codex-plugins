"""What npm, PyPI and OSV say about a package, cut down to dated facts. A fact that nobody gave stays unknown; it never turns into good news.

The registries hand on what publishers wrote, so every text in here is material: shortened, on one line, and never an instruction.
"""

from __future__ import annotations

import base64
import binascii
import datetime
import hashlib
import json
import os
import re
import sys
import time
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import quote, urlsplit

from ..core import storage as _storage
from . import package_names as _names
from . import package_rows as _rows
from . import registry_client as _client
from . import version_ranges as _ranges

KEPT = datetime.timedelta(hours=6)
SCRIPTS = ("preinstall", "install", "postinstall")  # What npm, pnpm, yarn and bun run when they install a package from a registry.
CODE_HOSTS = {"github.com", "gitlab.com", "bitbucket.org", "codeberg.org", "git.sr.ht", "gitea.com"}
SIMPLE = "application/vnd.pypi.simple.v1+json"
NPM_PROOFS = "/-/npm/v1/attestations/"  # The name and the version follow.
HIDDEN = "OSV hears only names that npm shows to everybody, and npm did not say so of this one"
NODE_TYPES = "@types/node"  # Its versions are named after the Node whose functions they describe.
LONGEST_LICENCE = 400  # Characters. PyTorch names eight licences, and one that was cut could not be weighed.


class Release(NamedTuple):
    """One version. `engine` is the range of Node or Python versions that it needs, `proof` the path of its build record."""

    at: str = ""
    deprecated: str = ""
    yanked: str = ""
    last: str = ""  # When its newest file came, where that was later: PyPI lets a publisher add files to an old version.
    scripts: tuple[str, ...] = ()
    engine: str = ""
    peers: tuple[tuple[str, str], ...] = ()  # Whole, however long: a range that was cut would hold nobody back.
    licence: str = ""
    proof: str = ""
    built: bool = True  # False for a PyPI version that exists as source only, whose setup code runs on installing.
    soft: tuple[str, ...] = ()  # The optional ones among the peers: they bind nobody who does not have them.
    bins: tuple[str, ...] = ()  # The commands that it brings.


@dataclass
class Facts:
    """`why` says why nothing is known, `missing` that the registry has no such name, `gone` that it took the package away."""

    ecosystem: str
    name: str
    asked: str = ""
    why: str = ""
    missing: bool = False
    gone: str = ""
    status: str = ""  # PyPI's archived or deprecated, with its publisher's reason.
    latest: str = ""
    tags: dict[str, str] = field(default_factory=dict)  # npm's names for versions, such as `next`.
    summary: str = ""
    repository: str = ""  # As its publisher states it: host/owner/name.
    changes: str = ""  # The page with its release notes, where PyPI's page links one.
    releases: dict[str, Release] = field(default_factory=dict)
    removed: list[str] = field(default_factory=list)  # Versions that existed and were taken away.
    unknown: list[str] = field(default_factory=list)

    @property
    def known(self) -> bool:
        return not self.why

    def early(self, number: str, has: str = "") -> bool:
        """Whether a version is a pre-release that nobody gets unasked. Where the latest version is one itself, as with parts of OpenTelemetry, everybody does."""
        return _ranges.early(self.ecosystem, number, has) and not _ranges.early(self.ecosystem, self.latest)


# Saved answers of another shape are asked for again. A new field changes this by itself; raise the number where a field gets another meaning.
FORMAT = " ".join(["1", *Release._fields, *Facts.__dataclass_fields__])


def said(text: object, limit: int = 160) -> str:
    """A publisher's words on one line, without control characters, cut to a length."""
    plain = " ".join("".join(letter if letter.isprintable() else " " for letter in text).split()) if isinstance(text, str) else ""
    return plain if len(plain) <= limit else plain[: limit - 1].rstrip() + "…"


def quoted(text: object, limit: int = 80) -> str:
    """The same in quotation marks, so that nobody takes it for this tool's own words."""
    return f'"{said(text, limit)}"'


# How a summary begins that gives its package up. PyPI's sklearn and dotenv say it nowhere else.
GIVEN_UP = re.compile(r"\W*(?:this (?:package|library|project|module) (?:is|has been) (?:now )?)?deprecated\b", re.IGNORECASE)
PIECE = r"[\w.~-]{1,100}"  # Of the path to a repository.


def repository(address: object) -> str:
    """`git+ssh://git@github.com/a/b.git`, `github:a/b` or `a/b` as `github.com/a/b`; nothing for an address that names no repository."""
    text = address.get("url") if isinstance(address, dict) else address
    if not isinstance(text, str):
        return ""
    text = text.strip()
    if match := re.fullmatch(rf"(?:(github|gitlab|bitbucket):)?({PIECE}/{PIECE}?)(?:\.git)?(?:#.*)?", text):
        host = {"gitlab": "gitlab.com", "bitbucket": "bitbucket.org"}.get(match[1] or "", "github.com")
        return f"{host}/{match[2]}"
    if match := re.fullmatch(r"(?:[\w.-]+@)?([\w.-]+\.\w+):([^/].*)", text):  # git@github.com:a/b.git
        text = f"ssh://{match[1]}/{match[2]}"
    try:
        parts = urlsplit(text)
        host = (parts.hostname or "").removeprefix("www.")
    except ValueError:
        return ""
    path = [part for part in parts.path.split("/") if part]
    if host != "gitlab.com" or "-" in path[2:]:  # There groups can stand inside groups.
        path = path[:2]
    if not re.fullmatch(r"[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63}){1,4}", host) or not 2 <= len(path) <= 6 or not all(re.fullmatch(PIECE, part) for part in path):
        return ""  # Its publisher could write a whole letter in there.
    return f"{host}/{'/'.join(path)}".removesuffix(".git")


def _licence(value: object) -> str:
    """npm's `license`, which is a text, a map or, in old packages, a list of maps."""
    if isinstance(value, list):
        return " OR ".join(filter(None, map(_licence, value)))
    return said(value.get("type") if isinstance(value, dict) else value, LONGEST_LICENCE)


def _texts(value: object) -> dict[str, str]:
    return {key: item for key, item in value.items() if isinstance(item, str)} if isinstance(value, dict) else {}


def _time(value: object) -> str:
    """`2026-05-14T19:25:27.735762Z` without its fraction; nothing for another shape."""
    return value[:19] + "Z" if isinstance(value, str) and re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", value) else ""


def _npm_release(entry: dict[str, Any], at: str) -> Release:
    scripts, dist = _texts(entry.get("scripts")), entry.get("dist")
    soft = entry.get("peerDependenciesMeta")
    optional = {peer for peer, meta in (soft.items() if isinstance(soft, dict) else ()) if isinstance(meta, dict) and meta.get("optional") is True}
    peers = {peer: said(wanted, _ranges.LONGEST) for peer, wanted in _texts(entry.get("peerDependencies")).items() if _rows.valid("npm", peer)}
    commands = entry.get("bin")
    bins = list(commands) if isinstance(commands, dict) else [str(entry.get("name", "")).rpartition("/")[2]] if isinstance(commands, str) else []
    deprecated = entry.get("deprecated")
    proof = isinstance(dist, dict) and isinstance(dist.get("attestations"), dict)
    described = f">={str(entry.get('version')).partition('.')[0]}" if entry.get("name") == NODE_TYPES else ""
    return Release(
        at, said(deprecated) or ("no reason given" if deprecated else ""), "", "", tuple(script for script in SCRIPTS if script in scripts),
        said(_texts(entry.get("engines")).get("node"), 80) or described, tuple(sorted(peers.items())),
        _licence(entry.get("license") or entry.get("licenses")), NPM_PROOFS if proof else "", soft=tuple(sorted(optional & set(peers))),
        bins=tuple(sorted(name for name in bins if re.fullmatch(r"[\w.-]{1,80}", name))[:20]))


def read_npm(name: str, data: dict[str, Any]) -> Facts:
    """The facts in npm's full answer for a name."""
    times, versions = _texts(data.get("time")), data.get("versions")
    tags = {tag: version for tag, version in _texts(data.get("dist-tags")).items() if _ranges.parse("npm", version)}
    facts = Facts("npm", name, latest=tags.get("latest", ""), tags=tags, summary=said(data.get("description")))
    entries = {version: entry for version, entry in versions.items() if isinstance(entry, dict)} if isinstance(versions, dict) else {}
    if not entries:
        facts.gone = "its publisher took it off npm"
        return facts
    newest = entries.get(facts.latest) or next(reversed(entries.values()))
    facts.repository = repository(newest.get("repository") or data.get("repository"))
    if facts.latest.endswith("-security") and facts.repository == "github.com/npm/security-holder":
        facts.gone = "npm took it away and holds the name with an empty package, often because of malware"
    facts.releases = {version: _npm_release(entry, _time(times.get(version))) for version, entry in entries.items()}
    facts.removed = [version for version in times if version not in entries and _ranges.parse("npm", version)]
    return facts


def _python_licence(info: dict[str, Any]) -> str:
    if text := info.get("license_expression"):
        return said(text, LONGEST_LICENCE)
    classifiers = info.get("classifiers")
    named = [text.rpartition(" :: ")[2] for text in (classifiers if isinstance(classifiers, list) else []) if isinstance(text, str) and text.startswith("License ::")]
    named = [text for text in named if text != "OSI Approved"]
    text = info.get("license")
    return said(" OR ".join(named), LONGEST_LICENCE) if named else said(text.strip().split("\n")[0], LONGEST_LICENCE) if isinstance(text, str) else ""  # Some paste the whole licence.


def _python_repository(info: dict[str, Any]) -> str:
    """The first link to a code host, those called source or repository before the others."""
    links = _texts(info.get("project_urls")) | {"Home": info.get("home_page") or ""}
    ranked = sorted(links.items(), key=lambda link: not re.search(r"source|repo|code|git", link[0], re.IGNORECASE))
    found = (repository(address) for _, address in ranked if "//" in address)
    return next((address for address in found if address.partition("/")[0] in CODE_HOSTS and "/sponsors/" not in address), "")


def _python_changes(info: dict[str, Any]) -> str:
    """The link that a publisher named after its release notes."""
    links = {title: address for title, address in _texts(info.get("project_urls")).items() if re.fullmatch(r"https://[\w./~%#?=&+-]{1,200}", address)}
    return next((address for title, address in links.items() if re.search(r"change|release|history|news|what'?s new", title, re.IGNORECASE)), "")


def read_pypi(name: str, data: dict[str, Any], simple: _client.Answer) -> Facts:
    """The facts in PyPI's two answers: the project's page, and its index, which alone says what PyPI thinks of the project."""
    found = data.get("info")
    info = found if isinstance(found, dict) else {}
    facts = Facts("pypi", name, latest=info["version"] if isinstance(info.get("version"), str) else "", summary=said(info.get("summary")), repository=_python_repository(info),
                  changes=_python_changes(info))
    listed, proofs = data.get("releases"), {}
    if simple.data is None:
        facts.unknown.append(f"whether PyPI archived or quarantined it ({simple.why or 'its index page is missing'})")
    else:
        state = simple.data.get("project-status")
        word, reason = (state.get("status"), said(state.get("reason"))) if isinstance(state, dict) else ("", "")
        if word == "quarantined":
            facts.gone = "PyPI put it in quarantine, which it does with suspected malware" + (f": {reason}" if reason else "")
        elif word not in ("active", None, ""):
            facts.status = said(word) + (f": {reason}" if reason else "")
        for file in simple.data.get("files") or []:
            if isinstance(file, dict) and isinstance(file.get("provenance"), str) and file["provenance"].startswith(_client.ADDRESSES["pypi"] + "/integrity/"):
                proofs[file.get("filename")] = file["provenance"].removeprefix(_client.ADDRESSES["pypi"])
    licence = _python_licence(info)
    for version, files in listed.items() if isinstance(listed, dict) else ():
        files = [file for file in files if isinstance(file, dict)] if isinstance(files, list) else []
        if not files:
            facts.removed.append(version)
            continue
        yanked = [file for file in files if file.get("yanked") is True]
        came = sorted(filter(None, (_time(file.get("upload_time_iso_8601")) for file in files))) or [""]
        facts.releases[version] = Release(
            came[0], "", (said(yanked[0].get("yanked_reason")) or "no reason given") if len(yanked) == len(files) else "", came[-1] if came[-1] != came[0] else "", (),
            next((said(file["requires_python"], 80) for file in files if file.get("requires_python")), ""), (), licence if version == facts.latest else "",
            next((proofs[file.get("filename")] for file in files if file.get("filename") in proofs), ""), any(file.get("packagetype") == "bdist_wheel" for file in files))
    if not facts.releases and not facts.gone:
        facts.gone = "its publisher took every version off PyPI"
    return facts


def notes(facts: Facts) -> list[str]:
    """Where the changes between versions are written up: the page that the publisher names, and the releases of its repository."""
    host = facts.repository.partition("/")[0]
    releases = f"https://{facts.repository}/{'-/' if host == 'gitlab.com' else ''}releases" if host in ("github.com", "gitlab.com") else ""
    return [link for link in dict.fromkeys((facts.changes, releases)) if link]


# Saved answers. They stand in the user's own cache folder, not in the project, whose files could otherwise bring good news about bad packages.

def cache_folder(env: Mapping[str, str] | None = None, home: Path | None = None) -> Path:
    env, home = os.environ if env is None else env, home or Path.home()
    if sys.platform == "darwin":
        return home / "Library/Caches/nicodeen/packages"
    if os.name == "nt":
        return Path(env.get("LOCALAPPDATA") or home / "AppData/Local") / "nicodeen/packages"
    return Path(env.get("XDG_CACHE_HOME") or home / ".cache") / "nicodeen/packages"


class Library:
    """Facts by name: from the saved answers where they are recent enough, else from the registries, which are asked once in a run."""

    def __init__(self, client: _client.Client, folder: Path | None = None, *, fresh: bool = False) -> None:
        self.client, self.folder, self.fresh = client, folder, fresh
        self.told: dict[str, dict[str, Any]] = {}  # What this run has heard itself.
        self.shown: dict[str, str] = {}  # Of each name in a scope that npm was asked about, why OSV may not hear it; nothing where it may.

    def _place(self, key: str) -> Path | None:
        return self.folder / f"{hashlib.sha256(key.encode()).hexdigest()[:32]}.json" if self.folder else None

    def saved(self, key: str) -> dict[str, Any] | None:
        if told := self.told.get(key):
            return {**told, "facts": dict(told["facts"])}
        place = self._place(key)
        if place is None or self.fresh:
            return None
        try:
            saved = json.loads(_storage.read_no_follow(str(place), 32 * 1024 * 1024))
            age = self.client.now - datetime.datetime.fromisoformat(saved["asked"])
            good = saved["format"] == FORMAT and saved["key"] == key and datetime.timedelta() <= age < KEPT
            return saved if good and isinstance(saved["facts"], dict) else None
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            return None  # Missing, old or damaged: the registry is asked again.

    def save(self, key: str, facts: dict[str, Any]) -> str:
        asked, place = self.client.now.replace(microsecond=0).isoformat(), self._place(key)
        # Read back from its text, so that a run sees the same shapes whether it asked itself or found the answer saved.
        text = json.dumps({"format": FORMAT, "key": key, "asked": asked, "facts": facts}, separators=(",", ":"))
        self.told[key] = json.loads(text)
        if place is not None:
            try:
                _storage.write_bytes(place, text.encode())
            except (OSError, ValueError):  # A sandbox may forbid it. Then the next run asks again, which is all that is lost.
                self.folder = None
        return asked

    def tidy(self) -> None:
        """Take away the saved answers that are a day old."""
        try:
            old = [path for path in self.folder.glob("*.json") if time.time() - path.lstat().st_mtime > 86_400] if self.folder else []
            for path in old:
                if re.fullmatch(r"[0-9a-f]{32}\.json", path.name):
                    path.unlink()
        except OSError:
            pass  # Another run may have been quicker.

    def shut(self, ecosystem: str, name: str) -> str:
        """Why OSV may not hear a name too; nothing where it may. npm holds private packages beside the public ones, so it has to show such a name first, unless all know it."""
        if ecosystem != "npm" or not name.startswith("@"):
            return ""
        if name not in self.shown:
            seen = _names.listed(ecosystem, name) or any(self.saved(key) for key in (f"npm {name}", f"shown {name}"))
            answer = _client.Answer({}) if seen else self.client.shows(name)
            self.shown[name] = "" if answer.data is not None else answer.why or HIDDEN
            if not seen and not self.shown[name]:
                self.save(f"shown {name}", {})
        return self.shown[name]

    def facts(self, ecosystem: str, name: str, version: str = "", wanted: str = "", grammar: str = "") -> Facts:
        """What the registry says about a name. A saved answer that lacks the version in question, or any for the range or the tag in `wanted`, is asked for again."""
        key, version = f"{ecosystem} {name}", _ranges.public(version)
        if saved := self.saved(key):
            facts = _unpacked(saved["facts"])
            facts.asked = saved["asked"]
            has = not version or _ranges.spelled(ecosystem, version, facts.releases) in facts.releases or version in facts.removed
            fits = wanted in ("", *facts.tags) or any(_ranges.allows(grammar or ecosystem, wanted, number) for number in facts.releases)
            if has and fits or key in self.told:
                return facts
        about = [(ecosystem, name)]
        if ecosystem == "npm":
            answer = self.client.ask("npm", "/" + quote(name, safe="@"), about)
        else:
            answer = self.client.ask("pypi", f"/pypi/{name}/json", about)
        self.shown[name] = "" if answer.data is not None else answer.why or HIDDEN
        if answer.data is None:
            return Facts(ecosystem, name, asked=self.client.now.replace(microsecond=0).isoformat() if answer.missing else "", why=answer.why, missing=answer.missing)
        rest = [] if ecosystem == "npm" else [self.client.ask("pypi", f"/simple/{name}/", about, accept=SIMPLE)]
        facts, why = self.client.read(ecosystem, read_npm if ecosystem == "npm" else read_pypi, name, answer.data, *rest)
        if facts is None:
            return Facts(ecosystem, name, why=why)
        facts.asked = ""
        if not facts.unknown:
            facts.asked = self.save(key, _packed(facts))
        facts.asked = facts.asked or self.client.now.replace(microsecond=0).isoformat()
        return facts

    def page(self, name: str, version: str) -> tuple[str, list[str], str]:
        """The licence of one version on PyPI, what it requires, and why neither is known. The answer for a name tells its newest version's alone."""
        version = _ranges.public(version)
        key = f"pypi {name} {version}"
        if not (saved := self.saved(key)):
            answer = self.client.ask("pypi", f"/pypi/{name}/{quote(version)}/json", [("pypi", name)])
            info = answer.data.get("info") if answer.data else None
            if not isinstance(info, dict):
                return "", [], answer.why or f"PyPI has no page for {version}"
            needs = info.get("requires_dist")
            saved = {"facts": {"licence": _python_licence(info), "needs": [line for line in needs if isinstance(line, str)] if isinstance(needs, list) else []}}
            self.save(key, saved["facts"])
        return str(saved["facts"]["licence"]), list(saved["facts"]["needs"]), ""

    def built_in(self, facts: Facts, version: str) -> str:
        """The repository that the registry holds a build record for, checked by it when the version was published; nothing without one."""
        path = facts.releases[version].proof if version in facts.releases else ""
        if not path:
            return ""
        path += f"{quote(facts.name, safe='@')}@{quote(version)}" if path == NPM_PROOFS else ""
        key = f"proof {facts.ecosystem} {facts.name} {version}"
        if saved := self.saved(key):
            return str(saved["facts"].get("repository", ""))
        answer = self.client.ask(facts.ecosystem, path, [(facts.ecosystem, facts.name)])
        if answer.data is None:
            return ""
        found, _ = self.client.read(facts.ecosystem, _npm_origin if facts.ecosystem == "npm" else _pypi_origin, answer.data)
        if found is not None:
            self.save(key, {"repository": found})
        return found or ""


def _packed(facts: Facts) -> dict[str, Any]:
    """The facts as JSON. Thousands of versions share a few dozen sets of scripts, engines and peers, so each set is written once."""
    sets: dict[str, int] = {}
    rows = []
    for number, (at, deprecated, yanked, last, *shared) in facts.releases.items():
        rows.append([number, at, deprecated, yanked, last, sets.setdefault(json.dumps(shared), len(sets))])
    return {**asdict(facts), "releases": rows, "sets": [json.loads(text) for text in sets]}


def _unpacked(facts: dict[str, Any]) -> Facts:
    releases = {}
    for number, at, deprecated, yanked, last, same in facts.pop("releases"):
        scripts, engine, peers, licence, proof, built, soft, bins = facts["sets"][same]
        releases[number] = Release(at, deprecated, yanked, last, tuple(scripts), engine, tuple((peer, wanted) for peer, wanted in peers), licence, proof, built, tuple(soft), tuple(bins))
    del facts["sets"]
    return Facts(**facts, releases=releases)


def _npm_origin(data: dict[str, Any]) -> str:
    for record in data.get("attestations") or []:
        if isinstance(record, dict) and str(record.get("predicateType")).startswith("https://slsa.dev/provenance/"):
            try:
                statement = json.loads(base64.b64decode(record["bundle"]["dsseEnvelope"]["payload"]))
                return repository(statement["predicate"]["buildDefinition"]["externalParameters"]["workflow"]["repository"])
            except (KeyError, TypeError, ValueError, RecursionError, binascii.Error):
                continue
    return ""


def _pypi_origin(data: dict[str, Any]) -> str:
    for bundle in data.get("attestation_bundles") or []:
        publisher = bundle.get("publisher") if isinstance(bundle, dict) else None
        if isinstance(publisher, dict) and isinstance(publisher.get("repository"), str):
            host = {"GitHub": "github.com", "GitLab": "gitlab.com"}.get(str(publisher.get("kind")))
            if host:
                return repository(f"https://{host}/{publisher['repository']}")
    return ""
