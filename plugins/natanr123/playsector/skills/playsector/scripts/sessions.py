#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Named, persistent and isolated browser sessions for Playwright and coding agents.

A session is one Chrome profile (a user data directory) that keeps its sign-ins
between runs. This tool starts Chrome on that profile the ordinary way, with a
DevTools endpoint on 127.0.0.1, and Playwright attaches to it over CDP:
`playwright-cli attach --cdp=<endpoint>`, the Playwright MCP's `--cdp-endpoint`,
or `connect_over_cdp()` / `connectOverCDP()` in a script.

Every command prints JSON on stdout. Errors go to stderr with a nonzero exit.
Standard library only. Python 3.9 or newer.
"""

from __future__ import annotations

import argparse
import base64
import contextlib
import datetime
import difflib
import fnmatch
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

VERSION = "0.8.0"
SCHEMA = 1
LOOPBACK = "127.0.0.1"
LOOPBACK_NAMES = ("localhost", LOOPBACK, "::1")
IS_WINDOWS = os.name == "nt"

NAME_PATTERN = re.compile(r"[a-z0-9](?:[a-z0-9._-]{0,62}[a-z0-9])?")
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {f"{p}{i}" for p in ("com", "lpt") for i in range(1, 10)}
BROWSER_PATH_PATTERN = re.compile(r"/devtools/browser/[0-9A-Fa-f-]{8,64}")
DEVTOOLS_LINE = re.compile(rb"DevTools listening on ws://127\.0\.0\.1:(\d{1,5})(/devtools/browser/[0-9A-Fa-f-]{8,64})")
#: What Chrome logs when the port it was given is taken. It then runs on without
#: DevTools, or with DevTools on the IPv6 loopback, which drivers do not try.
PORT_TAKEN = re.compile(rb"Cannot start http server for devtools|DevTools listening on ws://\[::1\]:")

#: Flags this tool owns, or that would weaken the session's security. They are
#: refused in --chrome-arg, with the reason shown to the caller.
FORBIDDEN_FLAGS = {
    "--user-data-dir": "the session chooses its own profile directory",
    "--profile-directory": "a session is exactly one profile; create another session instead",
    "--remote-debugging-port": "use --port",
    "--remote-debugging-pipe": "sessions attach over a loopback DevTools port",
    "--remote-debugging-io-pipes": "sessions attach over a loopback DevTools port",
    "--remote-debugging-address": "the DevTools port must stay on 127.0.0.1",
    "--remote-allow-origins": "it would let web pages connect to the DevTools port",
    "--headless": "use --headless",
    "--password-store": "it changes how cookies are encrypted and can sign the profile out",
    "--use-mock-keychain": "it changes how cookies are encrypted and can sign the profile out",
    "--disable-web-security": "it turns off the same-origin policy in a signed-in profile",
    "--enable-automation": "sessions run as an ordinary browser",
    "--renderer-cmd-prefix": "it makes Chrome run another program",
    "--utility-cmd-prefix": "it makes Chrome run another program",
    "--gpu-launcher": "it makes Chrome run another program",
    "--browser-subprocess-path": "it makes Chrome run another program",
    "--ppapi-plugin-launcher": "it makes Chrome run another program",
}
#: Accepted, with a warning in the command's output.
RISKY_FLAGS = {
    "--ignore-certificate-errors": "TLS errors are ignored for every site in this profile",
    "--no-sandbox": "the renderer sandbox is off",
    "--allow-running-insecure-content": "HTTPS pages may load HTTP scripts",
    "--unsafely-treat-insecure-origin-as-secure": "an HTTP origin is treated as secure",
    "--disable-site-isolation-trials": "site isolation is off",
    "--load-extension": "an unpacked extension can read every page and cookie of this profile",
}

#: Executables per channel. Linux names are looked up on PATH; macOS paths are
#: tried under /Applications and ~/Applications; Windows paths under Program
#: Files and %LOCALAPPDATA%.
CHANNELS: dict[str, dict[str, list[str]]] = {
    "chrome": {
        "linux": ["google-chrome", "google-chrome-stable", "/opt/google/chrome/chrome"],
        "darwin": ["Google Chrome.app/Contents/MacOS/Google Chrome"],
        "win32": [r"Google\Chrome\Application\chrome.exe"],
    },
    "chrome-beta": {
        "linux": ["google-chrome-beta", "/opt/google/chrome-beta/chrome"],
        "darwin": ["Google Chrome Beta.app/Contents/MacOS/Google Chrome Beta"],
        "win32": [r"Google\Chrome Beta\Application\chrome.exe"],
    },
    "chrome-dev": {
        "linux": ["google-chrome-unstable", "/opt/google/chrome-unstable/chrome"],
        "darwin": ["Google Chrome Dev.app/Contents/MacOS/Google Chrome Dev"],
        "win32": [r"Google\Chrome Dev\Application\chrome.exe"],
    },
    "chrome-canary": {
        "linux": ["google-chrome-canary", "/opt/google/chrome-canary/chrome"],
        "darwin": ["Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary"],
        "win32": [r"Google\Chrome SxS\Application\chrome.exe"],
    },
    "msedge": {
        "linux": ["microsoft-edge", "microsoft-edge-stable", "/opt/microsoft/msedge/msedge"],
        "darwin": ["Microsoft Edge.app/Contents/MacOS/Microsoft Edge"],
        "win32": [r"Microsoft\Edge\Application\msedge.exe"],
    },
    "chromium": {
        "linux": ["chromium", "chromium-browser"],
        "darwin": ["Chromium.app/Contents/MacOS/Chromium"],
        "win32": [r"Chromium\Application\chrome.exe"],
    },
    "brave": {
        "linux": ["brave-browser", "brave"],
        "darwin": ["Brave Browser.app/Contents/MacOS/Brave Browser"],
        "win32": [r"BraveSoftware\Brave-Browser\Application\brave.exe"],
    },
}
CHANNEL_ORDER = ("chrome", "msedge", "chromium", "brave", "chrome-beta", "chrome-dev", "chrome-canary")


class UserError(Exception):
    """A problem the caller can fix. Printed without a traceback."""


# --------------------------------------------------------------------------- utilities


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def session_name(value: str) -> str:
    if not NAME_PATTERN.fullmatch(value) or ".." in value or value.split(".")[0] in WINDOWS_RESERVED:
        raise argparse.ArgumentTypeError(
            f"invalid session name {value!r}: use 1-64 lowercase letters, digits, '.', '_' or '-', "
            "starting and ending with a letter or digit, for example github-work or app-admin"
        )
    return value


def port_number(value: str) -> int:
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid port {value!r}") from None
    if not 1024 <= port <= 65535:
        raise argparse.ArgumentTypeError("use a port from 1024 to 65535")
    return port


def port_or_auto(value: str) -> int:
    return 0 if value == "auto" else port_number(value)


def http_url(value: str) -> str:
    """A URL a session may be opened on: http(s) or about:blank, never a flag."""
    if value == "about:blank":
        return value
    parts = urllib.parse.urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname or any(c in value for c in "\r\n\0 "):
        raise argparse.ArgumentTypeError(f"use an http(s) URL or about:blank, not {value!r}")
    return value


def web_origin(value: str) -> str:
    """Normalize to scheme://host[:port], for storage state."""
    parts = urllib.parse.urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise argparse.ArgumentTypeError(f"use an http(s) origin such as https://app.example.com, not {value!r}")
    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    default = {"http": 80, "https": 443}[parts.scheme]
    port = f":{parts.port}" if parts.port and parts.port != default else ""
    return f"{parts.scheme}://{host}{port}"


def origin_of(url: str) -> str | None:
    try:
        return web_origin(url)
    except (argparse.ArgumentTypeError, ValueError):
        return None


def redact_url(url: str) -> str:
    """Keep scheme, host and path. Drop credentials, query and fragment, which
    often carry tokens (OAuth codes, magic links); shorten token-like path parts."""
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return "<unparseable URL>"
    if parts.scheme in ("about", "chrome", "edge", "brave"):
        return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    if parts.scheme not in ("http", "https"):
        return f"{parts.scheme}:" if parts.scheme else "<unknown>"
    host = parts.hostname or ""
    if parts.port:
        host = f"{host}:{parts.port}"
    segments = [
        "<redacted>" if len(s) >= 32 and re.fullmatch(r"[A-Za-z0-9._~%+=-]+", s) else s for s in parts.path.split("/")
    ]
    suffix = "?…" if parts.query or parts.fragment else ""
    return f"{parts.scheme}://{host}{'/'.join(segments) or '/'}{suffix}"


def check_flags(flags: list[str]) -> list[str]:
    """Validate extra Chrome flags. Returns warnings; raises on forbidden ones."""
    warnings = []
    for flag in flags:
        if not flag.startswith("--") or flag == "--" or any(c in flag for c in "\r\n\0"):
            raise UserError(f"--chrome-arg takes one Chrome switch such as --chrome-arg=--lang=de, not {flag!r}")
        switch = flag.split("=", 1)[0].lower()
        if switch in FORBIDDEN_FLAGS:
            raise UserError(f"{switch} is not allowed: {FORBIDDEN_FLAGS[switch]}")
        if switch in RISKY_FLAGS:
            warnings.append(f"{switch}: {RISKY_FLAGS[switch]}")
    return warnings


def write_private(path: Path, data: bytes) -> None:
    """Atomically write a file readable only by the current user."""
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if not IS_WINDOWS:
            os.chmod(temp, 0o600)
        os.replace(temp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise


def write_json(path: Path, value: Any) -> None:
    write_private(path, (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise UserError(f"cannot read {path}: {error}") from None


def harden_dir(path: Path, fix: bool = True) -> str | None:
    """Make a directory private to the current user (or, without `fix`, report
    that it is not). Refuse one owned by someone else."""
    if IS_WINDOWS:
        return None  # Windows uses access lists: see restrict_windows_folder.
    info = path.stat()
    if not stat.S_ISDIR(info.st_mode):
        raise UserError(f"{path} is not a directory")
    if info.st_uid != os.geteuid():
        raise UserError(f"{path} belongs to another user. Use a directory you own (see --home)")
    mode = stat.S_IMODE(info.st_mode)
    if mode & 0o077:
        if not fix:
            return f"{path} is readable by other users (mode {mode:o}); the next open restricts it"
        os.chmod(path, 0o700)
        return f"restricted {path} to its owner (was {mode:o})"
    return None


def restrict_windows_folder(path: Path, existing: bool = False) -> str | None:
    """Windows: limit a folder, and everything made in it, to the current user,
    SYSTEM and Administrators, like the user's own folders. A project outside
    the user's folder (C:\\dev) otherwise lets every user of the computer read
    it. With `existing`, files already inside are reset to inherit that.
    Returns a warning if it could not."""
    system32 = Path(os.environ.get("SYSTEMROOT") or r"C:\Windows") / "System32"
    try:
        who = subprocess.run(
            [str(system32 / "whoami.exe"), "/user", "/fo", "csv", "/nh"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        found = re.search(r'"(S-1-[0-9-]+)"\s*$', who.stdout.strip())
        if not found:
            raise ValueError("whoami did not report the user's SID")
        icacls = str(system32 / "icacls.exe")
        grants = [f"*{sid}:(OI)(CI)F" for sid in (found[1], "S-1-5-18", "S-1-5-32-544")]
        for arguments in (["/reset"], ["/inheritance:r", "/grant:r", *grants]):  # drop every other entry
            subprocess.run(
                [icacls, str(path), *arguments, "/q"],
                capture_output=True,
                text=True,
                check=True,
                timeout=60,
            )
        if existing and any(path.iterdir()):
            subprocess.run(
                [icacls, str(path / "*"), "/reset", "/t", "/c", "/q"],
                capture_output=True,
                text=True,
                check=True,
                timeout=600,
            )
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return f"could not limit {path} to the current user ({error}); other users of this computer may read it"
    return None


def harden_file(path: Path, fix: bool = True) -> str | None:
    if IS_WINDOWS or not path.exists():
        return None
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077:
        if not fix:
            return f"{path} is readable by other users (mode {mode:o}); the next open restricts it"
        os.chmod(path, 0o600)
        return f"restricted {path} to its owner (was {mode:o})"
    return None


def find_program(name: str) -> str | None:
    """A program from an absolute PATH entry. Never from the current directory,
    which Windows (and a relative or empty PATH entry) would search first, so a
    file planted in a cloned repository cannot run in its place. On Windows only
    .exe files count."""
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if not os.path.isabs(directory):
            continue
        candidate = Path(directory) / (f"{name}.exe" if IS_WINDOWS else name)
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def git_root(start: Path) -> Path | None:
    for directory in (start, *start.parents):
        if (directory / ".git").exists():
            return directory
    return None


def main_checkout(root: Path) -> Path:
    """The main working tree for a repository root. A linked worktree (git
    worktree add) has a .git file that points into the main checkout's .git
    folder; its sessions are kept with the main checkout's."""
    marker = root / ".git"
    try:
        if not marker.is_file():
            return root
        text = marker.read_text(encoding="utf-8", errors="replace").strip()
        if not text.startswith("gitdir:"):
            return root
        gitdir = Path(text[len("gitdir:") :].strip())
        gitdir = gitdir if gitdir.is_absolute() else root / gitdir
        commondir = gitdir / "commondir"
        if not commondir.is_file():
            return root  # a submodule, which is a repository of its own
        common = Path(commondir.read_text(encoding="utf-8", errors="replace").strip())
        common = Path(os.path.normpath(common if common.is_absolute() else gitdir / common))
    except OSError:
        return root
    if common.name == ".git" and common.is_dir():
        return common.parent
    return root


def ensure_not_committable(path: Path) -> None:
    """Refuse to write credentials into a git work tree unless git ignores the path."""
    root = git_root(path.parent)
    if root is None:
        return
    git = find_program("git")
    relative = path.relative_to(root).as_posix()
    if git is None:
        raise UserError(f"{path} is inside a git repository and git is unavailable to confirm it is ignored")
    tracked = subprocess.run(
        [git, "-C", str(root), "ls-files", "--error-unmatch", "--", relative],
        capture_output=True,
        check=False,
    )
    if tracked.returncode == 0:
        raise UserError(f"{relative} is tracked by git. Choose another path; never commit storage state")
    ignored = subprocess.run(
        [git, "-C", str(root), "check-ignore", "-q", "--", relative], capture_output=True, check=False
    )
    if ignored.returncode != 0:
        folder = path.parent.relative_to(root).as_posix()
        rule = f"{folder}/" if folder != "." else path.name
        raise UserError(
            f"{relative} is not ignored by git. Add `{rule}` to {root / '.gitignore'} first "
            "(storage state holds live credentials), or write it outside the repository"
        )


HELD_LOCKS: set[str] = set()


@contextlib.contextmanager
def file_lock(path: Path, timeout: float = 90.0) -> Iterator[None]:
    """An exclusive advisory lock shared by every command on one store.
    Re-entrant within this process, so nested locks on one file cannot hang."""
    key = os.path.normcase(os.path.abspath(path))
    if key in HELD_LOCKS:
        yield
        return
    fd = os.open(str(path), os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        deadline = time.monotonic() + timeout
        while True:
            try:
                if sys.platform == "win32":
                    import msvcrt

                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise UserError("another playsector command is still running; try again") from None
                time.sleep(0.1)
        HELD_LOCKS.add(key)
        try:
            yield
        finally:
            HELD_LOCKS.discard(key)
    finally:
        os.close(fd)  # Closing the descriptor releases the lock on every platform.


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    if sys.platform.startswith("linux"):
        with contextlib.suppress(OSError):
            # A zombie has ended. Without an init process, as in many containers, it stays listed.
            return Path(f"/proc/{pid}/stat").read_bytes().rpartition(b")")[2].split()[0] != b"Z"
    return True


def runs_profile(pid: int, profile: Path) -> bool:
    """Whether process `pid` runs with --user-data-dir=<profile>, read from its
    command line. False when that cannot be read."""
    try:
        if IS_WINDOWS:
            system = Path(os.environ.get("SYSTEMROOT") or r"C:\Windows") / "System32"
            query = (
                "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine"
            )
            command = [str(system / "WindowsPowerShell" / "v1.0" / "powershell.exe"), "-NoProfile", "-Command", query]
            raw = subprocess.run(command, capture_output=True, timeout=60, check=False).stdout
        elif sys.platform.startswith("linux"):
            # Chrome rewrites its process title, which may join the arguments with spaces.
            raw = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ")
        else:
            raw = subprocess.run(
                ["/bin/ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, timeout=30, check=False
            ).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    text = raw.decode("utf-8", errors="replace")
    return re.search(re.escape(f"--user-data-dir={profile}") + r'"?(\s|$)', text) is not None


def port_open(port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((LOOPBACK, port), timeout=timeout):
            return True
    except OSError:
        return False


def free_port() -> int:
    """A free port, for Chrome to listen on. Chrome could find one itself, with
    port 0, but it takes that for ChromeDriver and tells every page that it is
    automated (`navigator.webdriver`). Sites then refuse to sign anyone in."""
    with socket.socket() as probe:
        probe.bind((LOOPBACK, 0))
        return int(probe.getsockname()[1])


_NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_json(port: int, path: str, timeout: float = 2.0) -> Any:
    """GET a DevTools HTTP endpoint on loopback, never through a proxy."""
    try:
        with _NO_PROXY.open(f"http://{LOOPBACK}:{port}{path}", timeout=timeout) as response:
            return json.loads(response.read(4 * 1024 * 1024))
    except (OSError, ValueError, urllib.error.URLError):
        return None


# --------------------------------------------------------------------------- DevTools protocol client

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


class CDPError(RuntimeError):
    pass


def _mask(data: bytes, key: bytes) -> bytes:
    if not data:
        return b""
    repeated = (key * (len(data) // 4 + 1))[: len(data)]
    return (int.from_bytes(data, "big") ^ int.from_bytes(repeated, "big")).to_bytes(len(data), "big")


class CDP:
    """A small synchronous Chrome DevTools Protocol client (RFC 6455 text frames)
    for loopback endpoints only. Events that arrive while waiting are kept and
    passed to `on_event`."""

    MAX_MESSAGE = 256 * 1024 * 1024

    def __init__(self, ws_url: str, timeout: float = 15.0) -> None:
        parts = urllib.parse.urlsplit(ws_url)
        if parts.scheme != "ws" or parts.hostname != LOOPBACK or not parts.port:
            raise CDPError("only ws://127.0.0.1 DevTools endpoints are supported")
        self.timeout = timeout
        self.on_event: Callable[[dict[str, Any]], None] | None = None
        self.events: list[dict[str, Any]] = []
        self._buffer = b""
        self._next_id = 0
        self._sock = socket.create_connection((LOOPBACK, parts.port), timeout=timeout)
        try:
            self._handshake(parts.port, parts.path or "/")
        except BaseException:
            self._sock.close()
            raise

    def __enter__(self) -> CDP:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        with contextlib.suppress(OSError):
            self._send_frame(0x8, struct.pack("!H", 1000))
        self._sock.close()

    def _handshake(self, port: int, path: str) -> None:
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            f"GET {path} HTTP/1.1\r\nHost: {LOOPBACK}:{port}\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self._sock.sendall(request.encode("ascii"))
        while b"\r\n\r\n" not in self._buffer:
            if len(self._buffer) > 65536:
                raise CDPError("oversized handshake response")
            self._buffer += self._recv()
        head, _, self._buffer = self._buffer.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        if not lines[0].startswith("HTTP/1.1 101"):
            raise CDPError(f"DevTools refused the connection: {lines[0]}")
        headers = {
            name.strip().lower(): value.strip() for name, _, value in (line.partition(":") for line in lines[1:])
        }
        # SHA-1 is what RFC 6455 prescribes for the handshake check; it protects nothing here.
        digest = hashlib.sha1((key + WS_GUID).encode("ascii"), usedforsecurity=False).digest()
        accept = base64.b64encode(digest).decode("ascii")
        if headers.get("sec-websocket-accept") != accept:
            raise CDPError("invalid WebSocket handshake from the DevTools endpoint")

    def _recv(self) -> bytes:
        chunk = self._sock.recv(1 << 16)
        if not chunk:
            raise CDPError("the browser closed the DevTools connection")
        return chunk

    def _read(self, size: int) -> bytes:
        while len(self._buffer) < size:
            self._buffer += self._recv()
        data, self._buffer = self._buffer[:size], self._buffer[size:]
        return data

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        header = bytearray([0x80 | opcode])
        size = len(payload)
        if size < 126:
            header.append(0x80 | size)
        elif size < 1 << 16:
            header.append(0x80 | 126)
            header += struct.pack("!H", size)
        else:
            header.append(0x80 | 127)
            header += struct.pack("!Q", size)
        key = os.urandom(4)
        self._sock.sendall(bytes(header) + key + _mask(payload, key))

    def _message(self) -> dict[str, Any]:
        fragments: list[bytes] = []
        total = 0
        while True:
            first, second = self._read(2)
            opcode, size = first & 0x0F, second & 0x7F
            if size == 126:
                size = struct.unpack("!H", self._read(2))[0]
            elif size == 127:
                size = struct.unpack("!Q", self._read(8))[0]
            key = self._read(4) if second & 0x80 else b""
            total += size
            if total > self.MAX_MESSAGE:
                raise CDPError("DevTools message too large")
            payload = self._read(size)
            if key:
                payload = _mask(payload, key)
            if opcode == 0x8:
                raise CDPError("the browser closed the DevTools connection")
            if opcode == 0x9:
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:
                continue
            if opcode not in (0x0, 0x1, 0x2):
                raise CDPError(f"unexpected WebSocket opcode {opcode}")
            fragments.append(payload)
            if first & 0x80:
                message = json.loads(b"".join(fragments).decode("utf-8"))
                if not isinstance(message, dict):
                    raise CDPError("unexpected DevTools message")
                return message

    def _next(self, deadline: float) -> dict[str, Any]:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise CDPError("timed out waiting for the browser")
        self._sock.settimeout(remaining)
        try:
            return self._message()
        except socket.timeout:
            raise CDPError("timed out waiting for the browser") from None

    def _event(self, message: dict[str, Any]) -> None:
        self.events.append(message)
        del self.events[:-200]
        if self.on_event:
            self.on_event(message)

    def send(self, method: str, params: dict[str, Any] | None = None, session: str | None = None) -> int:
        self._next_id += 1
        message: dict[str, Any] = {"id": self._next_id, "method": method, "params": params or {}}
        if session:
            message["sessionId"] = session
        self._send_frame(0x1, json.dumps(message).encode("utf-8"))
        return self._next_id

    def call(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        session: str | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        wanted = self.send(method, params, session)
        deadline = time.monotonic() + (timeout or self.timeout)
        while True:
            message = self._next(deadline)
            if message.get("id") == wanted:
                if "error" in message:
                    raise CDPError(f"{method}: {message['error'].get('message', 'failed')}")
                result = message.get("result", {})
                return result if isinstance(result, dict) else {}
            if "method" in message:
                self._event(message)

    def wait_for(self, method: str, session: str | None = None, timeout: float | None = None) -> dict[str, Any]:
        def matches(message: dict[str, Any]) -> bool:
            return message.get("method") == method and (session is None or message.get("sessionId") == session)

        for index, message in enumerate(self.events):
            if matches(message):
                del self.events[index]
                return _params(message)
        deadline = time.monotonic() + (timeout or self.timeout)
        while True:
            message = self._next(deadline)
            if "method" not in message:
                continue
            if matches(message):
                return _params(message)
            self._event(message)


def _params(message: dict[str, Any]) -> dict[str, Any]:
    params = message.get("params")
    return params if isinstance(params, dict) else {}


READ_LOCAL_STORAGE = "JSON.stringify(Object.keys(localStorage).map(k => ({name: k, value: localStorage.getItem(k)})))"
BLANK_PAGE = base64.b64encode(b"<!doctype html><title>playsector</title>").decode("ascii")


@contextlib.contextmanager
def blank_origin_page(cdp: CDP, origin: str) -> Iterator[str]:
    """A background tab whose document is a blank page served locally at `origin`.

    The navigation is answered from here (the Fetch domain), so nothing reaches
    the network and no site code runs. Every other request from the tab fails.
    Yields the flattened DevTools session id of the tab."""
    # Hidden targets (Chrome 13x+) never show in the tab strip; older versions
    # ignore the flag and open a background tab instead.
    target = cdp.call("Target.createTarget", {"url": "about:blank", "hidden": True, "background": True})["targetId"]
    previous = cdp.on_event
    try:
        session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]

        def answer(message: dict[str, Any]) -> None:
            if message.get("sessionId") != session or message.get("method") != "Fetch.requestPaused":
                return
            params = message["params"]
            request_url = params.get("request", {}).get("url", "")
            if params.get("resourceType") == "Document" and origin_of(request_url) == origin:
                cdp.send(
                    "Fetch.fulfillRequest",
                    {
                        "requestId": params["requestId"],
                        "responseCode": 200,
                        "responseHeaders": [
                            {"name": "Content-Type", "value": "text/html; charset=utf-8"},
                            {"name": "Cache-Control", "value": "no-store"},
                        ],
                        "body": BLANK_PAGE,
                    },
                    session=session,
                )
            else:
                cdp.send(
                    "Fetch.failRequest",
                    {"requestId": params["requestId"], "errorReason": "BlockedByClient"},
                    session=session,
                )

        cdp.on_event = answer
        cdp.call("Page.enable", session=session)
        cdp.call("Network.enable", session=session)
        cdp.call("Network.setBypassServiceWorker", {"bypass": True}, session=session)
        cdp.call("Fetch.enable", {"patterns": [{"urlPattern": "*", "requestStage": "Request"}]}, session=session)
        result = cdp.call("Page.navigate", {"url": origin + "/"}, session=session)
        if result.get("errorText"):
            raise CDPError(f"could not open a blank page at {origin}: {result['errorText']}")
        cdp.wait_for("Page.loadEventFired", session=session)
        yield session
    finally:
        cdp.on_event = previous
        with contextlib.suppress(CDPError, OSError):
            cdp.call("Target.closeTarget", {"targetId": target})


def evaluate(cdp: CDP, session: str, expression: str) -> Any:
    result = cdp.call("Runtime.evaluate", {"expression": expression, "returnByValue": True}, session=session)
    if "exceptionDetails" in result:
        raise CDPError("the script failed in the page")
    return result.get("result", {}).get("value")


#: [how many visible fields match, how much is in them], also in open shadow
#: roots. With `select`, the only match gets the focus, and its text is selected.
FIND_FIELD = """((origin, selector, select) => {
  try { document.createDocumentFragment().querySelector(selector); } catch { return [-1, 0]; }
  const all = root => [...root.querySelectorAll('*')].flatMap(e => e.shadowRoot ? [e, ...all(e.shadowRoot)] : [e]);
  const usable = e => e.matches(selector) && 'value' in e && !e.disabled && !e.readOnly
    && e.offsetWidth > 1 && e.offsetHeight > 1 && getComputedStyle(e).visibility === 'visible';
  const fields = location.origin === origin ? all(document).filter(usable) : [];
  if (select && fields.length === 1) { fields[0].focus(); fields[0].select(); }
  return [fields.length, fields.reduce((sum, e) => sum + e.value.length, 0)];
})"""


def find_field(cdp: CDP, tab: str, origin: str, selector: str, select: bool = False) -> tuple[int, int]:
    arguments = ", ".join(json.dumps(value) for value in (origin, selector, select))
    count, length = evaluate(cdp, tab, f"{FIND_FIELD}({arguments})")
    if count < 0:
        raise UserError(f"--field {selector!r} is not a CSS selector")
    return int(count), int(length)


# --------------------------------------------------------------------------- browsers


def platform_key() -> str:
    """The CHANNELS key for this OS. Other Unix systems use the Linux names."""
    if sys.platform == "darwin":
        return "darwin"
    if sys.platform == "win32":
        return "win32"
    return "linux"


def channel_candidates(channel: str) -> list[Path]:
    entries = CHANNELS[channel][platform_key()]
    found: list[Path] = []
    for entry in entries:
        if platform_key() == "linux":
            resolved = entry if os.path.isabs(entry) else find_program(entry)
            if resolved:
                found.append(Path(resolved))
        elif platform_key() == "darwin":
            found += [Path(root) / entry for root in ("/Applications", str(Path.home() / "Applications"))]
        else:
            for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
                root = os.environ.get(variable)
                if root:
                    found.append(Path(root) / entry)
    return [path for path in found if path.is_file() and os.access(path, os.X_OK)]


def find_browser(channel: str | None, browser_path: str | None) -> tuple[str, Path]:
    """(channel, executable). An explicit path wins, then the requested channel,
    then the first installed browser in CHANNEL_ORDER."""
    if browser_path:
        path = Path(browser_path).expanduser()
        if not (path.is_file() and os.access(path, os.X_OK)):
            raise UserError(f"browser executable not found: {path}")
        return channel or "custom", path
    if channel:
        if channel not in CHANNELS:
            raise UserError(f"unknown channel {channel!r}; use one of: {', '.join(CHANNELS)}")
        candidates = channel_candidates(channel)
        if not candidates:
            raise UserError(
                f"{channel} is not installed here. Install it, choose another --channel, or pass --browser-path"
            )
        return channel, candidates[0]
    for name in CHANNEL_ORDER:
        candidates = channel_candidates(name)
        if candidates:
            return name, candidates[0]
    raise UserError("no Chrome, Edge, Chromium or Brave found. Install Google Chrome, or pass --browser-path")


def browser_warnings(path: Path) -> list[str]:
    warnings = []
    resolved = str(path.resolve())
    if resolved.startswith("/snap/") or "/flatpak/" in resolved:
        warnings.append(
            "this browser is a Snap or Flatpak package; its sandbox may block the session directory. "
            "If Chrome cannot start, install the .deb/.rpm build or set PLAYSECTOR_HOME "
            "to a non-hidden folder in your home directory"
        )
    return warnings


def display_problem(headless: bool) -> str | None:
    if headless or platform_key() != "linux":
        return None
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return "no display is available for a browser window here. Use --headless, or run in a desktop session"
    return None


# --------------------------------------------------------------------------- store and sessions


#: In the project's own tmp/ folder, as many projects keep local files (not the system /tmp).
STORE_DIR = "tmp/playsector"
STORE_ID = re.compile(r"[0-9a-f]{32}")
GITIGNORE = b"# Browser profiles with live sign-ins. Never commit them.\n*\n"
#: Extensions Chrome installs into every profile by itself.
CHROME_EXTENSIONS = {
    "ghbmnnjooekpmoecnnnilnnbdlolhkhi": "Google Docs Offline",
    "nmmhkkegccagdldgiimedpiccmgmieda": "Chrome Web Store Payments",
}


#: Folders in the home folder that hold files of every kind rather than one project.
GENERAL_FOLDERS = ("desktop", "documents", "downloads")


def find_store(start: Path) -> tuple[Path | None, str]:
    """Where sessions are kept for a command run in `start`, and why.

    $PLAYSECTOR_HOME wins. In a git repository: the nearest
    tmp/playsector in `start` or above it, up to the repository's
    root, and else that root's (a linked worktree uses the main checkout's).
    Outside a repository the working folder is the project: the nearest
    tmp/playsector in it or above it, below the home folder, and else
    the working folder's. In the home folder, its Desktop, Documents and
    Downloads, and shared or system folders, it is unclear: the person chooses.
    """
    override = os.environ.get("PLAYSECTOR_HOME")
    if override:
        return Path(override).expanduser(), "PLAYSECTOR_HOME"
    start = start.absolute()
    home = Path.home().absolute()
    project = git_root(start)
    if project is not None and project != home:  # a repository at the home folder holds dotfiles
        for directory in (start, *start.parents):
            candidate = directory / STORE_DIR
            if candidate.is_dir() or candidate.is_symlink():
                return candidate, "found"
            if directory == project:
                return main_checkout(project) / STORE_DIR, "project"
    if not searchable(start) or start in home.parents:
        return None, "unclear"  # a shared or system folder: never look for sessions there
    general = general_folder(start)
    for directory in (start, *start.parents):
        above_project = (directory == home and not general) or directory in home.parents
        if directory != start and (above_project or not searchable(directory)):
            break
        candidate = directory / STORE_DIR
        if candidate.is_dir() or candidate.is_symlink():
            return candidate, "found"
    if general:
        return None, "unclear"
    return start / STORE_DIR, "folder"


def general_folder(folder: Path) -> bool:
    """The home folder, or its Desktop, Documents or Downloads folder."""
    home = Path.home().absolute()
    return folder == home or (folder.parent == home and folder.name.lower() in GENERAL_FOLDERS)


def searchable(directory: Path) -> bool:
    """Outside a repository, whether `directory` may hold a session folder:
    only folders the user owns, never shared places such as /tmp or a drive
    root, where another user could plant one."""
    if IS_WINDOWS:
        return directory != Path(directory.anchor)
    try:
        return directory.stat().st_uid == os.geteuid()
    except OSError:
        return False


def same_place(first: Path | str, second: Path | str) -> bool:
    return os.path.normcase(os.path.realpath(first)) == os.path.normcase(os.path.realpath(second))


def tracked_files(folder: Path) -> list[str]:
    """Files git tracks inside `folder`. A session folder must have none: a
    `git pull` writes tracked files into it, over the ignored ones."""
    git = find_program("git") if git_root(folder) else None
    if git is None:
        return []
    try:
        listing = subprocess.run(
            [git, "--no-pager", "-c", "core.fsmonitor=false", "-C", str(folder), "ls-files", "-z", "--", "."],
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if listing.returncode != 0:
        return []
    return [name for name in listing.stdout.decode("utf-8", "replace").split("\0") if name]


def tracked_message(folder: Path, tracked: list[str]) -> str:
    return (
        f"git tracks {len(tracked)} file(s) inside {folder}, such as {tracked[0]}, so someone committed "
        "sessions. They are not used. Show the person `git log -- <that folder>`. If they committed them, "
        f"remove them from the repository (`git rm -r --cached {STORE_DIR}`), and if that was pushed, sign "
        "out of those accounts everywhere. If they did not, the sessions may have been tampered with: remove them"
    )


def state_home() -> Path:
    """The per-user folder, outside every project, that records which session
    folders this user created on this machine: %LOCALAPPDATA% on Windows,
    Application Support on macOS, else $XDG_STATE_HOME or ~/.local/state.
    $PLAYSECTOR_STATE overrides it."""
    override = os.environ.get("PLAYSECTOR_STATE")
    if override:
        return Path(override).expanduser()
    if IS_WINDOWS:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        xdg = os.environ.get("XDG_STATE_HOME", "")
        base = Path(xdg) if os.path.isabs(xdg) else Path.home() / ".local" / "state"
    return base / "playsector"


def known_stores() -> dict[str, Any]:
    """Session folders this user created on this machine, by their random id."""
    data = read_json(state_home() / "stores.json")
    stores = data.get("stores") if isinstance(data, dict) else None
    return stores if isinstance(stores, dict) else {}


def remember_store(store_id: str, root: Path) -> None:
    home = state_home()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    harden_dir(home)
    with file_lock(home / ".lock"):
        stores = known_stores()
        stores[store_id] = {"path": os.path.realpath(root), "added": now_iso()}
        write_json(home / "stores.json", {"schema": SCHEMA, "stores": stores})


def unclear_message(here: Path) -> str:
    here = here.absolute()
    if general_folder(here):
        what = "your home folder" if here == Path.home().absolute() else f"your {here.name} folder"
        offer = f"the folder of the project they work on, or {here} itself"
    else:
        what, offer = "a shared or system folder", "the folder of the project they work on"
    return (
        f"no session folder applies to {here}: it is {what}, not a project folder. Ask the person where "
        f"to keep sessions. Offer {offer}, or another folder they own. Then run `init <folder>`, and run "
        "later commands from that folder"
    )


STORE_README = """This folder holds browser profiles managed by playsector.
Each profile keeps live sign-ins: anyone who can read it can act as those accounts.
Do not copy, share, sync or commit this folder, and keep it out of Docker build
contexts (.dockerignore). Deleting it, or cleaning the tmp folder that holds it,
signs every session out. https://github.com/natanr123/playsector
"""

UNTRUSTED = (
    "{root} was not created by playsector for this user on this machine, in this place. It may "
    "have come with the repository, an archive or another computer, or been copied or moved here, and a "
    "prepared session folder can run programs or carry browser extensions, so it is not used. Show the "
    "person the output of `trust`, and run `trust --yes` only if they made this folder and accept what it lists"
)


class Store:
    """A folder of sessions. Only folders this tool created for this user on
    this machine, in their place, are used: each gets a random id when it is
    made, recorded with its path in the per-user state folder, and each
    session records its store's id. A session folder that arrives from
    elsewhere (a repository, an archive, a copy) is refused until the person
    reviews it (`trust`)."""

    def __init__(self, root: Path, source: str = "--home") -> None:
        self.root = root.expanduser().absolute()
        self.source = source
        self.sessions = self.root / "sessions"
        self.id_path = self.root / "store.json"
        self.notes: list[str] = []
        self.created = False
        self._id: str | None = None

    def exists(self) -> bool:
        return self.root.exists() or self.root.is_symlink()

    @property
    def id(self) -> str | None:
        if self._id is None and self.id_path.is_file() and not self.id_path.is_symlink():
            data = read_json(self.id_path)
            value = data.get("id") if isinstance(data, dict) else None
            self._id = value if isinstance(value, str) and STORE_ID.fullmatch(value) else None
        return self._id

    def trusted(self) -> bool:
        """Made by this tool, for this user, on this machine, in this place.
        A copy or a move keeps the id but needs a review (`trust`)."""
        entry = known_stores().get(self.id) if self.id else None
        path = entry.get("path") if isinstance(entry, dict) else None
        return isinstance(path, str) and same_place(path, self.root)

    def check(self) -> None:
        """Refuse a folder that this user did not create here as a session store."""
        if self.root.is_symlink() or not self.root.is_dir():
            raise UserError(f"{self.root} is a link or a file, not a session folder. Use the real folder")
        if not self.trusted():
            raise UserError(UNTRUSTED.format(root=self.root))
        tracked = tracked_files(self.root)
        if tracked:
            raise UserError(tracked_message(self.root, tracked))

    def ensure(self) -> Store:
        """Create the store, or check the one that is there, and keep it private."""
        if self.root.is_symlink() or (self.root.exists() and not self.root.is_dir()):
            self.check()
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        with file_lock(self.root / ".lock"):
            fresh = {entry.name for entry in self.root.iterdir()} <= {".lock"}
            if not fresh:
                self.check()
            notes = [harden_dir(self.root)]  # refuses a folder of another user before anything is written
            if fresh:
                if IS_WINDOWS:
                    notes.append(restrict_windows_folder(self.root))
                write_private(self.root / ".gitignore", GITIGNORE)  # first, so git never sees the rest
                self._id = secrets.token_hex(16)
                write_json(self.id_path, {"schema": SCHEMA, "id": self._id, "created": now_iso()})
                remember_store(self._id, self.root)
                self.created = True
                notes.extend((docker_exposure(self.root), sync_exposure(self.root)))
            self.sessions.mkdir(mode=0o700, exist_ok=True)
            notes.append(harden_dir(self.sessions))
            self.notes.extend(note for note in notes if note)
            for name, content in ((".gitignore", GITIGNORE), ("README.txt", STORE_README.encode("utf-8"))):
                if not (self.root / name).exists():
                    write_private(self.root / name, content)
        return self

    @contextlib.contextmanager
    def locked(self) -> Iterator[None]:
        self.ensure()
        with file_lock(self.root / ".lock"):
            yield

    def scan(self) -> list[tuple[str, bool]]:
        """(name, made in this store) for every session folder."""
        if self.sessions.is_symlink() or not self.sessions.is_dir():
            return []
        found = []
        for entry in self.sessions.iterdir():
            meta_path = entry / "session.json"
            if NAME_PATTERN.fullmatch(entry.name) and not entry.is_symlink() and meta_path.is_file():
                try:
                    meta = read_json(meta_path)
                except UserError:
                    meta = None
                own = isinstance(meta, dict) and self.id is not None and meta.get("store") == self.id
                found.append((entry.name, own))
        return sorted(found)

    def names(self) -> list[str]:
        return [name for name, own in self.scan() if own]

    def foreign(self) -> list[str]:
        return [name for name, own in self.scan() if not own]

    def get(self, name: str) -> Session:
        session = Session(self, name)
        if session.dir.is_symlink() or not session.meta_path.is_file():
            known = self.names()
            close = difflib.get_close_matches(name, known, n=3)
            hint = f" Did you mean: {', '.join(close)}?" if close else ""
            listing = f" Existing sessions: {', '.join(known)}." if known else " There are no sessions yet."
            raise UserError(f"no session named {name!r}.{hint}{listing} Create it with `create {name}`")
        _ = session.meta  # refuses a session folder that this store did not create
        return session

    def all(self) -> list[Session]:
        return [Session(self, name) for name in self.names()]


def extensions_in(profile: Path) -> dict[str, str]:
    """Extensions installed in a profile folder, by id, with Chrome's own marked."""
    found: dict[str, str] = {}
    if profile.is_dir() and not profile.is_symlink():
        for folder in sorted(profile.glob("*/Extensions")):
            for entry in sorted(folder.iterdir()) if folder.is_dir() else []:
                if entry.is_dir() and not entry.name.startswith("Temp"):
                    known = CHROME_EXTENSIONS.get(entry.name)
                    found[entry.name] = f"{known} (Chrome adds it)" if known else "not a Chrome default"
    return found


def project_of(store_root: Path) -> Path:
    """The project folder a store belongs to: the one holding its tmp/ folder."""
    parts = Path(STORE_DIR).parts
    return store_root.parents[len(parts) - 1] if store_root.parts[-len(parts) :] == parts else store_root.parent


def docker_exposure(store_root: Path) -> str | None:
    """A warning when a Docker build of the project would copy the store."""
    project = project_of(store_root)
    if not any((project / name).is_file() for name in ("Dockerfile", "Containerfile")):
        return None
    relative = store_root.relative_to(project).as_posix()
    pieces = relative.split("/")
    prefixes = ["/".join(pieces[: index + 1]) for index in range(len(pieces))]  # tmp, tmp/playsector
    ignore = project / ".dockerignore"
    lines = ignore.read_text(errors="replace").splitlines() if ignore.is_file() else []
    for line in lines:
        pattern = line.strip().lstrip("/").rstrip("/")
        if not pattern or pattern.startswith(("#", "!")):
            continue
        bare = pattern[3:] if pattern.startswith("**/") else pattern
        if any(fnmatch.fnmatchcase(prefix, pattern) or fnmatch.fnmatchcase(prefix, bare) for prefix in prefixes):
            return None
    return f"{project} has a Dockerfile: add `{relative}/` to {ignore}, or a build copies every session into the image"


SYNCED_FOLDER = re.compile(
    r"dropbox( \(.*\))?|onedrive( - .*)?|google ?drive(-.*)?|icloud ?drive|mobile documents|cloudstorage"
    r"|nextcloud|owncloud|pcloud drive|box sync",
    re.IGNORECASE,
)


def sync_exposure(store_root: Path) -> str | None:
    """A warning when the store seems to be inside a cloud-synced folder."""
    synced = [os.environ.get(name, "") for name in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")]
    for value in synced if IS_WINDOWS else []:
        if value and store_root.is_relative_to(Path(value)):
            return sync_warning(store_root, Path(value).name)
    for part in store_root.parts:
        if SYNCED_FOLDER.fullmatch(part):
            return sync_warning(store_root, part)
    return None


def sync_warning(store_root: Path, service: str) -> str:
    return (
        f"{store_root} seems to be inside a synced folder ({service}), which uploads its sign-ins. "
        "Keep sessions in a folder that is not synced: `init <folder>`, or set PLAYSECTOR_HOME"
    )


class Endpoint:
    def __init__(self, port: int, path: str, browser: str) -> None:
        self.port, self.path, self.browser = port, path, browser

    @property
    def http(self) -> str:
        return f"http://{LOOPBACK}:{self.port}"

    @property
    def ws(self) -> str:
        return f"ws://{LOOPBACK}:{self.port}{self.path}"


class Session:
    def __init__(self, store: Store, name: str) -> None:
        self.store, self.name = store, name
        self.dir = store.sessions / name
        self.profile = self.dir / "profile"
        self.meta_path = self.dir / "session.json"
        self.runtime_path = self.dir / "runtime.json"
        self.log_path = self.dir / "chrome.log"
        self._meta: dict[str, Any] | None = None

    @property
    def meta(self) -> dict[str, Any]:
        if self._meta is None:
            value = read_json(self.meta_path)
            if not isinstance(value, dict) or value.get("schema") != SCHEMA:
                raise UserError(f"{self.meta_path} is not a playsector {SCHEMA} file")
            if self.store.id is None or value.get("store") != self.store.id:
                raise UserError(
                    f"session {self.name!r} was not created in this session folder: it may have come with "
                    "the repository, so it is not used. Show the person the output of `trust`"
                )
            self._meta = value
        return self._meta

    def save(self) -> None:
        write_json(self.meta_path, self.meta)

    def harden(self, fix: bool = True) -> list[str]:
        notes = [harden_dir(self.dir, fix), harden_dir(self.profile, fix) if self.profile.is_dir() else None]
        notes += [harden_file(path, fix) for path in (self.meta_path, self.runtime_path, self.log_path)]
        return [note for note in notes if note]

    # -- liveness. Each launch gets a fresh browser id in its DevTools path. The
    # (port, path) pair comes from runtime.json, or from the "DevTools listening
    # on" line Chrome prints at startup into chrome.log. Neither is trusted
    # alone: the endpoint is live only if the profile is held by a running
    # browser AND the port answers with that same browser id.
    def candidates(self) -> list[tuple[int, str]]:
        found: list[tuple[int, str]] = []
        with contextlib.suppress(UserError):
            runtime = read_json(self.runtime_path)
            if (
                isinstance(runtime, dict)
                and isinstance(runtime.get("port"), int)
                and BROWSER_PATH_PATTERN.fullmatch(str(runtime.get("path", "")))
            ):
                found.append((runtime["port"], runtime["path"]))
        with contextlib.suppress(OSError):
            with open(self.log_path, "rb") as log:
                matches = DEVTOOLS_LINE.findall(log.read(256 * 1024))
            if matches:
                found.append((int(matches[-1][0]), matches[-1][1].decode("ascii")))
        return [pair for pair in dict.fromkeys(found) if 0 < pair[0] < 65536]

    def endpoint(self) -> Endpoint | None:
        if not self.profile_in_use():
            return None
        for port, path in self.candidates():
            version = http_json(port, "/json/version")
            if isinstance(version, dict) and str(version.get("webSocketDebuggerUrl", "")).endswith(path):
                return Endpoint(port, path, str(version.get("Browser", "")))
        return None

    def lock_owner(self) -> tuple[str, int] | None:
        """(host, pid) from Chrome's SingletonLock symlink (POSIX)."""
        try:
            target = os.readlink(self.profile / "SingletonLock")
        except OSError:
            return None
        host, _, pid = target.rpartition("-")
        return (host, int(pid)) if pid.isdigit() else None

    def profile_in_use(self) -> bool:
        """Whether some Chrome process holds this profile, with or without DevTools."""
        if IS_WINDOWS:
            lock = self.profile / "lockfile"
            if not lock.exists():
                return False
            try:
                descriptor = os.open(str(lock), os.O_RDWR)
            except PermissionError:
                return True  # Chrome holds it open without sharing.
            except OSError:
                return False
            os.close(descriptor)
            return False
        owner = self.lock_owner()
        if owner is None:
            return False
        host, pid = owner
        if host != socket.gethostname():
            return True  # Held by another machine (a shared or synced folder); never steal it.
        return pid_alive(pid)

    def browser_pid(self) -> int | None:
        if IS_WINDOWS:
            runtime = read_json(self.runtime_path) or {}
            pid = runtime.get("pid")
            return pid if isinstance(pid, int) and pid_alive(pid) else None
        owner = self.lock_owner()
        if owner and owner[0] == socket.gethostname() and pid_alive(owner[1]):
            return owner[1]
        return None

    def signin_record(self) -> dict[str, Any]:
        """What `signin` recorded about the last window, or {} if that window was
        opened for driving. The record stays when the person closes the window."""
        try:
            runtime = read_json(self.runtime_path)
        except UserError:
            return {}
        return runtime if isinstance(runtime, dict) and runtime.get("signin") is True else {}

    def signin_pid(self) -> int | None:
        """The pid of the browser `signin` started, while it still holds this
        profile. The pid comes from a file, so it must also hold the profile
        lock (POSIX) and carry this profile on its command line before anyone
        sends it a signal: a pid can belong to another program by now."""
        record = self.signin_record()
        pid, profile = record.get("pid"), record.get("profile")
        if not (isinstance(pid, int) and isinstance(profile, str) and self.profile_in_use()):
            return None
        if not IS_WINDOWS and self.lock_owner() != (socket.gethostname(), pid):
            return None
        return pid if runs_profile(pid, Path(profile)) else None

    def state(self) -> str:
        if self.endpoint():
            return "running"
        if self.signin_pid() is not None:
            return "signing-in"
        return "busy" if self.profile_in_use() else "stopped"

    def tabs(self, endpoint: Endpoint) -> list[dict[str, Any]]:
        listing = http_json(endpoint.port, "/json/list") or []
        return [
            {"url": redact_url(str(tab.get("url", "")))}
            for tab in listing
            if isinstance(tab, dict) and tab.get("type") == "page"
        ]

    def summary(self, endpoint: Endpoint | None = None, with_tabs: bool = False) -> dict[str, Any]:
        meta = self.meta
        if endpoint:
            state = "running"
        elif self.signin_pid() is not None:
            state = "signing-in"
        else:
            state = "busy" if self.profile_in_use() else "stopped"
        out: dict[str, Any] = {"session": self.name, "status": state}
        if endpoint:
            runtime = read_json(self.runtime_path) or {}
            out.update(
                {"endpoint": endpoint.http, "headless": bool(runtime.get("headless")), "browser": endpoint.browser}
            )
        for key in ("purpose", "account", "port", "last_opened"):
            if meta.get(key) not in (None, ""):
                out["pinned_port" if key == "port" else key] = meta[key]
        if endpoint and with_tabs:
            out["tabs"] = self.tabs(endpoint)
        if state == "signing-in":
            out["note"] = SIGNIN_NOTE
        if state == "busy":
            out["note"] = (
                "the profile is open in a browser without a DevTools endpoint (started by hand, or still shutting down)"
            )
        return out


def session_holding_port(store: Store, port: int) -> Session | None:
    for session in store.all():
        endpoint = session.endpoint()
        if endpoint and endpoint.port == port:
            return session
    return None


# --------------------------------------------------------------------------- launching and stopping


def browser_command(
    executable: Path,
    profile: Path,
    port: int | None,
    headless: bool,
    url: str,
    extra: list[str],
    restore: bool = False,
) -> list[str]:
    """Chrome's command line: the switches of a person's own launch script, plus
    the DevTools port, never 0 (see `free_port`). A sign-in window (port None)
    gets no port at all.
    `restore` reopens the last tabs, and with them Chrome keeps the cookies that
    otherwise end when it closes: some sites have no other sign-in cookie."""
    args = [str(executable), f"--user-data-dir={profile}"]
    if port is not None:
        args.append(f"--remote-debugging-port={port}")
    args += ["--no-first-run", "--no-default-browser-check", *extra]
    if restore:
        args.append("--restore-last-session")
    if headless:
        args.append("--headless=new")
    return [*args, "--", url]


def prepare_launch(session: Session, headless: bool, extra: list[str]) -> tuple[str, Path]:
    """The checks before any start of a session's browser. Returns (channel, executable)."""
    meta = session.meta
    channel, executable = find_browser(meta.get("channel"), meta.get("browser_path"))
    problem = display_problem(headless)
    if problem:
        raise UserError(problem)
    if platform_key() == "linux" and hasattr(os, "geteuid") and os.geteuid() == 0 and "--no-sandbox" not in extra:
        raise UserError(
            "Chrome does not run as root with its sandbox. Run as a regular user "
            "(recommended), or pass --chrome-arg=--no-sandbox if you accept the risk"
        )
    session.profile.mkdir(mode=0o700, parents=True, exist_ok=True)
    session.harden()
    for stale in (session.profile / "DevToolsActivePort", session.runtime_path):
        with contextlib.suppress(FileNotFoundError):
            stale.unlink()  # left by an earlier launch; no browser holds this profile now
    return channel, executable


def start_browser(session: Session, args: list[str]) -> subprocess.Popen[bytes]:
    log = os.fdopen(os.open(str(session.log_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb")
    try:
        options: dict[str, Any] = {
            "stdin": subprocess.DEVNULL,
            "stdout": log,
            "stderr": log,
            "cwd": str(session.dir),
            "close_fds": True,
        }
        if IS_WINDOWS:
            options["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        else:
            options["start_new_session"] = True  # outlive this command and the agent's shell
        return subprocess.Popen(args, **options)
    finally:
        log.close()


def launch(
    session: Session, port: int, headless: bool, url: str, extra: list[str], timeout: float, restore: bool = False
) -> Endpoint:
    """Start the session's browser for driving, on `port`, or on any free port if that is 0."""
    meta = session.meta
    channel, executable = prepare_launch(session, headless, extra)

    def start() -> subprocess.Popen[bytes]:
        chosen = port or free_port()
        return start_browser(
            session, browser_command(executable, session.profile, chosen, headless, url, extra, restore)
        )

    process = start()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        endpoint = session.endpoint()
        if endpoint:
            write_json(
                session.runtime_path,
                {
                    "pid": process.pid,
                    "port": endpoint.port,
                    "path": endpoint.path,
                    "headless": headless,
                    "started": now_iso(),
                    "channel": channel,
                    "executable": str(executable),
                },
            )
            meta.update({"channel": channel, "last_opened": now_iso()})
            session.save()
            return endpoint
        if process.poll() is not None and not session.profile_in_use():
            raise UserError(
                f"the browser exited during startup (code {process.returncode}). "
                f"Last lines of {session.log_path}:\n{log_tail(session.log_path)}"
            )
        if port_was_taken(session):
            discard(process)
            if port:
                raise UserError(f"port {port} is used by another program. Choose another --port or 'auto'")
            process = start()  # another program was faster: try the next free port
        time.sleep(0.2)
    raise UserError(f"the browser did not open its DevTools endpoint within {timeout:.0f}s. See {session.log_path}")


def port_was_taken(session: Session) -> bool:
    """Whether the browser just started says it could not listen on its port."""
    try:
        return PORT_TAKEN.search(session.log_path.read_bytes()) is not None
    except OSError:
        return False


def discard(process: subprocess.Popen[bytes]) -> None:
    """End a browser that this command started a moment ago."""
    quit_browser(process.pid)
    try:
        process.wait(5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(5)


#: What `signin` and `status` say about a sign-in window.
SIGNIN_NOTE = (
    "open for the person to sign in, in a window without a DevTools port, so no driver can attach. "
    "When they are done, `open` closes this window and reopens the session for driving"
)
NO_SIGNIN_DISPLAY = (
    "signing in needs a browser window, and no display is available here. Run signin in a desktop session"
)


def launch_signin(
    session: Session, url: str, extra: list[str], timeout: float, headless: bool = False, restore: bool = False
) -> int:
    """Start the session's browser for the person to sign in: an ordinary window
    with no DevTools port, so no driver can attach and no program can read what
    they type. Returns the browser's pid. `headless` is for tests only."""
    if not headless and display_problem(False):
        raise UserError(NO_SIGNIN_DISPLAY)
    meta = session.meta
    channel, executable = prepare_launch(session, headless, extra)
    process = start_browser(session, browser_command(executable, session.profile, None, headless, url, extra, restore))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if session.profile_in_use():
            # The process that holds the profile lock; on Windows, the chrome.exe started here.
            owner = None if IS_WINDOWS else session.lock_owner()
            pid = owner[1] if owner else process.pid
            write_json(
                session.runtime_path,
                {
                    "pid": pid,
                    "signin": True,
                    "profile": str(session.profile),
                    "headless": headless,
                    "started": now_iso(),
                    "channel": channel,
                    "executable": str(executable),
                },
            )
            meta.update({"channel": channel, "last_opened": now_iso()})
            session.save()
            return pid
        if process.poll() is not None:
            raise UserError(
                f"the browser exited during startup (code {process.returncode}). "
                f"Last lines of {session.log_path}:\n{log_tail(session.log_path)}"
            )
        time.sleep(0.2)
    raise UserError(f"the browser did not start within {timeout:.0f}s. See {session.log_path}")


def close_signin(session: Session, pid: int, timeout: float, force: bool) -> dict[str, Any]:
    """Quit the browser of a sign-in window as its own menu does. Chrome saves
    the new sign-in on its way out."""
    method = "quit"
    # Chrome ignores the request in the first moments after its start.
    with contextlib.suppress(FileNotFoundError):
        time.sleep(min(2.0, max(0.0, session.runtime_path.stat().st_mtime + 2 - time.time())))
    quit_browser(pid)
    if not wait_stopped(session, timeout, pid):
        if not force:
            raise UserError(
                f"the sign-in window of {session.name} (pid {pid}) did not close. "
                "Ask the person to close it, or run `stop` with --force"
            )
        method = "kill"
        terminate(pid, hard=True)
        if not wait_stopped(session, 10, pid):
            raise UserError(f"{session.name} (pid {pid}) is still running")
    with contextlib.suppress(FileNotFoundError):
        session.runtime_path.unlink()
    return {"session": session.name, "stopped": True, "method": method}


def log_tail(path: Path, lines: int = 12) -> str:
    try:
        text = path.read_bytes()[-4000:].decode("utf-8", errors="replace")
    except OSError:
        return "(no log)"
    return "\n".join(text.strip().splitlines()[-lines:]) or "(empty log)"


def stop(session: Session, timeout: float, force: bool) -> dict[str, Any]:
    endpoint = session.endpoint()
    if endpoint is None:
        signin = session.signin_pid()
        if signin is not None:
            return close_signin(session, signin, timeout, force)
        if session.profile_in_use():
            raise UserError(
                f"{session.name} is open in a browser that playsector did not start "
                "(no DevTools endpoint). Close that window yourself"
            )
        with contextlib.suppress(FileNotFoundError):
            session.runtime_path.unlink()
        return {"session": session.name, "stopped": False, "note": "it was not running"}
    pid = session.browser_pid()
    method = "Browser.close"
    try:
        with CDP(endpoint.ws, timeout=5) as cdp:
            cdp.call("Browser.close")
    except (CDPError, OSError):
        pass  # It may close before answering. The wait below decides.
    if not wait_stopped(session, timeout, pid):
        if pid is None:
            raise UserError(f"{session.name} did not stop within {timeout:.0f}s and its process is unknown")
        method = "terminate"
        terminate(pid, hard=False)
        if not wait_stopped(session, 10, pid):
            if not force:
                raise UserError(f"{session.name} (pid {pid}) did not stop. Retry with --force to kill it")
            method = "kill"
            terminate(pid, hard=True)
            if not wait_stopped(session, 10, pid):
                raise UserError(f"{session.name} (pid {pid}) is still running")
    with contextlib.suppress(FileNotFoundError):
        session.runtime_path.unlink()
    return {"session": session.name, "stopped": True, "method": method}


def wait_stopped(session: Session, timeout: float, pid: int | None) -> bool:
    """Wait until the browser has let go of the profile and its process has
    ended. It gives up the profile lock first and may still be saving cookies
    then, so a browser started at that moment could miss a new sign-in."""

    def stopped() -> bool:
        return not session.profile_in_use() and (pid is None or not pid_alive(pid))

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if stopped():
            return True
        time.sleep(0.2)
    return stopped()


def quit_browser(pid: int) -> None:
    """Ask a browser to quit and to save everything first. On Linux, SIGTERM
    would not do: Chrome takes it for the end of the desktop session and exits
    at once, which can lose a sign-in from the last half minute. SIGINT quits it
    as its menu does. Windows can only ask the window to close, like the X in its
    corner. Chrome then drops the cookies that end with the browser."""
    if IS_WINDOWS:
        terminate(pid, hard=False)
        return
    with contextlib.suppress(ProcessLookupError):
        os.kill(pid, signal.SIGINT)


def terminate(pid: int, hard: bool) -> None:
    if IS_WINDOWS:
        taskkill = Path(os.environ.get("SYSTEMROOT") or r"C:\Windows") / "System32" / "taskkill.exe"
        # Child processes (/T) only in a kill. They have no window that could take a
        # close request, and taskkill leaves a process running if its children stay.
        command = [str(taskkill), "/PID", str(pid)] + (["/T", "/F"] if hard else [])
        subprocess.run(command, capture_output=True, check=False)
        return
    with contextlib.suppress(ProcessLookupError):
        os.kill(pid, signal.SIGKILL if hard else signal.SIGTERM)


# --------------------------------------------------------------------------- storage state


def cookie_matches(cookie_domain: str, hosts: set[str]) -> bool:
    domain = cookie_domain.lstrip(".").lower()
    return any(host == domain or host.endswith("." + domain) or domain.endswith("." + host) for host in hosts)


def to_playwright_cookie(cookie: dict[str, Any]) -> dict[str, Any]:
    expires = cookie.get("expires", -1)
    return {
        "name": cookie["name"],
        "value": cookie["value"],
        "domain": cookie["domain"],
        "path": cookie.get("path", "/"),
        "expires": -1 if cookie.get("session") or not isinstance(expires, (int, float)) or expires <= 0 else expires,
        "httpOnly": bool(cookie.get("httpOnly")),
        "secure": bool(cookie.get("secure")),
        "sameSite": cookie.get("sameSite") if cookie.get("sameSite") in ("Strict", "Lax", "None") else "Lax",
    }


def to_cdp_cookie(cookie: dict[str, Any]) -> dict[str, Any] | None:
    if not all(isinstance(cookie.get(key), str) for key in ("name", "value", "domain")):
        return None
    out: dict[str, Any] = {
        "name": cookie["name"],
        "value": cookie["value"],
        "domain": cookie["domain"],
        "path": cookie.get("path") if isinstance(cookie.get("path"), str) else "/",
        "secure": bool(cookie.get("secure")),
        "httpOnly": bool(cookie.get("httpOnly")),
    }
    if cookie.get("sameSite") in ("Strict", "Lax", "None"):
        out["sameSite"] = cookie["sameSite"]
    expires = cookie.get("expires")
    if isinstance(expires, (int, float)) and expires > 0:
        out["expires"] = expires
    return out


def cookie_overview(cookies: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per-domain counts and expiry. Never values."""
    domains: dict[str, dict[str, Any]] = {}
    for cookie in cookies:
        entry = domains.setdefault(cookie["domain"], {"domain": cookie["domain"], "cookies": 0, "names": []})
        entry["cookies"] += 1
        if len(entry["names"]) < 12:
            entry["names"].append(cookie["name"])
        expires = cookie.get("expires", -1)
        if isinstance(expires, (int, float)) and expires > 0:
            stamp = datetime.datetime.fromtimestamp(expires, datetime.timezone.utc).date().isoformat()
            entry["expires_last"] = max(entry.get("expires_last", stamp), stamp)
        else:
            entry["session_cookies"] = entry.get("session_cookies", 0) + 1
    return sorted(domains.values(), key=lambda item: item["domain"].lstrip("."))


def running_endpoint(session: Session) -> Endpoint:
    endpoint = session.endpoint()
    if endpoint is None:
        if session.signin_pid() is not None:
            raise UserError(
                f"{session.name} is open for the person to sign in. Wait until they are done, "
                f"then run `open {session.name}`"
            )
        raise UserError(f"{session.name} is not running. Start it first with `open {session.name}`")
    return endpoint


# --------------------------------------------------------------------------- commands


def emit(value: Any) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def resolve(args: argparse.Namespace) -> tuple[Path | None, str]:
    if args.home:
        return args.home, "--home"
    return find_store(Path.cwd())


def current_store(args: argparse.Namespace) -> Store | None:
    """The session store for this command, or None when none applies. Refuses
    a folder there that this user did not create on this machine."""
    root, source = resolve(args)
    if root is None:
        return None
    store = Store(root, source)
    if store.exists():
        store.check()
    return store


def store_of(args: argparse.Namespace) -> Store:
    store = current_store(args)
    if store is None:
        raise UserError(unclear_message(Path.cwd()))
    return store


def cmd_list(args: argparse.Namespace) -> None:
    store = current_store(args)
    if store is None:
        here = Path.cwd().absolute()
        options = [str(here / STORE_DIR)] if general_folder(here) else []
        emit({"home": None, "sessions": [], "note": unclear_message(here), "options": options})
        return
    sessions = []
    for session in store.all():
        try:
            sessions.append(session.summary(session.endpoint()))
        except UserError as error:
            sessions.append({"session": session.name, "status": "unreadable", "note": str(error)})
    out: dict[str, Any] = {"home": str(store.root), "source": store.source, "sessions": sessions}
    if not store.exists():
        out["note"] = f"no sessions yet. The first `create` makes {store.root}, which git ignores"
    ignored = store.foreign()
    if ignored:
        out["ignored"] = ignored
        out["note"] = "these session folders were not created in this store and are not used. See `trust`"
    emit(out)


def cmd_create(args: argparse.Namespace) -> None:
    store = store_of(args)
    warnings = check_flags(args.chrome_arg)
    channel, executable = find_browser(args.channel, args.browser_path)
    warnings += browser_warnings(executable)
    with store.locked():
        session = Session(store, args.name)
        if session.dir.exists():
            raise UserError(f"session {args.name!r} already exists")
        session.dir.mkdir(mode=0o700)
        session.profile.mkdir(mode=0o700)
        root = git_root(Path.cwd())
        session._meta = {
            "schema": SCHEMA,
            "store": store.id,
            "name": args.name,
            "purpose": args.purpose or "",
            "account": args.account or "",
            "created": now_iso(),
            "last_opened": None,
            "channel": channel,
            "browser_path": args.browser_path and str(Path(args.browser_path).expanduser().absolute()),
            "port": args.port,
            "headless": bool(args.headless),
            "chrome_args": args.chrome_arg,
            "project": str(root or Path.cwd()),
        }
        session.save()
    out = {
        "created": args.name,
        "home": str(store.root),
        "directory": str(session.dir),
        "browser": str(executable),
        "channel": channel,
    }
    if store.created:
        out["note"] = f"made {store.root} to keep sessions; git ignores it. Tell the person where sessions are kept"
    if warnings or store.notes:
        out["warnings"] = warnings + store.notes
    out["next"] = (
        f"run `open {args.name} <url>`. If the site needs a sign-in, do it in that window: you, if the person gave you "
        "the login, or else the person"
    )
    emit(out)


def cmd_open(args: argparse.Namespace) -> None:
    store = store_of(args)
    with store.locked():
        session = store.get(args.name)
        meta = session.meta
        extra = list(meta.get("chrome_args") or []) + list(args.chrome_arg)
        warnings = check_flags(extra) + session.harden() + store.notes
        endpoint = session.endpoint()
        if endpoint:
            if args.port and args.port != endpoint.port:
                raise UserError(
                    f"{session.name} is running on port {endpoint.port}. Stop it first to move it to port {args.port}"
                )
            runtime = read_json(session.runtime_path) or {}
            if args.headless is not None and bool(runtime.get("headless")) != args.headless:
                warnings.append(
                    f"kept the running browser ({'headless' if runtime.get('headless') else 'headed'}); "
                    "stop it first to change the mode"
                )
            if args.url != "about:blank":
                with CDP(endpoint.ws) as cdp:
                    cdp.call("Target.createTarget", {"url": args.url})
            out = session.summary(endpoint, with_tabs=True)
            out["reused"] = True
        else:
            signin = session.signin_pid()
            after_signin = bool(session.signin_record())  # also when the person closed the window
            if signin is not None:
                close_signin(session, signin, args.timeout, force=False)
            elif session.profile_in_use():
                raise UserError(
                    f"{session.name}'s profile is open in another browser process without a "
                    "DevTools endpoint. Close that window, then open the session again"
                )
            port = args.port if args.port is not None else (meta.get("port") or 0)
            if port:
                holder = session_holding_port(store, port)
                if holder is not None:
                    if not args.replace:
                        raise UserError(
                            f"port {port} is used by session {holder.name!r}. "
                            f"Stop it, or pass --replace to stop it and open {session.name} there"
                        )
                    warnings.append(f"stopped {holder.name} to free port {port}")
                    stop(holder, timeout=20, force=False)
                elif port_open(port):
                    raise UserError(f"port {port} is used by another program. Choose another --port or 'auto'")
            headless = meta.get("headless", False) if args.headless is None else args.headless
            executable = find_browser(meta.get("channel"), meta.get("browser_path"))[1]
            warnings += browser_warnings(executable)
            endpoint = launch(session, port, headless, args.url, extra, args.timeout, restore=after_signin)
            out = session.summary(endpoint, with_tabs=True)
            out["reused"] = False
            if signin is not None:
                out["closed_signin_window"] = True
        out["verify"] = (
            f"confirm on the page that the signed-in identity is {meta['account']!r} before acting"
            if meta.get("account")
            else "no account recorded: read on the page who is signed in, then record it with "
            f"`set {session.name} --account ...`"
        )
        out["if_signed_out"] = (
            "sign in in this window: you, once, with a login the person gave you (`submit-password`), or else the "
            "person, who leaves it open. Leave CAPTCHAs, 2-step codes and pages such as Google's to them. If the site "
            f"refuses the browser, do not try again: run `signin {session.name} <url>` and let the person sign in there"
        )
        if warnings:
            out["warnings"] = warnings
    emit(out)


def cmd_signin(args: argparse.Namespace) -> None:
    store = store_of(args)
    with store.locked():
        session = store.get(args.name)
        extra = list(session.meta.get("chrome_args") or [])
        warnings = check_flags(extra) + session.harden() + store.notes
        if display_problem(False):
            raise UserError(NO_SIGNIN_DISPLAY)
        reused = False
        restore = bool(session.signin_record())  # an earlier sign-in window, closed by the person
        if session.endpoint():
            restore = True
            stop(session, timeout=20, force=False)
            warnings.append(
                "stopped the running browser so it reopens without a DevTools port; attached drivers were disconnected"
            )
        elif session.signin_pid() is not None:
            reused = True
        elif session.profile_in_use():
            raise UserError(
                f"{session.name}'s profile is open in another browser process without a "
                "DevTools endpoint. Close that window, then run signin again"
            )
        if not reused:
            warnings += browser_warnings(find_browser(session.meta.get("channel"), session.meta.get("browser_path"))[1])
            launch_signin(session, args.url, extra, args.timeout, restore=restore)
        out = session.summary()
        out["reused"] = reused
        out["next"] = (
            "Tell the person to sign in in the window that opened, to leave it open, and to tell you when they are "
            f"done. Then run `open {session.name}`: it closes the window and reopens the session, signed in, for "
            "driving"
        )
        if warnings:
            out["warnings"] = warnings
    emit(out)


def cmd_status(args: argparse.Namespace) -> None:
    if args.name:
        session = store_of(args).get(args.name)
        out = session.summary(session.endpoint(), with_tabs=True)
        runtime = read_json(session.runtime_path) or {}
        if out["status"] in ("running", "signing-in") and runtime.get("pid"):
            out["pid"] = runtime["pid"]
        emit(out)
        return
    store = current_store(args)
    if store is None:
        emit({"home": None, "running": [], "note": unclear_message(Path.cwd())})
        return
    running = []
    for session in store.all():
        endpoint = session.endpoint()
        if endpoint:
            running.append(session.summary(endpoint, with_tabs=True))
        elif session.signin_pid() is not None:
            running.append(session.summary())
    emit({"home": str(store.root), "running": running})


def cmd_stop(args: argparse.Namespace) -> None:
    store = store_of(args)
    if bool(args.name) == bool(args.all):
        raise UserError("name one session, or pass --all")
    with store.locked():
        if args.name:
            sessions = [store.get(args.name)]
        else:
            sessions = [s for s in store.all() if s.endpoint() or s.signin_pid() is not None]
        emit({"results": [stop(session, args.timeout, args.force) for session in sessions]})


def cmd_set(args: argparse.Namespace) -> None:
    store = store_of(args)
    with store.locked():
        session = store.get(args.name)
        meta = session.meta
        changed = []
        for key in ("purpose", "account"):
            value = getattr(args, key)
            if value is not None:
                meta[key] = value
                changed.append(key)
        if args.port is not None:
            meta["port"] = args.port or None
            changed.append("port")
        if args.headless is not None:
            meta["headless"] = args.headless
            changed.append("headless")
        if args.channel or args.browser_path:
            channel, executable = find_browser(args.channel, args.browser_path)
            meta["channel"] = channel
            meta["browser_path"] = args.browser_path and str(executable.absolute())
            changed.append("browser")
        if args.clear_chrome_args or args.chrome_arg:
            check_flags(args.chrome_arg)
            meta["chrome_args"] = list(args.chrome_arg)
            changed.append("chrome_args")
        if not changed:
            raise UserError("nothing to change")
        session.save()
    emit(
        {
            "session": session.name,
            "changed": changed,
            "applies": "the next time the session starts"
            if any(key in changed for key in ("port", "headless", "browser", "chrome_args"))
            else "now",
        }
    )


def cmd_remove(args: argparse.Namespace) -> None:
    store = store_of(args)
    if not args.yes:
        raise UserError("removing a session deletes its sign-ins for good. Confirm with the person, then pass --yes")
    with store.locked():
        session = store.get(args.name)
        if session.profile_in_use():
            raise UserError(f"{session.name} is running. Stop it first")
        target = session.dir
        if target.is_symlink() or target.resolve().parent != store.sessions.resolve():
            raise UserError(f"refusing to delete {target}: it is not a session folder of this store")

        def retry_writable(function: Callable[[str], object], path: str, _error: object) -> None:
            os.chmod(path, stat.S_IWRITE)  # Windows: read-only files in the profile
            function(path)

        # On Windows, helper processes of a browser that just closed can hold
        # profile files open for a moment; retry for a few seconds.
        deadline = time.monotonic() + 15
        while True:
            try:
                if sys.version_info >= (3, 12):
                    shutil.rmtree(target, onexc=retry_writable)
                else:
                    shutil.rmtree(target, onerror=retry_writable)
                break
            except PermissionError:
                if not IS_WINDOWS or time.monotonic() > deadline:
                    raise
                time.sleep(0.5)
    emit({"removed": args.name})


def cmd_inspect(args: argparse.Namespace) -> None:
    store = store_of(args)
    session = store.get(args.name)
    endpoint = running_endpoint(session)
    with CDP(endpoint.ws) as cdp:
        cookies = cdp.call("Storage.getCookies").get("cookies", [])
    if args.domain:
        cookies = [c for c in cookies if cookie_matches(c.get("domain", ""), {args.domain.lower()})]
    emit(
        {
            "session": session.name,
            "cookies": len(cookies),
            "domains": cookie_overview(cookies),
            "note": "names and expiry only; values are never printed",
        }
    )


def piped_password() -> str:
    """The password on stdin. It is never printed, not even in an error."""
    if sys.stdin.isatty():
        raise UserError("pipe the password in: <command that prints only the password> | sessions.py submit-password …")
    try:
        value = sys.stdin.buffer.read(64 * 1024).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise UserError("the input is not UTF-8 text") from None
    value = re.sub(r"\r?\n\Z", "", value)
    if not value:
        raise UserError("nothing came in on stdin: check the command that prints the password")
    if any(ord(character) < 32 for character in value):
        raise UserError("the input is more than one line: pipe in only the password")
    return value


def tab_with_field(
    cdp: CDP, endpoint: Endpoint, name: str, origin: str, selector: str, timeout: float
) -> tuple[str, str]:
    """Attach to the tab of `origin` that shows the one field to type in, once it does.
    Returns the DevTools session and the id of the tab."""
    deadline = time.monotonic() + timeout
    problem = ""
    while True:
        problem = (
            f"no tab of {name} is on {origin}. Open the site's sign-in page. If that is on another address, make sure "
            "the login is for that address before you change --origin"
        )
        for listed in http_json(endpoint.port, "/json/list") or []:  # the tab used last comes first
            if listed.get("type") != "page" or origin_of(str(listed.get("url", ""))) != origin:
                continue
            problem = f"no visible field matches {selector!r} on {origin}. Choose the password field with --field"
            tab = cdp.call("Target.attachToTarget", {"targetId": listed["id"], "flatten": True})["sessionId"]
            count = 0
            with contextlib.suppress(CDPError):  # the page is still loading
                count = find_field(cdp, tab, origin, selector)[0]
            if count == 1:
                return tab, listed["id"]
            if count:
                raise UserError(f"{count} visible fields match {selector!r} on {origin}. Choose one with --field")
            with contextlib.suppress(CDPError):
                cdp.call("Target.detachFromTarget", {"sessionId": tab})
        if time.monotonic() > deadline:
            raise UserError(problem)
        time.sleep(0.25)


def cmd_submit_password(args: argparse.Namespace) -> None:
    store = store_of(args)
    session = store.get(args.name)
    host = urllib.parse.urlsplit(args.origin).hostname or ""
    if not args.origin.startswith("https://") and host not in LOOPBACK_NAMES and not host.endswith(".localhost"):
        raise UserError(f"{args.origin} is not HTTPS: anyone on the way could read the password")
    password = piped_password()
    endpoint = running_endpoint(session)
    page = (args.origin, args.field)
    with CDP(endpoint.ws) as cdp:
        tab, target = tab_with_field(cdp, endpoint, session.name, *page, args.timeout)
        # Pages act on a field only while they believe that they have the focus.
        cdp.call("Emulation.setFocusEmulationEnabled", {"enabled": True}, session=tab)
        find_field(cdp, tab, *page, select=True)
        cdp.call("Input.insertText", {"text": password}, session=tab)
        if find_field(cdp, tab, *page) != (1, len(password.encode("utf-16-le")) // 2):
            raise UserError("the page did not take the password as it is, so it was not submitted. Reload the page")
        time.sleep(0.3)  # many pages enable their button only when they have seen a password
        enter = {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"}
        with contextlib.suppress(CDPError):  # the page may be gone before it answers
            for event in ("keyDown", "keyUp"):
                cdp.call("Input.dispatchKeyEvent", {"type": event, **enter}, session=tab)
        left, deadline = True, time.monotonic() + args.timeout
        while left and time.monotonic() < deadline:
            time.sleep(0.25)
            try:
                left = find_field(cdp, tab, *page)[1] > 0
            except CDPError:  # between two pages, or a sign-in popup that has closed
                left = any(listed.get("id") == target for listed in http_json(endpoint.port, "/json/list") or [])
    out = {"session": session.name, "submitted": True, "still_in_page": left, "tabs": session.tabs(endpoint)}
    out["next"] = (
        "the password is still in the page, so the site has not taken it: an error, a CAPTCHA or a slow page. Look "
        "with a screenshot: a snapshot shows the password, and playwright-cli saves one after most commands"
        if left
        else "read on the page who is signed in. If the site rejected the login, stop and tell the person"
    )
    emit(out)


def default_state_path(session: Session) -> Path:
    return session.dir / "state.json"


def cmd_export_state(args: argparse.Namespace) -> None:
    store = store_of(args)
    session = store.get(args.name)
    endpoint = running_endpoint(session)
    out_path = Path(args.out).expanduser().absolute() if args.out else default_state_path(session)
    if out_path.exists() and not args.force and args.out:
        raise UserError(f"{out_path} exists. Pass --force to replace it")
    if not out_path.parent.is_dir():
        raise UserError(f"folder {out_path.parent} does not exist")
    ensure_not_committable(out_path)
    origins = list(dict.fromkeys(args.origin))
    with CDP(endpoint.ws) as cdp:
        if not origins:
            targets = cdp.call("Target.getTargets").get("targetInfos", [])
            origins = list(
                dict.fromkeys(o for o in (origin_of(t.get("url", "")) for t in targets if t.get("type") == "page") if o)
            )
        every = cdp.call("Storage.getCookies").get("cookies", [])
        cookies = [c for c in every if not c.get("partitionKey")]
        partitioned = len(every) - len(cookies)
        if not args.all_cookies:
            hosts = {urllib.parse.urlsplit(o).hostname or "" for o in origins}
            if not hosts:
                raise UserError(
                    "no origin to export. Pass --origin https://the.site (repeatable), "
                    "open the site in the session, or pass --all-cookies"
                )
            cookies = [c for c in cookies if cookie_matches(c.get("domain", ""), hosts)]
        states = []
        for origin in origins:
            with blank_origin_page(cdp, origin) as page:
                items = json.loads(evaluate(cdp, page, READ_LOCAL_STORAGE))
            if items:
                states.append({"origin": origin, "localStorage": items})
    state = {"cookies": [to_playwright_cookie(c) for c in cookies], "origins": states}
    write_json(out_path, state)
    out: dict[str, Any] = {
        "session": session.name,
        "path": str(out_path),
        "cookies": len(state["cookies"]),
        "domains": sorted({c["domain"] for c in state["cookies"]}),
        "origins": [{"origin": s["origin"], "localStorage_keys": len(s["localStorage"])} for s in states],
        "note": "this file holds live credentials: keep it private, out of git and out of the chat",
    }
    if partitioned:
        out["skipped_partitioned_cookies"] = partitioned
    expiring = [c["expires"] for c in state["cookies"] if c["expires"] > 0]
    if expiring:
        out["first_cookie_expiry"] = (
            datetime.datetime.fromtimestamp(min(expiring), datetime.timezone.utc).replace(microsecond=0).isoformat()
        )
    emit(out)


def cmd_import_state(args: argparse.Namespace) -> None:
    store = store_of(args)
    session = store.get(args.name)
    endpoint = running_endpoint(session)
    source = Path(args.file).expanduser()
    state = read_json(source)
    if (
        not isinstance(state, dict)
        or not isinstance(state.get("cookies", []), list)
        or not isinstance(state.get("origins", []), list)
    ):
        raise UserError(f"{source} is not a Playwright storage state file")
    warnings = []
    if not IS_WINDOWS and stat.S_IMODE(source.stat().st_mode) & 0o077:
        warnings.append(f"{source} is readable by other users; restrict it with chmod 600")
    wanted = set(args.origin)
    cookies = [c for c in (to_cdp_cookie(c) for c in state.get("cookies", []) if isinstance(c, dict)) if c]
    if wanted:
        hosts = {urllib.parse.urlsplit(o).hostname or "" for o in wanted}
        cookies = [c for c in cookies if cookie_matches(c["domain"], hosts)]
    origins = []
    for entry in state.get("origins", []):
        origin = origin_of(entry.get("origin", "")) if isinstance(entry, dict) else None
        items = entry.get("localStorage") if origin else None
        if origin and isinstance(items, list) and (not wanted or origin in wanted):
            pairs = [
                [i["name"], i["value"]]
                for i in items
                if isinstance(i, dict) and isinstance(i.get("name"), str) and isinstance(i.get("value"), str)
            ]
            origins.append((origin, pairs))
    with CDP(endpoint.ws) as cdp:
        if cookies:
            cdp.call("Storage.setCookies", {"cookies": cookies})
        for origin, pairs in origins:
            with blank_origin_page(cdp, origin) as page:
                evaluate(
                    cdp,
                    page,
                    f"(() => {{ for (const [k, v] of {json.dumps(pairs)}) "
                    "localStorage.setItem(k, v); return true; })()",
                )
    out: dict[str, Any] = {
        "session": session.name,
        "cookies": len(cookies),
        "origins": [{"origin": o, "localStorage_keys": len(p)} for o, p in origins],
        "next": "reload open tabs of these sites to use the imported state",
    }
    if warnings:
        out["warnings"] = warnings
    emit(out)


def other_users() -> int:
    """How many other regular user accounts have processes here (POSIX)."""
    me = os.geteuid() if hasattr(os, "geteuid") else -1
    uids: set[int] = set()
    if Path("/proc/self/status").exists():
        for entry in Path("/proc").iterdir():
            if entry.name.isdigit():
                with contextlib.suppress(OSError, ValueError, IndexError):
                    for line in (entry / "status").read_text().splitlines():
                        if line.startswith("Uid:"):
                            uids.add(int(line.split()[1]))
                            break
        floor = 1000
    elif sys.platform == "darwin" and Path("/bin/ps").is_file():
        listing = subprocess.run(["/bin/ps", "-axo", "uid="], capture_output=True, text=True, check=False).stdout
        uids = {int(value) for value in listing.split() if value.isdigit()}
        floor = 501
    else:
        return 0
    return len({uid for uid in uids if uid >= floor and uid not in (me, 65534)})


def cookie_encryption(profile: Path) -> str | None:
    """Linux only: which key protects this profile's cookies, from the 3-byte
    version prefix of stored values (the values themselves are not read)."""
    if platform_key() != "linux":
        return None
    try:
        import sqlite3
    except ImportError:
        return None
    for candidate in (profile / "Default" / "Network" / "Cookies", profile / "Default" / "Cookies"):
        if candidate.exists():
            try:
                uri = f"{candidate.as_uri()}?mode=ro&immutable=1"
                with contextlib.closing(sqlite3.connect(uri, uri=True)) as db:
                    rows = db.execute("SELECT DISTINCT substr(encrypted_value, 1, 3) FROM cookies LIMIT 5").fetchall()
            except sqlite3.Error:
                return None
            prefixes = {bytes(row[0]) for row in rows if row[0]}
            if b"v11" in prefixes:
                return "keyring"
            if b"v10" in prefixes:
                return "basic"
            return None
    return None


def cmd_init(args: argparse.Namespace) -> None:
    here = Path.cwd()
    if args.folder:
        folder = Path(args.folder).expanduser().absolute()
        if not folder.is_dir():
            raise UserError(f"{folder} is not an existing folder")
        root, source = folder / STORE_DIR, "init"
    else:
        found, source = resolve(args)
        if found is None:
            raise UserError(unclear_message(here))
        root = found
    store = Store(root, source).ensure()
    out: dict[str, Any] = {"home": str(store.root), "created": store.created, "sessions": store.names()}
    used, used_source = resolve(args)
    if used is not None and Store(used).root == store.root:
        if store.created:
            out["note"] = f"sessions are kept in {store.root}; git ignores it"
    elif used_source == "PLAYSECTOR_HOME":
        out["note"] = f"PLAYSECTOR_HOME is set to {used}, so commands use that folder, not this one"
    else:
        reach = "" if git_root(store.root.parent) else ", outside git repositories"
        out["note"] = (
            f"commands run in {here} use {used or 'no session folder'}, not this one. This one is used in "
            f"{store.root.parent} and the folders below it{reach}. Elsewhere, pass --home {store.root}"
        )
    if store.notes:
        out["warnings"] = store.notes
    emit(out)


def cmd_trust(args: argparse.Namespace) -> None:
    root, source = resolve(args)
    if root is None:
        raise UserError(unclear_message(Path.cwd()))
    store = Store(root, source)
    if store.root.is_symlink() or not store.root.is_dir():
        raise UserError(f"{store.root} is not a session folder")
    harden_dir(store.root, fix=False)  # refuses a folder that belongs to another user
    tracked = tracked_files(store.root)
    if tracked:
        raise UserError(tracked_message(store.root, tracked))
    trusted = store.trusted()
    review = []
    for name, own in store.scan():
        if trusted and own:
            continue
        entry: dict[str, Any] = {"session": name}
        try:
            meta = read_json(store.sessions / name / "session.json")
        except UserError:
            meta = None
        if not isinstance(meta, dict) or meta.get("schema") != SCHEMA:
            entry["problem"] = "not a playsector session file; it stays unused"
        else:
            for key in ("channel", "browser_path", "chrome_args", "port", "headless"):
                entry[key] = meta.get(key)
            entry["extensions"] = extensions_in(store.sessions / name / "profile")
        review.append(entry)
    if trusted and not review:
        emit({"home": str(store.root), "trusted": True, "note": "nothing to review"})
        return
    if not args.yes:
        emit(
            {
                "home": str(store.root),
                "trusted": trusted,
                "review": review,
                "next": "show this to the person. Only if they made this folder and accept these browsers, "
                "switches and extensions, run `trust --yes`",
            }
        )
        return
    # Never adopt an id that came with the folder: its author could have planted the same id elsewhere.
    store_id = store.id if trusted and store.id else secrets.token_hex(16)
    with file_lock(store.root / ".lock"):
        if not trusted:
            write_json(store.id_path, {"schema": SCHEMA, "id": store_id, "created": now_iso()})
        stamped = []
        for name, own in store.scan():
            path = store.sessions / name / "session.json"
            try:
                meta = read_json(path)
            except UserError:
                continue
            if isinstance(meta, dict) and meta.get("schema") == SCHEMA:
                if not (trusted and own):
                    meta["store"] = store_id
                    write_json(path, meta)
                stamped.append(name)
        remember_store(store_id, store.root)
    notes = []
    if IS_WINDOWS:
        notes.append(restrict_windows_folder(store.root, existing=True))
    trusted_store = Store(store.root, source).ensure()
    notes.extend(trusted_store.notes)
    out: dict[str, Any] = {"home": str(trusted_store.root), "trusted": True, "sessions": stamped}
    if any(notes):
        out["warnings"] = [note for note in notes if note]
    emit(out)


def cmd_doctor(args: argparse.Namespace) -> int:
    """Report problems; exit status 1 when a check fails."""
    checks: list[dict[str, Any]] = []

    def check(name: str, status: str, detail: str) -> None:
        checks.append({"check": name, "status": status, "detail": detail})

    check("python", "ok" if sys.version_info >= (3, 9) else "fail", sys.version.split()[0])
    try:
        channel, executable = find_browser(None, None)
        check("browser", "ok", f"{channel}: {executable}")
        for warning in browser_warnings(executable):
            check("browser sandbox", "warn", warning)
    except UserError as error:
        check("browser", "fail", str(error))
    problem = display_problem(False)
    check("display", "warn" if problem else "ok", problem or "headed windows can open")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        check("user", "warn", "running as root: Chrome needs --no-sandbox, which weakens isolation")
    root, source = resolve(args)
    store = Store(root, source) if root is not None else None
    usable = False
    if store is None:
        check("session folder", "info", unclear_message(Path.cwd()))
    else:
        why = {
            "--home": "set by --home",
            "PLAYSECTOR_HOME": "set by PLAYSECTOR_HOME",
            "found": "found in this folder or above",
            "project": "this git repository's folder",
            "folder": "this folder, which is not in a git repository",
        }.get(source, source)
        check("session folder", "ok", f"{store.root} ({why}{'' if store.exists() else ', made on first use'})")
        if store.exists():
            try:
                store.check()
                usable = True
                notes = [
                    note
                    for note in (
                        harden_dir(store.root, fix=False),
                        harden_dir(store.sessions, fix=False) if store.sessions.is_dir() else None,
                    )
                    if note
                ]
                check(
                    "folder permissions", "warn" if notes else "ok", "; ".join(notes) or "private to the current user"
                )
                ignored = store.foreign()
                if ignored:
                    check(
                        "unknown sessions",
                        "warn",
                        f"not created in this session folder, so not used (see `trust`): {', '.join(ignored)}",
                    )
            except UserError as error:
                check("folder check", "fail", str(error))
        exposure = docker_exposure(store.root)
        if exposure:
            check("docker", "warn", exposure)
        synced = sync_exposure(store.root)
        if synced:
            check("sync", "warn", synced)
    others = other_users()
    if others:
        check(
            "shared machine",
            "warn",
            f"{others} other user account(s) run processes here. Any local process "
            "can drive a running session through its DevTools port: stop sessions "
            "when not in use, and avoid signed-in sessions on shared machines",
        )
    for name, command in (("playwright-cli", "playwright-cli"), ("node", "node")):
        found = shutil.which(command)
        check(name, "ok" if found else "info", found or "not found on PATH")
    proxies = [v for v in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy") if os.environ.get(v)]
    if proxies:
        check(
            "proxy",
            "info",
            f"{', '.join(proxies)} set. This tool bypasses proxies for 127.0.0.1; make sure "
            "your Playwright client does too (NO_PROXY=127.0.0.1)",
        )
    sessions = []
    for session in store.all() if store is not None and usable else []:
        try:
            entry = {"session": session.name, "status": session.state()}
            warnings = session.harden(fix=False)
            encryption = cookie_encryption(session.profile)
            if encryption:
                entry["cookie_encryption"] = encryption
                if encryption == "basic":
                    warnings.append(
                        "cookies use Chrome's fixed fallback key (no OS keyring): anyone who can "
                        "read the profile can read them"
                    )
            if warnings:
                entry["warning"] = "; ".join(warnings)
            sessions.append(entry)
        except UserError as error:
            sessions.append({"session": session.name, "status": "unreadable", "note": str(error)})
    worst = (
        "fail"
        if any(c["status"] == "fail" for c in checks)
        else "warn"
        if any(c["status"] == "warn" for c in checks)
        else "ok"
    )
    emit({"version": VERSION, "result": worst, "checks": checks, "sessions": sessions})
    return 1 if worst == "fail" else 0


# --------------------------------------------------------------------------- argument parsing


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sessions.py",
        description="Named, persistent and isolated Chrome sessions for Playwright and coding agents.",
        epilog="Docs: https://github.com/natanr123/playsector",
    )
    parser.add_argument("--version", action="version", version=f"playsector {VERSION}")
    parser.add_argument(
        "--home",
        type=Path,
        help="session folder to use (default: $PLAYSECTOR_HOME, else this project's tmp/playsector)",
    )
    commands = parser.add_subparsers(dest="command", metavar="<command>", required=True)

    def add(name: str, handler: Callable[[argparse.Namespace], int | None], help_text: str) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=help_text, description=help_text)
        command.set_defaults(handler=handler)
        return command

    def browser_options(command: argparse.ArgumentParser) -> None:
        command.add_argument("--channel", choices=sorted(CHANNELS), help="browser to use (default: first found)")
        command.add_argument("--browser-path", help="explicit browser executable")

    def chrome_args(command: argparse.ArgumentParser) -> None:
        command.add_argument(
            "--chrome-arg",
            action="append",
            default=[],
            metavar="--SWITCH[=VALUE]",
            help="extra Chrome switch, repeatable; write it as --chrome-arg=--lang=de",
        )

    def headless(command: argparse.ArgumentParser) -> None:
        group = command.add_mutually_exclusive_group()
        group.add_argument("--headless", dest="headless", action="store_true", default=None, help="no window")
        group.add_argument("--headed", dest="headless", action="store_false", help="a visible window")

    add("list", cmd_list, "list sessions and whether each is running")

    command = add("create", cmd_create, "create a session (an empty profile), signed out until someone signs in")
    command.add_argument("name", type=session_name)
    command.add_argument("--purpose", help="what the session is for, e.g. 'GitHub work account'")
    command.add_argument("--account", help="the identity to verify on the page, e.g. 'github.com: @octocat'")
    command.add_argument("--port", type=port_number, help="pin a DevTools port (default: a free port each start)")
    browser_options(command)
    chrome_args(command)
    command.add_argument("--headless", action="store_true", help="start without a window by default")

    command = add("open", cmd_open, "start a session's browser, or reuse it if running; prints its endpoint")
    command.add_argument("name", type=session_name)
    command.add_argument("url", nargs="?", default="about:blank", type=http_url, help="page to open")
    command.add_argument("--port", type=port_or_auto, help="DevTools port, or 'auto' (default: pinned or auto)")
    command.add_argument("--replace", action="store_true", help="stop the session that holds --port first")
    command.add_argument("--timeout", type=float, default=30.0, help="seconds to wait for the browser")
    headless(command)
    chrome_args(command)

    command = add(
        "signin",
        cmd_signin,
        "open a session in a window with no DevTools port, for the person to sign in with nothing able to attach; "
        "`open` then closes it and reopens the session for driving",
    )
    command.add_argument("name", type=session_name)
    command.add_argument("url", nargs="?", default="about:blank", type=http_url, help="sign-in page to open")
    command.add_argument("--timeout", type=float, default=30.0, help="seconds to wait for the browser")

    command = add("status", cmd_status, "show one session in detail, or every running session")
    command.add_argument("name", nargs="?", type=session_name)

    command = add("stop", cmd_stop, "close a session's browser gracefully (only browsers of this session folder)")
    command.add_argument("name", nargs="?", type=session_name)
    command.add_argument(
        "--all", action="store_true", help="stop every running session and sign-in window of this session folder"
    )
    command.add_argument("--force", action="store_true", help="kill the browser if it ignores the close request")
    command.add_argument("--timeout", type=float, default=20.0, help="seconds to wait for a clean exit")

    command = add("set", cmd_set, "change a session's notes or launch settings")
    command.add_argument("name", type=session_name)
    command.add_argument("--purpose")
    command.add_argument("--account", help="identity verified on the page; '' clears it")
    command.add_argument("--port", type=port_or_auto, help="pin a port, or 'auto' to unpin")
    browser_options(command)
    chrome_args(command)
    command.add_argument("--clear-chrome-args", action="store_true")
    headless(command)

    command = add("remove", cmd_remove, "delete a session and its sign-ins (asks for --yes)")
    command.add_argument("name", type=session_name)
    command.add_argument("--yes", action="store_true", help="confirm deletion")

    command = add(
        "submit-password",
        cmd_submit_password,
        "type a password from stdin into the open sign-in page and press Enter, without printing it",
    )
    command.add_argument("name", type=session_name)
    command.add_argument(
        "--origin", type=web_origin, required=True, help="the site the login is for; it is typed nowhere else"
    )
    command.add_argument(
        "--field", default="input[type=password]", metavar="CSS", help="the field (default: %(default)s)"
    )
    command.add_argument("--timeout", type=float, default=10.0, help="seconds to wait for the field, then for the site")

    command = add("inspect", cmd_inspect, "cookie domains, names and expiry of a running session (no values)")
    command.add_argument("name", type=session_name)
    command.add_argument("--domain", help="only cookies for this domain")

    command = add(
        "export-state",
        cmd_export_state,
        "save a running session's cookies and localStorage as a Playwright storage state file",
    )
    command.add_argument("name", type=session_name)
    command.add_argument(
        "--origin",
        action="append",
        default=[],
        type=web_origin,
        help="site whose cookies and localStorage to save, repeatable (default: open tabs)",
    )
    command.add_argument("--all-cookies", action="store_true", help="save every cookie in the profile")
    command.add_argument("--out", help="file to write (default: state.json in the session folder)")
    command.add_argument("--force", action="store_true", help="replace an existing --out file")

    command = add("import-state", cmd_import_state, "load a Playwright storage state file into a running session")
    command.add_argument("name", type=session_name)
    command.add_argument("file")
    command.add_argument(
        "--origin", action="append", default=[], type=web_origin, help="only import this site, repeatable"
    )

    command = add("init", cmd_init, "make the folder that keeps sessions (default: the project's tmp/playsector)")
    command.add_argument("folder", nargs="?", help="keep sessions in <folder>/tmp/playsector")

    command = add("trust", cmd_trust, "review a session folder this tool did not make here; --yes to use it")
    command.add_argument("--yes", action="store_true", help="confirm, after the person has reviewed it")

    add("doctor", cmd_doctor, "check the browser, session folder, permissions and security warnings")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        status = args.handler(args)
    except UserError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except CDPError as error:
        print(f"error: DevTools: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return status if isinstance(status, int) else 0


if __name__ == "__main__":
    sys.exit(main())
