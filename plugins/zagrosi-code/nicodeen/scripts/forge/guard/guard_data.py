"""The guard's `wipe-data` rule: commands that empty, drop or destroy what Git cannot bring back.

A database on this computer may be wiped, as development does every day. One elsewhere, one only the shell knows and
whatever a cloud tool destroys are refused. As everywhere in the guard, scripts, SQL files and requests to an API stay
unread."""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Iterable, Iterator, Sequence

from .shell_parse import parse
from .shell_reader import ShellReader
from .shell_state import Shell, State
from .shell_words import GuardError
from .wipe_addresses import (ASKED, STORES, address_host, asked_host, bare_host, farthest_host, is_local,
                             postgres_keywords)
from .wipe_calls import (UNKNOWN, Call, find_action, first_operand, names_no_address, options_and_words, read_call,
                         read_word, tool_name)
from .wipe_places import SSH_VALUED, remote_runner, works_here
from .wipe_settings import (SETTING, Settings, as_words_see, configured_host, fill_variables, possible_environments,
                            settings_for, settings_text)
from .wipe_tools import (CLIENTS, CLOUD, CONTAINERS, DATABASE, HERE, JUDGED, MYSQL_OPTIONS, NICKNAMES, QUERIES, RUNNERS,
                         SENDERS, TOOLS)

OPTIONS = r"^\$\{?\w*(?:ARG|OPT|FLAG|PARAM|CONN|HOST|URL)\w*\}?$"  # A variable by one of these names may hold several words, such as `-h HOST`.
# What empties a database when a client is handed it, and what only speaks of it: comments and text in quotes.
WIPING = (r"\bdrop\s+(?:database|schema|table|owned)\b|\btruncate\s+(?:table\s+)?[\w\"`.$]|\bdelete\s+from\s+[\w.\"`${}]+\s*(?:;|\Z)"
          r"|\bdropDatabase\s*\(|\bdb(?:\.\w+(?:\([^)]*\))?|\[[^\]]*\])+\.drop\s*\(|\b(?:deleteMany|remove)\s*\(\s*\{\s*\}|(?m:^[^\S\n]*flush(?:all|db)(?!\S))")
SAID = r"--[^\n]*|/\*(?!!)(?:[^*]|\*(?!/))*+(?:\*/|\Z)|(?<!\bdo )'(?:[^';\\]|\\.|'')*+'?"
RUNS_TEXT = r"\b(?:exec(?:ute)?|prepare)\b"  # These, and psql's `\gexec`, do run what stands in quotes,
PLANNED = r"(?m:^|(?<=;))[^\S\n]*explain\b(?![^;\\]*\banaly[sz]e\b)[^;\\]*"  # and this one only shows how a statement would run.
SHELL_TEXT = r"-\w*c|-C|--command|--call"  # Options whose value is shell text.
URLS = frozenset({"--url", "-url", "--db-url", "--database-url", "-database", "-u"})  # Options of project tools whose value is an address.


def _addressed(tool: str, word: str) -> str | None:
    """The host in a word that may hold an address: `postgres://…`, `host=… dbname=…`, or mongosh's `host/database`; None without one."""
    if (host := address_host(word, STORES)) is not None:
        return host
    if ASKED & (given := postgres_keywords(word)).keys():
        return asked_host(given)
    if tool.startswith("mongo") and re.fullmatch(r"[\w.-]+(?::\d+)?(?:/\S*)?", word) and re.search(r"[.:/]", word) and not word.endswith(".js"):
        return bare_host(word.partition("/")[0])
    return UNKNOWN if word.startswith("-") or re.search(r"[$`]", word) and not names_no_address(word) else None  # A variable may hold options too.


def _refused(what: str, host: str, entry: str, where: str = "") -> tuple[str, str] | None:
    if UNKNOWN in host or "`" in host:
        return f"it runs {what} on a database only the shell knows.", entry
    return None if is_local(host) else (f"it runs {what} on the database at {host}{f', which {where} names' if where else ''}.", host)


def _wiped(call: Call, pairs: Iterable[tuple[str, str]]) -> str | None:
    """What a client is told to wipe."""
    tool, pairs = call.tool, list(pairs)
    plain = [value for option, value in pairs if not option]
    if tool == "dropdb" and plain or tool in ("mysqladmin", "mariadb-admin") and "drop" in plain:
        return tool if tool == "dropdb" else f"{tool} drop"
    given = plain[:1] if tool in ("redis-cli", "valkey-cli") else [value for _, value in pairs]  # The first word is Redis's command.
    for text in (*given, *call.reads):
        if not tool.startswith("mongo"):
            bare = re.sub(SAID, " ", text, flags=re.IGNORECASE)
            if "\\gexec" not in text and not re.search(RUNS_TEXT, bare, re.IGNORECASE):
                text = re.sub(PLANNED, " ", bare, flags=re.IGNORECASE)
        if found := re.search(WIPING, text, re.IGNORECASE):
            return f"{tool} with {' '.join(found[0].split()).upper().rstrip('; ')}"
    return None


def _pairs(call: Call) -> list[tuple[str, str]]:
    """The options of a database client's command, each with its value, and its words."""
    [client] = CLIENTS[call.tool]
    words = [word for word in call.words if word != "-p" or client.values is not MYSQL_OPTIONS]  # That one asks for a password.
    if "--cluster" in words and "call" in words[(at := words.index("--cluster")):at + 2]:  # `redis-cli --cluster call HOST:PORT flushall`
        words[at:at + 2] = ["-h"]
    return list(options_and_words(words, {*client.host.split(), *client.address.split(), *client.values.split(), *NICKNAMES}))


def _client(context: ShellReader, call: Call, around: tuple[Call, ...]) -> tuple[str, str] | None:
    """Why a database client's command is refused, and the entry that would allow it. A server it names decides; what else only the
    shell knows, such as a user, a port or a password, does not."""
    [client] = CLIENTS[call.tool]
    named, addresses, pairs = client.host.split(), client.address.split(), _pairs(call)
    if not (what := _wiped(call, pairs)):
        return None
    if place := remote_runner(context, around):
        return f"it runs {what} on a database elsewhere.", place
    settings, told, guessed = settings_for(context, call, around), [], []
    seen = as_words_see(settings, call)
    for option, value in pairs:
        host, word = None, fill_variables(value, seen)
        if option in NICKNAMES:
            host = UNKNOWN
        elif option in named:
            host = bare_host(word.rpartition("/")[2] if call.tool.startswith("mongo") else word)
        elif option in addresses or not option and (client.words or re.search(OPTIONS, value, re.IGNORECASE)):
            host = _addressed(call.tool, word)
        if host:  # None is a word without an address, "" an address without a host, as `postgres:///main`.
            (told if word == value else guessed).append(host)  # What a variable holds may be empty in truth.
    there = context.env
    if holders := [outer for outer in around if outer.tool in CONTAINERS | {"kubectl", "oc"}]:  # It has no files of this computer's, and only
        there = {name: value for name, value in there.items() if any(name in outer.words for outer in holders)}  # what `-e PGHOST` hands it.
    elif client.values is MYSQL_OPTIONS and not told and not guessed:
        told = _kept(context, call, dict(pairs), settings)
    found = [*told, *guessed]
    for given in possible_environments(settings, there):
        known = [*told]
        for name in client.variable.split():
            if (value := given.get(name)) and (not known or name == "PGHOSTADDR"):  # That one counts beside any host.
                known.append(UNKNOWN if name == "PGSERVICE" else bare_host(fill_variables(value, settings)))
        found += [host for host in known if not guessed or not is_local(host)]
    return _refused(what, farthest_host(found), call.tool) if found else None


def _kept(context: ShellReader, call: Call, given: dict[str, str], settings: Settings) -> list[str]:
    """The servers MySQL's option files name: the one at home and any the call adds, or only the one it says to read instead."""
    files = [given["--defaults-file"]] if "--defaults-file" in given else [given.get("--defaults-extra-file", ""), "~/.my.cnf"]
    group = rf"(?ms)^\[(?:client|mysql)(?:{re.escape(given.get('--defaults-group-suffix', ''))})?\](.*?)(?=^\[|\Z)"
    paths = [re.sub(r"^~(?=[/\\])", lambda _: context.home or "~", fill_variables(file, settings)) for file in files if file]  # MySQL knows it too.
    return [bare_host(match["value"]) for path in paths for options in re.findall(group, settings_text(context.resolve(path, call.cwd or context.cwd)))
            for match in SETTING.finditer(options) if match["name"] == "host"]


def _inner(context: ShellReader, call: Call) -> Iterator[Call]:
    """The commands a program such as `pnpm exec`, `docker run` or `ssh` runs: one from each of the first two words that name a tool, since
    the first may name a project or a container, and those in its shell text."""
    words, texts, found, runs = call.words, [], 0, call.words[1:]
    if call.tool == "ssh":  # It joins the words after the host. Without any, or where a variable may hold others, a shell reads its input.
        host = first_operand(words, SSH_VALUED)
        texts = [" ".join(words[first_operand(words, SSH_VALUED, host + 1):])]
        runs = re.split(r"[\s;&|()]+", texts[0])
        if not runs[0] or UNKNOWN in words[host] + runs[0]:
            runs = ["sh"]
    for index in range(words.index("--") + 1 if call.tool in ("kubectl", "oc") and "--" in words else 1, 0 if texts else len(words)):
        before, word = words[index - 1], words[index]
        if word.startswith("-"):
            before, _, word = word.partition("=")
        if re.search(r"\s", word.strip()):
            if call.tool in ("dokku", "heroku", "kamal", "railway") or call.tool not in ("py", "python") and re.fullmatch(SHELL_TEXT, before):
                texts.append(word)
        elif word and found < 2 and tool_name(word) in TOOLS:
            found += 1
            yield call._replace(words=[word, *words[index + 1:]])
    if any(word and tool_name(word) in context.SHELLS | {"su", "sudo"} for word in runs):  # Those two may start one.
        texts += call.reads
    for text in filter(str.strip, texts):
        try:
            shells = list(context.walk(parse(text, "posix", 1, spans=True), State(call.cwd, pwd=(call.cwd,) if call.cwd else ()), 1))
        except GuardError:  # What can't be read stays unread, as in a script.
            continue
        for shell in shells:
            if shell.argv and not shell.wrapper:
                inner = read_call(shell, text)
                yield inner._replace(reads=inner.reads or call.reads, sets=inner.sets | call.sets)


def _judged(context: ShellReader, call: Call, around: tuple[Call, ...] = ()) -> Iterator[tuple[str, str]]:
    """As `wipes`, for one command and those it runs. `around` holds the commands that run it, outermost first."""
    tool = call.tool
    if tool in RUNNERS and len(around) < 6:
        for inner in _inner(context, call):
            yield from _judged(context, inner, (*around, call))
    if tool in CLIENTS:
        if refused := _client(context, call, around):
            yield refused
    elif (what := find_action(CLOUD.get(tool, ()), call)) and (remote_runner(context, around) or not works_here(context, call)):
        yield f"it runs {what}, which destroys what Git cannot bring back.", what
    elif find_action(SENDERS.get(tool, ()), call) and (what := _wiped(call, options_and_words(call.words))):
        if not any(is_local(host) for word in call.words if (host := address_host(word, "https?|libsql")) is not None):
            yield f"it runs {what} on a database elsewhere.", tool
    elif what := find_action(DATABASE.get(tool, ()), call) or find_action(QUERIES.get(tool, ()), call) and _wiped(call, options_and_words(call.words)):
        if place := remote_runner(context, around):
            yield f"it runs {what} on a database elsewhere.", place
            return
        settings, told = settings_for(context, call, around), []
        for option, value in options_and_words(call.words, URLS):
            address = fill_variables(value, as_words_see(settings, call))
            if (host := address_host(address)) is not None or option in URLS and UNKNOWN in address:
                told.append(UNKNOWN if host is None else host)
        host, where = (farthest_host(told), "") if told else configured_host(tool, settings)
        if refused := _refused(what, host, what, where):
            yield refused


def wipes(context: ShellReader, commands: Iterable[Shell]) -> Iterator[tuple[str, str]]:
    """Each command that destroys data elsewhere: why, as a sentence, and the entry that would allow it."""
    for shell in commands:
        if shell.argv and tool_name(read_word(shell, context.command_text, 0)) in JUDGED:
            yield from _judged(context, read_call(shell, context.command_text))


def emptied(words: Sequence[str], reads: Sequence[str] = ()) -> str | None:
    """What a command, or one that it runs, takes away for good, wherever that is. Development does that every day on its own
    computer, but only while someone watches. `reads` holds what the command is handed to read."""
    for at, tool in enumerate(map(tool_name, words)):
        if tool not in TOOLS and tool not in HERE:
            continue
        inner = Call([*words[at:]], None, [*reads], frozenset(), frozenset())
        if tool in CLIENTS:
            what = _wiped(inner, _pairs(inner))
        else:
            what = find_action([row for rows in (CLOUD, DATABASE, HERE) for row in rows.get(tool, ())], inner)
            if not what and find_action([row for rows in (QUERIES, SENDERS) for row in rows.get(tool, ())], inner):
                what = _wiped(inner, options_and_words(inner.words))
        if what:
            return what
    return None


def allowed(entry: str, allow: list[str]) -> bool:
    """An `allow` entry names the command or the host, or is a glob matching it."""
    return any(fnmatch.fnmatchcase(entry.lower(), item.strip().lower()) for item in allow)
