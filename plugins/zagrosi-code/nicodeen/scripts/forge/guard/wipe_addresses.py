"""Which host a database address names, and whether that is this computer."""

from __future__ import annotations

import re
from urllib.parse import unquote

from .wipe_calls import UNKNOWN

# Whole names: anybody may own one that only begins like these, such as `localhost.shop.io`.
LOOPBACK = r"localhost|127(?:\.\d{1,3}){1,3}|\[?::1\]?"
LOCAL_HOST = re.compile(rf"{LOOPBACK}|0\.0\.0\.0|host\.docker\.internal"
                        r"|(?:.*\.)?(?:test|localhost(?:\.localstack\.cloud)?|example(?:\.(?:com|net|org))?)", re.IGNORECASE)
# A socket, a container or a name this computer gives itself, unless it speaks of production. Google's proxy keeps its sockets in
# `/cloudsql`, and `sql01.corp.local` is a company's.
LIKELY_HOST = re.compile(r"(?!.*(?:prod|production|prd|staging|(?<![a-z])live)(?![a-z]))(?:/(?!cloudsql/).*|[a-z][\w-]*(?:\.local)?)", re.IGNORECASE)
# An address, and what follows the name and password in it. Some tools let a password hold a `?` or a `/`, unless a port stands before it.
URL = r"(?s)(?P<java>jdbc:(?:[\w+.-]+:)*)?(?P<scheme>[a-z][\w+]*)://(?P<body>(?:(?:[^:/@[]*:(?!\d+[,/])[^@]*|[^/@]*)@)?(?P<rest>.*))"
PAIR = r"\b(\w++)\s*+=\s*(?:'((?:[^'\\]|\\.)*+)|((?:[^\s\\]|\\.)*+))"  # One of PostgreSQL's `host=… dbname=…`.
ASKED = frozenset({"host", "hostaddr", "service"})  # Those that tell it where to connect.
STORES = r"(?!sqlite|file).*"  # Whatever a client connects to.
DATABASES = r"(?:prisma|(?:prisma\+)?(?:postg\w+|pgsql|cockroach\w*|timescale\w*|redshift|mysql\w*|mariadb|trilogy|mssql\w*|sqlserver|mongodb|libsql))(?:\+\w+)?"


def address_host(text: str, schemes: str = DATABASES) -> str | None:
    """The host an address of these schemes names, "" when it names none, as for a socket; None for any other text."""
    address = re.match(URL, text, re.IGNORECASE)
    if not address or not address["java"] and not re.fullmatch(schemes, address["scheme"], re.IGNORECASE):
        return None
    if "sqlserver" in address["scheme"].lower():
        host = re.split("[/?;]", address["body"])[0].rpartition("@")[2]
        return bare_host(",".join([host, *re.findall(r"(?i);server(?:name)?=([^;]+)", address["body"])]))
    found = []
    for part in (address["body"].partition("#")[0], address["rest"]):  # Others end the host there, and the address at a `#`: both count.
        host = re.split("[/?#]", part)[0]
        found.append(final_host(host.rpartition("@")[2], part[len(host):]))
    return min(found, key=is_local)


def final_host(host: str, rest: str) -> str:
    """Where an address leads, by its host and what follows. Any part of it may be encoded, as in `?%68ost=…`."""
    return asked_host({unquote(name): unquote(value) for option in re.split("[?&]", rest) for name, _, value in [option.partition("=")]}, unquote(host))


def postgres_keywords(text: str) -> dict[str, str]:
    """What PostgreSQL's `host=… dbname=…` sets."""
    return {name: re.sub(r"(?s)\\(.)", r"\1", quoted or bare) for name, quoted, bare in re.findall(PAIR, text)}


def asked_host(given: dict[str, str], host: str = "") -> str:
    """The server these options name, else the host that stands before them; "" for a socket. PostgreSQL connects to `hostaddr`, but a
    host elsewhere beside one of this computer is where a tunnel leads."""
    hosts = [found for one in (given.get("host", host), given.get("hostaddr", "")) if (found := bare_host(one))]
    return farthest_host(hosts) if hosts else UNKNOWN if "service" in given else ""


def bare_host(hosts: str) -> str:
    """The host that decides in `HOST:PORT,HOST:PORT` or SQL Server's `tcp:HOST\\INSTANCE,PORT`."""
    found = []
    for host in re.sub(r"^(?:tcp|np|lpc|admin):", "", hosts).split(","):
        host = host.lstrip("\\")  # Two stand before the host of a pipe, as in `np:\\HOST\pipe\sql\query`.
        if host.startswith((".", "(local")):  # SQL Server's names for this computer.
            host = "localhost"
        elif host.startswith("["):
            host = host.partition("]")[0] + "]"
        elif host.count(":") < 2:  # No bare IPv6 address.
            host = re.split(r"[:\\]", host)[0]
        found += [] if host.isdecimal() and len(host) < 6 else [host]  # SQL Server's port. A larger number is an address.
    return farthest_host(found or [""])


def is_local(host: str) -> bool:
    """Whether a host is this computer or a container on it."""
    return not host or (LOCAL_HOST.fullmatch(host) or LIKELY_HOST.fullmatch(host)) is not None


def farthest_host(hosts: list[str]) -> str:
    """The one of these hosts that decides: one elsewhere, else one that is known."""
    return min(hosts, key=lambda host: 2 if UNKNOWN in host or "`" in host else int(is_local(host)))
