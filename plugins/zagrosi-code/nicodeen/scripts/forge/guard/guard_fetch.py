"""What curl and wget have in common: where their config files stand, how to read one, and `file:` URLs.

Where the guard can't tell what a client reads, the secret-read rule denies the call.
"""

from __future__ import annotations

import os
import re
import stat
from collections.abc import Iterable
from dataclasses import dataclass, field
from urllib.parse import unquote

from .guard_config import CONFIG_LIMIT
from .guard_context import Context, acts, quoted
from .guard_text import WRITES, cli_words, harmless, outside_messages
from .shell_state import Shell, Value
from .shell_words import GuardError


@dataclass
class Fetch:
    """What a network client may read from the disk and send on: the arguments naming files, and why it may read
    one the guard can't tell, each of which denies."""
    files: list[list[Value] | None] = field(default_factory=list)
    opaque: list[str] = field(default_factory=list)


def url_scheme(text: str, nt: bool) -> str | None:
    """The scheme curl reads a URL by, lowercased: letters, digits, `+`, `-` or `.` before `:/`. On Windows a drive
    letter is no scheme."""
    if nt and re.match(r"[A-Za-z]:[\\/]", text):
        return None
    match = re.match(r"([A-Za-z][A-Za-z0-9+.-]*):/", text)
    return match[1].lower() if match else None


def file_url_paths(url: str, nt: bool, as_file: bool) -> list[str]:
    """The local paths a curl file: URL reads, both with `.` and `..` folded as curl folds them and as written: its
    host empty, localhost or 127.0.0.1, on Windows a drive or a UNC host too; its query and fragment dropped and
    `%XX` decoded. A URL without a scheme reads as one only when `as_file`, under --proto-default file. On Windows
    each path also stays as written, since Git Bash turns an argument such as /c/Users into C:/Users before curl
    reads it."""
    scheme = url_scheme(url, nt)
    if scheme == "file":
        rest = url[5:]
    elif scheme is None and as_file:
        rest = "//" + url
    else:
        return []
    rest = re.split(r"[?#]", rest, maxsplit=1)[0]
    if rest.startswith("//"):
        after = rest[2:]
        if re.match(r"[A-Za-z][:|](?:[\\/]|$)", after):
            if not nt:
                return []
            rest = after
        elif host := re.match(r"(?:localhost|127\.0\.0\.1)(?=/)", after, re.IGNORECASE):
            rest = after[host.end():]
        elif after.startswith("/"):
            rest = after
        elif nt and re.match(r'[^\\/:*?"<>|]+/', after):
            rest = "//" + after  # A UNC path.
        else:
            return []
    if nt:
        rest = re.sub(r"^/?([A-Za-z])[:|](?=[\\/]|$)", r"\1:", rest)
    elif re.match(r"/?[A-Za-z][:|](?:[\\/]|$)", rest):
        return []  # curl takes a drive letter only on Windows.
    found = []
    for form in dict.fromkeys((rest, _dedotted(rest))):
        text = unquote(form, errors="surrogateescape")
        if text and "\0" not in text:
            found += [text, text.replace("/", "\\")] if nt else [text]
    return found


def _dedotted(path: str) -> str:
    """A URL path without `.` and `..` segments, as curl folds them before the system reads the path."""
    kept: list[str] = []
    for segment in path.split("/"):
        if segment == "..":
            if len(kept) > 1 or (kept and kept[0]):
                kept.pop()
        elif segment != ".":
            kept.append(segment)
    return "/".join(kept) or ("/" if path.startswith("/") else "")


def local_paths(context: Context, paths: Iterable[str | None]) -> list[str]:
    """Absolute paths, each once, without UNC paths, which would wait on the network."""
    resolved = (context.resolve(path, None) for path in paths if path)
    return [path for path in dict.fromkeys(resolved) if path and not context.remote(path)]


def program_dirs(context: Context, name: str) -> list[str]:
    """On Windows, the folders on PATH holding `name`.exe."""
    if not context.nt:
        return []
    folders = (context.env.get("PATH") or "").split(";")
    return [folder for folder in folders if folder and not context.remote(folder)
            and os.path.isfile(context.path.join(folder, f"{name}.exe"))]


def _config_text(path: str) -> str | None:
    """A regular file's text, or None when it doesn't exist or can't be read; past CONFIG_LIMIT bytes, a
    GuardError."""
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            return None
        with open(path, "rb") as handle:
            data = handle.read(CONFIG_LIMIT + 1)
    except (OSError, ValueError):
        return None
    if len(data) > CONFIG_LIMIT:
        raise GuardError(f"{path!r} holds more than the {CONFIG_LIMIT} bytes the guard reads")
    return data.decode("utf-8", errors="surrogateescape")


def client_config(context: Context, shell: Shell, fetch: Fetch, text: str, what: str) -> str | None:
    """The text of a file a network client reads options or URLs from, or None after a deny: when the guard can't
    place or read it, or another command in the call may write it first."""
    path = context.resolve(text, shell.cwd)
    body = _config_text(path) if path is not None and not context.remote(path) else None
    if path is None or body is None:
        fetch.opaque.append(f"it gives {shell.program} {what} {quoted(text)}, which the guard can't read and which "
                            f"may make {shell.program} read secrets.")
        return None
    if _written(context, shell, [path], {context.path.basename(path).lower()}):
        fetch.opaque.append(f"it may change {quoted(text)} before {shell.program} reads it, which may make "
                            f"{shell.program} read secrets.")
        return None
    return body


def default_configs(context: Context, shell: Shell, fetch: Fetch, variables: tuple[str, ...],
                    paths: list[str], names: set[str]) -> list[str]:
    """The texts of the default config files a network client reads, or none after a deny: when the call sets a
    variable that moves them, or another command in it may write one first."""
    given = {name.upper() for name in shell.environment} if context.nt else shell.environment
    if moved := next((name for name in variables if name in given), None):
        fetch.opaque.append(f"it runs {shell.program} where the call sets {moved}, which moves the config files "
                            f"{shell.program} reads and may make it read secrets.")
        return []
    if _written(context, shell, paths, names):
        fetch.opaque.append(f"it may change a {shell.program} config file before {shell.program} reads it, which "
                            f"may make {shell.program} read secrets.")
        return []
    return [body for path in paths if (body := _config_text(path)) is not None]


def _written(context: Context, client: Shell, paths: list[str], names: set[str]) -> bool:
    """Whether another command of the call's reading may write a config file a client reads: output redirected into
    one, or a command other than a plain reader with a word holding one's name, as a copy or an interpreter's code
    may; while the call names one, also a redirect or such a command with a word only the shell knows. `names` are
    lowercase file names."""
    named = any(name in text for text in outside_messages(context) for name in names)
    keys = {context.key(path) for path in paths}
    for shell in context.commands:
        if shell is client or shell.reading != client.reading:
            continue
        for operator, values in shell.redirects:
            for target in context.targets(values, shell.cwd) if WRITES.fullmatch(operator) else []:
                if (target.path is None and named) or (target.path and context.key(target.path) in keys):
                    return True
        if acts(shell) and not harmless(context, shell) and any(
                (word is None and named) or (word and any(name in word for name in names))
                for word in cli_words(shell)):
            return True
    return False
