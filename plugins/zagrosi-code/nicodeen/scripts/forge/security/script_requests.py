"""Follow a request that brings no sign-in along through a function of a script: a middleware, a guard or the one that answers.

Nothing is run. What such a request never gets to is blanked, and what is left says whether it is turned away."""

from __future__ import annotations

import functools
import itertools
import re
from collections.abc import Mapping
from typing import NamedTuple

from .caller_checks import blank
from .constants import controlled
from .scanned_code import Code, blanked, short_code
from .script_syntax import BLANKS, ELSE, WORD, one_way, picked, prefixes, statement

# What a value is for such a request: what is not there, what says no, an empty text, the list that one is split into, how long these two are, something, or a call that fails. None is not known.
NOBODY, NO, EMPTY, LIST, ZERO, ONE, SOME, FAILS = "nobody", "no", "empty", "list", "0", "1", "some", "fails"
FALSE, NONE = (NOBODY, NO, EMPTY, ZERO), (NOBODY, NO)
MADE = {EMPTY: {"length": ZERO, "split": LIST, "match": NOBODY, **dict.fromkeys(("startsWith", "endsWith", "includes"), NO),
                **dict.fromkeys(("trim", "trimStart", "trimEnd", "replace", "replaceAll", "slice", "substring", "substr", "toLowerCase", "toUpperCase", "toString"), EMPTY)},
        LIST: {"length": ONE, "includes": NO, **dict.fromkeys(("pop", "shift", "at", "join"), EMPTY)}}
WORDS = r"auth|token|key|session|cookie|user|jwt|credential|bearer|secret|signature"
WHO = rf"(?![\w-]*(?i:user-?agent|csrf|xsrf|idempotency))[\w-]*(?i:{WORDS})"
TRIED, CAUGHT, AWAITS = re.compile(r"\btry\s*(?P<open>\{)"), re.compile(r"\}\s*catch\b\s*(?:\([^()]*\))?"), re.compile(r"\s*(?:await\b\s*)*")
LEAVES, OTHERWISE = re.compile(r"\b(?:return|throw)\b"), re.compile(r"\belse\s*\Z")
# A condition, or a name that is given a value, `let token`, `req.user = found` or `const { token } = req.cookies`.
STEP = re.compile(r"\bif\s*(?P<asks>\()|\b(?:let|var)\s+(?P<bare>[\w$]+(?:\s*,\s*[\w$]+)*)\s*(?::[^=;,\n]*)?(?=[;\n])|\b(?:const|let|var)\s*(?P<taken>[\[{])"
                  r"|(?<![\w$.])(?P<name>[\w$]+(?:\??\.[\w$]+)*)\s*(?::[^=;\n(){}?]{0,80})?=(?![=>])")
GIVEN, KEY = re.compile(r"\s*(?::[^=;\n]{0,80})?=(?![=>])"), re.compile(r"\s*(?:\.\.\.)?([\w$]+)\s*(?::\s*([\w$]+))?")
PART = re.compile(r"\s*([\w$]+)\s*\??\.\s*(headers|cookies|signedCookies|session|query|body|params)\s*")
MOST = 200  # More steps than any has that is written by hand.
CALLS = re.compile(r"(?<![\w$.])(?P<name>[\w$]+(?:\s*\??\.\s*[\w$]+|\[[^\][]*\])*)\s*(?P<open>\()")
HEARS = re.compile(r"\s*(?:async\s*)?(?:function\b\s*\w*\s*)?\(\s*(?P<error>e|_\w*|err\w*)\b[^,()]*(?:,\s*(?P<who>\w+)[^()]*)?\)")  # `(error, user) => { … }` is told that the call failed.
# The parts of an expression, the weakest first.
ELSEWISE, EITHER, BOTH, SAME = re.compile(r"\?\?"), re.compile(r"\|\|"), re.compile(r"&&"), re.compile(r"(?<![=!<>])(?:[=!]==?|[<>]=?)(?![=>])")
LITERAL = re.compile(r"(?:(?P<nobody>null|undefined|void\s+0)|(?P<no>false)|(?P<zero>0)|(?P<some>true|\d[\w.]*|new\s+[\w$.]+\s*(?:\(\s*\))?))\s*\Z")
NAMED, LINK = re.compile(r"[\w$]+(?:\s*\??\.\s*[\w$]+)*"), re.compile(r"\s*!?\s*(?:(?P<maybe>\?)?\.\s*(?P<name>[\w$]+)|(?P<may>\?\.)?\s*(?P<open>[\[(]))")
TYPED, TYPEOF = re.compile(r"\s*!?\s*(?:\b(?:as|satisfies)\s[\w$.<>\[\]|&\s]*)?\Z"), re.compile(r"\s*typeof\b")
PARTED = re.compile(r"[;,{}\n:]|(?<!\?)\?(?![?.])|=>|(?<![=!<>])=(?![=>])|\b(?:return|throw|case|await|else|do)\b")
JOINS, STOPS = re.compile(r"&&|\|\||\?\?|(?<!\?)\?(?![?.])"), {"&&": re.compile(r"\|\||\?\?|(?<!\?)\?(?![?.])|[:,;]"), "||": re.compile(r"(?<!\?)\?(?![?.])|[:,;]")}
# Calls that turn nobody away: they write a log, read a text or, of the request and its response, only look or set something for later. And those that end with an error where no token is.
FINDS = (r"(?:[A-Z]\w*|(?:this\.)?(?:prisma|db|models?)\.\w+)\.find(?:One|ById|ByPk|Unique|First|Many|All|By|OneBy|OneAnd\w+|ByIdAnd\w+|OrCreate|AndCount\w*)?\Z")  # `User.findOne({ token })` gives nobody.
HARMLESS = re.compile(r"(?:if|for|while|switch|catch|function|return|await|async|next|String|Boolean|Number|require|Date|setTimeout)\Z|(?:this\.)?(?:\w*[lL]ogger|\w+Log|logs?|logging|console|winston|Object|Array|JSON|Math|Date|performance|process|moment)\."
                      rf"|.*\.(?:includes|trim|split|replace|startsWith|endsWith|toLowerCase|slice|substring|match|test|indexOf|join|map|filter|find|some|push|switchToHttp|getRequest|getResponse|getHandler|getClass)\Z|{FINDS}")
THROWS = re.compile(r"(?i:jwt|jsonwebtoken|jose)\.\w*verify\w*\Z|jwtVerify\Z|(?:\w+\.)*verifyIdToken\Z")
GIVES_NOBODY, HELPS = re.compile(rf"(?:jwt|jsonwebtoken)\.decode\Z|{FINDS}"), re.compile(rf"(?:[\w$]+\.)*[\w$]*(?i:{WORDS})[\w$]*\Z")  # `extractToken(req)`
ASKS_WHETHER = re.compile(r"\b(?:is|has)(?=[A-Z_])\w+\Z")  # It says no, and not nobody: `hasToken(req) ?? true`.
# Calls that turn nobody away in the function that answers, whatever they are given: they answer or go through a list. And those that make something, `new Orders(req.user)`, whose own functions may.
LETS = re.compile(r"(?:res\w*|rep\w*|h|ctx|context|c|)\??\.(?:json|send\w*|end|render|view|response|file|status|type|code|set|header|cookie|write)\Z|.*\.(?:forEach|every|reduce|flatMap|findIndex|sort|concat|then|catch|finally)\Z|(?:reply|validationResult)\Z")
MAKES, FOUND, USED = re.compile(r"(?:\w+\.)*[A-Z]\w*\Z"), re.compile(r".*\.(?:find|match|pop|shift|at)\Z"), re.compile(r"\)\s*!?\s*[.\[]")  # `users.find(…).id` fails where nobody is found.
GETS = re.compile(r"(?<![\w$.])(?P<name>[\w$]+)\s*(?::[^=;\n]{0,60})?=\s*new\s+\Z")  # `const orders = new Orders(req.user)`
FUNCTION, CHAINED = re.compile(r"=>|\bfunction\b"), re.compile(r"\)\s*(?P<name>\??\.\s*[\w$]+)\s*(?P<open>\()")  # `services.get(Orders).of(req.user)`
# What a function answers whom it does not know: an error, or the way to the sign-in.
QUIET = re.compile(r"\b(?i:console|\w*log\w*|winston)\s*\.\s*error\s*\(")  # It only writes a log.
OBJECT = re.compile(r"(?:[(,\[=:?]|&&|\|\||\breturn)\s*\Z")  # What stands in front of the brackets of an object and not of a block.
REFUSES = re.compile(r"\bthrow\b|\bBoom\.|\bauth\??\.error\b|(?i:redirect|\b4[0-2]\d\b|unauth|forbid|denied|deny|not.?allowed)|\b[eE]rror\w*\s*\(|\bnew\s+(?:\w+\.)*\w*Error\b|\berrors?[\"']?\s*:\s*(?:[\"'`](?![\"'`])|true\b|\d|new\b|\{|\[(?!\s*\]))|\b(?:success|ok)[\"']?\s*:\s*false\b|\breject\w*\(|\bnext\(\s*(?![)\s]|[\"'`]route)")
WHOM = re.compile(r"(?i)\b40[13]\b|unauth|forbid|denied|deny|not.?allowed|token|jwt|credential|session|(?:log|sign)[-_ ]?(?:in|on)\b")  # What only somebody is told who is not signed in,
WHOSE = re.compile(rf"(?<![\w-]){WHO}")  # and what a condition is about that asks who that is.
ELSEWHERE = re.compile(r"\.\s*(?:method|path|pathname|url|originalUrl|baseUrl|hostname)\b")
SENT_ON = re.compile(r"(?i)redirect|errors?[\"']?\s*:")  # Everyone may be sent on, or get a page that has a place for errors.
SIGNS_IN, ANSWERS = re.compile(r"(?i)(?:log|sign)[-_ ]?(?:in|on)\b"), re.compile(r"\breturn\b|\b\w+\s*\.\s*(?:json|send\w*|end|render|view|response|file|status|type|code)\s*\(|\breply\s*\(")


@functools.lru_cache(512)
def _brings(req: str, answers: bool) -> re.Pattern[str]:
    """What only a request with a sign-in brings along, or has on it once that is read. To the function that answers a cookie or a token in the address can be about something else."""
    kept = r"(?!(?:destroy|save|regenerate|reload|touch|cookie|id|flash)\b)"
    cookies = rf"(?:cookies|signedCookies|session)\??(?:\.|\[\s*[\"'`]?)(?=[\w.-]*(?i:{WORDS}|\bsid|passport|account|admin|member|log))" if answers else r"(?:cookies|signedCookies|session)\??[.\[]"
    sent = r"(?!)" if answers else r"(?:query|body|params)\??(?:\.|\[\s*[\"'`])\w*(?i:token|jwt|api_?key|secret|signature)"
    put = r"(?!(?i:user_?agent|is(?:Un)?Authenticated|accountability|cookieAuth))\w*(?i:user|account|member|auth)\w*(?!\??\.(?:mode|strategy|error|isInjected)\b)"  # What a middleware leaves there, `req.userId`.
    return re.compile(rf"(?<![\w$.])(?:\w+\.locals\??\.{put}\b|(?:{req})\??\.(?:(?:headers(?:\??\.)?\[?|(?:get|header)\(\s*)[\"'`]?{WHO}|{cookies}{kept}|(?:auth\??\.(?:credentials|artifacts|isAuthenticated)|oidc\??\.(?:user|\w+Token)|accountability\??\.(?:user|role|admin|oauth)|{put}|token)\b|(?P<asks>(?:oidc\??\.)?isAuthenticated)\(|(?P<not>isUnauthenticated)\(|{sent}))")


@functools.lru_cache(512)
def _trips(req: str) -> str:
    """What fails where nobody has signed in, `req.user.id`."""
    return rf"(?:{req})\.(?:(?:user|oidc\.user|session\.\w*(?i:user|account|passport|auth|member|admin)\w*|auth\.(?:credentials|artifacts))\s*[.\[]|auth\.(?!isAuthenticated|credentials|artifacts|mode|strategy|error)\w|headers\.\w*(?i:auth|token|key)\w*\s*[.\[])|\w+\.locals\.\w*(?i:user|account|member)\w*\s*[.\[]"


def _truth(said: str | None) -> bool | None:
    return None if said in (None, FAILS) else said not in FALSE


def _says(holds: bool | None) -> str | None:
    return None if holds is None else SOME if holds else NO


class Apart(NamedTuple):
    """What only somebody who is not signed in gets to."""

    start: int
    end: int
    why: str
    others: bool  # Whether everyone else is answered somewhere else.
    rest: bool = False  # Whether it is all that is left of a block once everyone else is gone.


class Body:
    """What a request without a sign-in gets to in a function, with blanks in place of the rest of its code. `names` are what is known of values beforehand, those on the request with a dot in front."""

    def __init__(self, code: Code, text: str, begins: int, req: str, looks: str = r"(?!)", names: Mapping[str, str | None] = {}, answers: bool = False,
                 parts: Mapping[str, str] = {}) -> None:
        self.code, self.text, self.begins, self.req, self.looks, self.answers = code, text, begins, req, looks, answers
        self.loud = QUIET.sub(blank, code.bare)
        self.own, self.helps = _brings(req, answers), re.compile(rf"(?<![\w$])(?=\w*(?i:{WORDS}|logged_?in|signed_?in))\w+\(\s*(?:{req})\s*[,)]")  # `getUser(req)`
        self.names: dict[str, str | None] = {f"{req}{name}" if name.startswith(".") else name: said for name, said in names.items() if name}
        self.told = {name for name in self.names if name}  # The names whose value hangs on who asks,
        self.parts = {**parts}  # and those of a part of the request, `const { session } = req`.
        self.sure = {match.start("open") for match in TRIED.finditer(code.bare, begins)}  # The blocks that surely run, as far as nothing fails.
        self.perhaps: list[tuple[int, int]] = []  # What a condition holds back that nobody can tell,
        self.elsewhy: list[tuple[int, int]] = []  # or one that says nothing about who asks, `if (limits.full())`,
        self.elsewhere: list[tuple[int, int]] = []  # and one for other requests only, `if (req.method === "OPTIONS")`,
        self.apart: list[Apart] = []  # what only somebody who is not signed in gets to,
        self.unsure: list[tuple[int, int, tuple[tuple[int, int], ...]]] = []  # and what hangs on who asks, though nobody can tell how, with where everyone else gets to.
        self.tripped: list[int] = []  # Where it fails for nobody.
        self.failed: dict[int, int] = {}  # Where such a request fails in a `try`,
        self.caught: list[tuple[int, int]] = []  # and what is caught if it fails.
        self.calls = [(match, [heard for start, _ in code.parts(match.start("open")) if (heard := HEARS.match(text, start))]) for match in CALLS.finditer(text, begins)]
        for match, heard in ((match, one) for match, every in self.calls for one in every):  # `jwt.verify(token, KEY, (error, user) => { … })` tells of an error and of nobody.
            fails = bool(THROWS.match(match["name"]))
            self.names |= {heard["error"]: SOME, **({heard["who"]: NOBODY} if heard["who"] else {})} if fails else {}
            self.told |= {heard["error"], heard["who"] or ""} if fails else {heard["who"]} if heard["who"] and self.about(match.end(), heard.start()) else set()
        if ends := self._ends(begins - 1, len(code.bare)) if code.bare.startswith("{", begins - 1) else None:  # Nobody gets behind it.
            self._blank(code.until(ends.end()), len(text))
        for match in itertools.islice(STEP.finditer(code.bare, begins), MOST):
            if not self._gone(match.start()):
                self._choose(match) if match["asks"] else self._bind(match)
        self._joined()
        self._attempts()

    # What a value is.
    def value(self, start: int, end: int, deep: int = 0) -> str | None:
        """What an expression gives such a request, None where nobody can tell."""
        code, bare = self.code, self.code.bare
        start, end = AWAITS.match(bare, start, end).end(), start + len(bare[start:end].rstrip())
        if start >= end or deep > 12:
            return None
        if bare[start] == "(" and code.end(start) == end - 1:
            return self.value(start + 1, end - 1, deep + 1)
        flat = code.flat(start, end)
        if signs := picked(flat):
            asks, other = start + signs[0], start + signs[1]
            holds = _truth(self.value(start, asks, deep + 1))
            ways = {self.value(*way, deep + 1) for way, runs in (((asks + 1, other), holds), ((other + 1, end), holds is not None and not holds)) if runs or holds is None}
            return ways.pop() if len(ways) == 1 else None
        for joins, ends in ((ELSEWISE, None), (EITHER, True), (BOTH, False)):
            if cuts := [match.span() for match in joins.finditer(flat)]:
                said: list[str | None] = []
                for first, last in zip([0, *(cut[1] for cut in cuts)], [*(cut[0] for cut in cuts), len(flat)]):
                    said.append(self.value(start + first, start + last, deep + 1))
                    if said[-1] != NOBODY if ends is None else _truth(said[-1]) is ends:  # `false ?? true` stays `false`.
                        return said[-1]
                return None if None in map(_truth, said) else said[-1]
        if cuts := [match for match in SAME.finditer(flat)]:
            return _says(self._same((start, start + cuts[0].start()), cuts[0][0], (start + cuts[0].end(), end), deep + 1)) if len(cuts) == 1 else None
        if bare[start] == "!":
            holds = _truth(self.value(start + 1, end, deep + 1))
            return _says(None if holds is None else not holds)
        if bare[start] in "\"'`":
            return None if bare.find(bare[start], start + 1, end) != end - 1 else SOME if end - start > 2 else EMPTY
        if bare[start] in "[{" or "=>" in flat or re.match(r"(?:async|function|class)\b", flat):
            return SOME if bare[start] not in "[{" or code.end(start) == end - 1 else None
        if literal := LITERAL.match(flat):
            return {"nobody": NOBODY, "no": NO, "zero": ZERO}.get(literal.lastgroup or "", SOME)
        return self._named(start, end, deep)

    def _named(self, start: int, end: int, deep: int) -> str | None:
        """The same of a name or a call, and of what is taken from it."""
        code, bare = self.code, self.code.bare
        if bare[start] == "(":
            return self._on(self.value(start + 1, code.end(start), deep + 1), code.end(start) + 1, end)
        if named := NAMED.match(bare, start, end):
            if known := next(((name, behind) for name, behind in prefixes(named[0]) if name in self.names), None):  # `req.user`, once a middleware has put somebody there, before what `req` is.
                return self._on(self.names[known[0]], start + known[1], end)
        part = self.parts.get(first[0], "") if (first := WORD.match(bare, start, end)) else ""
        if own := self.own.match(f"{part}{code.text[first.end():end]}") if part else self.own.match(code.text, start, end):
            behind = own.end() + (first.end() - len(part) if part else 0)
            at = max([behind, *(code.end(opening) + 1 for opening in itertools.takewhile(lambda opening: opening >= start, code.around(behind)))])
            return self._on(NO if own["asks"] else SOME if own["not"] else NOBODY, word.end() if (word := WORD.match(bare, at, end)) else at, end)
        if call := CALLS.match(bare, start, end):
            close, name = code.end(call.start("open")), re.sub(r"\s|\?(?=\.)", "", call["name"])
            given = self.value(call.end(), close, deep + 1) if name in ("Boolean", "String") else None
            said = _says(_truth(given)) if name == "Boolean" else given if name == "String" and given == EMPTY else FAILS if self._fails(call, deep) and "=>" not in bare[call.end():close] \
                else (NO if ASKS_WHETHER.search(name) else NOBODY) if GIVES_NOBODY.match(name) and self.about(call.end(), close) or not self.answers and HELPS.match(name) and re.fullmatch(rf"\s*(?:{self.req})\s*", bare[call.end():close]) else None  # In the function that answers, `getUser(req)` can be whom the address names.
            return self._on(said, close + 1, end)
        return None

    def _fails(self, call: re.Match[str], deep: int = 0) -> bool:
        """Whether a call ends with an error where nobody has signed in, `jwt.verify(token, KEY)` or `JSON.parse(req.cookies.user)`."""
        return bool(THROWS.match(call["name"])) or call["name"] == "JSON.parse" and self.value(call.end(), self.code.end(call.start("open")), deep + 1) in (NOBODY, EMPTY)

    def _on(self, said: str | None, at: int, end: int) -> str | None:
        """What is left of a value behind `.trim()`, `[1]` and the like."""
        part = False
        while link := LINK.match(self.code.bare, at, end):
            inside = link.start("open") + 1 if link["open"] else 0
            at = min(end, self.code.end(inside - 1) + 1) if inside else link.end()
            if link["open"] == "(":
                said, part = said if part else None, False  # What a function gives, `tokenOf(req)`.
                continue
            part = bool(link["name"])
            if said in NONE:
                if link["maybe"] or link["may"]:  # `req.user?.name.first`: the rest is not looked at.
                    return NOBODY
                self.tripped += [link.start()] if said == NOBODY else []
                said = NOBODY
            elif inside:
                said = {EMPTY: NOBODY, LIST: EMPTY if self.code.bare[inside:at - 1].strip() == "0" else NOBODY}.get(said or "")
            elif said != FAILS:
                said = MADE.get(said or "", {}).get(link["name"])
        return said if TYPED.match(self.code.bare, at, end) else None

    def _same(self, one: tuple[int, int], how: str, other: tuple[int, int], deep: int) -> bool | None:
        """Whether a comparison holds."""
        code = self.code
        if TYPEOF.match(code.bare, *other):
            one, other = other, one
        word = code.text[slice(*other)].strip()
        if typed := TYPEOF.match(code.bare, *one):
            kind = {NOBODY: "undefined", EMPTY: "string"}.get(self.value(typed.end(), one[1], deep) or "")
            return (kind == word[1:-1]) is (how[0] == "=") if kind and word[:1] in ("\"", "'", "`") else None
        first, second = self.value(*one, deep), self.value(*other, deep)
        sizes = [int(said) if said in (ZERO, ONE) else int(text) if (text := code.text[slice(*span)].strip()).isdecimal() and len(text) < 10 else None for said, span in ((first, one), (second, other))]
        if None not in sizes and {first, second} & {ZERO, ONE}:
            return {"<": sizes[0] < sizes[1], "<=": sizes[0] <= sizes[1], ">": sizes[0] > sizes[1], ">=": sizes[0] >= sizes[1]}.get(how, (sizes[0] == sizes[1]) is (how[0] == "="))
        both = {first, second}
        if how[0] in "<>" or both & {None, FAILS} or NO in both and SOME not in both or both == {SOME} or both == {NOBODY} and len(how) == 3 and "null" in (word, code.text[slice(*one)].strip()):
            return None
        return (len(both) == 1) is (how[0] == "=")

    def about(self, start: int, end: int) -> bool:
        """Whether this looks at who asks."""
        named = [*NAMED.finditer(self.code.bare, start, end)]
        return bool(self.own.search(self.code.text, start, end) or self.helps.search(self.code.bare, start, end)) or any(not self.told.isdisjoint(name for name, _ in prefixes(one[0])) for one in named) or any(
            part and self.own.match(f"{part}{self.code.text[one.start() + len(first):end]}") for one in named for first in WORD.findall(one[0])[:1] for part in (self.parts.get(first),))

    # What such a request gets to.
    def _blank(self, start: int, end: int) -> None:
        self.text = blanked(self.text, start, end)

    def _gone(self, at: int) -> bool:
        return self.text[at:at + 1].isspace()

    def _surely(self, at: int, first: int | None = None) -> bool:
        """Whether such a request gets here from the place `first` on, whatever else holds."""
        bare, first = self.code.bare, self.begins if first is None else first
        return not any(first <= start <= at < end for start, end in self.perhaps) and all(
            opening in self.sure or (OBJECT.search(bare[max(0, opening - 30):opening]) if bare[opening] == "{" else "=>" not in self.code.flat(opening + 1, at))
            for opening in itertools.takewhile(lambda opening: opening >= first, self.code.around(at)))

    def _bind(self, match: re.Match[str]) -> None:
        """Names get a value: `let token`, `const token = header && header.split(" ")[1]` or `const { token } = req.cookies`."""
        code, bare = self.code, self.code.bare
        if match["bare"]:
            self.names |= dict.fromkeys(re.split(r"\s*,\s*", match["bare"]), NOBODY)
            return
        begins = match.end()
        if match["taken"]:
            if not (given := GIVEN.match(bare, code.end(match.start("taken")) + 1)):
                return
            begins = given.end()
        begins = BLANKS.match(bare, begins).end()
        end = code.until(begins)
        told = self.about(begins, end)
        if match["taken"]:
            self._take(match.start("taken"), begins, end, told)
            return
        said, name, of = self.value(begins, end), match["name"].replace("?", ""), PART.fullmatch(bare, begins, end)
        if of and re.fullmatch(self.req, of[1]):
            self.parts[name] = f"{of[1]}.{of[2]}"
        elif re.fullmatch(self.req, name):
            return
        elif said == FAILS:
            self.names.setdefault(name, NOBODY)
        else:  # Nobody can tell who is there behind `if (process.env.DEMO) req.user = { id: 1 };`.
            before = self.names.get(name, said if not re.match(rf"(?:{self.req}|\w+\.locals)\.", name) else NOBODY if self.own.match(name) else None)
            self.names[name] = said if before == said or self._surely(match.start()) else None
        self.told |= {name} if told or not self._surely(match.start()) and any(start <= match.start() < end for start, end, _ in self.unsure) else set()

    def _take(self, opening: int, begins: int, end: int, told: bool) -> None:
        """`const { token } = req.cookies`, `const { id } = req.user || {}` or `const [, token] = header.split(" ")`."""
        code, bare, front = self.code, self.code.bare, re.sub(r"\bawait\b|\s|\?(?=\.)", "", self.code.bare[begins:end])
        said = self.value(begins, end)
        self.tripped += [begins] if said == NOBODY or said is None and self.names.get(front, "") is None and re.match(_trips(self.req), f"{front}.") else []
        for number, (first, last) in enumerate(code.parts(opening)):
            if not (key := KEY.match(bare, first, last)):
                continue
            if PART.fullmatch(f"{front}.{key[1]}") and re.fullmatch(self.req, front):
                self.parts[key[2] or key[1]] = f"{front}.{key[1]}"
                continue
            if bare[opening] == "[":
                one = (EMPTY if number == 0 else NOBODY) if said == LIST else None
            else:
                one = self.names.get(f"{front}.{key[1]}", NOBODY if self.own.match(f"{front}.{key[1]}") or front.endswith(("||{}", "??{}")) and told else None)
            self.names[key[2] or key[1]] = None if "=" in bare[first:last] and one == NOBODY and not re.search(r"=\s*(?:null|undefined|''|\"\")\s*\Z", code.text[first:last]) else one
            self.told |= {key[2] or key[1]} if told or one else set()

    def _choose(self, match: re.Match[str]) -> None:
        """`if (token) { … }` is not for such a request, and `if (!token) return next();` ends it."""
        code, closes = self.code, self.code.end(match.start("asks"))
        about, holds = self.about(match.end(), closes), _truth(self.value(match.end(), closes))
        then = statement(code, closes + 1)
        other = statement(code, said.end()) if (said := ELSE.match(code.bare, then[1])) else (then[1], then[1])
        if holds is None:
            self._perhaps(then, other, (match.start(), closes))
            if about:
                behind = other[1], self._block(match.start())
                self.unsure += (*then, (other, behind)), (*other, (then, behind)), *((*behind, (one,)) for one in (then, other) if one[0] < one[1] and self._ends(*one))
            return
        runs, idle = (then, other) if holds else (other, then)
        self.sure |= {runs[0]} if code.bare.startswith("{", runs[0]) else set()
        if about:
            for one in STEP.finditer(code.bare, *idle):
                self.told |= {one["name"]} if one["name"] else set()
            why, rest = code.text[match.start():closes + 1], (other[1], self._block(match.start()))
            self.apart.append(Apart(*runs, why, self._answers(*idle) or bool(self._ends(*runs)) and self._answers(*rest)))
            if self._ends(*idle):
                self.apart.append(Apart(*rest, why, self._answers(*idle), rest=True))
        self._blank(*idle)
        self._leave(*runs, other[1])

    def _perhaps(self, runs: tuple[int, int], other: tuple[int, int], why: tuple[int, int]) -> None:
        self.perhaps += runs, other
        self.elsewhy += () if WHOSE.search(self.code.text, *why) or self.about(*why) else (runs, other)
        self.elsewhere += (runs, other) if ELSEWHERE.search(self.code.bare, *why) else ()

    def _answers(self, start: int, end: int) -> bool:
        """Whether somebody is answered here, and not only turned away or sent on to another page."""
        said = (self.loud[at:min(end, self.code.until(at))] for at in (match.start() for match in ANSWERS.finditer(self.loud, start, end)))
        return any(one.strip() != "return" and not REFUSES.search(one) for one in said)

    def _block(self, at: int) -> int:
        """Where the block ends that holds this place."""
        opening = next(self.code.around(at), -1)
        return self.code.end(opening) if opening >= self.begins - 1 and opening >= 0 else len(self.text)

    def _joined(self) -> None:
        """`req.user && next()` and `token ? decode(token) : null`, where such a request gets to one side."""
        code = self.code
        for match in itertools.islice(JOINS.finditer(code.bare, self.begins), MOST):
            if self._gone(at := match.start()):
                continue
            front = code.flat(max(next(code.around(at), -1) + 1, self.begins), at).rstrip()
            parted = [one.end() for one in PARTED.finditer(front)]
            start = at - len(code.bare[:at]) + len(code.bare[:at].rstrip()) - len(front) + (parted[-1] if parted else 0)
            said, how = self.value(start, at), match[0]
            holds = said != NOBODY if how == "??" and _truth(said) is not None else _truth(said)
            end = code.until(match.end())
            flat, why = code.flat(match.end(), end), code.text[start:at].strip()
            if how == "?":
                if (colon := (picked(f"?{flat}") or (0, 0))[1] - 1) < 0:
                    continue
                runs, idle = (match.end(), match.end() + colon), (match.end() + colon + 1, end)
            else:
                runs, idle = (match.end(), match.end() + next((one.start() for one in STOPS["&&" if how == "&&" else "||"].finditer(flat)), len(flat))), (0, 0)
            if holds is None:
                self.unsure += ((*runs, (idle,)), (*idle, (runs,))) if self.about(start, at) else ()
                self._perhaps(runs, idle, (start, at))
                continue
            runs, idle = (idle, runs) if holds is (how in ("||", "??")) else (runs, idle)
            if self.about(start, at):
                self.apart.append(Apart(*runs, why, self._answers(*idle)))
            self._blank(*idle)

    def _ends(self, first: int, last: int) -> re.Match[str] | None:
        """The `return` or the `throw` with which a statement always ends the function, and not only under a condition of its own."""
        code, block = self.code, self.code.bare.startswith("{", first)
        for found in LEAVES.finditer(code.bare, first, last):
            at = found.start()
            if next(code.around(at), -1) == first and not controlled(code, at) and not OTHERWISE.search(code.bare, max(first, at - 40), at) if block else at == first:
                return found
        return None

    def _leave(self, first: int, last: int, behind: int) -> None:
        """Blanks for what stands behind a statement that always ends the function, or the `try` around it."""
        code = self.code
        if not (ends := self._ends(first, last)):
            return
        over = len(self.text)
        for opening in itertools.takewhile(lambda opening: opening >= self.begins, code.around(first)):
            tries = TRIED.match(code.bare, max(0, code.bare.rfind("try", 0, opening)), opening + 1)
            if tries and ends[0] == "throw" and CAUGHT.match(code.bare, code.end(opening)) or opening not in self.sure:
                over = code.end(opening)
                self.failed |= {opening: behind} if tries else {}
                break
        self._blank(behind, over)

    def _left(self, start: int, end: int, hears: bool = False) -> list[tuple[re.Match[str], bool]]:
        """The calls between two places that may turn somebody away, each with whether it fails without a token. One that `hears` of an error in a function of its own counts only if told so."""
        calls = (match for match, heard in self.calls if start <= match.start() < end and (hears or not heard) and not self._gone(match.start()) and not re.match(self.looks, match["name"]))
        return [(match, fails) for match in calls if (fails := self._fails(match)) or not HARMLESS.match(match["name"])
                or FOUND.match(match["name"]) and not GIVES_NOBODY.match(match["name"]) and USED.match(self.code.bare, self.code.end(match.start("open")))]

    def _attempts(self) -> None:
        """What fails in a `try` is caught. Then only what the `catch` does says whether such a request goes on, and it does nothing where nothing can fail."""
        code = self.code
        for match in reversed([*itertools.islice(TRIED.finditer(code.bare, self.begins), MOST)]):
            opens, closes = match.start("open"), code.end(match.start("open"))
            if self._gone(match.start()) or not (caught := CAUGHT.match(code.bare, closes)):
                continue
            handler, left = statement(code, caught.end()), self._left(opens, closes)
            fails = [call.start() for call, throws in left if throws and next((one for one in code.around(call.start()) if code.bare[one] == "{"), -1) == opens]
            fails += [self.failed[opens]] if opens in self.failed else []
            if fails:
                self._blank(min(fails), closes)
                self._leave(*handler, handler[1])
            elif not (left or self.trips(opens, closes) or re.compile(r"\bthrow\b").search(self.text, opens, closes)):
                self._blank(*handler)
            self.text = self.text[:opens] + re.sub(r"\bthrow\b", "     ", self.text[opens:closes]) + self.text[closes:]
            self.caught.append((opens + 1, closes))

    def trips(self, start: int, end: int) -> bool:
        """Whether such a request fails here over what is not there, `req.user.id`."""
        nobody = "|".join(re.escape(name) for name, said in self.names.items() if said == NOBODY)
        found = re.compile(rf"(?<![\w$.])(?:{_trips(self.req)}|(?:{nobody or '(?!)'})\s*[.\[]\s*[\w$\"'])").finditer(self.text, start, end)
        return any(start <= at < end and not self._gone(at) for at in self.tripped) or any(self.names.get(match[0].rstrip(" .[")) != SOME for match in found)

    def lets_on(self, turns: re.Pattern[str], goes: re.Pattern[str]) -> bool | None:
        """Whether everyone gets on to where this code `goes`, as it `turns` nobody away who brings no sign-in along. None where only what it calls can tell."""
        went = [match.start() for match in goes.finditer(self.text, self.begins)]
        away = [match.start() for match in itertools.islice(turns.finditer(self.text, self.begins), MOST)]
        if not went or not any(self._alone(at) and not turns.search(self.text[at:at + one_way(self.code.flat(at, self.code.until(at)))]) for at in went[:MOST]) and not all(
                any(start <= at < end for start, end in self.elsewhy) and not WHOM.search(self.code.text, at, min(self.code.until(at), at + MOST)) for at in away):
            return False
        held = all(any(start <= at < end and not any(first <= one < last for one in went for first, last in others) for start, end, others in self.unsure) for at in went)  # `if (key === KEY) next();`
        for start, end in self.caught:
            self._blank(start, end)
        left = self._left(self.begins, len(self.text))
        if any(throws for _, throws in left):
            return False
        return None if away or left or held or self.trips(self.begins, len(self.text)) else True

    def _alone(self, at: int) -> bool:
        """Whether only somebody who is not signed in gets to this place, and by nothing else that says who it is: `if (!token) { if (strict) return deny(res); next(); }`."""
        begins = max((one.start for one in self.apart if one.start <= at < one.end), default=None)
        return begins is not None and not any(start <= at < end for start, end in self.elsewhere) and not any(begins <= start <= at < end for start, end, _ in self.unsure)

    def set_apart(self, address: str) -> tuple[str, bool]:
        """The condition with which the function that answers turns such a request away, and whether it may do so where nobody can tell. The way to the sign-in is none at that `address`."""
        text = QUIET.sub(blank, self.text)
        ways = () if SIGNS_IN.search(address) else (SIGNS_IN,)
        places = [(match.start(), bool(SENT_ON.match(match[0])) and not any(way.search(self.code.text, match.end(), min(self.code.until(match.end()), match.end() + MOST)) for way in ways))
                  for how in (REFUSES, *ways) for match in how.finditer(text, self.begins)]
        silent = not ANSWERS.search(text, self.begins)  # Such a request is answered nowhere.

        def refuses(start: int, end: int, alone: bool = True) -> list[int]:
            return [at for at, sent in places if start <= at < end and (alone or not sent)]

        def surely(one: Apart) -> bool:
            before = [span for span in self.perhaps if one.start <= span[0] and self._answers(*span)]
            return any(self._surely(at, one.start) and not any(end <= at for _, end in before) for at in refuses(one.start, one.end, one.others or not one.rest))

        why = next((one.why for one in self.apart if surely(one)), "")
        return short_code(why), self.trips(self.begins, len(text)) or self._hands_on() or any(refuses(start, end) for start, end, _ in self.unsure) or any(
            one.others and (silent or ANSWERS.search(text, one.start, one.end)) or not one.rest and refuses(one.start, one.end) for one in self.apart)

    def _hands_on(self) -> bool:
        """Whether it gives the request, or who asks, to a function that may turn somebody away, `orders.of(req.user)`."""
        chained = (call for call in CHAINED.finditer(self.text, self.begins) if not HARMLESS.match(call["name"]))
        served = {WORD.match(call["name"])[0] for call, _ in self.calls if "." in call["name"]}  # `orders` of `orders.all()`
        calls = (call for call in itertools.chain((call for call, _ in self._left(self.begins, len(self.text), True)), chained)
                 if not LETS.match(call["name"]) and (not MAKES.match(call["name"]) or CHAINED.match(self.text, self.code.end(call.start("open")))
                                                      or (gets := GETS.search(self.text, max(self.begins, call.start() - 99), call.start())) and gets["name"] in served))
        spans = (span for call in itertools.islice(calls, MOST) for span in self.code.parts(call.start("open")))
        return any(not FUNCTION.search(self.code.flat(*span)) and (self.about(*span) or re.fullmatch(self.req, self.code.bare[slice(*span)].strip())) for span in spans)

    def gives(self, goes: re.Pattern[str]) -> dict[str, str | None]:
        """What it leaves on the request for the next function, by names with a dot in front, and in `res.locals`: nobody where such a request never gets to what sets it, and not known behind a place where it `goes` on."""
        bare, on = self.code.bare, found.start() if (found := goes.search(self.text, self.begins)) else len(self.text)
        steps = (match for match in itertools.islice(STEP.finditer(bare, self.begins), MOST) if match["name"] and re.match(rf"(?:{self.req}|\w+\.locals)\.", match["name"]))
        sets = [(match["name"], match.start(), bare[match.start():self.code.until(match.end())].rstrip()) for match in steps]
        kept = {name: at > on for name, at, whole in sets if not self._gone(at + len(whole) - 1)}  # `req.user = jwt.verify(token)` sets nothing where it fails.
        return {name if ".locals." in name else name[name.index("."):]: NOBODY if name not in kept or self.names.get(name) == NOBODY else None if kept[name] else self.names.get(name) for name, *_ in sets}
