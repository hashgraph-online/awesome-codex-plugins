"""Where a tool finds its database: the variables, `.env` files and options a call hands it, and the host they name."""

from __future__ import annotations

import glob
import os
import re
from collections.abc import Collection, Iterable, Iterator
from functools import lru_cache
from typing import NamedTuple

from .shell_reader import ShellReader
from .wipe_addresses import (DATABASES, STORES, address_host, asked_host, bare_host, farthest_host, is_local,
                             postgres_keywords)
from .wipe_calls import SPELLED, UNKNOWN, VALUED, VARIABLE, Call, first_operand, option_value, text_matches, tool_name

SETTINGS_LIMIT = 256 * 1024
SETTING = re.compile(r"^[ \t]*(?P<export>export[ \t]+)?(?P<name>\w+)(?:[ \t]*=|:(?=[ \t]))[ \t]*(?P<quote>[\"'`])?(?P<value>(?(quote)(?:(?!(?P=quote)).)+|[^\s\"'#]+))", re.MULTILINE)
HOSTS = frozenset({"DB_HOST", "DATABASE_HOST", "PGHOST", "PGHOSTADDR", "POSTGRES_HOST", "MYSQL_HOST", "MONGO_HOST"})
AGREED = HOSTS | {"DATABASE_URL", "DB_URL"}  # The variables that name a project's own database.
GIVEN = r"(?<![\w-])(?P<name>[A-Z][A-Z\d_]*)=(?P<quote>[\"'])?(?P<value>(?(quote)(?:(?!(?P=quote)).)+|[^\s\"';&|]+))"
ENV_FILE = r"(?<![\w.~/\\:-])[\w.~/\\:-]*\.env[\w.-]*"
SOURCED = rf"(?<![^\s\"'`;&|(){{}}])(?:source|\.)\s+[\"']?({ENV_FILE})"  # It hands a tool only what it exports itself,
EXPORTED = r"(?s)(?:\bset\s+-\w*a|\ballexport)\b(.*?)(?=\bset\s+\+|\Z)"  # except where the shell exports all.
UNSET = r"\bunset\s+(?:-v\s+)?(\w+(?:[ \t]+\w+)*)|(?<![$\w])(?i:env):\\?(\w+)"  # The second is PowerShell's `Remove-Item Env:NAME`.
FOLDERS = frozenset({"-C", "--dir", "--cwd", "--prefix", "--schema", "--config", "--project-directory"})
PACKAGES = frozenset({"--filter", "-F", "--workspace", "-w", "workspace"})


class Source(NamedTuple):
    """Where variables get their values. What the call only writes or names, as in `cp .env.example .env`, is not `sure` to reach a tool."""
    where: str
    values: dict[str, str]
    sure: bool = True


Settings = list[list[Source]]  # Nearest first. Those as near as each other all count, and a sure value hides the ones behind it.


def settings_text(path: str | None) -> str:
    """The text of a small file, "" without one: a pipe may wait for ever."""
    try:
        if path and os.path.isfile(path):
            with open(path, "rb") as stream:
                return stream.read(SETTINGS_LIMIT).decode("utf-8-sig", "replace")
    except (OSError, ValueError):
        pass
    return ""


@lru_cache(maxsize=4)
def _given(text: str) -> dict[str, str]:
    """The variables a call sets, also in a file it writes, as it spells them. Of several values, one elsewhere counts, else one only the
    shell knows, else the last."""
    given: dict[str, tuple[int, str]] = {}
    for match in re.finditer(GIVEN, re.sub(r"\$(?i:env):(\w+)\s*=\s*", r"\1=", text)):
        host = _host(match["name"], match["value"]) or ""
        found = 1 if re.search(r"[$`]", host) else 2 * is_local(host), match["value"]
        if match["name"] not in given or found[0] <= given[match["name"]][0]:
            given[match["name"]] = found
    return {name: value for name, (_, value) in given.items()}


def _folders(context: ShellReader, call: Call, words: list[str]) -> list[str]:
    """Where a tool may keep its settings, nearest first: a folder or a workspace package the command names, the script's folder, its own
    folder, the project."""
    join, dirname, cwd, found = context.path.join, context.path.dirname, call.cwd or context.cwd, []
    if call.cwd is None:  # An option of npx, which is not among these words, moved it.
        words = text_matches(SPELLED, context.command_text)
    for before, word in zip(words, words[1:]):
        option, equals, value = word.partition("=")
        if not equals or not option.startswith("-"):
            option, value = before, word
        value = value.strip("{}!^\"'")
        if option in PACKAGES and not value.startswith(".") and (name := glob.escape(value.strip(".").rpartition("/")[2])):
            found += [path for pattern in (name, join("*", name)) for path in sorted(glob.glob(join(glob.escape(context.target), pattern)))]
        elif option in FOLDERS | PACKAGES and (path := context.resolve(value, cwd)):
            folder = path if os.path.isdir(path) else dirname(path)
            found += [folder, dirname(folder)] if context.path.basename(folder) == "prisma" else [folder]
    if "/" in call.words[0] and (path := context.resolve(call.words[0], cwd)):  # `api/manage.py` or `api/bin/rails`.
        found += [dirname(path), dirname(dirname(path))]
    return list(dict.fromkeys([*found, cwd, context.target]))


def _read(context: ShellReader, paths: Iterable[str | None], sure: bool = True, exported: bool = False) -> list[Source]:
    """What each of these files sets, or only what it exports."""
    return [Source(context.path.relpath(path, context.target) if context.inside(path, context.target) else path,
                   {match["name"]: match["value"] for match in SETTING.finditer(settings_text(path)) if match["export"] or not exported}, sure)
            for path in dict.fromkeys(paths) if path]


def told_at_start(context: ShellReader, call: Call, around: tuple[Call, ...] = ()) -> Settings:
    """What a tool learns as it starts: what the call sets for it, then as near as each other the environment, the settings files the call
    loads, any of which may win, and what it only writes or names."""
    text, words = context.command_text, [word for each in (*around, call) for word in each.words]
    given, sets, sourced = _given(text), {*call.sets, *text_matches(r"\$(?i:env):(\w+)\s*=", text)}, text_matches(SOURCED, text)
    dropped = {*(call.sets - given.keys()), *" ".join(name for names in text_matches(UNSET, text) for name in names).split()}  # `env -u` too.
    last = {*call.unseen, *(() if sourced else sets - dropped)}  # A file may set again what was exported before the shell sources it.
    loaded = [*re.findall(ENV_FILE, "\n".join(words)), *(name for part in text_matches(EXPORTED, text) for name in re.findall(SOURCED, part))]
    spoken = [name for name in text_matches(ENV_FILE, text) if name not in loaded]

    def found(names: list[str], sure: bool = True, exported: bool = False) -> list[Source]:
        return _read(context, (context.resolve(name, folder or context.cwd) for name in names for folder in (call.cwd, None)), sure, exported)

    def some(where: str, values: dict[str, str], names: Collection[str], sure: bool = True) -> Source:
        return Source(where, {name: value for name, value in values.items() if name in names}, sure)

    near = [some("the environment", context.env, context.env.keys() - dropped), some("the environment", context.env, dropped, sure=False),
            *found(loaded), *found(sourced, exported=True), some("the command", given, sets - last), *found(spoken, sure=False),
            some("the command", given, given.keys() - sets, sure=False), Source("the command", dict.fromkeys(dropped, ""), sure=False)]
    for at, word in enumerate(words):
        if tool_name(word) == "dotenv" and (stage := option_value(words[at:at + first_operand(words[at:], VALUED)], "-c")):  # It loads four files,
            files = [source for source in found([f".env.{stage}.local", ".env.local", f".env.{stage}", ".env"]) if source.values]
            values = {name: value for file in reversed(files) for name, value in file.values.items()}  # of which the first wins.
            near.append(Source(" or ".join(file.where for file in files), values))
    return [[some("the command", given, last)], near]


def settings_for(context: ShellReader, call: Call, around: tuple[Call, ...]) -> Settings:
    """What may tell a tool its database, nearest first: what it learns as it starts, then each file it reads in development."""
    known, words = {**context.env, **_given(context.command_text)}, [word for each in (*around, call) for word in each.words]
    stage = option_value(call.words, "--env") or next(
        (known[name] for name in ("RAILS_ENV", "RACK_ENV", "NODE_ENV", "APP_ENV", "MIX_ENV") if name in known), "")
    names = {"prisma": (".env", "prisma/.env"), "artisan": (f".env.{stage}", ".env"),
             **dict.fromkeys(("manage.py", "django", "django-admin", "dbmate"), (".env",))}.get(
                 call.tool, (f".env.{stage or 'development'}.local", ".env.local", f".env.{stage or 'development'}", ".env"))
    paths = dict.fromkeys(context.path.join(folder, name) for folder in _folders(context, call, words) for name in names)
    changed = {context.resolve(name, folder or context.cwd) for name in text_matches(ENV_FILE, context.command_text) for folder in (call.cwd, None)}
    return [*told_at_start(context, call, around), *(_read(context, [path], sure=path not in changed) for path in paths)]


def possible_environments(settings: Settings, there: dict[str, str]) -> Iterator[dict[str, str]]:
    """The environments a tool may start with, `there` being the one it would without the call. Each source wins in one of them, since a file
    may win over what was there, as with `source .env`, or not, as with `dotenv`."""
    [command], [_, *others] = settings[:2]
    near = [Source("", there), *others]
    sure = {name: value for source in near if source.sure for name, value in source.values.items()}
    for source in near:
        yield {**sure, **source.values, **command.values}


def as_words_see(settings: Settings, call: Call) -> Settings:
    """The settings as a call's own words see them: `A=1 echo $A` prints what A was before, and only a guess is left when it was nothing."""
    [command], *others = settings
    return [[Source("", {name: value for name, value in command.values.items() if name not in call.unseen})], *others, [command]]


def fill_variables(text: str, settings: Settings) -> str:
    """A text with the variables in it that the settings hold, which may hold others in turn. Of values as near, one elsewhere counts."""
    def value(used: re.Match[str]) -> str:
        name = used[1] or used[3]
        for sources in settings:
            if held := [values[name] for _, values, _ in sources if used[0] not in values.get(name, used[0])]:
                return min(held, key=lambda one: is_local(address_host(one, STORES) or bare_host(one)))
        return used[2] or used[0]
    for _ in range(3):
        text = re.sub(VARIABLE, value, text)
    return text


def _host(name: str, value: str) -> str | None:
    """The host a setting names, "" for a database in a file; None when it names no database."""
    host = address_host(value, STORES if name in HOSTS else DATABASES)
    if host is not None or name not in AGREED:
        return host
    return bare_host(value) if name in HOSTS else UNKNOWN if re.search(r"[$`]", value) else asked_host(postgres_keywords(value))


def configured_host(tool: str, settings: Settings) -> tuple[str, str]:
    """The host of the project's database, and where the settings name it: by the variables tools agree on, else by the nearest address. Which
    of those variables a tool reads is unknown, so the nearest value of each counts, but its own address counts before a host behind it."""
    found: dict[str, str] = {}
    for agreed in (True, False):
        hidden: set[str] = set()
        for sources in settings:
            told = [(host, name, source) for source in sources for name, value in source.values.items() if value and (name in AGREED) is agreed
                    and name not in hidden and (host := _host(name, fill_variables(value, settings))) is not None]
            found = {**{host: f"{name} in {source.where}" for host, name, source in told}, **found}
            sure = {name for _, name, source in told if source.sure}
            hidden |= sure | (HOSTS if ("DB_URL" if tool == "artisan" else "DATABASE_URL") in sure else set())
            if sure and not agreed:
                break
        if hidden:
            break
    return ((host := farthest_host(list(found))), found[host]) if found else ("", "")
