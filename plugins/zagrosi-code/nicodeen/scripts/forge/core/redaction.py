"""Hide secrets in text before it is shown or saved: keys, tokens, passwords and what is assigned to a secret's name."""

from __future__ import annotations

import re

ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")  # Colors and cursor moves in a terminal's output.
REDACTED = "[REDACTED]"
# Controls, invisible format characters, bidirectional controls, separators, blank fillers and lone surrogates would
# hide, reorder or break text. A fixed list, not the running Python's Unicode tables, keeps the bytes the same.
HIDDEN = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\xad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f"
                    "\u2028-\u202e\u2060-\u206f\u2800\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\uffff\ud800-\udfff"
                    "\U00013430-\U0001343f\U0001bca0-\U0001bca3\U0001d173-\U0001d17a\U000e0000-\U000e0fff]")
# Keys print with real or escaped line breaks (`\n`, or `\\n` for JSON inside JSON), on one line with spaces as
# `echo $KEY` does, sometimes behind a line prefix such as pytest's `E   + ` or a container name, and the tail
# limit can cut them at either end. A cut that lands inside the prefix of the first kept line, a prefix that
# changes from line to line, or under 16 characters of body after a cut end still leaves that part.
_BREAK = r"(?:\r?\n|(?:\\{1,2}r)?\\{1,2}n)"
_LABEL = r"[A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"
_BEGIN = rf"(?:^(?P<prefix>[^\r\n]*?))?-----BEGIN {_LABEL}"
_NEXT_LINE = rf"{_BREAK}(?:(?P=prefix))?[ \t]*+"
_HEADER = r"(?:Proc-Type|DEK-Info|Version|Comment):"
_QUOTING = rf"{_HEADER}[^\r\n\\]*-----BEGIN {_LABEL}(?={_BREAK})"  # A header that ends as another key begins.
_KEY_LINE = rf"(?>{_NEXT_LINE}(?:(?!{_QUOTING}){_HEADER}[^\r\n\\]*+|[A-Za-z0-9+/=]*+[ \t]*+)(?={_BREAK}|\Z))"
# What stands between the first line of a key and its last. In a long row of quoting headers each could start a key, and would read all the rest.
_INSIDE = rf"{_KEY_LINE}*(?:(?>{_NEXT_LINE}{_QUOTING}){_KEY_LINE}*){{0,3}}"
_BODY_LINE = rf"(?>{_NEXT_LINE}[A-Za-z0-9+/=]{{16,}}+[ \t]*+(?={_BREAK}|\Z))"
# Unexpanded variables, template fields, empty markers, rows of stars, what a form asks for and the place where a secret is kept are never secrets.
_STARS = "[*\u2022]+"
_PLACEHOLDER = re.compile(_STARS + r"|\$\{?[A-Za-z_]\w*\}?|%[A-Za-z_]\w*%|\$?\{\{.*\}\}|<[^<>]*>|\.env[\w.]*|op://\S+|(?i:undefined|null|nil|none|required|optional|1password\S*)")
_AUTHORIZATION = re.compile(r"(?i)(?:(?<![A-Za-z0-9])|(?<=\\[nrt]))(?:proxy-)?authorization\\?[\"']?[ \t]*"
                            r"(?P<separator>[:=])[ \t]*\\?[\"']?(?:(?P<scheme>[a-z][\w-]*)[ \t]+)?(?P<credential>[^\s\"'\\,;]+)")


def _authorization(match: re.Match) -> str:
    credential = match["credential"]
    masked = credential.startswith(REDACTED) and not any(map(str.isalnum, credential[len(REDACTED):]))  # A dot, a bracket or a mark may follow.
    if (masked or len(credential) < 8 or _PLACEHOLDER.fullmatch(credential)
            or (match["separator"] == ":" and not match["scheme"] and credential.isalpha() and credential.islower())):
        return match[0]
    return match[0][:match.start("credential") - match.start()] + REDACTED


# What services issue, told by its form alone.
TOKEN = re.compile(r"(?<![\w.-])(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|(?:xox[abeoprs]|xapp)-[A-Za-z0-9-]{10,}"
                   r"|sk-[\w-]{20,}|[rs]k_(?:live|test)_[A-Za-z0-9]{10,}|whsec_[A-Za-z0-9+/]{20,}|A(?:KI|SI)A[A-Z0-9]{16}|AIza[\w-]{35}"
                   r"|(?:do[opr]_v1|gsk|hf|lin_(?:api|oauth|wh)|napi|nfp|npm|ntn|r8|re_(?=\w*\d)[A-Za-z0-9]{8}|rubygems|sbp|shp(?:at|ca|pa|ss)|vc[a-z])_[A-Za-z0-9]{20,}"
                   r"|(?:(?:gl(?:cbt|dt|ft|pat|ptt|rt|soat)|GOCSPX|HRKU|PMAK|pypi)-|(?:dckr_pat|figd|glsa|pscale_[a-z]+|sb_secret|sntry[su])_)[\w-]{20,}"
                   r"|(?:SG\.[\w-]{16,}|hv[bs]|ya29|\w{14}\.atlasv1|[MNO][\w-]{23,28}\.[\w-]{6})\.[\w-]{20,}|eyJ[\w-]{5,}\.eyJ[\w-]{5,}\.[\w-]*"
                   r"|hooks\.slack\.com/\w+/[\w/]{20,}|discord(?:app)?\.com/api/webhooks/\d+/[\w-]{20,}|(?:bot)?\d{8,10}:AA[\w-]{30,}"
                   r"|LS0tLS1CRUdJTi[A-Za-z0-9+/=]*)", re.ASCII)
# What a command takes as a password: behind a short option only of these programs, as `-p` is a port, a path or a package to others.
# Up to that option, a quoted argument and a line that ends in a backslash belong to the command. The name of a program is a file's,
# which has no more than 255 characters.
_GAP = r"(?:\.exe)?\\?[\"']?[ \t](?>\"[^\"\r\n]{0,400}\"|'[^'\r\n]{0,400}'|\\\r?\n|[^\r\n;|&]){0,400}?(?<=\s)"
_OPTION = re.compile(
    rf"((?:\b(?:mysql|mariadb)[\w-]{{0,250}}+{_GAP}-p|\b(?:redis|valkey)-cli{_GAP}-(?:a|-pass)[ \t]+"
    rf"|\b(?:sshpass|mongo(?:sh|dump|restore|export|import)?|sqlcmd|(?:docker|podman|registry|az) login){_GAP}-[pP][ \t]*"
    r"|(?<![\w-])--(?:[\w-]+-secret|(?:[\w-]+-)?(?:password|passphrase|token|api-?key|(?:access|account|secret)-key))[ \t]+)\\?[\"']?)"
    r"(?![\d.]+:|-)(?P<value>[^\s\"'`\\$<{][^\s\"'`\\]{6,}[^\s\"'`\\;|&,)])")


# A key without its start: base64 lines behind one repeated prefix, up to its last line.
_FOOTER = re.compile(rf"-----END {_LABEL}")
_FOOTED_KEY = re.compile(rf"^(?P<prefix>(?:[^\r\n]{{0,63}}?[^ \t\r\n])??[ \t]*+)(?>[A-Za-z0-9+/=]++[ \t]*+{_BREAK}(?P=prefix))+-----END {_LABEL}", re.MULTILINE)
_KEY_LINES = 1000  # More than the longest key has.


def _redact_footed_keys(text: str) -> str:
    """Look only above a key's last line, as far up as a key goes: in a long list, where each line could be its first, a search from
    the top takes time that grows with the square of the list."""
    parts, done, start = [], 0, 0
    for footer in _FOOTER.finditer(text):
        top = footer.start()
        for _ in range(_KEY_LINES):
            if (top := text.rfind("\n", start, top)) < 0:
                break
        if key := _FOOTED_KEY.search(text, max(top, start), footer.end()):
            parts += [text[done:key.start()], key["prefix"], REDACTED]
            done = key.end()
        start = footer.end()
    return "".join(parts) + text[done:]


def _option(match: re.Match) -> str:
    value = match["value"]
    return match[0] if _WORDS.fullmatch(value) or _PLACEHOLDER.fullmatch(value) or _place(value) else match[1] + REDACTED


_KEYS = [
    (re.compile(rf"{_BEGIN}{_INSIDE}{_NEXT_LINE}-----END {_LABEL}", re.MULTILINE), rf"\g<prefix>{REDACTED}"),
    (re.compile(rf"-----BEGIN {_LABEL}[ \t]*+[A-Za-z0-9+/=]{{16,}}+(?:[ \t]++[A-Za-z0-9+/=]++)*+[ \t]*+-----END {_LABEL}"),
     REDACTED),
    (re.compile(rf"{_BEGIN}{_INSIDE}{_BODY_LINE}", re.MULTILINE), rf"\g<prefix>{REDACTED}"),
]
_SECRETS = [
    (_AUTHORIZATION, _authorization),
    (re.compile(r"(?i)(\bbearer[ \t]+)[A-Za-z0-9._~+/-]{16,}=*"), rf"\1{REDACTED}"),
    (re.compile(rf"(?<=://)([^/\s:@\"']*):(?!{_STARS}@(?![^/\s\"']*@))[^/\s\"']+@"), rf"\1:{REDACTED}@"),
    (re.compile(r"(?<=://)[A-Za-z0-9_-]{20,}(?=@)"), REDACTED),
    (re.compile(rf"(\bcurl{_GAP}(?:-u[ \t]*|--user[ \t=]{{1,99}})\\?[\"']?[^\s\"'\\:$]+:)[^\s\"'`$<{{\\](?:[^\s\"'`\\]|\\(?![\"'])){{3,}}"), rf"\1{REDACTED}"),
    (_OPTION, _option),
    (TOKEN, REDACTED),
]


def _pairs(between: str) -> re.Pattern:
    """`name=value`, `"name": "value"` and `name: value` pairs up to the value; the name decides, and values need 8+ characters. Of a long
    `--a--a--a` without a value all is taken at once, or it would be read again from every place in it where a name may start."""
    return re.compile(r"(?<![\w./])(?<![\w.]-)(?P<name>[A-Za-z_][\w.-]*+(?: (?i:key))?)"
                      rf"(?:(?P<close>\\?[\"'])?{between}|(?<=[\w.-]{{200}}))", re.ASCII)


_ASSIGNMENT = _pairs(r"[ \t]*(?:=>|=(?!=)|(?P<colon>:)(?!:))[ \t]*")
# In a note, Markdown marks stand around both, and a value may stand in the next cell of a table, or in a sentence.
_NOTED = _pairs(r"[*`]*(?:(?:[ \t]+(?:\([^()\r\n]*\)|(?:for|of|on)(?:[ \t]+[\w.@-]+){1,4}?)[*`]*)?"
                r"(?:[ \t]*(?P<pair>=>|=(?!=)|(?P<colon>[:|])(?!:))|[ \t]+(?:is|was|to|[-–—]>?|→)[ \t]+)|[ \t]+)[*` \t]*")
_WORDS = re.compile(r"[^\d!@#$%^&*+=]+|[A-Z][A-Z\d]*(?:_[A-Z\d]+)+")  # Also the name of a variable.
_LONGEST = 1000  # No word and no placeholder is longer. Without an end, a long `token:{{token:{{` would be read again from every name in it.
_MIXED = re.compile(r"\d[^\dA-Za-z]*+[A-Za-z][^\d]*+\d")
_CHOSEN = re.compile(r"(?i)pass|pwd|secret")  # What a person may think up. A service puts digits into its keys and tokens.
_QUOTED = re.compile(r"(?P<quote>[\"'])(?P<value>(?:(?!(?P=quote))[^\\\r\n]|\\[^\r\n])*)")
_ESCAPED = re.compile(r"\\(?P<quote>[\"'])(?P<value>(?:[^\\\r\n]|\\(?!(?P=quote)))*)")
_BARE = re.compile(r"(?:[^\s\"'`\\&;,]++|[&;,](?![A-Za-z_][\w.-]*=))+", re.ASCII)
_OWN_LINE = re.compile(r"[ \t]*(?:(?:-|export)[ \t]+)?")
_LINE_VALUE_END = re.compile(r"(?<![ \t])[ \t]++(?:#|\(|[A-Za-z_][\w.-]*=)", re.ASCII)
_PATH = re.compile(r"(?:~|\.\.?)?(?:/[\w.@+-]+)+/?")
# Traceback source such as `token = get_token(client)` or `os.environ["TOKEN"]`: calls and subscripts that close.
_CODE = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?:(?:\((?:[^()\n]|\([^()\n]*\))*\)|\[[^\[\]\n]*\])(?:\.[A-Za-z_]\w*)*)+")
_OPENING = re.compile(r"([\"'])-{0,2}\Z")
_NAME_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+")
_SECRET_STEMS = ("CREDENTIAL", "PASSPHRASE", "PASSWD", "PASSWORD", "SECRET")
_KEY_QUALIFIERS = ("ACCESS", "ACCOUNT", "ADMIN", "API", "APP", "AUTH", "CLIENT", "CRYPTO", "DECRYPTION", "DEPLOY",
                   "ENCRYPTION", "FERNET", "HMAC", "JWT", "LICENSE", "MASTER", "PRIVATE", "ROOT", "SECRET", "SECURITY",
                   "SERVER", "SERVICE", "SESSION", "SHARED", "SIGNING", "STORAGE", "SUBSCRIPTION", "WEBHOOK", "WRITE")
_NOT_SECRET_LAST = {"ARN", "AT", "COUNT", "DATE", "DIR", "DIRECTORY", "ENABLED", "ENDPOINT", "ENV", "ERROR", "EXCEPTION",
                    "EXPIRES", "EXPIRY", "FIELD", "FILE", "FOLDER", "FORMAT", "HEADER", "HOST", "ID", "LENGTH", "LIMIT",
                    "LOCATION", "MODE", "NAME", "ON", "PATH", "PORT", "PREFIX", "PROVIDER", "REF", "REGION", "SIZE",
                    "TIME", "TIMESTAMP", "TTL", "TYPE", "URI", "URL", "USER", "USERNAME", "VAR", "VERSION", "WARNING"}
_FILE_SUFFIXES = {"c", "cfg", "conf", "cpp", "cs", "css", "env", "go", "h", "html", "ini", "java", "js", "json", "jsx",
                  "kt", "lock", "log", "md", "mjs", "pem", "php", "py", "rb", "rs", "sh", "sql", "toml", "ts", "tsx", "txt",
                  "xml", "yaml", "yml"}
# File locations such as `auth.py:42` or `config/sa.json`, and attribute chains such as `user.auth_token`.
_LOCATION = re.compile(rf"(?:[\w.@+-]*/)*[\w.@+-]+\.(?:{'|'.join(sorted(_FILE_SUFFIXES))})(?::\d+)*", re.ASCII)
_WORD = r"(?>[a-z_][a-z0-9_]*+(?=\.|\Z)|[A-Z_][A-Z0-9_]*+)"  # Read in one way only: `_` alone fits both.
_ATTRIBUTES = re.compile(rf"{_WORD}(?:\.{_WORD})+")
# The tail limit can cut a secret's name off; a first word that still holds a long value or a token goes too.
_CUT_PAIR = re.compile(r"[\w.-]*(?:=\\?[\"']?|\\?[\"'][ \t]*:[ \t]*\\?[\"'])(?P<value>[^\s\"'\\=][^\s\"'\\]{7,})", re.ASCII)
_CUT_TOKEN = re.compile(r"(?:(?=\S*[A-Za-z])(?=\S*[0-9])[A-Za-z0-9_+/-]{20,}=*|[\w-]*\.eyJ[\w-]{5,}\.[\w-]*)(?=\s|\Z)",
                        re.ASCII)
# A tail that starts inside a key keeps none of its header, and none of its footer when the command stopped before
# printing it: a partial first line, base64 lines behind one repeated prefix, then any footer. The first full line
# needs 40+ characters that mix cases and digits, which hex digests and words alone on a line do not.
_CUT_LINE_END = rf"[ \t]*+(?={_BREAK}|[\"'\\]|\Z)"
_CUT_KEY = re.compile(
    rf"(?:[^\r\n]*?[ \t])?[A-Za-z0-9+/=]*+{_BREAK}(?P<prefix>[^\r\n]{{0,64}}?)(?=[A-Za-z0-9+/=]*?[a-z])"
    rf"(?=[A-Za-z0-9+/=]*?[A-Z])(?=[A-Za-z0-9+/=]*?[0-9])[A-Za-z0-9+/=]{{40,}}+{_CUT_LINE_END}"
    rf"(?:{_BREAK}(?P=prefix)[A-Za-z0-9+/=]{{16,}}+{_CUT_LINE_END})*+"
    rf"(?:(?:{_BREAK}(?P=prefix)[A-Za-z0-9+/=]++)?{_BREAK}(?P=prefix)[ \t]*+-----END {_LABEL})?")
# Lines picked from a file can be a key's without its header: such base64 with nothing else on its line, and the lines that go on.
_KEY_PART = re.compile(r"^[ \t]*+(?=\S*?[a-z])(?=\S*?[A-Z])(?=\S*?[0-9])[A-Za-z0-9+/]{40,}+={0,2}[ \t]*+(?=\r?$)"
                       r"(?:\r?\n[ \t]*+(?:[A-Za-z0-9+/]{16,}+={0,2}|[A-Za-z0-9+/]++={1,2})[ \t]*+(?=\r?$))*", re.MULTILINE)


def secret_name(name: str) -> bool:
    words = [word.upper() for word in _NAME_WORD.findall(name)]
    if words[-2:] == ["SECRET", "ID"]:  # Vault AppRole's credential
        return True
    if (not words or words[-1] in _NOT_SECRET_LAST
            or ("." in name and name.rpartition(".")[2].lower() in _FILE_SUFFIXES)):
        return False
    last = words[-1]
    key = last.endswith("KEY") and (last[:-3].endswith(_KEY_QUALIFIERS)
                                    or (last == "KEY" and len(words) > 1 and words[-2].endswith(_KEY_QUALIFIERS)))
    return (key or last in {"AUTH", "PAT"} or (len(words) > 1 and (last == "PASS" or "PWD" in words))
            or any(word.endswith("TOKEN") or any(stem in word for stem in _SECRET_STEMS) for word in words))


def _place(value: str) -> bool:
    return bool(_PATH.fullmatch(value) and "." in value.rpartition("/")[2] or _LOCATION.fullmatch(value))


def _value_span(text: str, match: re.Match, own_line: bool, says: bool) -> tuple[int, int, bool]:
    """Return where a pair's value starts and ends, and whether it was unquoted."""
    start, name = match.end(), match.start("name")
    line_end = text.find("\n", start)
    # Windows output ends its lines with \r\n; the \r stays with the line ending.
    line_end = len(text) if line_end < 0 else line_end - text.endswith("\r", 0, line_end)
    opening = _OPENING.search(text, max(0, name - 3), name)
    if opening and not match["close"] and not match["colon"] and not says:
        # A quoted `NAME=value`, as in `-e "PASSWORD=..."` or `'--password=...'`, runs to its closing quote.
        end = text.find(opening[1], start, line_end)
        end = line_end if end < 0 else end
        return start, end - 1 if text[start:end].endswith("\\") else end, False
    if quoted := _QUOTED.match(text, start) or _ESCAPED.match(text, start):
        return quoted.start("value"), quoted.end("value"), False
    end = bare.end() if (bare := _BARE.match(text, start)) else start
    if own_line:
        # A pair on its own line, as in `env` or YAML output, may hold spaces up to a comment, a note in
        # parentheses or the next pair.
        stop = _LINE_VALUE_END.search(text, start, line_end)
        end = stop.start() if stop else line_end
    return start, start + len(text[start:end].rstrip().rstrip(",;)]}>")), True


def _only_said(match: re.Match, value: str, bare: bool) -> bool:
    """Whether words in a note tell where a secret is kept or what it is like. One word in quotes, as in `password: "sunflower"`,
    is the secret."""
    if bare and len(value) > _LONGEST:
        return False
    if not _WORDS.fullmatch(value):
        return not match["pair"] and not _MIXED.search(value)
    return bare or not match["pair"] or not _CHOSEN.search(match["name"]) or " " in value or value.isupper()


def _redact_assignments(text: str, note: bool) -> str:
    parts, done, position = [], 0, 0
    while match := (_NOTED if note else _ASSIGNMENT).search(text, position):
        position = match.end()
        if position == match.end("name") or not secret_name(match["name"]):
            continue
        line_start = text.rfind("\n", 0, match.start()) + 1
        says = note and not match[0].endswith("=")  # Unlike `NAME=value`, it may say in words where the secret is kept.
        own_line = not says and _OWN_LINE.fullmatch(text, line_start, match.start("name")) is not None
        start, end, bare = _value_span(text, match, own_line, says)
        value = text[start:end]
        # `token: expected a JWT` is prose, not a pair.
        prose = (_only_said(match, value, bare) if says else
                 bare and match["colon"] and not own_line and value.isalpha() and value.islower())
        if (prose or len(value) < 8 or text.startswith(REDACTED, start)
                or (hole := _PLACEHOLDER.match(text, start, start + _LONGEST)) and hole.end() >= end
                or _place(value)
                or bare and ((code := _CODE.match(text, start)) and (code.end() >= end or text[code.end()].isspace())
                             or _ATTRIBUTES.fullmatch(value))):
            continue
        parts += [text[done:start], REDACTED]
        done = position = end
    return "".join(parts) + text[done:]


def redact(text: str, *, cut: bool = False, note: bool = False, part: bool = False) -> str:
    """Replace secrets in captured output with a marker; deterministic and idempotent, and only secrets change,
    so line endings stay as captured.

    `cut` says the text is a tail whose start the output limit removed, `note` that somebody wrote it in Markdown, and
    `part` that it is some lines of a file.
    """
    if part:
        text = _KEY_PART.sub(REDACTED, text)
    if cut and (key := _CUT_KEY.match(text)):
        text = REDACTED + text[key.end():]
    for _ in range(4):
        previous = text
        for pattern, replacement in _KEYS:
            text = pattern.sub(replacement, text)
        text = _redact_footed_keys(text)
        for pattern, replacement in _SECRETS:
            text = pattern.sub(replacement, text)
        text = _redact_assignments(text, note)
        if text == previous:
            break
    if cut:
        if (pair := _CUT_PAIR.match(text)) and not pair["value"].startswith(REDACTED):
            return text[:pair.start("value")] + REDACTED + text[pair.end("value"):]
        if token := _CUT_TOKEN.match(text):
            return REDACTED + text[token.end():]
    return text
