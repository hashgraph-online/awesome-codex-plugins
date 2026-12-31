"""Rule secret-read: refuse to read files that hold credentials, by name, folder or hard link."""

from __future__ import annotations

import fnmatch
import os
import re
import stat
from collections.abc import Callable, Iterator

from .guard_config import RULES
from .guard_context import Context, Finding, quoted, values_within
from .guard_copies import COPIERS, copied_arguments
from .guard_files import host_dirs
from .guard_git import GitCall
from .guard_powershell import (GET_CONTENT, GET_CONTENT_VALUES, PWSH_COPIERS, PWSH_PATHS, SELECT_STRING,
                               SELECT_STRING_VALUES, WEB_CMDLETS, pwsh_arguments, pwsh_sources)
from .guard_text import CLI_FLAGS, PLAIN_READERS, cli_words, outside_messages
from .shell_globs import braces
from .shell_options import FILE_OPTIONS, PATTERN_OPTIONS, PATTERN_READERS, option_pairs
from .shell_state import Shell, Value, single

_SECRET_NAME = re.compile(r"\.env(?!(?:\..+)?\.(?:example|sample|template|dist)$).*|(?!(?:example|sample|template)\.).+\.env"
                          r"|id_(?:rsa|dsa|ecdsa|ed25519)(?:_sk)?"
                          r"|.+\.(?:pem|key|p12|pfx|p8|jks|keystore|ppk)|[._]netrc|\.git-credentials|\.pgpass|\.pypirc",
                          re.IGNORECASE)
# What no program keeps a credential in, whatever the folder: source code, a page, a log, a project's own folders and
# build files, or the 600 of `tail -c 600`.
_NO_SECRET = re.compile(
    r"\d+|.*\.(?:adoc|astro|bash|c|cc|cjs|cpp|cs|css|cts|cxx|dart|diff|erl|exs?|fs|gif|go|graphql|groovy|h|hpp|html?"
    r"|ipynb|java|jpe?g|jsx?|kts?|less|log|lua|mdx?|mjs|mm?|mts|out|patch|pdf|php|png|prisma|proto|pyi?|rb|rs|rst"
    r"|s[ac]ss|scala|sh|sql|svelte|svg|swift|tf|tsx?|txt|vue|webp|xml|zsh)"
    r"|(?!.*\.\.)(?:.*/)?(?:\.github(?:/.*)?|(?:docs|lib|scripts|src|tests?)/?|dockerfile[\w.-]*|makefile|\.\w+ignore"
    r"|package(?:-lock)?\.json|tsconfig[\w.-]*\.json|pyproject\.toml|pytest\.ini|ruff\.toml)", re.IGNORECASE)
_HOME_SECRET_DIRS = (".aws", ".azure", ".config/gcloud", ".gnupg")
_HOME_SECRET_FILES = (".kube/config", ".docker/config.json", ".npmrc", ".yarnrc.yml", ".config/gh/hosts.yml",
                      ".terraform.d/credentials.tfrc.json", ".vault-token", ".codex/auth.json",
                      ".claude/.credentials.json")
_SSH_PUBLIC = re.compile(r".*\.pub|known_hosts.*|config|authorized_keys.*", re.IGNORECASE)
_READERS = frozenset({"cat", "tac", "nl", "bat", "batcat", "less", "more", "most", "head", "tail", "strings", "xxd",
                      "hexdump", "od", "vi", "vim", "nvim", "view", "nano", "emacs", "ed", "ex", "base64", "base32",
                      "openssl", "gpg", "7z", "type", "diff", "cmp", "sort", "cut", "uniq", "comm", "paste"})
_SEARCH_GLOBS = frozenset({"-g", "--glob", "--iglob", "--include"})  # rg and grep options that pick files by glob.
_TAR_VALUES = frozenset({"--file", "--directory", "--exclude", "--exclude-from", "--files-from", "--transform",
                         "--use-compress-program", "--owner", "--group", "--mode", "--mtime", "--newer",
                         "--blocking-factor", "--format", "--label", "--tape-length", "--volno-file", "--strip-components"})
_GIT_SHOWS = frozenset({"show", "diff", "log", "blame", "annotate", "cat-file", "grep", "archive", "difftool"})
_FIND_NAMES = frozenset({"-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename"})
_UNDO_VALUES = frozenset({"--path", "--target-dir"})
_UNDO_NAMES = (*_UNDO_VALUES, "--passed", "--diff", "--help")


def _home_secret(context: Context, path: str) -> bool:
    if not context.home or not context.inside(path, context.home, strict=True):
        return False
    relative = context.key(path)[len(context.key(context.home)):].strip("\\/")
    return _secret_location(relative.replace("\\", "/").lower())


def _secret_location(relative: str) -> bool:
    """Whether a path below a home folder, lowercased with `/` between names, is a credential file or folder."""
    if relative == ".ssh" or relative in _HOME_SECRET_DIRS:
        return True  # Reading the folder reads what it holds.
    if relative.startswith(".ssh/"):
        return not _SSH_PUBLIC.fullmatch(relative.rsplit("/", 1)[-1])
    return (relative in _HOME_SECRET_FILES or relative.startswith(".cargo/credentials")
            or any(relative.startswith(folder + "/") for folder in _HOME_SECRET_DIRS))


def _secret_folders(context: Context) -> list[str]:
    """Credential locations outside `H`'s fixed list: Windows gcloud and the hosts' own credential files."""
    claude, codex = host_dirs(context)
    folders = [context.path.join(claude, ".credentials.json") if claude else None,
               context.path.join(codex, "auth.json") if codex else None]
    if context.nt and (appdata := context.env.get("APPDATA")):
        folders.append(context.resolve(context.path.join(appdata, "gcloud"), None, follow=True))
    return [folder for folder in folders if folder]


def _secret(context: Context, path: str) -> bool:
    """Whether a path names a secret: by name in any case, under `H`, as the target of a link, or as another
    name of an existing secret file."""
    forms = {path, context.resolve(path, None, follow=True) or path}
    for form in forms:
        if _SECRET_NAME.fullmatch(context.path.basename(form.rstrip("\\/"))) or _home_secret(context, form):
            return True
        if any(context.inside(form, folder) for folder in _secret_folders(context)):
            return True
    if context.remote(path):
        return False
    try:
        info = os.stat(path)
    except (OSError, ValueError):
        return False
    folder = context.path.dirname(path)
    return stat.S_ISREG(info.st_mode) and (info.st_dev, info.st_ino) in _secret_inodes(context, folder)


def _secret_inodes(context: Context, folder: str) -> set[tuple[int, int]]:
    """Device and inode of existing secret files: under `H`, at the top of `R` and in `folder`."""
    def scan(directory: str, keep: Callable[[str], object]) -> list[str]:
        try:
            with os.scandir(directory) as entries:
                return [entry.path for entry in entries if keep(entry.name)]
        except OSError:
            return []

    def identities(paths: list[str]) -> set[tuple[int, int]]:
        found = set()
        for path in paths:
            try:
                info = os.stat(path)
            except OSError:
                continue
            if stat.S_ISREG(info.st_mode):
                found.add((info.st_dev, info.st_ino))
        return found

    cache = context.inodes
    if "" not in cache:
        paths = scan(context.target, _SECRET_NAME.fullmatch)
        if context.home:
            home = context.home
            paths += [context.path.join(home, *relative.split("/")) for relative in _HOME_SECRET_FILES]
            paths += scan(context.path.join(home, ".ssh"), lambda name: not _SSH_PUBLIC.fullmatch(name))
            paths += scan(context.path.join(home, ".cargo"), lambda name: name.startswith("credentials"))
            for relative in _HOME_SECRET_DIRS:
                paths += scan(context.path.join(home, *relative.split("/")), bool)
        cache[""] = identities(paths)
    if folder not in cache:
        cache[folder] = cache[""] | identities(scan(folder, _SECRET_NAME.fullmatch))
    return cache[folder]


def _tar_values(context: Context, shell: Shell) -> Iterator[list[Value] | None]:
    """The paths tar reads: the operands, from the folder the `-C` options before them name, as written so that a
    folder only the shell knows leaves them unknown."""
    folder: str | None = None
    known = True
    for option, values in option_pairs(shell.argv, short="fCXTbHgIKLNV", long=_TAR_VALUES, start=1):
        if option in ("-C", "--directory"):
            text = single(values)
            folder = (context.path.join(folder, text) if folder else text) if text and known else None
            known = folder is not None
        elif option in ("-T", "--files-from"):
            yield values  # The list of names is read too.
        elif option is None:
            yield values_within(context, values, folder) if known else None


def _zip_values(shell: Shell) -> Iterator[list[Value] | None]:
    excluded = False
    for index in range(1, len(shell.argv)):
        text = shell.text(index)
        if text is not None and text.startswith("-"):
            excluded = text in ("-x", "--exclude")
        elif not excluded:
            yield shell.argv[index]


def _reader_values(context: Context, shell: Shell) -> Iterator[list[Value] | None]:
    """The arguments a reading command may read as files."""
    name = shell.program
    if name in PATTERN_READERS:
        short, long = PATTERN_READERS[name]
        pairs = list(option_pairs(shell.argv, short=short, long=frozenset(long), start=1))
        given = any(option in PATTERN_OPTIONS or option in FILE_OPTIONS for option, _ in pairs)
        operands = [values for option, values in pairs if option is None]
        if name == "sed" and any(option == "-i" for option, _ in pairs) and operands and single(operands[0]) == "":
            operands = operands[1:]  # macOS' `sed -i ''` names no backup; the script comes after it.
        yield from operands[0 if given else 1:]
        yield from (values for option, values in pairs if option in FILE_OPTIONS)
    elif name in ("select-string", "sls"):
        named, positional = pwsh_arguments(context, shell, SELECT_STRING, SELECT_STRING_VALUES)
        yield from (values for key in PWSH_PATHS for values in named.get(key, []))
        yield from positional[0 if "pattern" in named else 1:]  # Pattern, then path, by position.
    elif name == "findstr":
        operands, named_pattern = [], False
        for index in range(1, len(shell.argv)):
            text = shell.text(index)
            if text is not None and text.startswith("/"):
                named_pattern |= text.lower().startswith(("/c:", "/g:"))
                if text.lower().startswith(("/g:", "/f:")):
                    yield [Value(text[3:])]
            else:
                operands.append(shell.argv[index])
        yield from operands[0 if named_pattern else 1:]
    elif name == "type" and shell.dialect == "posix":
        return  # The shell builtin names commands; it reads no file.
    elif name in ("get-content", "gc") or (shell.dialect == "pwsh" and (
            name == "type" or (name == "cat" and context.nt))):  # cat is an alias on Windows.
        yield from pwsh_sources(context, shell, GET_CONTENT, GET_CONTENT_VALUES, first=False)
    elif name in _READERS:
        for option, values in option_pairs(shell.argv, start=1):
            if option is None or values is not None:  # A flag holds no path.
                yield values
    elif name == "tar":
        yield from _tar_values(context, shell)
    elif name == "zip":
        yield from _zip_values(shell)
    elif name in PWSH_COPIERS or name in COPIERS:
        yield from copied_arguments(context, shell)[0]
    elif name == "dd":
        for index in range(1, len(shell.argv)):
            if (text := shell.text(index)) and text.startswith("if="):
                yield [Value(text[3:])]
    else:
        yield from _undo_patch(context, shell)


def _undo_patch(context: Context, shell: Shell) -> Iterator[list[Value] | None]:
    """The files named to the helper's `undo show --diff`, which prints their lines even where Git ignores them."""
    words = cli_words(shell)
    start = next((index for index in range(3, len(words) + 1) if words[index - 2:index] == ["undo", "show"]), None)
    if start is None or shell.program in PLAIN_READERS or not (words[start - 3] or "nicodeen").endswith(
            ("nicodeen", "zagrosi_skills.py")):
        return  # `echo` only names it.
    line = [values for index, values in enumerate(shell.argv) if shell.text(index) not in CLI_FLAGS]
    pairs = list(option_pairs(line, long=_UNDO_VALUES, names=_UNDO_NAMES, start=start))
    if any(option == "--diff" for option, _ in pairs):
        folder = next((single(values) for option, values in reversed(pairs) if option == "--target-dir"), None)
        yield from (values_within(context, values, folder) for option, values in pairs if option == "--path")


def _fetched(context: Context, shell: Shell) -> tuple[list[list[Value] | None], list[str]]:
    """The arguments naming files a network client reads, and why it may read one the guard can't tell."""
    name = shell.program
    if name not in ("curl", "wget") and name not in WEB_CMDLETS:
        return [], []
    from .guard_curl import Curl
    from .guard_fetch import Fetch
    from .guard_wget import read_web_cmdlet, read_wget

    fetch = Fetch()
    if name == "curl":
        Curl(context, shell, fetch).read()
    elif name == "wget":
        read_wget(context, shell, fetch)
    alias = shell.dialect == "pwsh" and context.nt and name in ("curl", "wget")  # Windows PowerShell's aliases.
    if alias or name in WEB_CMDLETS:
        read_web_cmdlet(context, shell, fetch, alias=alias)
    return fetch.files, fetch.opaque


def _search_globs(shell: Shell) -> Iterator[str]:
    """The globs a search command picks files by: rg -g, --glob and --iglob, grep --include."""
    if shell.program in PATTERN_READERS:
        short, long = PATTERN_READERS[shell.program]
        for option, values in option_pairs(shell.argv, short=short, long=frozenset(long), start=1):
            if option in _SEARCH_GLOBS:  # Only a program's value-taking options come with values.
                yield from (value.text for value in values or [] if value.feed is None)


def _find_patterns(shell: Shell) -> Iterator[str]:
    """The name and path patterns a `find` picks files by."""
    for index in range(1, len(shell.argv) - 1):
        if shell.text(index) in _FIND_NAMES and (text := shell.text(index + 1)) is not None:
            yield text


def _glob_finding(context: Context, rule: str, pattern: str) -> Finding | None:
    """A search limited to files a glob picks: denied when the glob picks secret names and no ordinary ones."""
    if pattern.startswith("!") or not _names_secrets(pattern) or any(
            fnmatch.fnmatchcase(pattern, entry) for entry in context.config.allow(rule)):
        return None
    return context.allows(rule, f"it searches files matching {quoted(pattern)}, which may hold secrets.", pattern)


def _git_read_paths(call: GitCall) -> Iterator[str]:
    pairs = list(option_pairs(call.args, short="ef" if call.command == "grep" else ""))
    texts = [values[0].text for option, values in pairs if option is None and values and len(values) == 1]
    if call.command == "grep" and not any(option in ("-e", "-f") for option, _ in pairs):
        texts = texts[1:]  # The pattern.
    for text in texts:
        yield text.rsplit(":", 1)[-1] if ":" in text and not re.match(r"[A-Za-z]:[\\/]", text) else text


def secret_rule(context: Context) -> Iterator[Finding]:
    rule = RULES[3]
    reads: list[str] = []
    unplaced: list[str] = []  # Paths in a folder the guard cannot resolve.
    unknown = False  # A read of a value only the shell knows.
    opaque: list[str] = []  # Why a network client may read a file the guard can't tell.
    patterns: list[str] = []
    if context.tool == "Read" and isinstance(path := context.data.get("file_path"), str):
        reads.append(context.resolve(path, context.cwd) or path)
    elif context.tool == "Grep":
        if isinstance(path := context.data.get("path"), str) and path:
            reads.append(context.resolve(path, context.cwd) or path)
        if isinstance(pattern := context.data.get("glob"), str):
            patterns.append(pattern)
    elif context.shell_call:
        for shell in context.commands:
            arguments = [values for operator, values in shell.redirects if operator in ("<", "<>")]
            if not shell.wrapper:
                arguments.extend(_reader_values(context, shell))
                patterns.extend(_search_globs(shell))
                files, unread = _fetched(context, shell)
                arguments.extend(files)
                opaque.extend(unread)
            for values in arguments:
                for value in values or []:
                    if value.feed is not None and value.feed.program == "find":
                        patterns.extend(_find_patterns(value.feed))  # What find -exec or xargs reads.
                    elif value.feed is not None:
                        unknown = True  # Items a cmdlet hands on, which only words naming them may show.
                for target in context.targets(values, shell.cwd):
                    if target.path is not None:
                        reads.append(target.path)
                    elif target.unplaced:
                        harmless = _NO_SECRET.fullmatch(target.shown) and not _named_secret(target.shown)
                        unplaced += [] if harmless else [target.shown]
                    else:
                        unknown = True
            call = context.git_call(shell)
            if call and call.command in _GIT_SHOWS:
                for path in _git_read_paths(call):
                    if call.cwd is None and context.absolute(path, None) is None:
                        unplaced += [path] if _named_secret(path) else []  # Nobody keeps ~/.aws in a repository.
                    else:
                        reads.append(context.resolve(path, call.cwd) or path)
    for pattern in dict.fromkeys(patterns):
        if finding := _glob_finding(context, rule, pattern):
            yield finding
    for path in dict.fromkeys(reads):
        if _secret(context, path) and not context.allowed(rule, path):
            yield context.allows(rule, f"it reads {quoted(path)}, which may hold secrets.", path)
    for text in dict.fromkeys(unplaced):  # Any folder may be a credential folder, such as ~/.aws.
        yield Finding(rule, f"it reads {quoted(text)} in a folder the guard cannot resolve, which may hold secrets.",
                      context.how_written(rule))
    for text in dict.fromkeys(opaque):
        yield Finding(rule, text, context.how_written(rule))
    if unknown and (named := next(filter(None, map(_named_secret, outside_messages(context))), None)):
        yield Finding(rule, f"it reads a value only the shell knows, and the command names {quoted(named)}, which "
                            "may hold secrets.", context.how_written(rule))


def _named_secret(text: str) -> str | None:
    """A word of the command naming a secret file: by name, or as a credential file or folder below any home."""
    for word in re.split(r"[\s'\"`;|&()<>=,{}$]+", text):
        names = [name for name in re.split(r"[\\/]", word) if name not in ("", ".", "~")]
        if names and (_SECRET_NAME.fullmatch(names[-1]) or any(
                _secret_location("/".join(names[index:]).lower()) for index in range(len(names)))):
            return word
    return None


def _names_secrets(pattern: str) -> bool:
    """A search glob with a brace alternative that matches secret file names and no ordinary ones."""
    samples = (".env", ".env.local", "prod.env", "id_rsa", "id_ed25519", "server.pem", "server.key", ".netrc")
    ordinary = ("main.py", "README.md", "index.ts", "settings.json")
    for option in braces(pattern):
        last = option.replace("\\", "/").rsplit("/", 1)[-1]
        if (any(fnmatch.fnmatch(sample, last) for sample in samples)
                and not any(fnmatch.fnmatch(sample, last) for sample in ordinary)):
            return True
    return False
