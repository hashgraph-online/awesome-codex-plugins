"""Read a function of Python as a request goes through it that brings no sign-in along.

Does it turn such a request away, or let it go on? Nothing is run: the statements are read one by one, with what is known of each value in such a request."""

from __future__ import annotations

import ast
import re
from collections.abc import Mapping
from typing import NamedTuple, Protocol

from .caller_checks import CHECK
from .python_syntax import DEPENDS, FUNCTIONS, LEAVES, holds, keyword, last, leaves, needed, parameters, takes_none, written

# What a value is in such a request: the sign-in that is not there, perhaps that one, a user made up in its place, nothing, false or true where one asks, the request, what it brings along, its cookies, or not known.
NOBODY, PERHAPS, GUEST, NOTHING, EMPTY, SOME, REQUEST, SENT, COOKIES, ANY = "nobody", "perhaps", "guest", "nothing", "empty", "some", "request", "sent", "cookies", "any"
FALSE, TOLD = (NOBODY, NOTHING, EMPTY), (NOBODY, PERHAPS, GUEST, REQUEST, SENT, COOKIES)
APART = "(apart)"  # Beside the values, whether only such a request gets to a place, `if not user:`, which is SOME, or others may as well, PERHAPS.
WHO = re.compile(r"(?i)auth|token|key|session|cookie|user|jwt|credential|bearer|secret|signature|\bsid|log_?in\b")
NOBODYS = re.compile(r"(?i)author(?!i)|key(?:words?|board)|(?<![\w-])(?=[\w-]*(?:[cx]srf|captcha))[\w-]+|(?:idempotency|cache|sort|object|storage)[-_]?key|(?:page|next|continuation|max|reset|invite|invitation|unsubscribe)[-_]?tokens?|user[-_]?agent"
                     r"|(?:session|cookies)(?:\.\w+\(|\[)\s*['\"][^'\"]*(?:cart|basket|csrf|xsrf|lang|locale|theme|flash|messages|currency|consent)[^'\"]*")  # They only sound so.
SECRETS = {"Query": re.compile(r"(?i)auth|token|api[-_]?key|jwt|credential|bearer|secret|signature"), "Header": re.compile(r"(?i)auth|token|key|jwt|credential|bearer|secret|signature|session")}
ASKS = re.compile(r"(?i)auth|token|user|credential|permission|login|signature")
# What a route answers whom it does not know: an error, or the way to its sign-in, unless that is what it is there for.
REFUSES, SIGNS_IN = re.compile(r"(?i)\b4[0-2]\d\b|HTTP_4|(?P<sends>redirect)|unauth|forbid|denied|deny|not.?allowed|\berror\w*\(|\berrors?'?\s*[:=]\s*(?:f?['\"](?!['\"])|True\b|\d|\{[^}]|\[[^\]])|'(?:success|ok)': False"), re.compile(r"(?i)(?:log|sign)[-_ ]?(?:in|on)\b")
UNKNOWN = re.compile(r"(?i)\b401\b|HTTP_401|unauthori[sz]ed|unauthenticated|not.?authenticated|credentials?_?exc|(?P<allowed>\b403\b|HTTP_403|forbidden)")
TURNS = re.compile(r"(?i)abort|deny|denied|reject|refus|forbid|unauth|raise|fail|requir|redirect|\b4[0-2]\d\b")  # What a function is called that does so.
# Calls that turn nobody away, wherever they are written. The others may fail over a sign-in that is not there. A name with a capital makes something, `Order(user=user)`.
SAFE = re.compile(r"(?:self\.)?_*(?i:log|logg(?:er|ing)|structlog|warnings|time|datetime|metrics?)\b|(?:str|bool|repr|print|isinstance|hasattr|getattr)\Z")
HARMLESS = re.compile(rf"{SAFE.pattern}|(?:len|int|set|dict|list|tuple|sorted|any|all|min|max)\Z|(?:\w+\.)*[A-Z]\w*\Z")
REFUSAL, FILLS = frozenset({"HTTPException"}), frozenset({"append", "add", "extend", "update", "insert", "setdefault"})
MOST = 1_000_000  # Values copied for the ways through one function, more than any has that is written by hand.


class Found(NamedTuple):
    """What becomes of such a request in a function: it `stops` with an error, a function `asks` where it may stop, `passes` where it cannot, or is `unsure`."""
    ends: str = "unsure"
    value: str = ANY  # What the function gives,
    setting: str = ""  # what makes a sign-in optional in it,
    error: frozenset[str] = REFUSAL  # the names of the error with which it stops,
    who: int = 0  # whether it stops because of who asks, which is 2 where it says so with its error, `HTTPException(401)`,
    reads: bool = False  # and whether it reads a sign-in and goes on where there is none, `request.cookies.get("token")`.


class Project(Protocol):
    """What such a function asks about the rest of its project."""

    def way(self, file: str, one: ast.arg, default: ast.expr | None) -> tuple[str, str, ast.Call | None]: ...

    def find(self, file: str, node: ast.AST) -> tuple[ast.stmt | None, str]: ...

    def kinds(self, file: str, node: ast.expr | None) -> frozenset[str]: ...

    def dependency(self, file: str, node: ast.AST | None, steps: int) -> Found: ...

    def function(self, file: str, node: ast.FunctionDef | ast.AsyncFunctionDef, given: Mapping[str, str] | None, steps: int) -> Found: ...


class Stopped(Exception):
    """The request ends here with an error, which has the names of its class and of those behind it, because of `who` asks or for another reason."""

    def __init__(self, node: ast.AST, error: frozenset[str] = REFUSAL, who: int = 1) -> None:
        super().__init__(*error)
        self.node, self.error, self.who = node, error, who


def signs(text: str) -> bool:
    """Whether this names something that says who asks."""
    return bool(WHO.search(NOBODYS.sub("", text)))


def constant(node: ast.AST | None) -> str:
    return (NOTHING if node.value is None else SOME if node.value else EMPTY) if isinstance(node, ast.Constant) else ANY


def _one_of(values: set[str]) -> str:
    """What is known of a value that is one of these."""
    return next(iter(values)) if len(values) == 1 else PERHAPS if values & {NOBODY, PERHAPS} else ANY


def _truth(value: str) -> bool | None:
    return False if value in FALSE else True if value in (SOME, GUEST, REQUEST, SENT) else None


def _catches(handler: ast.ExceptHandler, error: frozenset[str]) -> bool:
    kinds = {last(kind) for kind in (handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type])} if handler.type else {"Exception"}
    return not kinds.isdisjoint({"Exception", "BaseException", *error}) or not error.isdisjoint(REFUSAL) and any(kind.endswith("HTTPException") for kind in kinds)


class Run:
    """One function, read from its first statement to where such a request leaves it."""

    def __init__(self, project: Project, file: str, steps: int, answers: str = "") -> None:
        self.project, self.file, self.steps = project, file, steps
        self.answers = answers  # The route that it answers, if any: that it may fail says nothing about who asks, unless a sign-in that is not there is why.
        self.gives: set[str] = set()
        self.turns: set[int] = set()  # Of each place where it may turn such a request away, whether that is because of who asks,
        self.made: set[str] = set()  # the names of what it makes from a sign-in, whatever that is,
        self.broken: list[dict[str, str]] = []  # and what is known of each value where a loop is left.
        self.unsure = self.reads = self.tried = False
        self.copied = 0
        self.setting = self.at = ""

    def through(self, node: ast.FunctionDef | ast.AsyncFunctionDef, given: Mapping[str, str] | None, around: Mapping[str, str] | None = None) -> Found:
        """What becomes of such a request in a function, which is `given` this, or which FastAPI calls. `around` are the values of the function that it stands in."""
        values = {**(around or {}), APART: (given or {}).get(APART, ANY)}
        try:
            for one, default in parameters(node):
                values[one.arg] = self.parameter(one, default) if given is None else given.get(one.arg, constant(default))
            if self.block(node.body, values):
                self.gives.add(NOTHING)
                self.unsure |= bool(self.answers) and values[APART] == SOME  # Everyone else had an answer.
        except RecursionError:
            return Found()
        except Stopped as error:
            if not self.gives:
                self.at = self.at or written(error.node)
                return Found("stops", setting=self.setting, error=error.error, who=error.who)
            self.stops(error)
        value = _one_of({NOBODY if one == NOTHING and given is None else one for one in self.gives} or {NOTHING})
        ends, who = "unsure" if self.unsure else "asks" if self.turns and not self.answers else "passes", max(self.turns, default=0)  # `asks` for a reason of its own, `raise HTTPException(429)`, unless it is because of who does.
        return Found("asks" if who and not self.answers else ends, value, self.setting, who=who, reads=self.reads)

    def parameter(self, one: ast.arg, default: ast.expr | None) -> str:
        """What FastAPI gives for a parameter."""
        file, kind, call = self.project.way(self.file, one, default)
        name = last(call.func) if call else ""
        if name in DEPENDS:
            found = self.project.dependency(file, needed(call), self.steps)
            self.setting = self.setting or found.setting
            if found.ends == "stops":
                raise Stopped(call, who=found.who)
            self.note(found, not self.answers)
            return found.value
        if kind in ("Request", "HTTPConnection", "WebSocket") or one.arg == "request" and not one.annotation:
            return REQUEST
        alias = keyword(call, "alias") if call else None
        said = NOBODYS.sub("", f"{one.arg} {written(alias) if alias else ''}")
        if name in ("Header", "Cookie", "Query") and WHO.search(said):
            fallback = default if default is not call else call.args[0] if call.args else keyword(call, "default")
            if not (fallback is None or isinstance(fallback, ast.Constant) and fallback.value is Ellipsis):
                self.made.add(one.arg)
                self.reads = True
                return NOBODY if constant(fallback) == NOTHING else constant(fallback)
            if name == "Cookie" or SECRETS[name].search(said):
                raise Stopped(call)
            if name == "Header":  # What stands in front of the project may put it there, `X-User-Id`, and so may anybody who calls it directly.
                self.unsure, self.setting = True, self.setting or f"{one.arg} from a header"
        return NOBODY if not call and constant(default) == NOTHING and SECRETS["Query"].search(said) else ANY  # `token: str | None = None` stands in the address.

    def note(self, found: Found, counts: bool) -> None:
        """What may become of the request in something that this function calls or depends on."""
        self.reads |= found.reads
        if found.ends == "asks" and not self.answers:
            self.turns.add(found.who)
        self.unsure |= counts and found.ends == "unsure" or bool(self.answers) and found.ends == "asks" and (counts or found.who > 0)

    def stops(self, error: Stopped) -> None:
        """The request may end so."""
        self.turns.add(error.who)
        self.unsure |= bool(self.answers and error.who)

    def asks(self, node: ast.AST, values: Mapping[str, str], guests: bool = True) -> bool:
        """Whether this looks at who asks: at a sign-in, at what was made from one, or at where the request brings it along. That there is somebody holds for `guests` too."""
        held = {NOBODY if one.id in self.made else values.get(one.id) for one in ast.walk(node) if isinstance(one, ast.Name)}
        return not held.isdisjoint((NOBODY, PERHAPS, COOKIES, GUEST if guests else NOBODY)) or not held.isdisjoint((REQUEST, SENT)) and signs(written(node))

    @property
    def counts(self) -> bool:
        """Whether it says something about who asks that this may fail. In the function that answers it does where an error is caught, `except KeyError: raise HTTPException(401)`."""
        return self.tried or not self.answers

    # Statements. Each says whether the request gets to what stands behind it.
    def block(self, body: list[ast.stmt], values: dict[str, str]) -> bool:
        return all(self.step(one, values) for one in body)

    def step(self, node: ast.stmt, values: dict[str, str]) -> bool:
        if isinstance(node, ast.Return) or isinstance(node, ast.Expr) and isinstance(node.value, ast.Yield):
            return self.leave(node.value if isinstance(node, ast.Return) else node.value.value, values)
        if isinstance(node, ast.Raise):
            apart, says = values[APART] != ANY, UNKNOWN.search(written(node))
            raise Stopped(node, self.project.kinds(self.file, node.exc), 2 if says and (apart or not says["allowed"]) else int(apart or bool(says)))
        if isinstance(node, (ast.Break, ast.Continue)):
            self.broken.append(dict(values))
            return False
        if isinstance(node, ast.If):
            return self.choose(node, values)
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            return self.loop(node, values)
        if isinstance(node, ast.Try) or type(node).__name__ == "TryStar":
            return self.attempt(node, values)
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for one in node.items:
                if isinstance(one.context_expr, ast.Call) and last(one.context_expr.func) == "suppress":
                    return self.attempt(ast.Try(node.body, [ast.ExceptHandler(ast.Tuple(one.context_expr.args), None, [ast.Pass()])], [], []), values)
                self.bind(one.optional_vars, self.value(one.context_expr, values) and ANY, values)
            return self.block(node.body, values)
        if isinstance(node, ast.Match):
            self.value(node.subject, values)
            return self.either([*(case.body for case in node.cases), []], values, PERHAPS if self.asks(node.subject, values) else "")
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and node.value:
            value, made = self.value(node.value, values), values[APART] != ANY or self.asks(node.value, values)
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                if last(target) == "status_code" and values[APART] != ANY and REFUSES.search(written(node.value)):  # `response.status_code = 401`
                    raise Stopped(node)
                self.bind(target, ANY if isinstance(node, ast.AugAssign) else value, values, made)
        elif isinstance(node, ast.Assert):
            if (asked := self.truth(node.test, values)) is not True:
                error = Stopped(node, frozenset({"AssertionError"}), self.asks(node.test, values))
                if asked is False:
                    raise error
                self.stops(error)
        elif isinstance(node, ast.Expr):
            self.value(node.value, values)
        elif isinstance(node, FUNCTIONS) and self.answers:  # `def rows(): yield user.name`, which it streams, runs later or never.
            self.unsure |= Run(self.project, self.file, self.steps).through(node, {}, values).who > 0
        return True

    def leave(self, node: ast.expr | None, values: dict[str, str]) -> bool:
        """The function gives this and ends. Where that is the answer to such a request alone, it may be a refusal."""
        if isinstance(node, ast.IfExp):
            return self.choose(ast.If(node.test, [ast.Return(node.body)], [ast.Return(node.orelse)]), values)
        value, apart = self.value(node, values), values[APART]
        if self.answers and apart != ANY:
            what = self.project.find(self.file, node.func)[0] if isinstance(node, ast.Call) else None
            text, told = written(node) if node else "", [written(one.value) for one in ast.walk(what) if isinstance(one, ast.Return) and one.value] if isinstance(what, FUNCTIONS) else []
            says = SIGNS_IN.search(text) if not SIGNS_IN.search(self.answers) else None
            says = says or next((one for one in REFUSES.finditer(text) if apart == SOME or not one["sends"]), None)  # Everyone may be sent on, `return RedirectResponse("/orders")`.
            if says or told and all(map(REFUSES.search, told)):  # `return denied()`
                raise Stopped(ast.Return(node))
            self.unsure |= apart == SOME or any(map(REFUSES.search, (text, *told)))
        self.gives.add(value)
        return False

    def choose(self, node: ast.If, values: dict[str, str]) -> bool:
        asked, before = self.truth(node.test, values), values[APART]
        who = self.asks(node.test, values, asked is None)
        if asked is None:
            goes_on = self.either([node.body, node.orelse], values, PERHAPS if who else "")
            values[APART] = PERHAPS if who and before == ANY == values[APART] and holds(LEAVES, [*node.body, *node.orelse]) else values[APART]
            return goes_on
        runs, idle = (node.body, node.orelse) if asked else (node.orelse, node.body)
        values[APART] = SOME if who else before
        goes_on = self.block(runs, values)
        if who:
            values[APART] = self.behind(idle, before)
        return goes_on

    @staticmethod
    def behind(others: list[ast.stmt], before: str) -> str:
        """Who gets to what stands behind statements that only others run: such a request alone where those had their answer, and not only an error or the way to another page."""
        answered = leaves(others) and not (isinstance(others[-1], ast.Raise) or isinstance(others[-1], ast.Return) and REFUSES.search(written(others[-1])))
        return SOME if before == SOME or answered else PERHAPS if holds(LEAVES, others) else before

    def loop(self, node: ast.For | ast.AsyncFor | ast.While, values: dict[str, str]) -> bool:
        """A loop may not run at all, and what stands behind its `else` runs unless something breaks it off."""
        asked = self.truth(node.test, values) if isinstance(node, ast.While) else None
        if not isinstance(node, ast.While):
            self.bind(node.target, self.value(node.iter, values) and ANY, values, self.asks(node.iter, values))
        if asked is False:
            return self.block(node.orelse, values)
        outer, self.broken = self.broken, []
        try:
            goes_on = self.either([node.body] if asked else [node.body, []], values)
            ways = [*([dict(values)] if goes_on else []), *self.broken]
        finally:
            self.broken = outer
        self.join(ways, values)
        if not ways or not node.orelse:
            return bool(ways)
        return self.either([node.orelse, *([[]] if holds(ast.Break, node.body) else [])], values, PERHAPS if self.asks(node, values) else "")

    def attempt(self, node: ast.Try, values: dict[str, str]) -> bool:
        """What is tried, and what catches its error: `except JWTError: return None` lets go on whom the code above it turned away."""
        before, self.turns, self.unsure = (self.turns, self.unsure), set(), False
        own, stopped, goes_on, around = dict(values), None, False, self.tried
        self.tried = True
        try:
            goes_on = self.block(node.body, own)
        except Stopped as error:
            stopped = error
        self.tried = around
        shaky, all_caught = self.turns or self.unsure, any(_catches(one, REFUSAL) for one in node.handlers)
        who = stopped.who if stopped else self.unsure or any(self.turns)
        self.turns, self.unsure = before[0] | (set() if all_caught else self.turns), before[1] or self.unsure and not all_caught
        handlers = [one for one in node.handlers if _catches(one, stopped.error)][:1] if stopped else node.handlers if shaky else []
        caught = {name: value if values.get(name) == value else ANY for name, value in own.items()}
        try:
            goes_on = goes_on and self.block(node.orelse, own)
        except Stopped as error:  # No handler beside it catches what its `else` raises.
            goes_on, stopped = False, None if handlers else error
            self.stops(error) if handlers else None
        after = [own] if goes_on else []
        try:
            if stopped and not handlers:
                raise stopped
            if handlers and self.either([one.body for one in handlers], caught, SOME if who else ""):
                after.append(caught)
        except Stopped as error:
            if stopped:
                self.block(node.finalbody, dict(values))
                raise
            self.stops(error)
        apart = self.behind([*node.body, *node.orelse], values[APART]) if stopped and who else ANY
        self.join(after, values)
        values[APART] = values[APART] if apart == ANY else apart
        return self.block(node.finalbody, values) and bool(after)

    def either(self, bodies: list[list[ast.stmt]], values: dict[str, str], mark: str = "") -> bool:
        """One of these runs, and nobody can tell which. The `mark` says so where that may hang on who asks."""
        after, stopped, before = [], [], values[APART]
        self.copied += len(values) * len(bodies)
        if self.copied > MOST:
            raise RecursionError("too many ways through one function")
        for body in bodies:
            own = {**values, APART: before if before == SOME or not mark else mark}
            try:
                if self.block(body, own):
                    own[APART] = before if own[APART] == mark else own[APART]
                    after.append(own)
            except Stopped as error:
                stopped.append(error)
        if stopped and len(stopped) == len(bodies):
            raise stopped[0]
        for error in stopped:
            self.stops(error)
        self.join(after, values)
        return bool(after)

    @staticmethod
    def join(after: list[dict[str, str]], values: dict[str, str]) -> None:
        """What is known of each value where these ways meet."""
        for name in {name for one in after for name in one}:
            values[name] = _one_of({one.get(name, ANY) for one in after})

    def bind(self, target: ast.expr | None, value: str, values: dict[str, str], made: bool = False) -> None:
        """Give a name a value, which may be `made` from a sign-in."""
        if isinstance(target, ast.Name):
            values[target.id] = value
            self.made |= {target.id} if made else set()
        elif isinstance(target, (ast.Tuple, ast.List)):
            for one in target.elts:
                self.bind(one, ANY, values, made)
        elif isinstance(target, (ast.Attribute, ast.Subscript)):  # `user.seen = now()`, while `request.state.user = user` asks nothing.
            unsure = self.unsure
            self.part(target, self.value(target.value, values), values, True)
            self.unsure = unsure

    # Expressions.
    def truth(self, node: ast.expr, values: dict[str, str]) -> bool | None:
        """Whether a condition holds in such a request, None where nobody can tell."""
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            asked = self.truth(node.operand, values)
            return None if asked is None else not asked
        if isinstance(node, ast.BoolOp):
            stop, seen = isinstance(node.op, ast.Or), []
            for one in node.values:
                seen.append(self.maybe(one, values) if None in seen else self.truth(one, values))
                if seen[-1] is stop:
                    return stop
            return None if None in seen else not stop
        if isinstance(node, ast.Compare):
            left, *others = (self.value(one, values) for one in (node.left, *node.comparators))
            how, right = node.ops[0], others[0]
            if len(others) > 1 or not isinstance(how, (ast.Is, ast.IsNot, ast.Eq, ast.NotEq, ast.In, ast.NotIn)):
                return None
            if isinstance(how, (ast.In, ast.NotIn)):
                named = right in (COOKIES, EMPTY) or right == SENT and isinstance(node.left, ast.Constant) and signs(str(node.left.value))
                return isinstance(how, ast.NotIn) if named else None
            if {ANY, PERHAPS} & {left, right} or not {left, right} & {NOBODY, NOTHING}:
                return None
            return (left in (NOBODY, NOTHING) and right in (NOBODY, NOTHING)) is isinstance(how, (ast.Is, ast.Eq))
        return _truth(self.value(node, values))

    def maybe(self, node: ast.expr, values: dict[str, str]) -> bool | None:
        """The same of a condition that is only asked where the one before it says so."""
        try:
            return self.truth(node, values)
        except Stopped as error:
            self.stops(error)
            return None

    def value(self, node: ast.expr | None, values: dict[str, str]) -> str:
        if node is None:
            return NOTHING
        if isinstance(node, (ast.Constant, ast.Name)):
            return constant(node) if isinstance(node, ast.Constant) else values.get(node.id, ANY)
        if isinstance(node, ast.Await):
            return self.value(node.value, values)
        if isinstance(node, ast.NamedExpr):
            self.bind(node.target, value := self.value(node.value, values), values, self.asks(node.value, values))
            return value
        if isinstance(node, ast.BoolOp):
            for number, one in enumerate(node.values):
                value = self.value(one, values)
                if (asked := _truth(value)) is None:
                    for other in node.values[number + 1:]:
                        self.maybe(other, dict(values))
                    return ANY
                if asked is isinstance(node.op, ast.Or):
                    return value
                values = {**values, APART: SOME} if self.asks(one, values) else values  # `user or abort(401)`
            return value
        if isinstance(node, ast.IfExp):
            asked = self.truth(node.test, values)
            who = self.asks(node.test, values, asked is None)
            own = {**values, APART: SOME if asked is not None else PERHAPS} if who and values[APART] != SOME else dict(values)
            if asked is not None:
                return self.value(node.body if asked else node.orelse, own)
            for one in (node.body, node.orelse):
                self.maybe(one, own)
            return ANY
        if isinstance(node, ast.Compare) or isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            asked = self.truth(node, values)
            return ANY if asked is None else SOME if asked else EMPTY
        if isinstance(node, (ast.Attribute, ast.Subscript)):
            return self.part(node, self.value(node.value, values), values)
        if isinstance(node, ast.Call):
            return self.call(node, values)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            return self.each(node, dict(values))
        if isinstance(node, ast.Lambda):
            self.maybe(node.body, {**values, **{one.arg: ANY for one, _ in parameters(node)}})
            return SOME
        for one in ast.iter_child_nodes(node):
            self.value(one, values) if isinstance(one, ast.expr) else None
        if isinstance(node, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
            return SOME if (node.keys if isinstance(node, ast.Dict) else node.elts) else EMPTY
        return SOME if isinstance(node, ast.JoinedStr) else ANY

    def each(self, node: ast.ListComp | ast.SetComp | ast.GeneratorExp | ast.DictComp, values: dict[str, str]) -> str:
        """`[one for one in orders if one.owner == user.id]`, of which only the list itself is surely looked at."""
        for number, part in enumerate(node.generators):
            self.maybe(part.iter, values) if number else self.value(part.iter, values)
            self.bind(part.target, ANY, values)
            for one in part.ifs:
                self.maybe(one, values)
        for one in (node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,):
            self.maybe(one, values)
        return ANY

    def part(self, node: ast.Attribute | ast.Subscript, whole: str, values: dict[str, str], given: bool = False) -> str:
        """`request.headers`, `credentials.username` or `request.headers["authorization"]`, or what is `given` a value there."""
        if whole in (NOBODY, NOTHING):
            raise Stopped(node, frozenset({"AttributeError" if isinstance(node, ast.Attribute) else "TypeError"}))
        if isinstance(node, ast.Attribute):
            self.unsure |= whole == REQUEST and node.attr in ("user", "auth", "state", "scope")  # A middleware put it there, and may have turned everybody else away.
            return {"cookies": COOKIES, "session": COOKIES, "headers": SENT, "query_params": SENT}.get(node.attr, ANY) if whole == REQUEST else ANY
        self.value(node.slice, values)
        if not given and (whole == COOKIES and signs(written(node)) or whole == SENT and isinstance(node.slice, ast.Constant) and signs(str(node.slice.value))):
            raise Stopped(node, frozenset({"KeyError"}))
        self.unsure |= not given and self.counts and self.asks(node, values, False)  # `USERS[token]`
        return ANY

    def call(self, node: ast.Call, values: dict[str, str]) -> str:
        on = self.value(node.func.value, values) if isinstance(node.func, ast.Attribute) else None
        if on in (NOBODY, NOTHING):
            raise Stopped(node, frozenset({"AttributeError"}))
        given = [self.value(one.value if isinstance(one, ast.Starred) else one, values) for one in node.args]
        named = {key.arg or "**": self.value(key.value, values) for key in node.keywords}
        name, text, apart = last(node.func), written(node.func), values[APART]
        if on in (REQUEST, SENT, COOKIES):
            if name == "close" and apart != ANY:  # `await websocket.close(code=1008)`
                raise Stopped(node)
            asked = on == COOKIES and signs(written(node)) or on == SENT and node.args and signs(written(node.args[0]))
            self.reads |= bool(asked) and name == "get"
            return next(iter([*given[1:], *named.values()]), NOBODY) if asked and name == "get" else ANY
        if on == EMPTY and name == "get":  # `claims.get("sub")`, where these are `{}`
            return next(iter([*given[1:], *named.values()]), NOBODY)
        if on == EMPTY and name in FILLS and isinstance(node.func.value, ast.Name):  # `found.append(order)`
            values[node.func.value.id] = ANY
        if on == EMPTY or name == "getattr" and given[:1] == [NOBODY] and len(given) > 2:
            return EMPTY if on else given[2]
        if name == "bool" and given and given[0] in FALSE:
            return EMPTY
        if name == "isinstance" and len(node.args) == 2 and given[0] in (NOBODY, NOTHING) and (true := takes_none(node.args[1])) is not None:
            return SOME if true else EMPTY
        handed = any(value in TOLD for value in (*given, *named.values())) or self.counts and any(self.asks(one, values, False) for one in (*node.args, *(key.value for key in node.keywords)))
        what, file = self.project.find(self.file, node.func)
        if HARMLESS.match(text):  # `ChatService(token)` may ask later, and `int(token)` fails without one.
            self.unsure |= handed and (self.counts and not SAFE.match(text) or isinstance(what, ast.ClassDef) and any(isinstance(one, FUNCTIONS) for one in what.body))
            return SOME if name[:1].isupper() else ANY
        told = (name != "get" or not node.args) and (handed or bool(ASKS.search(text)))  # `USERS.get(token)` finds somebody or nobody, `current_user.get()` whom a middleware put there.
        told |= apart != ANY and bool(TURNS.search(written(node))) or bool((CHECK if self.answers else TURNS).search(f"{text}("))  # `if not user: abort(401)`, `require_role("admin")`
        if isinstance(what, FUNCTIONS) and "**" not in named and not any(isinstance(one, ast.Starred) for one in node.args):
            takes = [one.arg for one, _ in parameters(what)]
            takes = takes[1:] if isinstance(node.func, ast.Attribute) and takes[:1] in (["self"], ["cls"]) else takes
            if len(given) <= len(takes) and named.keys() <= {*takes}:
                found = self.project.function(file, what, {**dict(zip(takes, given)), **named, **({} if apart == ANY else {APART: apart})}, self.steps)
                self.setting = self.setting or found.setting
                if found.ends == "stops":
                    self.at = written(node)
                    raise Stopped(node, found.error, found.who)
                self.note(found, told or not self.answers)
                return found.value
        self.unsure |= told
        return ANY
