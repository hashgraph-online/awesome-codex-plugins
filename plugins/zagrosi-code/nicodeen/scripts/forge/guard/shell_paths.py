"""The first layer of the shell reader: the call's tool, folders and environment, and paths on POSIX and Windows."""

from __future__ import annotations

import ntpath
import os
import posixpath
import re
import sys
from collections.abc import Iterable
from typing import Any

from .shell_words import GuardError

LONGEST_PATH = 32_767 if os.name == "nt" else 8192  # Characters: no system opens a folder and a word that are longer together.
TEMP_VARIABLES = ("TMPDIR", "TEMP", "TMP")
# Where temporary files go without them; on a Mac, `mktemp` takes a folder of its own.
TEMPS = ("/tmp", "/private/tmp", *filter(None, [os.confstr(65537) if sys.platform == "darwin" else None]))


def _windows_path(text: str) -> str | None:
    """A Windows path in one spelling: device prefixes, MSYS `/c/…`, forward slashes, stream suffixes, and the
    trailing dots and spaces Windows ignores, all removed, and a drive's administrative share on this machine, as
    in `\\\\localhost\\c$`, read as the drive. A device path naming no drive, such as a volume GUID, is None."""
    if match := re.match(r"[\\/]{2}[?.][\\/](UNC[\\/])?", text, re.IGNORECASE):
        text = ("\\\\" if match[1] else "") + text[match.end():]
        if not match[1] and not re.match(r"[A-Za-z]:", text):
            return None
    elif match := re.match(r"/(?:cygdrive/)?([A-Za-z])(?=/|$)", text):
        text = f"{match[1].upper()}:{text[match.end():] or '/'}"
    if (share := re.match(r"[\\/]{2}([^\\/]+)[\\/]([A-Za-z])\$(?=[\\/]|$)", text)) and _this_machine(share[1]):
        rest = text[share.end():] or "\\"
        text = f"{share[2].upper()}:{rest}"
    drive, rest = ntpath.splitdrive(text.replace("/", "\\"))
    parts = [part if part in (".", "..") else part.split(":")[0].rstrip(". ") for part in rest.split("\\")]
    return drive + "\\".join(parts)


def _this_machine(host: str) -> bool:
    """Whether a UNC host names this machine: localhost, a 127.x.x.x address, ::1 as Windows writes it in a UNC
    path, or the computer's name, alone or with its domain."""
    host, name = host.lower(), os.environ.get("COMPUTERNAME", "").lower()
    return bool(re.fullmatch(r"localhost|127(?:\.\d{1,3}){3}|0--1\.ipv6-literal\.net", host)) or bool(
        name and (host == name or host.startswith(name + ".")))


class ShellPaths:
    """One host event's tool, folders and environment as they are now, and its paths in the host's flavor."""

    def __init__(self, event: dict[str, Any], target_dir: str | os.PathLike[str], host: str | None = None):
        self.host = host
        # Paths stay strings: pathlib picks its flavor from `os.name` per call, and tests patch it to simulate Windows.
        self.nt = os.name == "nt"
        self.path = ntpath if self.nt else posixpath
        self.env = {key.upper(): value for key, value in os.environ.items()} if self.nt else dict(os.environ)
        tool, data = event.get("tool_name"), event.get("tool_input")
        if not isinstance(tool, str) or not isinstance(data, dict):
            raise GuardError("the event holds no tool_name and tool_input object")
        self.event, self.tool, self.data = event, tool, data
        self._followed: dict[str, str] = {}
        target = self.resolve(os.fspath(target_dir), None, follow=True)
        if target is None:
            raise GuardError(f"the project root {os.fspath(target_dir)!r} is not an absolute path")
        self.target = target
        cwd = event.get("cwd")
        self.cwd = (self.resolve(cwd, None, follow=True) if isinstance(cwd, str) and cwd else None) or target
        home = ((self.env.get("USERPROFILE") or self.env.get("HOMEDRIVE", "") + self.env.get("HOMEPATH", ""))
                if self.nt else self.env.get("HOME") or os.path.expanduser("~"))
        self.home = self.resolve(home, None, follow=True) if home else None
        # A shell may name the folder it starts in as the host does, as an inherited PWD does, or by its path.
        self.pwd = self._names(self.cwd, [cwd, self.env.get("PWD")])
        self._temps: list[str] | None = None

    @property
    def shell_call(self) -> bool:
        return self.tool in ("Bash", "PowerShell")

    def expand_home(self, text: str) -> str:
        return self.home + text[1:] if self.home and re.match(r"~(?:$|[\\/])", text) else text

    def absolute(self, text: str, cwd: str | None) -> str | None:
        """An absolute path in the host's flavor, or None when it depends on an unknown folder. On Windows a
        PowerShell drive or provider other than the file system's is unknown too."""
        if self.nt:
            text = re.sub(r"(?i)^(?:Microsoft\.PowerShell\.Core\\)?FileSystem::", "", text)
            if re.match(r"[A-Za-z][\w.-]*::|[A-Za-z][\w-]+:", text):
                return None
            text = _windows_path(text) or ""
        if not text or "\0" in text:
            return None
        if not self.path.isabs(text) or (self.nt and not ntpath.splitdrive(text)[0]):
            if cwd is None:
                return None
            text = self.path.join(cwd, text)
        return text

    def resolve(self, text: str, cwd: str | None, *, follow: bool = False) -> str | None:
        """Absolute, with `..` folded and links resolved; a final link resolves only when `follow` is set or a
        trailing separator or `/.` makes the system follow it."""
        absolute = self.absolute(text, cwd)
        if absolute is None or self.remote(absolute):
            return absolute and self.path.normpath(absolute)
        stripped = absolute.rstrip("/\\") or absolute
        head, tail = self.path.split(stripped)
        if follow or stripped != absolute or tail in ("", ".", ".."):
            return self._follow(absolute)
        return self.path.join(self._follow(head), tail)

    def _follow(self, path: str) -> str:
        """An absolute path with its links resolved, looked up once for a call."""
        if path not in self._followed:
            self._followed[path] = self._real(path)
        return self._followed[path]

    def _real(self, path: str) -> str:
        """As the system resolves it. None opens what lies past LONGEST_PATH characters, so nothing is looked up there, as for
        each slash in a picture's base64, unless a `..` may lead back."""
        if (len(path) > LONGEST_PATH and not re.search(r"[\\/]\.\.(?:[\\/]|$)", path)
                and len(folded := self.path.normpath(path)) > LONGEST_PATH):
            cut = folded.rfind(self.path.sep, 0, LONGEST_PATH) + 1
            return self.path.join(self._follow(folded[:cut]), folded[cut:])
        return self.path.realpath(path)

    def remote(self, path: str) -> bool:
        """A Windows UNC path, compared as written: resolving or globbing it would wait on the network."""
        return self.nt and path.startswith("\\\\")

    def key(self, path: str) -> str:
        return self.path.normcase(path)

    def inside(self, child: str, parent: str, *, strict: bool = False) -> bool:
        child, parent = self.key(child), self.key(parent)
        if child == parent:
            return not strict
        return child.startswith(parent if parent.endswith(self.path.sep) else parent + self.path.sep)

    def is_root(self, path: str) -> bool:
        return self.path.splitdrive(path)[1] in ("", "/", "\\")

    def temps(self) -> list[str]:
        """Temp folders, read at call time; one that is a root, `H` or a parent of `H` is ignored."""
        if self._temps is None:
            names = [self.env.get(name) for name in TEMP_VARIABLES]
            self._temps = [path for name in [*names, *(() if self.nt else TEMPS)]
                           if name and (path := self.resolve(name, None, follow=True))
                           and not self.is_root(path) and not (self.home and self.inside(self.home, path))]
        return self._temps

    def in_temp(self, path: str, *, strict: bool = True) -> bool:
        return any(self.inside(path, temp, strict=strict) for temp in self.temps())

    @staticmethod
    def _enterable(path: str) -> bool:
        """Whether the system enters the folder `path` names, resolving it as it goes."""
        return os.path.isdir(path) and os.access(path, os.X_OK)

    def _chased(self, path: str) -> str:
        """A Windows path as a POSIX system resolves it: each `..` climbs from where the links before it lead."""
        parts = re.split(r"[\\/]+", path)
        current = parts[0] + self.path.sep
        for part in parts[1:]:
            if part == "..":
                current = self.path.dirname(self.path.realpath(current))
            elif part not in ("", "."):
                current = self.path.join(current, part)
        return self.path.realpath(current)

    def _climbs(self, path: str) -> bool:
        """Whether each `..` in an absolute path follows a folder, as bash and zsh check before they fold it."""
        parts = re.split(r"[\\/]+" if self.nt else "/+", path)
        current = parts[0] + self.path.sep
        for part in parts[1:]:
            if part == "..":
                if not os.path.isdir(current):
                    return False
                current = self.path.dirname(current)
            elif part not in ("", "."):
                current = self.path.join(current, part)
        return True

    def _names(self, folder: str | None, texts: Iterable[Any]) -> tuple[str, ...]:
        """The names a shell in `folder` may give it: its path, and each absolute path among `texts`, such as the
        PWD it inherits, that names the same folder."""
        if folder is None:
            return ()
        names = {folder}
        for text in texts:
            if isinstance(text, str) and (path := self.absolute(text, None)) and not self.remote(path):
                name = self.path.normpath(path)
                if self.key(self._follow(name)) == self.key(folder):
                    names.add(self._canonical(name))
        return tuple(sorted(names))

    def _canonical(self, name: str) -> str:
        """The physical path of the folder `name` names when `..` climbs through the same folders from both, as it
        does unless a link or junction lies on the way; otherwise `name`."""
        if self.remote(name):
            return name
        logical, real = name, (physical := self._follow(name))
        while physical != name:
            (parent, last), (real_parent, real_last) = self.path.split(logical), self.path.split(real)
            # Where both end with the same name, they lead to one folder if those above do.
            if not (last and self.key(last) == self.key(real_last)) and self.key(self._follow(logical)) != self.key(real):
                break
            if parent == logical or real_parent == real:  # A root.
                return physical if parent == logical and real_parent == real else name
            logical, real = parent, real_parent
        return name
