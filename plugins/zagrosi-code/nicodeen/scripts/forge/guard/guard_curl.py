"""What a curl command reads from the disk: files it sends, its config files and `file:` URLs."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from itertools import product

from .guard_context import Context, quoted
from .guard_fetch import Fetch, client_config, default_configs, file_url_paths, local_paths, program_dirs, url_scheme
from .shell_state import Shell, Value, single
from .shell_targets import GLOB_LIMIT
from .shell_words import NESTING_LIMIT

_CURL_VALUES = frozenset((  # curl 8's long options taking a value. One missing makes the guard read its value as a
    # URL too, at no cost; one taking no value would hide the URL after it.
    "abstract-unix-socket alt-svc aws-sigv4 cacert capath cert cert-type ciphers config connect-timeout connect-to "
    "continue-at cookie cookie-jar create-file-mode crlfile curves data data-ascii data-binary data-raw "
    "data-urlencode delegation dns-interface dns-ipv4-addr dns-ipv6-addr dns-servers doh-url dump-header ech "
    "egd-file engine etag-compare etag-save expect100-timeout form form-string ftp-account ftp-alternative-to-user "
    "ftp-method ftp-port ftp-ssl-ccc-mode happy-eyeballs-timeout-ms haproxy-clientip header hostpubmd5 "
    "hostpubsha256 hsts interface ip-tos ipfs-gateway json keepalive-time key key-type krb libcurl limit-rate "
    "local-port login-options mail-auth mail-from mail-rcpt max-filesize max-redirs max-time netrc-file noproxy "
    "oauth2-bearer output output-dir parallel-max pass pinnedpubkey preproxy proto proto-default proto-redir proxy "
    "proxy-cacert proxy-capath proxy-cert proxy-cert-type proxy-ciphers proxy-crlfile proxy-header proxy-key "
    "proxy-key-type proxy-pass proxy-pinnedpubkey proxy-service-name proxy-tls13-ciphers proxy-tlsauthtype "
    "proxy-tlspassword proxy-tlsuser proxy-user proxy1.0 pubkey quote random-file range rate referer request "
    "request-target resolve retry retry-delay retry-max-time sasl-authzid service-name sigalgs socks4 socks4a "
    "socks5 socks5-gssapi-service socks5-hostname speed-limit speed-time ssl-sessions stderr telnet-option "
    "tftp-blksize time-cond tls-max tls13-ciphers tlsauthtype tlspassword tlsuser trace trace-ascii trace-config "
    "unix-socket upload-file upload-flags url url-query user user-agent variable vlan-priority write-out").split())
_CURL_SHORT = {**dict.fromkeys("ACDEPQUXYcemortuxyz", ""), "b": "cookie", "d": "data", "F": "form",
               "H": "header", "K": "config", "T": "upload-file", "w": "write-out"}  # Short options taking a value.
_CURL_AT = frozenset({"data", "data-ascii", "data-binary", "json", "header", "proxy-header", "write-out"})
_CURL_NAMED = frozenset({"data-urlencode", "url-query", "variable"})  # @file and name@file read; name=text doesn't.
_CURL_FILES = frozenset({"upload-file", "etag-compare"})
_CURL_READS = _CURL_AT | _CURL_NAMED | _CURL_FILES | {"form", "cookie", "config", "url", "proto-default",
                                                     "proto-redir"}
_CURL_VARIABLES = ("CURL_HOME", "XDG_CONFIG_HOME", "HOME")
_IPV6 = re.compile(r"\[(?:[0-9A-Fa-f.]*:[0-9A-Fa-f:.]*(?:%[\w.~-]+)?)?\]")  # Or `[]`: curl's glob leaves both.
_RANGE = re.compile(r"\[(?:([A-Za-z])-([A-Za-z])|(\d+)-[ \t]*(\d+))(?::(\d+))?\]")


class Curl:
    """One curl command's local reads, as curl 8 reads its arguments, config files and URLs. An older curl also
    takes a unique prefix of a long option, so a prefix reads as each option it may stand for as well."""

    def __init__(self, context: Context, shell: Shell, fetch: Fetch):
        self.context, self.shell, self.fetch = context, shell, fetch
        self.urls: list[tuple[list[Value] | None, str | None]] = []  # Each URL's values and its known start.
        self.as_file = False  # --proto-default file makes a URL without a scheme a file: URL.
        self.depth = 0  # Config files read inside one another.

    def read(self) -> None:
        first = self.shell.text(1) if len(self.shell.argv) > 1 else None
        if not first or not (first.startswith("-q") or first == "--disable"):
            for body in default_configs(self.context, self.shell, self.fetch, _curl_variables(self.context),
                                        _curlrc_paths(self.context), {".curlrc", "_curlrc", "curlrc"}):
                self.config(body)
        self.arguments()
        for values, head in self.urls:
            self.url(values, head)

    def deny(self, reason: str) -> None:
        self.fetch.opaque.append(reason)

    def head(self, index: int) -> str | None:
        return self.shell.heads[index] if index < len(self.shell.heads) else None

    def arguments(self) -> None:
        """The command's words, as curl reads them: `--` ends options, and every word not an option is a URL."""
        words, index, options = self.shell.argv, 1, True
        while index < len(words):
            values, text, head = words[index], self.shell.text(index), self.head(index)
            index += 1
            if not options or (text is not None and not text.startswith("-")):
                self.urls.append((values, head))
            elif text == "--":
                options = False
            elif text is None:
                self.unknown(values, head)
            elif text.startswith("--"):
                index = self.long(text[2:], index)
            else:
                index = self.short(text[1:], index)

    def unknown(self, values: list[Value] | None, head: str | None) -> None:
        """A word where an option may stand that only the shell knows, or that may take several values."""
        if values is not None:
            if any(value.feed is None and value.text.startswith("-") for value in values):
                self.deny("it gives curl an option only the shell knows, which may read a file holding secrets.")
            else:
                self.urls.append((values, head))
        elif head and head.startswith("-"):
            if not (len(head) > 1 and _CURL_SHORT.get(head[1]) == ""):  # Unless a value for an option reading none.
                self.deny("it gives curl an option only the shell knows, which may read a file holding secrets.")
        else:
            self.urls.append((None, head))

    def long(self, name: str, index: int) -> int:
        """A long option, which takes the word after it when it takes a value."""
        words, expand = self.shell.argv, name.startswith("expand-")
        name = name.removeprefix("expand-")
        given = (words[index], self.head(index)) if index < len(words) else None
        if name in _CURL_VALUES:
            if given:
                self.option(name, *given, expand=expand)
            return index + 1
        for option in sorted(_CURL_VALUES):
            if given and name and option.startswith(name):  # The word after stays a URL as well.
                self.option(option, *given, expand=expand)
        return index

    def short(self, letters: str, index: int) -> int:
        """Short options run together: the first taking a value takes the rest of the word, or the next word."""
        words = self.shell.argv
        for position, letter in enumerate(letters, 1):
            if (name := _CURL_SHORT.get(letter)) is None:
                continue
            if rest := letters[position:]:
                self.option(name, [Value(rest)], rest)
                return index
            if index < len(words):
                self.option(name, words[index], self.head(index))
            return index + 1
        return index

    def option(self, name: str, values: list[Value] | None, head: str | None, *, expand: bool = False) -> None:
        """What an option reads. With --expand-, curl fills a value's `{{name}}` from its variables, so such a value
        is unknown."""
        if name not in _CURL_READS:
            return
        if expand and values and any(value.feed is None and "{{" in value.text for value in values):
            values, head = None, values[0].text.partition("{{")[0] if len(values) == 1 else None
        if name == "url":
            self.urls.append((values, head))
            for value in values or []:
                if value.feed is None and value.text.startswith("@"):
                    self.url_file(value.text[1:])
        elif name == "proto-default":
            self.as_file |= values is None or any(value.text.lower() == "file" for value in values)
        elif name == "proto-redir":
            if values is None or any(_redirects_to_file(value.text) for value in values):
                self.deny("it lets curl follow redirects to file: URLs, which may read secrets.")
        elif values is None:
            if not _curl_known(name, head):
                self.deny(f"it gives curl --{name} a value only the shell knows, which may name a file holding "
                          "secrets.")
        else:
            for value in values:
                if value.feed is not None:  # What find or a pipe hands on.
                    if value.feed.program == "find":
                        self.fetch.files.append([value])
                    else:
                        self.deny(f"it gives curl --{name} values another command hands on, which may name a file "
                                  "holding secrets.")
                elif name == "config":
                    self.config_file(value)
                else:
                    for text in _curl_files(name, value.text):
                        self.file(name, value if text == value.text else Value(text))

    def file(self, name: str, value: Value) -> None:
        """A file an option reads; `-`, or `.` for -T, is standard input, which the guard reads on its own."""
        if value.text == "-" or (name == "upload-file" and value.text == "."):
            return
        found = [value]
        if name == "upload-file":  # curl globs what it uploads.
            if (expanded := _curl_globs(value.text)) is None:
                self.deny(f"it gives curl {quoted(value.text)}, a glob of more files than the guard reads, which "
                          "may read secrets.")
                return
            found += [Value(text) for text in expanded if text != value.text]
        self.fetch.files.append(found)

    def url_file(self, text: str) -> None:
        """A file of URLs, which a newer curl reads for --url @file."""
        if text == "-":
            self.deny("it gives curl URLs on input the guard can't read, which may be file: URLs reading secrets.")
            return
        self.fetch.files.append([Value(text)])
        if (body := client_config(self.context, self.shell, self.fetch, text, "the URL file")) is not None:
            for line in body.split("\n"):
                if (line := line.strip(" \t\r")) and not line.startswith("#"):
                    self.urls.append(([Value(line)], line))

    def config_file(self, value: Value) -> None:
        """A -K config file. For `-`, its input: a here-document or here-string, or a file `<` redirects."""
        text = value.text
        if text == "-":
            redirected = [values for operator, values in self.shell.redirects if operator == "<"]
            if redirected and (source := single(redirected[-1])) is not None:
                text = source
            elif not redirected and self.shell.stdin and len(self.shell.stdin) == 1:
                self.config(self.shell.stdin[0].text)
                return
            else:
                self.deny("it gives curl a config on input the guard can't read, which may make curl read secrets.")
                return
        self.fetch.files.append([value if text == value.text else Value(text)])
        if (body := client_config(self.context, self.shell, self.fetch, text, "the config file")) is not None:
            self.config(body)

    def config(self, body: str) -> None:
        """The options a config file gives, as curl's parseconfig reads each line: `option = value`, the option
        named with or without dashes."""
        if self.depth >= NESTING_LIMIT:
            self.deny("it nests curl config files deeper than the guard reads, which may make curl read secrets.")
            return
        self.depth += 1
        for option, param in _curl_config(body):
            if option.startswith("-") and not option.startswith("--"):
                for position, letter in enumerate(option[1:], 2):
                    if (name := _CURL_SHORT.get(letter)) is not None:
                        if (given := option[position:] or param) is not None:
                            self.option(name, [Value(given)], given)
                        break
            elif param is not None:  # An option taking a value fails without one.
                name = option.removeprefix("--")
                expand = name.startswith("expand-")
                name = name.removeprefix("expand-")
                for match in [name] if name in _CURL_VALUES else [
                        candidate for candidate in sorted(_CURL_VALUES) if name and candidate.startswith(name)]:
                    self.option(match, [Value(param)], param, expand=expand)
        self.depth -= 1

    def url(self, values: list[Value] | None, head: str | None) -> None:
        """The files a URL reads: a file: URL's, or with --proto-default file, those of a URL without a scheme."""
        nt, start = self.context.nt, (head or "").lower()
        if values is None:
            if self.as_file or start and "file:".startswith(start[:5]) or "file:" in self.context.command_text.lower():
                self.deny("it gives curl a URL only the shell knows, which may be a file: URL reading secrets.")
            elif url_scheme(start, nt) is None:
                self.fetch.files.append(None)
            return
        for value in values:
            if value.feed is not None:
                if value.feed.program != "find":
                    self.url(None, None)
                elif self.as_file:
                    self.fetch.files.append([value])
                continue
            if url_scheme(value.text, nt) not in (None, "file"):
                continue
            if (expanded := _curl_globs(value.text)) is None:
                self.deny(f"it gives curl {quoted(value.text)}, a glob of more URLs than the guard reads, which may "
                          "read secrets.")
                continue
            paths = [path for url in dict.fromkeys([value.text, *expanded])
                     for path in file_url_paths(url, nt, self.as_file)]
            if paths:
                self.fetch.files.append([Value(path) for path in dict.fromkeys(paths)])


def _curl_files(name: str, text: str) -> list[str]:
    """The files a curl option reads given its value."""
    if name in _CURL_AT:
        return [text[1:]] if text.startswith("@") else []
    if name in _CURL_NAMED:
        cut = re.search("[@=]", text.removeprefix("+" if name == "url-query" else "%"))
        return [text[text.index("@") + 1:]] if cut and cut[0] == "@" else []
    if name == "form":
        return _form_files(text)
    if name == "cookie":
        return [] if "=" in text else [text]
    return [text] if name in _CURL_FILES else []


def _curl_known(name: str, head: str | None) -> bool:
    """Whether the known start of a value only the shell knows shows that a curl option reads no file with it."""
    if not head:
        return False
    if name in _CURL_AT:
        return not head.startswith("@")
    if name in _CURL_NAMED:
        cut = re.search("[@=]", head.removeprefix("+" if name == "url-query" else "%"))
        return bool(cut) and cut[0] == "="
    return name == "cookie" and "=" in head


def _form_files(text: str) -> list[str]:
    """The files a curl form field reads: its `@` files, a comma between several, its `<` file, and a `headers=@`
    or `headers=<` file, each before the `;` parameters after it, quoted or not."""
    content = text.partition("=")[2]
    pieces: list[tuple[str, str]] = []  # Each piece with the separator before it.
    piece, separator, quoted, index = "", "", False, 0
    while index < len(content):
        char = content[index]
        index += 1
        if quoted and char == "\\" and index < len(content):
            piece += content[index]
            index += 1
        elif char == '"':
            quoted = not quoted
        elif char in ";," and not quoted:
            pieces.append((separator, piece))
            piece, separator = "", char
        else:
            piece += char
    pieces.append((separator, piece))
    files, listed = [], content.startswith("@")
    for position, (separator, piece) in enumerate(pieces):
        if position == 0 and piece[:1] in ("@", "<"):
            files.append(piece[1:])
        elif separator == "," and listed:
            files.append(piece)
        elif separator == ";" and (match := re.fullmatch(r"\s*headers\s*=\s*[@<](.*)", piece, re.IGNORECASE)):
            files.append(match[1])
    return [file.strip() for file in files if file.strip()]


def _redirects_to_file(text: str) -> bool:
    """Whether a --proto-redir list lets a redirect reach a file: URL. curl starts from its default protocols, file
    not among them, and reads each item in turn: `=` sets, `-` removes, `+` or none adds, and `all` is every one."""
    allowed = False
    for item in text.lower().split(","):
        item = item.strip()
        mode, name = (item[0], item[1:]) if item[:1] in ("+", "-", "=") else ("+", item)
        if name in ("all", "file"):
            allowed = mode != "-"
        elif mode == "=":
            allowed = False
    return allowed


def _curl_config(text: str) -> Iterator[tuple[str, str | None]]:
    """A curl config file's options with their values, as curl's parseconfig reads each line: blank lines and
    lines starting `#`, `/` or `*` are comments; an option is a word, ended by `=` or `:` unless it starts with a
    dash; a quoted value reads escapes, and an unquoted one ends at a space."""
    for line in text.split("\n"):
        line = line.lstrip(" \t\v\f\r")
        if not line or line[0] in "#/*":
            continue
        dashed = line.startswith("-")
        option = re.match(r"[^ \t\v\f\r]+" if dashed else r"[^ \t\v\f\r=:]+", line)
        if option is None:
            continue
        rest = line[option.end():].lstrip(" \t\v\f\r" if dashed else " \t\v\f\r=:")
        if rest.startswith('"'):
            value, index = "", 1
            while index < len(rest) and rest[index] != '"':
                if rest[index] == "\\" and index + 1 < len(rest):
                    index += 1
                    value += {"t": "\t", "n": "\n", "r": "\r", "v": "\v"}.get(rest[index], rest[index])
                else:
                    value += rest[index]
                index += 1
            yield option[0], value
        else:
            yield option[0], re.split(r"[ \t\v\f\r]", rest, maxsplit=1)[0] or None


def _curl_globs(text: str) -> list[str] | None:
    """The texts curl's globbing makes of a URL or upload: `{a,b}` sets and `[1-9]`, `[01-10]` or `[a-z]` ranges
    with an optional `:step`, a backslash escaping a brace or bracket, and an IPv6 literal or `[]` left alone. None
    past GLOB_LIMIT; a glob curl rejects stays as written."""
    parts: list[tuple[int, Callable[[int], str]]] = []
    literal, index = "", 0
    while index < len(text):
        char = text[index]
        if char == "\\" and text[index + 1:index + 2] in ("{", "}", "[", "]"):
            literal += text[index + 1]
            index += 2
        elif char == "[" and (skip := _IPV6.match(text, index)):
            literal += skip[0]
            index = skip.end()
        elif char in "{[":
            found = _glob_set(text, index) if char == "{" else _glob_range(text, index)
            if found is None:
                return [text]
            count, show, index = found
            parts += [(1, lambda _, text=literal: text), (count, show)]
            literal = ""
        elif char in "}]":
            return [text]
        else:
            literal += char
            index += 1
    parts.append((1, lambda _, text=literal: text))
    total = 1
    for count, _ in parts:
        total *= count
        if total > GLOB_LIMIT:
            return None
    return ["".join(show(place) for (_, show), place in zip(parts, places))
            for places in product(*(range(count) for count, _ in parts))]


def _glob_set(text: str, index: int) -> tuple[int, Callable[[int], str], int] | None:
    """A `{a,b}` set from its brace: how many items, the item at each place and where it ends. curl rejects `{}`
    and a brace or bracket inside one."""
    items, item, index = [], "", index + 1
    if text.startswith("}", index):
        return None
    while index < len(text):
        char = text[index]
        index += 1
        if char in "{[]":
            return None
        if char in ",}":
            items.append(item)
            item = ""
            if char == "}":
                return len(items), lambda place: items[place], index
        elif char == "\\" and index < len(text):
            item += text[index]
            index += 1
        else:
            item += char
    return None


def _glob_range(text: str, index: int) -> tuple[int, Callable[[int], str], int] | None:
    """A `[a-z]` or `[1-10]` range from its bracket, with an optional `:step` and the zero padding of a first number
    written with leading zeros: how many items, the item at each place and where it ends."""
    match = _RANGE.match(text, index)
    if match is None:
        return None
    letter, last_letter, first, last, step = match.groups()
    low, high = (ord(letter), ord(last_letter)) if letter else (int(first), int(last))
    by = int(step) if step is not None else 1
    if not by or (low == high and by != 1) or (low != high and (low > high or by > high - low)) or (
            letter and high - low > 25):
        return None
    numbers = range(low, high + 1, by)
    if letter:
        return len(numbers), lambda place: chr(numbers[place]), match.end()
    pad = len(first) if first.startswith("0") else 0
    return len(numbers), lambda place: str(numbers[place]).zfill(pad), match.end()


def _curl_variables(context: Context) -> tuple[str, ...]:
    return (*_CURL_VARIABLES, *(("USERPROFILE", "APPDATA") if context.nt else ()))


def _curlrc_paths(context: Context) -> list[str]:
    """The default config files curl may read: .curlrc in $CURL_HOME, $XDG_CONFIG_HOME and the home folder, and
    curlrc in a .config folder there; on Windows also _curlrc, in %APPDATA% and beside curl.exe."""
    env, join = context.env, context.path.join
    folders = [*(env.get(name) for name in _curl_variables(context)), context.home]
    if context.nt and (profile := env.get("USERPROFILE")):
        folders += [join(profile, "Application Data"), *program_dirs(context, "curl")]
    names = (".curlrc", "_curlrc") if context.nt else (".curlrc",)
    found = [join(folder, name) for folder in folders if folder for name in names]
    for folder in (env.get("XDG_CONFIG_HOME"), *(join(home, ".config") for home in (
            env.get("CURL_HOME"), env.get("HOME"), context.home) if home)):
        found += [join(folder, "curlrc"), join(folder, ".curlrc")] if folder else []
    return local_paths(context, found)
