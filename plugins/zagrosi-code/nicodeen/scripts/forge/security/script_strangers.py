"""Whether the guards and middlewares of a script turn away somebody who is not signed in, or let every request go on, as their own code and settings say."""

from __future__ import annotations

import functools
import re
from collections.abc import Iterable, Mapping

from .caller_checks import CHECK, CHECK_TEXT, OPTIONAL, PUBLIC, Followed, blank, settings
from .project_code import Sources
from .scanned_code import Answer, Code, blanked, short_code
from .script_requests import HEARS, KEY, LEAVES, NO, NOBODY, WHO, Body

# A middleware of Express that has its request, response and next step named, and where what it does begins.
TAKES = re.compile(r"\(\s*(?P<req>\w+)(?:\s*:[^,()]*)?,\s*(?P<res>\w+)(?:\s*:[^,()]*)?,\s*next(?:\s*:[^()]*)?\s*\)\s*(?::[^={]*)?(?:=>\s*\{?|\{)")
GOES, FAILED = re.compile(r"\bnext\(\s*\)"), re.compile(r"\bif\s*\(\s*(err\w*)\s*\)\s*\{?\s*(?:return\s+)?next\(\s*\1\s*\)\s*;?")  # Something broke: that says nothing about who asks.
PASSPORT = re.compile(r"\.authenticate\s*(?P<open>\()")  # `passport.authenticate("jwt", (error, user) => { … })(req, res, next)`, where only the function in it decides.
HANDED_ON = re.compile(r"\)\s*\(\s*\w+\s*,\s*\w+\s*,\s*next\s*\)")
CALLED = re.compile(r"\A\s*(?:export\s+)?(?:default\s+)?(?:(?:const|let|var|async\s+function|function)\s+[\w$]+|(?:module\.)?exports\.[\w$]+)")
SETS = r"\.(?:locals|set|setHeader|header|cookie|clearCookie|on|once)\b"
LOOKS = r"\??\.(?:\w+\??\.)*(?:get|header|is|accepts|param|on|once|set|setHeader|cookie|clearCookie|isAuthenticated|isUnauthenticated)\Z"
# The function that answers: `(req, res) => …`, `({ user }, res) => …`, `req => …` or `list(req, res) { … }`.
HEAD = re.compile(r"(?:\(\s*(?:(?P<req>[\w$]+)|(?P<parts>\{))[^()]*(?:\([^()]*\)[^()]*)*\)\s*(?::[^={;]*)?(?:=>|(?=\{))|(?<![\w$.])(?P<only>[\w$]+)\s*=>)\s*\{?")
# The same of NestJS: what a guard writes over, and the one behind it, which turns a stranger away with an error and never says no.
TOLD = re.compile(r"\s*(?:@(?P<how>\w+)\((?P<what>(?:[^()]|\([^()]*\))*)\)\s*)+(?:(?P<name>[\w$]+)|(?P<open>\{))")  # `@CurrentUser() user: User` or `@Req() { user }`
PARTS = {"Session": "session", "Cookies": "cookies", "SignedCookies": "signedCookies", "Headers": "headers"}  # What NestJS gives a method with these, and what says nothing about who asks.
PLAIN = frozenset("Body Param Query Res Response Next Ip HostParam UploadedFile UploadedFiles RawBody Args Parent Root Info Payload MessageBody ConnectedSocket".split())
GUARDS = re.compile(r"@UseGuards\((?P<names>(?:[^()]|\([^()]*\))*)\)")
OVER, BASE = re.compile(r"(?<![\w.])(?P<how>handleRequest|canActivate)\s*(?:<[^()]*>\s*)?(?P<open>\()"), re.compile(r"\bclass\s+\w+\s+extends\s+([\w$]+)\s*(?:<[^{}()]*>\s*)?(?:implements\b[^{}()]*)?\{")
BEHIND = re.compile(r"(?P<gives>\breturn[\s(]*+(?:await\b[\s(]*+)?)?\bsuper\s*\.\s*canActivate\([^()]*\)(?(gives)\)*(?:\s*as\s+[\w<>| ]+)?)")
REFUSES, SAYS_NO = re.compile(r"\bthrow\b|Exception\b|\bsuper\s*\.|\bredirect\b|\bstatus\b"), re.compile(r"\bthrow\b|Exception\b|\breturn\b(?!\s+true\b)")
# What hapi is told of who may ask: whether a sign-in has to be there at all, and what asks for it.
MODE = re.compile(r"\bmode[\"']?\s*:\s*(?:(?P<open>[\"'`](?:try|optional)[\"'`])|(?P<asks>[\"'`]required[\"'`])|[^,}]+)")
STRATEGY = re.compile(r"[\"'`]|\{(?=[^{}]*\b(?:strateg(?:y|ies)|scope|access|mode)\b)")


@functools.lru_cache(4096)
def _through(text: str) -> tuple[bool | None, Mapping[str, str | None]]:
    """Whether a middleware of Express lets everyone go on, None where only what it calls can tell, and what it leaves on the request."""
    code, at, says, given = Code(text, ".ts"), 0, set(), {}
    while taken := TAKES.search(code.bare, at):  # There are two in `if (options.disabled) return (req, res, next) => next(); return (req, res, next) => { … }`.
        at = code.end(taken.end() - 1) if taken[0].endswith("{") else code.until(taken.end())
        one, gives = _one(code, taken, at)
        says, given = says | {one}, {name: gives.get(name) if given.get(name, gives.get(name)) == gives.get(name) else None for name in (*given, *gives)}
    return (None if None in says and False not in says else says == {True}, given) if says else (_made(text), {})


def _one(code: Code, taken: re.Match[str], ends: int) -> tuple[bool | None, Mapping[str, str | None]]:
    """The same of one function that ends there."""
    if not GOES.search(code.bare, taken.end(), ends):
        return False, {}
    req, res = taken["req"], taken["res"]
    heard = next((heard for match in PASSPORT.finditer(code.bare, taken.end(), ends) for start, _ in code.parts(match.start("open")) if (heard := HEARS.match(code.bare, start))), None)
    turns = re.compile(rf"\bthrow\b|\b{res}\b(?!{SETS})|\b{res}{SETS}(?:[^;{{}}]|\{{[^;{{}}]{{0,300}}\}}){{0,300}}?\)\s*\.\s*(?:status|sendStatus|send|json|end|redirect|render)\b|\bnext\(\s*[^)\s]|\b(?:reject|assert)\w*\(")
    text = blanked(code.bare, ends, len(code.bare))
    body = Body(code, HANDED_ON.sub(blank, text) if heard else text, taken.end(), req, rf"(?:{req}|{res}){LOOKS}", {heard["error"]: NOBODY, heard["who"] or "": NO} if heard else {})
    fails = FAILED.search(body.text, body.begins)
    body.text = FAILED.sub(blank, body.text)
    given = body.gives(GOES)
    says = body.lets_on(turns, GOES)
    return None if says and fails else says, given


def _made(text: str) -> bool | None:
    """Whether a library makes this middleware with a setting that lets everyone go on, `expressjwt({ credentialsRequired: false })`, None where something beside it may say otherwise."""
    loose = [*settings(text, ".ts"), *((*match.span(), "", True) for match in PUBLIC.finditer(text))]
    for start, end, *_ in loose:
        text = blanked(text, start, end)
    return bool(loose) and not (CHECK.search(Code(CALLED.sub(blank, text), ".ts").bare) or CHECK_TEXT.search(text)) and (all(sure for *_, sure in loose) or None)


def goes_on(text: str) -> bool | None:
    return _through(text)[0]


def passed(text: str, behind: Answer, ahead: Iterable[tuple[str, str]], answers: str, address: str) -> Followed:
    """The middlewares of a route that let everyone go on, or may do so, by the names in its call and by their code, which can stand in the call itself."""
    whole, names, given, others = f"{text}\n{behind.front}", [], {}, []
    spans: dict[bool | None, list[tuple[int, int]]] = {True: [], None: []}
    for word, own in (*behind.ahead, *ahead):
        (says, gives), loose = _through(own), next((loose[2] for loose in settings(own, ".ts")), "")
        asks = CHECK.search(f"{word}\n{own}") or CHECK_TEXT.search(own)
        if says is False or not (loose or asks):
            others += [own] if not asks else []
            continue
        names.append(word or loose or own)
        given |= gives
        spans[says] += (match.span() for match in re.finditer(rf"(?<![\w$.]){re.escape(word)}(?![\w$])", text) if word)
        spans[says] += [(start, start + len(own)) for start in {text.find(own), whole.find(own, len(text) + 1)} if start >= 0]
    for start, end, loose, sure in settings(whole, ".ts"):  # `app.use("/orders", expressjwt({ …, credentialsRequired: false }), router)`
        if not any(first <= start < last for first, last in (*spans[True], *spans[None])):
            names.append(loose)
            spans[sure or None].append((start, end))
    if given and any(re.search(rf"(?:{'|'.join(map(re.escape, given))})\b", own) for own in others):  # `if (!req.customer) return res.redirect("/start")`, behind the one that looks for a customer.
        spans[None], spans[True] = spans[True] + spans[None], []
    return _answered(Followed(tuple(spans[True]), tuple(spans[None]), short_code(", ".join(dict.fromkeys(names)))), answers, address, given)


def _answered(told: Followed, answers: str, address: str, given: Mapping[str, str | None]) -> Followed:
    """The same once the function that answers has shown whether it turns somebody away who got through to it."""
    code = Code(answers, ".ts") if told.open or told.doubtful else None
    if not code or not (head := HEAD.search(code.bare)):
        return told
    names = {name if ".locals." in name else f".{name.lstrip('.')}": said for name, said in given.items()}
    if head["parts"]:
        names |= {key[2] or key[1]: given.get(f".{key[1]}", NOBODY) for start, end in code.parts(head.start("parts")) if (key := KEY.match(code.bare, start, end)) and (key[1] in ("user", "auth", "token") or f".{key[1]}" in given)}
    return _judged(told, Body(code, code.bare, head.end(), head["req"] or head["only"] or "(?!)", names=names, answers=True), address)


def _judged(told: Followed, body: Body, address: str) -> Followed:
    why, may = body.set_apart(address)
    if why:
        return Followed(told.open + told.doubtful, asks=why)
    return told._replace(doubtful=told.open + told.doubtful) if may else told


def asking_guards(sources: Sources, name: str, text: str, at: int) -> str:
    """The text without the guards of NestJS that let everyone pass."""
    return re.sub(r"\b[A-Z]\w*Guard\b", lambda word: "" if _lets_pass(sources, word[0], name, at) else word[0], text)


def guarded(sources: Sources, name: str, text: str, at: int, method: str, address: str) -> Followed:
    """The guards of NestJS above a method that let everyone pass, or may do so, once the method has shown whether it asks itself who is there."""
    idle: list[str] = []
    spans: dict[bool | None, list[tuple[int, int]]] = {True: [], None: []}
    for marked in GUARDS.finditer(text):
        words = [match for match in re.finditer(r"[A-Z]\w*", text) if marked.start("names") <= match.start() < marked.end("names")]
        says = [_lets_pass(sources, word[0], name, at) for word in words]
        idle += [word[0] for word, one in zip(words, says) if one is not False]
        if words and False not in says:
            spans[None if None in says else True].append(marked.span())
        else:
            for word, one in zip(words, says):
                spans.get(one, []).append(word.span())
    told, code = Followed(tuple(spans[True]), tuple(spans[None]), ", ".join(dict.fromkeys(idle))), Code(method, ".ts")
    last = len(code.bare.rstrip()) - 1
    begins = next((match.end() for match in re.finditer(r"\{", code.bare) if code.end(match.start()) >= last), 0)
    if not begins or not (told.open or told.doubtful):
        return told
    return _answers(told, code, begins, address)


def _answers(told: Followed, code: Code, begins: int, address: str) -> Followed:
    """The same once a method of NestJS has shown whether it turns somebody away, by what its decorators give it."""
    takes = [match for start, end in code.parts(code.bare.find("(")) if (match := TOLD.match(code.bare, start, end))]
    req = next((match["name"] for match in takes if match["how"] in ("Req", "Request") and match["name"]), "")
    names: dict[str, str | None] = {}
    parts: dict[str, str] = {}
    fails = False  # Nobody has no `id` to take: `@CurrentUser() { id }`.
    for match in takes:
        how, what, name = match["how"], code.text[slice(*match.span("what"))].strip(), match["name"]
        keys = {key[2] or key[1]: key[1] for start, end in code.parts(match.start("open")) if (key := KEY.match(code.bare, start, end))} if match["open"] else {}
        if how in ("Req", "Request"):
            names |= {own: NOBODY for own, key in keys.items() if key in ("user", "auth", "token")}
            parts |= {own: f"{req or 'req'}.{key}" for own, key in keys.items() if key in PARTS.values()}
        elif how in PARTS and not what:
            names |= {own: NOBODY for own, key in keys.items() if re.match(WHO, key)}
            parts |= {name: f"{req or 'req'}.{PARTS[how]}"} if name else {}
        elif how in PARTS:  # `@Cookies("token") token`
            names |= {name: NOBODY} if name and re.match(WHO, what[1:]) else {}
        elif how not in PLAIN:  # A decorator of the project, `@CurrentUser()` or `@Me()`.
            names |= {name: NOBODY if re.match(WHO, how) else None} if name else {}
            fails |= bool(keys)
    found = _judged(told, Body(code, code.bare, begins, req or r"(?:this\.)?req(?:uest)?", names=names, answers=True, parts=parts), address)
    return found._replace(doubtful=told.open + told.doubtful) if fails and not found.asks else found


def _lets_pass(sources: Sources, word: str, name: str, at: int, further: int = 4) -> bool | None:
    """Whether a guard lets everyone pass, None where only what it calls can tell. What it does not write itself, its base does: one of the project, or one that asks."""
    found = sources.definition(word, name, at)
    if further and not OVER.search(found.text) and (base := BASE.search(found.text)):
        return _lets_pass(sources, base[1], found.file, found.start, further - 1)
    return passes(found.text)


@functools.lru_cache(4096)
def passes(text: str) -> bool | None:
    code = Code(text, ".ts")
    does = {how: code.block(at) for how, at in {match["how"]: match.start() for match in OVER.finditer(code.bare)}.items()}
    handled = _guards(does["handleRequest"], REFUSES) if "handleRequest" in does else False
    if "canActivate" not in does:
        return handled
    behind = {True: "true", None: "asked()", False: "jwtVerify()"}[handled]
    return _guards(BEHIND.sub(lambda match: (f"{behind}; " if handled is not True else "") + "return true" if match["gives"] else behind, does["canActivate"]), SAYS_NO)


def _guards(text: str, turns: re.Pattern[str]) -> bool | None:
    code = Code(text, ".ts")
    begins = code.bare.find("{", code.end(code.bare.find("("))) + 1
    asks = re.search(r"\b(\w+)\s*(?::[^=;\n]*)?=[^;\n]*\bgetRequest\b", code.bare)
    who = [match[0] for start, _ in code.parts(code.bare.find("("))[:2] if (match := re.compile(r"\w+").match(code.bare, start))] if turns is REFUSES else []  # `handleRequest(error, user)`
    return Body(code, code.bare, begins, asks[1] if asks else "req(?:uest)?", names=dict(zip(who, (NOBODY, NO)))).lets_on(turns, LEAVES) if begins else False


def said(code: Code, value: tuple[int, int] | None, within: str, answers: str, address: str) -> Followed:
    """What hapi's `auth` says in the options of a route: a strategy that asks, `mode: "try"` with which everyone goes on, or `false`."""
    if not value or (start := within.find(own := code.text[slice(*value)])) < 0:
        return Followed()
    mode = MODE.search(own)
    if loose := "auth: false" if own == "false" else mode if mode and mode["open"] else OPTIONAL.search(own):
        return _answered(Followed(((start, start + len(own)),), optional=loose if isinstance(loose, str) else loose[0]), answers, address, {})
    return Followed(optional=mode[0].strip() if mode and not mode["asks"] else "", asks=short_code(f"auth: {own}")) if STRATEGY.match(own) else Followed()
