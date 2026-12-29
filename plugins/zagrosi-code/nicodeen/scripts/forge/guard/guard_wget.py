"""What wget and PowerShell's web cmdlets read from the disk: files they send, `.wgetrc` and `file:` URLs."""

from __future__ import annotations

import re

from .guard_context import Context
from .guard_fetch import Fetch, client_config, default_configs, file_url_paths, local_paths, program_dirs
from .guard_powershell import PWSH_COMMON, PWSH_SWITCHES, pwsh_arguments
from .shell_state import Shell, Value

_WGET_READS = frozenset({"input-file", "post-file", "body-file", "load-cookies", "input-metalink", "config",
                         "execute"})
_WGET_SHORT = {**dict.fromkeys("aBoOPQtTUwlARDIXn", ""), "e": "execute", "i": "input-file"}
_WGETRC_READS = frozenset({"input", "postfile", "bodyfile", "loadcookies", "inputmetalink"})  # Without case, - or _.
_SYSTEM_WGETRC = ("/etc/wgetrc", "/usr/local/etc/wgetrc", "/opt/homebrew/etc/wgetrc")
_WEB_VALUES = ("uri", "method", "custommethod", "body", "infile", "outfile", "headers", "contenttype", "form",
               "websession", "sessionvariable", "sv", "credential", "certificate", "certificatethumbprint",
               "useragent", "proxy", "proxycredential", "timeoutsec", "connectiontimeoutseconds",
               "operationtimeoutseconds", "maximumredirection", "maximumretrycount", "retryintervalsec",
               "transferencoding", "authentication", "token", "sslprotocol", "httpversion", "unixsocket",
               "responseheadersvariable", "statuscodevariable", "maximumfollowrellink", *PWSH_COMMON)
_WEB = (*_WEB_VALUES, "usebasicparsing", "usedefaultcredentials", "noproxy", "proxyusedefaultcredentials",
        "disablekeepalive", "skipcertificatecheck", "skipheadervalidation", "skiphttperrorcheck", "passthru",
        "preserveauthorizationonredirect", "allowunencryptedauthentication", "resume", "allowinsecureredirect",
        "preservehttpmethodonredirect", "followrellink", *PWSH_SWITCHES)


def _wgetrc_paths(context: Context) -> list[str]:
    """The default config files wget may read: $WGETRC, .wgetrc in the home folder, the system wgetrc, and on
    Windows wget.ini or .wgetrc beside wget.exe."""
    join = context.path.join
    found = [context.env.get("WGETRC"), context.home and join(context.home, ".wgetrc")]
    found += [] if context.nt else list(_SYSTEM_WGETRC)
    found += [join(folder, name) for folder in program_dirs(context, "wget") for name in ("wget.ini", ".wgetrc")]
    return local_paths(context, found)


def read_wget(context: Context, shell: Shell, fetch: Fetch) -> None:
    """wget's local reads: the files its options name, what `-e` and its config files run, and its default config
    files unless --no-config. A long option cut to a prefix reads as each option it may stand for. wget takes no
    file: URLs."""
    words, configs, defaults = shell.argv, [], True
    index, options = 1, True
    while index < len(words):
        values, text = words[index], shell.text(index)
        head = shell.heads[index] if index < len(shell.heads) else None
        index += 1
        given: tuple[list[Value] | None, str | None] | None = None
        names: list[str] = []
        if not options or (text is not None and not text.startswith("-")) or text == "-":
            continue
        if text == "--":
            options = False
        elif text is None:
            if (any(value.feed is None and value.text.startswith("-") for value in values) if values is not None
                    else head and not _wget_known(head)):
                fetch.opaque.append("it gives wget an argument only the shell knows, which may be an option reading "
                                    "a file holding secrets.")
            fetch.files += [None] if values is None and not head else []
        elif text.startswith("--"):
            name, equals, value = text[2:].partition("=")
            defaults &= name != "no-config"
            names = [name] if name in _WGET_READS else [
                option for option in sorted(_WGET_READS) if name and option.startswith(name)]
            if names and equals:
                given = ([Value(value)], value)
            elif names and index < len(words):
                given = (words[index], shell.heads[index] if index < len(shell.heads) else None)
                index += 1
        else:
            for position, letter in enumerate(text[1:], 2):
                if (name := _WGET_SHORT.get(letter)) is None:
                    continue
                names = [name] if name else []
                if rest := text[position:]:
                    given = ([Value(rest)], rest)
                elif index < len(words):
                    given = (words[index], shell.heads[index] if index < len(shell.heads) else None)
                    index += 1
                break
        for name in names:
            if given is not None:
                configs += _wget_option(context, fetch, name, given[0])
    if defaults:
        for body in default_configs(context, shell, fetch, ("WGETRC", "HOME"), _wgetrc_paths(context),
                                    {".wgetrc", "wgetrc", "wget.ini"}):
            fetch.files.extend([Value(path)] for path in _wgetrc_reads(context, body))
    for text in configs:
        if (body := client_config(context, shell, fetch, text, "the config file")) is not None:
            fetch.files.extend([Value(path)] for path in _wgetrc_reads(context, body))


def _wget_option(context: Context, fetch: Fetch, name: str, values: list[Value] | None) -> list[str]:
    """What one wget option reads; the config files it names, to read once all are known."""
    if values is None:
        fetch.opaque.append(f"it gives wget --{name} a value only the shell knows, which may name a file holding "
                            "secrets.")
        return []
    configs = []
    for value in values:
        if value.feed is not None:
            if value.feed.program == "find" and name != "execute":
                fetch.files.append([value])
            else:
                fetch.opaque.append(f"it gives wget --{name} values another command hands on, which may name a "
                                    "file holding secrets.")
        elif name == "execute":
            fetch.files.extend([Value(path)] for path in _wgetrc_reads(context, value.text))
        elif value.text != "-":  # Standard input: URLs, which wget reads no file by.
            fetch.files.append([value])
            configs += [value.text] if name == "config" else []
    return configs


def _wget_known(head: str | None) -> bool:
    """Whether the known start of a word only the shell knows shows wget reads no file by it: a URL, or a value
    given to an option reading none."""
    if not head:
        return False
    if not head.startswith("-"):
        return True
    if head.startswith("--"):
        name, equals, _ = head[2:].partition("=")
        return bool(equals and name) and not any(option.startswith(name) for option in _WGET_READS)
    return len(head) > 1 and _WGET_SHORT.get(head[1]) == ""


def _wgetrc_reads(context: Context, text: str) -> list[str]:
    """The files a wgetrc, or one `-e` command, reads: input, post_file, body_file, load_cookies and
    input_metalink, named without regard to case, `-` or `_`."""
    found = []
    for line in text.split("\n"):
        match = re.fullmatch(r"[ \t]*([\w-]+)[ \t]*=[ \t]*(.*?)[ \t\r]*", line)
        if match and match[2] and re.sub("[-_]", "", match[1].lower()) in _WGETRC_READS:
            found.append(context.expand_home(match[2]))
    return found


def read_web_cmdlet(context: Context, shell: Shell, fetch: Fetch, *, alias: bool) -> None:
    """What PowerShell's web cmdlets send from the disk: the -InFile, the files a -Form names, and on Windows, where
    Windows PowerShell reads file: URIs and rooted paths, the -Uri. Called by a curl or wget alias, arguments the
    cmdlet doesn't take make it fail."""
    named, positional = pwsh_arguments(context, shell, _WEB, _WEB_VALUES)
    if alias and any(name not in _WEB for name in named):
        return
    for values in named.get("infile", []):
        if values is None:
            fetch.opaque.append("it gives a web cmdlet an -InFile only the shell knows, which may name a file "
                                "holding secrets.")
        else:
            fetch.files.append(values)
    if "form" in named:
        fetch.files.append(None)  # A form's files show only by name: see `_named_secret`.
    for values in [*named.get("uri", []), *positional] if context.nt else []:
        if values is None or any(value.feed is not None for value in values):
            fetch.opaque.append("it gives a web cmdlet a URI only the shell knows, which may be a file holding "
                                "secrets.")
        elif paths := [path for value in values for path in _uri_paths(value.text)]:
            fetch.files.append([Value(path) for path in paths])


def _uri_paths(text: str) -> list[str]:
    """The local paths Windows PowerShell's web cmdlets read for a URI: a file: URI's, or a path from a drive or a
    UNC share, which they take as one."""
    if re.match(r"file:[A-Za-z][:|]", text, re.IGNORECASE):
        text = "file:///" + text[5:]
    if re.match(r"file:", text, re.IGNORECASE):
        return file_url_paths(text, True, False)
    return [text] if re.match(r"[A-Za-z]:[\\/]|[\\/]{2}", text) else []
