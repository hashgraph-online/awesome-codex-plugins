"""List what an attacker would try first in a web project: every door, every open table and every secret in reach.

It reads files and Git's history, and runs none of the project's code. Each row is a lead to try against a local copy:
a door with a check in sight can still hand one customer's data to another, and one without may be public on purpose.
Secrets are named by place, never shown."""

from __future__ import annotations

import argparse
import base64
from collections.abc import Iterator
import json
from pathlib import Path, PurePosixPath
import platform
import re
from typing import Any

from ..changes import leftover_code as _leftover_code
from ..changes import provenance as _provenance
from ..core import output as _output
from ..core import recognize_tests as _recognize_tests
from ..core import redaction as _redaction
from ..core import storage as _storage
from ..core import wording as _wording
from ..guard.wipe_addresses import bare_host, final_host, is_local
from ..guard.wipe_calls import UNKNOWN
from ..guard.wipe_settings import HOSTS, SETTING
from ..testing import line_mutants as _line_mutants
from . import project_code as _project_code
from . import scanned_code as _scanned_code
from . import security_data as _data
from . import security_doors as _doors
from . import security_sheet as _sheet
from . import shared_checks as _shared_checks
from . import unread_routes as _unread_routes
from .python_strangers import strangers_of

SHOWN = 60
SECRET_NAME = r"\w*(?:SECRET|PASSWORD|PASSWD|TOKEN|SALT|PRIVATE_KEY|API_KEY|SIGNING_KEY|ENCRYPTION_KEY)\w*"
BROWSER = r"\b(?:NEXT_PUBLIC|VITE|REACT_APP|EXPO_PUBLIC|NUXT_PUBLIC|GATSBY|PUBLIC)_"
CALLER = r"(?:req|request|ctx|c|event)\.(?:req\.)?\w*"
IDENTITY = r"(?:role|roles|isAdmin|is_admin|userId|user_id|ownerId|owner_id|price|unit_?amount|amount|total|discount|credits)"
RISKS = tuple((kind, re.compile(pattern, re.IGNORECASE), text) for kind, pattern, text in (
    ("exposed-secret", BROWSER + r"\w*(?:SECRET|SERVICE_ROLE|PRIVATE|PASSWORD|ADMIN_KEY)\w*|" + BROWSER + r"(?:OPENAI|ANTHROPIC|GEMINI|MISTRAL|GROQ|RESEND|SENDGRID|TWILIO)\w*KEY\w*",
     "its prefix puts this secret in the page that every visitor downloads"),
    ("exposed-secret", r"\bdangerouslyAllowBrowser\s*:\s*true", "the model provider's key goes to every visitor's browser"),
    ("known-secret", rf"\benv\W{{1,3}}(?!\w*(?:ANON|PUBLIC|PUBLISHABLE|SITE_)){SECRET_NAME}\W{{0,3}}\s*(?:\|\||\?\?)\s*[\"'][^\"'\s]{{3,}}[\"']"
     rf"|(?:getenv|environ\.get|\benv(?:\.\w+)?|\bconfig)\(\s*[\"']{SECRET_NAME}[\"']\s*,\s*(?:default\s*=\s*)?[\"'][^\"'\s]{{3,}}[\"']"
     r"|^\s*(?:(?:export\s+)?const\s+|app\.)?(?:\w+_)?(?:SECRET_KEY|JWT_SECRET|SESSION_SECRET|AUTH_SECRET)\s*=\s*[\"'][^\"'\s]{6,}[\"']"
     r"|\bsecret\s*:\s*[\"'][^\"'\s]{4,}[\"']|\bjwt\.(?:sign|encode|verify|decode)\(\s*(?:\{[^}\n]*\}|[^,\"'`\n{]+),\s*[\"'][^\"'\n]{3,}[\"']",
     "everyone who can read the code knows this secret, and can sign what it signs"),
    ("sql-text", r"\b(?:query|execute|raw|\$queryRawUnsafe|\$executeRawUnsafe)\(\s*(?:f[\"']|`[^`]*\$\{|[\"'][^\"'\n]*[\"']\s*(?:\+|%|\.format\())"
     r"|(?:\bf[\"']|(?<![\w)])`)(?:select|insert into|update|delete from)\b[^\"'`\n]*\{|[\"'`](?:select|insert into|update|delete from)\b[^\"'`\n]*(?:=|like|\()\s*'?[\"'`]\s*\+",
     "a value is written into the SQL text instead of being passed beside it"),
    ("shell-text", r"(?:(?<![\w.])|\b(?:child_process|cp)\.)exec(?:Sync)?\(\s*(?:`[^`]*\$\{|[\"'][^\"']*[\"']\s*\+)|\bos\.system\(\s*f?[\"'][^\"']*(?:\{|[\"']\s*[+%])|\bshell\s*=\s*True", "a shell runs this text"),
    ("raw-html", r"\bdangerouslySetInnerHTML\b(?!.*JSON\.stringify)|\.innerHTML\s*=(?!=|\s*[\"'`][^$]*[\"'`]\s*;?\s*$)|\bv-html\s*=|\{@html\b|\|\s*safe\b\s*\}\}|\bmark_safe\(",
     "what a user typed can run as code if it reaches this HTML"),
    ("runs-code", r"(?<![\w.])eval\(\s*(?![\"')])|\bnew Function\(\s*(?!\))|\bpickle\.loads?\(|\byaml\.load\((?![^)]*Safe)", "it runs what it is given"),
    ("open-origin", r"\borigin\s*:\s*(?:true|[\"']\*[\"'])[^}\n]*credentials\s*:\s*true|credentials\s*:\s*true[^}\n]*\borigin\s*:\s*(?:true|[\"']\*[\"'])"
     r"|\ballow_origins\s*=\s*\[\s*[\"']\*[\"']\s*\]", "any site may call this in a visitor's name"),
    ("no-certificate-check", r"\brejectUnauthorized\s*:\s*false|\bverify\s*=\s*False\b|\bInsecureSkipVerify\s*:\s*true|\bNODE_TLS_REJECT_UNAUTHORIZED\b", "it accepts any certificate, or a token it did not verify"),
    ("unverified-token", r"\bverify_signature[\"']?\s*:\s*False|\balgorithms?[\"']?\s*[:=]\s*\[?\s*[\"']none[\"']", "a token counts without its signature"),
    ("debug-on", r"^\s*DEBUG\s*=\s*True\b|\bapp\.run\([^)]*debug\s*=\s*True|\bALLOWED_HOSTS\s*=\s*\[\s*[\"']\*[\"']", "error pages show code and settings to visitors"),
    ("weak-cookie", r"\bhttpOnly\s*:\s*false|\bhttponly\s*=\s*False|\bSESSION_COOKIE_(?:SECURE|HTTPONLY)\s*=\s*False", "a script on the page, or anyone on the network, can read this cookie"),
    ("guessable", r"\b(?:code|\w*(?:token|secret|otp|password|passcode|session)\w*)\s*[:=][^=\n]*\b(?:Math\.random\(|random\.(?:random|randint|choice)\()", "this value can be guessed"),
    ("weak-password-hash", r"\b(?:md5|sha1|sha256)\b[^\n]*\bpassw|\bpassw\w*[^\n]*\b(?:md5|sha1|sha256)\b", "stolen passwords hashed this way are read back quickly"),
    ("open-fetch", rf"\b(?:fetch|axios(?:\.\w+)?|requests\.\w+|urlopen|httpx\.\w+)\(\s*{CALLER}(?:query|body|params|args|json|form)\b", "a caller chooses which address the server opens"),
    ("open-redirect", rf"\bredirect\(\s*(?:\d+\s*,\s*)?{CALLER}(?:query|body|params|args)\b", "a caller chooses where a visitor is sent"),
    ("trusts-caller", rf"\b(?:body|input|payload|query)\??(?:\.|\[[\"']|\.get\([\"']){IDENTITY}\b|\{{[^}}=]*\b{IDENTITY}\b[^}}=]*\}}\s*=\s*(?:await\s+)?(?:{CALLER}(?:body|json|query)\b|body\b|input\b)",
     "the caller says who they are, what they may do or what it costs"),
    ("no-gateway-check", r"^\s*verify_jwt\s*=\s*false\b", "Supabase lets every caller through to this function"),
    ("source-maps", r"\bproductionBrowserSourceMaps\s*:\s*true|\bsourcemap\s*:\s*true", "visitors can read the source code"),
    ("wipes-data", r"\bmigrate[ :](?:reset|fresh)\b|--accept-data-loss|--force-reset|\bdb reset\b.*--linked|\bterraform (?:destroy|apply\b.*-auto-approve)|\bdb:(?:drop|reset|wipe)\b|\bdrop database\b"
     r"|\bskip_final_snapshot\s*=\s*true|\bdeletion_protection\s*=\s*false", "pointed at production, it takes the data with it")))
SCRIPTS = re.compile(r"(?:^|/)(?:package\.json|[Mm]akefile|\.?[Jj]ustfile)$|\.(?:sh|ps1|ya?ml|tf)$")
RISK_FILES = {"no-gateway-check": re.compile(r"\.toml$"), "wipes-data": SCRIPTS,
              "source-maps": re.compile(r"(?:^|/)(?:next|vite|svelte|nuxt|webpack)\.config\.\w+$")}
# Kinds a development-only file may hold: its settings never reach a visitor.
DEVELOPMENT = re.compile(r"(?:^|[/_.-])(?:dev|local|test|testing|development|example|demo|seed)(?:[/_.-]|$)", re.IGNORECASE)

FIREBASE_APP = re.compile(r"\b(?:authDomain|firebaseapp|firebaseConfig|messagingSenderId)\b")
KEY_HEAD = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")
# Keys that begin the way their makers write them, and the part of each that is the same for everyone.
TOKEN = re.compile(rf"{_redaction.TOKEN.pattern}|(?<![\w.-])(?:xai-[A-Za-z0-9]{{40,}}|SK[a-f0-9]{{32}}|key-[a-f0-9]{{32}})", re.ASCII)
TOKEN_START = re.compile(r"[A-Za-z]+_(?:live|test|secret|pat|v1)_|sk-(?:proj|svcacct|admin|ant)-|A[KS]IA|LS0t|SK|[A-Za-z\d]+[-_.]")
MADE_UP = re.compile(r"x{4}|example|placeholder|your[-_ ]|change|replace|insert|<|\$\{|\.\.\.|dummy|fake|sample|1234567", re.IGNORECASE)
# An address, with the password in it. A `$` belongs to the password unless a variable is all there is, and so does all but a port before the `@`.
ADDRESS = re.compile(r"\b(?P<scheme>[a-z][\w+]*)://(?:[^/\s:@\"'`<{]*(?::(?P<word>(?!\d+[/;,])[^\s\"'`<{]{1,200}))?@)?(?P<host>\[[\da-f:]+\]|[\w.%-]+)(?=(?P<options>[^\s\"'`<]{0,2000}))", re.IGNORECASE)
NO_PASSWORD = re.compile(r"\$\w+|%\w+%?|\*+|(?:pass(?:word|wd)?|secret|user|postgres|root|admin|mysql|mongo|redis|guest|test|local|dev)\w{0,4}", re.IGNORECASE)
PASSWORD = re.compile(r"\b\w*(?:password|passwd|pwd)\b[\"']?\s*(?::|=>?)\s*[\"'](?P<value>(?=[^\"'\s]*\d)(?=[^\"'\s]*[A-Za-z])[^\"'\s(){}|<>]{8,})[\"']", re.IGNORECASE)
WORDS = re.compile(r"[/$.]|[a-z]+(?:[-_.:/][a-z\d]+)+$|.*(?:://|p[a@]ss|test|demo|admin|qwert)", re.IGNORECASE)  # A path, a class name, a hash or a password for show.
ENV_FILE = re.compile(r"(?:^|/)\.env(?:\.(?!example|sample|template|dist|test|ci|defaults|schema|vault)[\w.-]+)?$", re.IGNORECASE)
SECRET_SETTING = re.compile(r"KEY|SECRET|TOKEN|PASS", re.IGNORECASE)
PASSWORD_SETTING = re.compile(r"(?:PASS(?:WORD|WD|PHRASE)?|PWD)$", re.IGNORECASE)
SERVER_SETTING = re.compile(r"(\w+?)(?:HOST|SERVER)(?:ADDR|NAME)?$")  # The password for `DB_HOST` begins with `DB_` too, and that for `PGHOST` with `PG`.
DATABASE_SETTING = re.compile(r"(?:^|_)(?:DB|DATABASE|PG|POSTGRES|MYSQL|MARIADB|MONGO)")
BUILT = re.compile(r"\.(?:lock|svg|snap|map|ipynb)$|(?:package-lock\.json|pnpm-lock\.yaml)$")
DATABASES = re.compile(r"^(?:postgres(?:ql)?|mysql|mariadb|mongodb|rediss?|amqps?|libsql|sqlserver|cockroachdb)(?:\+\w+)?$", re.IGNORECASE)
MESSAGES = re.compile(r"^(?:RESEND|SENDGRID|POSTMARK|MAILGUN|TWILIO|SMTP_PASS|SLACK_WEBHOOK)", re.IGNORECASE)
MAIL_HOST = re.compile(r"(?:SMTP|MAIL)\w*_(?:HOST|SERVER)$", re.IGNORECASE)
MAIL_TRAP = re.compile(r"mailtrap|ethereal|mailhog|mailpit", re.IGNORECASE)
LOCKS = re.compile(r"(?:^|/)(?:package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|uv\.lock|poetry\.lock|Pipfile\.lock|pdm\.lock|go\.sum|"
                   r"Cargo\.lock|Gemfile\.lock|composer\.lock|requirements[\w.-]*\.txt)$")
MANIFESTS = re.compile(r"(?:^|/)(?:package\.json|pyproject\.toml|requirements[\w.-]*\.txt|go\.mod|Cargo\.toml|Gemfile|composer\.json)$")
# What a project that real people use has somewhere, and what happens without it.
SAFEGUARDS = (
    ("limits how often someone may try", r"rate.?limit|throttl|\blimiter\b|slowapi|turnstile|captcha|too.?many.?requests", "passwords can be guessed, and a paid service behind a door can run up a bill"),
    ("checks what a request holds", r"\b(?:zod|yup|joi|valibot|ajv|superstruct|arktype|pydantic|marshmallow|class-validator|wtforms|cerberus|typebox|validator)\b", "a request can carry fields, sizes and amounts nobody expected"),
    ("reports errors to someone", r"\b(?:sentry|bugsnag|rollbar|honeybadger|datadog|newrelic|opentelemetry|airbrake|logfire|axiom|betterstack|logtail)\b", "customers find out first when something breaks"),
    ("sets security headers", r"\bhelmet\b|content-security-policy|x-frame-options|secure_headers|SecurityMiddleware|secureHeaders|talisman|strict-transport-security", "other sites can put this one in a frame, and injected scripts run freely"))
REFUSAL = r"\b(?:401|403|404)\b|unauthori[sz]ed|forbidden|denied"


def _claims(token: str) -> dict[str, Any]:
    """What a JSON web token says about itself."""
    try:
        part = token.split(".")[1]
        found = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except (IndexError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def _token(token: str, text: str) -> str | None:
    """What kind of secret this is, or None for one that is meant to be seen or made up."""
    if token.startswith("eyJ"):
        claims = _claims(token)
        return "a Supabase service key, which skips every row rule" if claims.get("role") == "service_role" and claims.get("iss") != "supabase-demo" else None
    if len(set(token)) < 10 or MADE_UP.search(token) or token.startswith("LS0t") and len(token) < 60:  # Every private key begins like this, in Base64.
        return None
    if token.startswith("AIza"):
        return None if FIREBASE_APP.search(text) else "a Google key, open to every Google service it was not restricted from"
    start = TOKEN_START.match(token)
    return f"a {'test ' if '_test_' in token else ''}key" + (f" that starts with {start[0]}" if start else "")


def _password(address: re.Match[str]) -> bool:
    """Whether an address holds the password of a server that is not on this computer. One of a few letters is made up, but GitHub
    warns about any at MongoDB's own hosts."""
    word, host = address["word"], final_host(address["host"], address["options"]).lower()
    return bool(word and (len(word) > 4 or host.endswith(".mongodb.net")) and not is_local(host) and not MADE_UP.search(address[0])
                and not NO_PASSWORD.fullmatch(word))


def _settings(text: str) -> Iterator[tuple[int, str, str]]:
    """Each `NAME=value` of a settings file, with its line."""
    return ((number, match["name"], match["value"]) for number, line in enumerate(text.splitlines(), 1) if (match := SETTING.match(line)))


def holds_secrets(text: str) -> bool:
    """Whether a settings file such as `.env` has a real value for a secret."""
    rows = [(name.upper(), value) for _, name, value in _settings(text)]
    servers = [(found[1], is_local(bare_host(value))) for name, value in rows if (found := SERVER_SETTING.match(name))]

    def here(name: str) -> bool:
        """Whether a password opens nothing beyond this computer: it is for the server named alike or, without one, for a database when all of them run here."""
        own = [local for start, local in servers if name.startswith(start)] or [
            local for start, local in servers if DATABASE_SETTING.search(start) and DATABASE_SETTING.search(name)]
        return bool(own) and all(own)

    def secret(name: str, value: str) -> bool:
        if address := ADDRESS.search(value):
            return _password(address)
        if not SECRET_SETTING.search(name) or re.search(BROWSER + r"|PUBLISHABLE|ANON_KEY|_(?:FILE|PATH)$", name) or MADE_UP.search(value) or NO_PASSWORD.fullmatch(value):
            return False
        return len(value) >= 6 and not here(name) if PASSWORD_SETTING.search(name) else len(value) >= 12

    return any(secret(name, value) for name, value in rows)


def secrets_in(name: str, text: str, *, code: bool) -> list[tuple[int, str, str]]:
    """The first secret of each line in a file: the line, what the secret is, and its text, to compare and never to show."""
    if BUILT.search(name):
        return []
    found: dict[int, tuple[str, str]] = {}
    for match in KEY_HEAD.finditer(text):
        body = re.match(r"[A-Za-z0-9+/=]*", re.sub(r"\\[nr]|[\s\"'\\]", "", text[match.end():match.end() + 400]))
        if body and len(body[0]) > 80 and len(set(body[0])) > 20:
            found[match.start()] = "a private key", match[0] + body[0]
    found |= {match.start(): (what, match[0]) for match in TOKEN.finditer(text) if (what := _token(match[0], text))}
    found |= {match.start(): ("a password inside an address", match[0]) for match in ADDRESS.finditer(text) if _password(match)}
    if code and not DEVELOPMENT.search(name):
        found |= {match.start(): ("a password written into the code", match[0]) for match in PASSWORD.finditer(text)
                  if not WORDS.match(match["value"]) and not MADE_UP.search(match["value"])}
    lines: dict[int, tuple[str, str]] = {}
    for at, (what, secret) in sorted(found.items()):
        lines.setdefault(text.count("\n", 0, at) + 1, (what + (" in a test" if _recognize_tests.is_test_path(name) else ""), secret))
    return [(line, what, secret) for line, (what, secret) in lines.items()]


def _secrets(sources: _project_code.Sources) -> Iterator[dict[str, Any]]:
    """Secrets in the files that belong to the project, named by kind and place. Each has a fingerprint of what an answer is about, beyond its line."""
    listed = _provenance.git(sources.root, "ls-files", "-z", check=False)
    tracked = set((listed or "").split("\0"))
    ignored = any(".env" in line for line in sources.text(".gitignore").splitlines())

    def row(name: str, line: int | None, text: str, *about: str) -> dict[str, Any]:
        return {"kind": "secret", "file": name, "line": line, "text": text, "fingerprint": _scanned_code.hashed(*about)}

    for name in sources.names:
        text = "" if BUILT.search(name) else sources.text(name)
        if ENV_FILE.search(name) and holds_secrets(text):
            said = ("Git keeps this file, so everyone with the code has its secrets" if name in tracked
                    else "Git does not ignore this file, so the next commit gives its secrets to everyone with the code" if listed is not None
                    else "" if ignored else "no .gitignore names this file, so the first commit would give its secrets to everyone with the code")
            if said:
                yield row(name, None, said, said, text)
            continue
        yield from (row(name, line, what, secret) for line, what, secret in secrets_in(name, text, code=name in sources.code))
    commit, known = "", set()
    for line in (_provenance.git(sources.root, "-c", "core.quotePath=false", "log", "--all", "--diff-filter=D", "--no-renames", "--relative", "--raw", "--abbrev=12", "--format=%h",
                                 "--", ":(glob)**/.env", ":(glob)**/.env.*", check=False) or "").splitlines():
        change, _, name = line.partition("\t")
        if not name:
            commit = change or commit
        elif ENV_FILE.search(name) and name not in tracked and (left := (name, change.split()[2])) not in known:  # The same content can be deleted on several branches.
            known.add(left)
            yield row(name, None, f"deleted in {commit}, but the history still holds its secrets: replace each one where it was issued", left[1])


def _risks(sources: _project_code.Sources, answering: set[str]) -> Iterator[dict[str, Any]]:
    for name in sources.names:
        suffix = PurePosixPath(name).suffix.lower()
        code = name in sources.code and suffix not in (".rules", ".toml", ".yml", ".yaml") and (name in answering or not _leftover_code.SPEAKS.search(name))
        kinds = [(kind, pattern, why) for kind, pattern, why in RISKS
                 if (RISK_FILES[kind].search(name) if kind in RISK_FILES else name in answering if kind == "trusts-caller" else code)
                 and not (kind in ("debug-on", "known-secret", "weak-cookie") and DEVELOPMENT.search(name))]
        if not kinds or _recognize_tests.is_test_path(name):
            continue
        text = sources.code.get(name) or sources.text(name)
        running: list[str] = []  # Its lines without comments, made when one is wanted.
        for number, line in enumerate(text.split("\n")):
            if 5 < len(line) < 2000:
                for kind, pattern, why in kinds:
                    if pattern.search(line):
                        running = running or _line_mutants.code(text, suffix, strings=True).split("\n")
                        if pattern.search(running[number]):
                            yield {"kind": kind, "file": name, "line": number + 1, "text": why}


def _reach(sources: _project_code.Sources) -> list[dict[str, Any]]:
    """What starting this project here would touch. The settings are read from disk, since Git ignores them, and only their names are told."""
    folders = sorted({".", *(PurePosixPath(name).parent.as_posix() for name in sources.names if MANIFESTS.search(name))})
    files = [path.relative_to(sources.root).as_posix() for folder in folders for path in sorted((sources.root / folder).glob(".env*")) if path.is_file() and ENV_FILE.search(path.name)]
    settings = [(file, *row) for file in files for row in _settings(sources.text(file))]
    production = {value for file, _, _, value in settings if "production" in file}
    rows = []
    for file, number, name, value in settings:
        scheme, _, rest = value.partition("://")
        address = ADDRESS.match(value)
        host = final_host(address["host"] if address else value, rest)
        remote = UNKNOWN not in host and not is_local(host)
        what = ("a database that is not on this computer" + (", the one production uses" if "production" not in file and value in production else "")
                if remote and (DATABASES.match(scheme) if rest else name.upper() in HOSTS) else "a hosted Supabase project" if remote and address and "SUPABASE" in name.upper() else
                "live payments" if re.match(r"[rs]k_live_", value) else "a service that sends real messages"
                if MESSAGES.match(name) and len(value) > 12 and not MADE_UP.search(value) or remote and MAIL_HOST.search(name) and not MAIL_TRAP.search(value) else None)
        if what:
            rows.append({"file": file, "line": number, "name": name, "text": what})
    return rows


def _absent(sources: _project_code.Sources) -> list[dict[str, str]]:
    manifests = [name for name in sources.names if MANIFESTS.search(name)]

    def found(pattern: str, texts: dict[str, str]) -> bool:
        """Whether code says so, rather than a comment about what is still to do."""
        wanted = re.compile(pattern, re.IGNORECASE)
        return any(wanted.search(_line_mutants.code(text, PurePosixPath(name).suffix.lower(), strings=True)) for name, text in texts.items() if wanted.search(text))

    everything = {**{name: sources.text(name) for name in manifests}, **sources.code}
    rows = [{"what": what, "why": why} for what, pattern, why in SAFEGUARDS if not found(pattern, everything)]
    if manifests and not any(LOCKS.search(name) for name in sources.names):
        rows.append({"what": "locks the versions of its packages", "why": "the next install can bring in code nobody chose"})
    if not found(REFUSAL, sources.tests):
        rows.append({"what": "tests that someone without the right is refused", "why": "the next change can open a door without anyone noticing"})
    return rows


def scan(root: Path) -> tuple[dict[str, Any], list[_sheet.Row]]:
    """The report, and each way in as a row that wants an answer."""
    sources = _project_code.Sources(root)
    doors = _doors.doors(sources)
    shared = _shared_checks.shared(sources)
    tables, gaps = _data.tables(sources)
    rules, unknown = _data.rules(sources)
    worst = list(dict.fromkeys(["secret", "open-rules", "any-account-rules", *(kind for kind, _, _ in RISKS)]))
    findings = sorted([*_secrets(sources), *rules, *_risks(sources, {door.file for door in doors})], key=lambda row: worst.index(row["kind"]))
    rows = [door.as_dict() for door in doors]
    for door, row in zip(doors, rows):
        above = [one for one in shared if one["file"] == door.file and "under" in one and door.path.startswith(one["under"])
                 and (one["line"] < door.line or door.file.endswith(".rs"))]  # In Rust it follows the routes it covers.
        door.above = " ".join(one["fingerprint"] for one in above)
        if above and not door.check:
            row["maybe"] = f"{above[-1]['text'].partition(', for ')[0]} in line {above[-1]['line']}"
    unknown += [f"{name} is no Python that {platform.python_version()} can read, so a sign-in there counts by its name, optional or not." for name in strangers_of(sources).unread]
    shown = [{name: value for name, value in row.items() if name != "fingerprint"} for row in findings[:SHOWN]]  # A weak secret can be guessed from it.
    report = {"success": True, "doors": rows, "shared_checks": shared, "tables": [table.as_dict() for table in tables], "findings": shown, "more": max(0, len(findings) - SHOWN),
              "starting_it_touches": _reach(sources), "absent": _absent(sources) if doors else [], "gaps": gaps + unknown + _unread_routes.unread(sources, doors)}
    return report, _sheet.rows(doors, tables, findings, sources)


def _where(row: dict[str, Any]) -> str:
    return row["file"] + (f":{row['line']}" if row["line"] else "")


def _text(report: dict[str, Any]) -> list[str]:
    if "doors" not in report:
        return [report["error"]]
    rows, tables = report["doors"], [table for table in report["tables"] if table["problems"]]
    unasked, asked = [row for row in rows if not row["check"]], [row for row in rows if row["check"]]
    doubted = [row for row in asked if "optional" in row]
    lines = [f"{_wording.plural(len(rows), 'door')}, {len(unasked)} with no check in sight{f' and {len(doubted)} whose check may let everyone through' if doubted else ''}. "
             f"{_wording.plural(len(report['tables']), 'table')}, {len(tables)} open. "
             f"{_wording.plural(len(report['findings']) + report['more'], 'other lead')}."]

    def group(title: str, items: list[str], more: int = 0) -> None:
        more += max(0, len(items) - SHOWN)
        if items:
            lines.extend(["", title, *(f"  {item}" for item in items[:SHOWN]), *([f"  and {more} more"] if more else [])])

    def door(row: dict[str, Any]) -> str:
        notes = [*([row["check"]] if row["check"] else []), *([f"{row['optional']} {'may let' if row['check'] else 'lets'} everyone through"] if "optional" in row else []),
                 *(["no owner in sight"] if row["check"] and row["takes_id"] and not row["owner"] else []),
                 *([f"maybe covered by {row['maybe']}"] if "maybe" in row else []), *([f"the code of {row['not_found']} was not found"] if "not_found" in row else [])]
        return f"{row['method']} {row['path']}  {_where(row)}" + (f" ({', '.join(notes)})" if notes else "")

    group("Starting this project here touches these: name a throwaway copy first", [f"{_where(row)} {row['name']}: {row['text']}" for row in report["starting_it_touches"]])
    group(f"No check in sight{', though one further down may stand in front of it' if report['shared_checks'] else ''}: ask as a stranger", [door(row) for row in unasked])
    group("A check that may let everyone through: ask as a stranger", [door(row) for row in doubted])
    group("Takes an id: ask for another customer's", [door(row) for row in asked if row["takes_id"]])
    group("Checks in front of several doors: read which they cover", [f"{_where(row)} {row['text']}" for row in report["shared_checks"]])
    group("Tables", [f"{table['table']}  {_where(table)} {'; '.join(table['problems'])}" for table in tables])
    group("Leads", [f"[{row['kind']}] {_where(row)} {row['text']}" for row in report["findings"]], report["more"])
    group("Nothing here", [f"{row['what']}: {row['why']}" for row in report["absent"]])
    group("Not looked at", report["gaps"])
    group("Counted as checked, for the word in brackets: read whether it really asks", [door(row) for row in asked if not row["takes_id"] and "optional" not in row])
    return lines + _sheet.lines(report.get("sheet"))


def run(args: argparse.Namespace) -> int:
    try:
        root = _storage.listed(_storage.resolve_path(args.target_dir))
        report, ways_in = scan(root)
        if args.sheet:
            report["sheet"] = _sheet.update(root, ways_in, report["shared_checks"])
            report["success"] = report["sheet"]["complete"]
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1, text=_text)
    return _output.print_json(report, 0 if report["success"] else 1, text=_text)
