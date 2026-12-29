"""One door of a web project, and the words in its code that show whether it asks who is calling and whose record it hands out."""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, NamedTuple

from ..core import redaction as _redaction
from ..testing import line_mutants as _line_mutants
from .scanned_code import Code, blanked, hashed, short_code

CHANGES = re.compile(r"POST|PUT|PATCH|DELETE|ALL|action|mutation|command|form|message|onRequest|createServerFn", re.IGNORECASE)

# Words in code that show a handler asks who is calling. They say nothing about whether it asks the right question, so the report shows them.
# Each as a word of its own: `isUnknownError` holds no owner and `isDirectusError` no user.
_WHO = "(?:" + "|".join(rf"[{word[0]}{word[0].upper()}]{word[1:]}|{word.upper()}" for word in (
    "auth", "user", "session", "login", "logged", "admin", "token", "jwt", "permission", "role", "owner", "access", "member", "signature", "webhook", "identity", "credential")
    ) + r"|LogIn|log_in|WebHook|web_hook|[aA]pi_?[kK]ey|API_?K(?:ey|EY))"
# requireUser, is_admin, withAuth. `checkoutSession` and `issueToken` only begin like one, and `checkUserInput`, `IsErrUserNotExist` or `isLoginEnabled` ask something else.
_VERB = (r"\b(?=VERBS)(?!withCredentials\b|IsErr[A-Z]|[hH]as_?(?:[uU]sers|[aA]ny_?[uU]sers?)\b|[iI]s_?(?:[nN]ew|[fF]irst)_?(?:[uU]ser|[lL]ogin)|[iI]s\w*(?:[cC]lient|[tT]eam|[wW]ebhook|[cC]ollection|I[dD]|_id|[mM]embership|[cC]hecked|[cC]hanged|OAuth2?|[rR]oute|[pP]ath|[pP]age|[eE]ndpoint|U(?:rl|RL))\b|(?:[iI]s|[hH]as)(?!\w*[vV]alid)\w*[sS]ignature|\w*(?i:captcha|csrf|xsrf|turnstile|unauth|check_?(?:run|suite|out)|(?:check|rate)_?limit|(?:enabled|supported)\b|(?:auth|authentication|login|credential|key)_?(?:type|method|enabled)|authori[sz]ation_?code))"
         r"(?:VERBS)(?:(?=_|[A-Z])\w*?)?" + _WHO + r"(?!\w*(?i:input|data|body|schema|email|name|exists|form|payload|agent|count|stats|ible|balance|limit|quota|validator|settings))\w*")
_OTHER_GUARD = r"\w*(?:Throttl\w*|Limit\w*|Captcha\w*|(?:I|Ui|Uui)dGuard|SlugGuard)\b"  # It wants a pause, or a name in the address.
_THE_CALL = r"\(\s*(?:\)|(?:Astro\.)?(?:req|request|ctx|c|event|headers|cookies|token|auth|r)\b(?!\.(?:param|query|body)))"
_ENVIRONMENT = r"\b(?:process\.env|import\.meta\.env|env|ENV|os\.environ|os\.getenv|settings|config)(?:\.get)?[.\[(]+[\"']?\w*(?:SECRET|TOKEN|KEY|PASSWORD)\w*"

# Words that name who is calling, or ask something about them.
_NAMES = (
    _VERB.replace("VERBS", r"(?<!\.)[wW]ith|[iI]s|[hH]as|[cC]an"),
    # It looks up who is calling: getServerSession(, getUser(request), currentUser, auth().
    r"\bget(?:Server|Current|User|Auth|Api|Iron|My|Active|Valid|Admin|Request|Safe|Cached|Login|App|Page|Route|Edge)+(?:Session|Identity|Principal|Viewer)\(",
    r"\bget(?:Session|Identity|Principal|Viewer)\(\s*(?:\)|\{|(?:Astro\.)?(?:req|request|ctx|c|event|context|cookies|headers)\b(?!\.(?:param|query|body)))",
    r"\bget_(?:current|auth|login|server|user)_(?:session|identity)\b|\bget_jwt(?:_identity)?\b|\bgetAuth\(\s*(?:req|request|c|ctx|context|event)\b",
    rf"\bget_?[A-Za-z_]*?(?i:user|account|auth)(?:_?(?i:id|info|claims|context|token|details|profile|from\w*)|_?[oO]r(?=_|[A-Z\d])\w*)?{_THE_CALL}",
    r"\b\w*[cC]urrent_?[uU]ser\b|\b\w*(?:User|Auth|Claims|Session|Account|Identity|Principal)[a-z]*(?:[A-Z]+[a-z]*){0,2}From(?:Context|Request|Ctx)\b|\bClaims\b|\bIdentity\b(?!::|>)|\bclaims(?:\.(?:sub|get|role|user|email|scope)|\[)|\bvalidateRequest\(\s*\)|\b[aA]uth\s*\(|,\s*+(?:\[\s*+)?(?:\w+\.)*[aA]uth\s*[,\]]",
    r"\b[aA]uth(?:enticat(?!ion|ors?(?![a-z])|\w*Response\b)\w*|ori[sz](?!ation[\"']?\s*:|(?:e|ation)_?(?i:ur[li]|code|endpoint|form|servers?|data|redirect|access_token)\b|ed_?(?i:keys?|string|menu)|\w*Enabled\b)\w*|ed\w*|_?(?:[uU]ser|[gG]uard|[mM]iddleware|[cC]ontext|[aA]ction|[iI]nfo)\w*)",
    r"\bauth\??\.(?!(?i:sign|create|delete|update|reset|send|exchange|set|refresh|resend|handler|invite|link|list|generate|log[io]|register|config|options|provider|source|find|cookie|d?ldap|(?:no)?type\b|plain\b|name|rename|seal|oauth2|must_?source|builtin|cors|routes?\b|is_?err)|on[A-Z]|admin\b|verifyOtp|api\.sign"
    r"|(?:[gG]et|[hH]as|[eE]xists)\w*(?<!User)(?<!Session)(?<!Account)(?<!Token)(?:By|For)[A-Z]|[A-Z]\w*+(?!\s*[(,)]))\w+",  # `auth.GetSourceByID` looks up a record that others can have.
    r"\b(?:ctx|context|request|req|event|locals|g|state|var)\??\.(?:auth|user|currentUser|userId|user_id|jwt|identity|principal|viewer|"
    r"session(?!\??\.(?!\w*(?i:user|id|admin|auth|logged|account|role|passport))))\b")
# Words that turn someone away: the names of decorators, middlewares and libraries that ask, and what a refusal says.
_TURNS_AWAY = (
    _VERB.replace("VERBS", r"[rR]equire[ds]?|[eE]nsure|[aA]ssert|[cC]heck|[vV]erify|[vV]alidate|[pP]rotect|[mM]ust|[oO]nly|[rR]estrict"),
    rf"\badmin_view\(|\bget_?[A-Za-z_]*?[aA]uthori[sz]ation_?(?i:header|data){_THE_CALL}",
    r"\b(?i:log_?in|jwt|token|auth|roles?|permissions?|admin|staff|staff_member|superuser|api_?key|scopes?|user|session|access|member|owner|verified|mfa|otp)(?:_required|Required)\b",
    r"\b(?i:admin|auth|user|member|owner|staff|login|logged_?in|signed_?in)s?(?:_only|Only)\b|\bprotect(?:Route)?\b|\brestrictTo\b|\buser_passes_test\b|\bpermission_(?!classes\b)\w+",
    rf"\b(?:Login|Permission|UserPassesTest|Access)\w*Mixin\b|\bpermission_classes\s*[=(]\s*[\[(]*\s*[\w.]+|\bUseGuards\((?!\s*(?:(?:new\s+)?{_OTHER_GUARD}(?:\s*\(\s*\))?\s*(?:,\s*|(?=\))))*\))[^()\n]*|\b(?=[A-Z]\w*Guard\b)(?!{_OTHER_GUARD})(?=\w*{_WHO})\w+",
    r"\bjwt\.verify\b|\bjwt\.decode\([^(){}]*,(?!\s*\{)|\bjwt_?[vV]erify\b|\bexpress[jJ]wt\(|\b(?:koa)?[jJ]wt\(\s*\{|\b[bB](?:earer|asic)_?[aA]uth\b|\b(?:clerk|authkit)(?:Middleware|Proxy)\b|\bgetToken\(\s*\{[^}]*\breq\b",
    r"\bconstruct_?[eE]vent\w*|\b(?:wh|svix|receiver|[wW]ebhooks?)\.(?:verify|unwrap)\b|\btimingSafeEqual\b|\bcompare_digest\b|\bConstantTimeCompare\b|\bhmac\b",
    r"\b(?i:protected|admin|authed|authenticated|private|user|member|org\w*|owner|staff|secure|signed_?in|logged_?in)_?[pP]rocedure\b|@[\w.]+\([^\n]*\bauth\s*=\s*(?!None\b)\w",
    r"\bHTTP(?:Bearer|Basic|Digest|AuthorizationCredentials)\b|\bAPIKey(?:Header|Query|Cookie)\b|\b[oO][aA]uth2_?\w*[sS]cheme\b",
    r"\b(?:Depends|Security)\(\s*(?!\w*(?i:service|repo|store|manager|dao|crud|settings|use_?case|db\b))(?:\w+\.)*\w*(?i:user|auth|admin|token|permission|role|login|principal|identity|api_?key|owner|member)\w*",
    r"\bdependencies\s*=\s*(?:\[(?:\s*\w+\s*,)*\s*\w*(?i:auth|token|permission|principal|identity|api_?key)\w*(?:\s*,\s*\w+)*\s*\]|(?!(?i:\w*(?:limit|optional|public|unauth|author(?!i))|_*no_))(?:\w+\.)*\w*(?i:auth|permission|principal|signed_?in)\w*\b(?![\w.(]))",  # `dependencies=[ServiceToken]`, `dependencies=AUTH_DEPENDENCIES`
    # It refuses someone. A comparison with 401 is about another server's answer.
    r"(?<![=!<>]= )(?<![=!<>]=)\b401\b|\bHTTP_401_\w+|\b(?!reject|IsErr[A-Z]|(?i:check|verify|handle))\w*(?i:unauthori[sz]ed|unauthenticated|not_?authenticated)\w*")
_REFUSES = r"(?<![=!<>]= )(?<![=!<>]=)\b403\b|\bHTTP_403_\w+|\b(?!reject|IsErr[A-Z])\w*(?i:forbidden|access_?denied|permission_?denied)\w*"  # For any reason.
# What refuses where nobody has to be signed in: `!isAdmin(user)`, `if (!user) throw redirect("/")`, `if not request.user: raise PermissionDenied`. The statement behind
# such a question sends whoever asks to another address or answers with 403. A name in capitals is a setting.
_SENDS_OFF = (r"\s*\{?\s*(?:(?:throw|raise)\s+(?:new\s+)?(?:\w+\.)*\w*(?:[aA]uth|[pP]ermission|[dD]enied|[fF]orbidden)|(?:(?:return|throw|raise|await|new)\s+)*(?:\w+\.)*"
              r"(?:redirect\b|\w*[rR]edirect(?:Response)?\(|\w*Forbidden\(|\w+\((?=(?:[^()]|\([^()]*\))*?\b(?:HTTP_403_|403\b))))")
_DENIES = (r"(?:(?<!!)!\s*|\bnot\s+)(?:\(\s*)?(?:await\s+)?(?:\w+\??\.)*(?=\w*(?i:admin|staff|superuser|permission|role|owner|access|member)\w*\()" + _VERB.replace("VERBS", "[iI]s|[hH]as|[cC]an"),
           r"\b[aA]uthori[sz]e(?=_|[A-Z])(?!\w*(?i:ur[li]\b|redirect|access_?token|public))\w+\(",
           rf"\bif\s*\(\s*!\s*(?:\w+\??\.)*(?=\w*{_WHO})(?![A-Z_]+\b)\w+(?:\([^()]*\))?[^(){{}};]*\)(?={_SENDS_OFF})",
           rf"\bif\s+(?:not\s+(?:\w+\.)*(?=\w*{_WHO})(?![A-Z_]+\b)\w+[^\n:]*|(?:\w+\.)*(?=\w*{_WHO})\w+\s+is\s+None)(?=:{_SENDS_OFF})")
CHECK, TURNS_AWAY = re.compile("|".join((*_NAMES, *_TURNS_AWAY, _REFUSES))), re.compile("|".join((*_TURNS_AWAY, *_DENIES)))
# The same in the text of strings: a header, a session's entry or a secret setting that the request is compared with.
CHECK_TEXT = re.compile("|".join((
    r"@(?:\w+\.)*requires\((?!\s*[\w.]*(?i:feature|flag)|\s*[\"'](?i:json|html|text|form|files?)\b)[^()\n]*",  # Starlette's scopes: `@requires("edit")`
    r"\b(?:[gG]et|[hH]eaders?|getHeader|META)\s*(?:\(\s*(?:\w+\s*,\s*)?|\[\s*)[\"'`](?i:(?:http_)?authorization|[\w-]*(?:signature|secret|api[-_]key|auth[-_]token))[\"'`]\s*[\])](?!\s*=[^=])",
    r"\b(?:session|cookies?(?:\(\s*\))?\)?)(?:\??\.[gG]et\(|\[)\s*[\"'][\w.-]*(?i:user|id\b|admin|auth|logged|session|token|jwt|sid)\w*[\"'](?!\s*\]\s*=(?!=))",
    r"\b(?:c|ctx|context)\.(?:[gG]et|MustGet)\(\s*[\"'](?i:user\w*|jwtPayload|session\w*|auth\w*|account\w*|claims)[\"']",
    rf"{_ENVIRONMENT}[\"'\])]*\s*[!=]==?|[!=]==?\s*(?:f?[\"'`]Bearer \$?\{{\s*)?{_ENVIRONMENT}|\bCRON_SECRET\b|\bwrap\s*=\s*\"[^\"]*[aA]uth",
    r"\b(?:throw|raise|reject|abort|HTTPException|Error|Response|json|send|status|text)\b[^;\n\"'`]{0,60}[\"'`][^\"'`\n]{0,30}\b(?i:unauthori[sz]ed|unauthenticated|forbidden|not (?:authenticated|authori[sz]ed|(?:logged|signed) in)|(?:access|permission) denied)")))
# What says that everyone may call: it is no check, whatever its words.
PUBLIC = re.compile(r"\b(?:permission|authentication)_classes\s*[=(]\s*[\[(]*\s*(?:(?:\w+\.)*AllowAny\s*,?\s*)?[\])]+"
                    r"|@(?:\w+\.)*(?:Public|IsPublic|AllowAnonymous|SkipAuth\w*|NoAuth\w*|public_route|allow_anonymous|auth_exempt)\b(?:\(\s*\w*\s*\))?"
                    r"|\bclerkMiddleware\(\s*\)|\bauthkit(?:Middleware|Proxy)\(\s*(?:\)|\{(?![^;]{0,2000}?\benabled\s*:\s*true\b))"  # These only read who has signed in.
                    r"|\b(?:allowUnauthenticated|skipAuth)\s*:\s*true\b|\bAllowAnonymous\(\)|\breturn\s*\[\s*(?:\w+\.)*AllowAny\(\)\s*\]")
# What lets everyone through as well, though it asks: `getOptionalUser(req)`, `auth.optional` or `Option<Claims>` anywhere, and `auth({ optional: true })`, `jwt({ passthrough: true })`,
# `Authenticated({ public: true })` or `auth_required = False` in front of the function that answers. In that function `savePost({ public: true })` is about a post.
_SOMEONE = r"(?i:auth|user|session|login|logged|jwt|token|api_?key|identity|admin)"
MAYBE = re.compile(rf"\b\w*{_SOMEONE}(?i:enticat\w+|ori[sz]\w+|_?(?:id|info|context|claims|in_?request|from|or_)\w*)?\((?=[^()\n]*\boptional[\"']?\s*[=:]\s*[tT]rue\b)[^()\n]*|\b(?=\w*{_SOMEONE})\w*(?:[oO]ptional|[mM]aybe)\w*|\bauth\??\.\s*[oO]ptional\b|\bOption<\s*(?:\w+::)*(?=\w*(?:{_SOMEONE}|[cC]laims))\w+")
OPTIONAL = re.compile(rf"{MAYBE.pattern}|\b(?=\w*{_SOMEONE})\w++\((?=[^()\n]*\b(?:(?:optional|public|passthrough)[\"']?\s*[=:]\s*[tT]rue|required[\"']?\s*[=:]\s*[fF]alse)\b)[^()\n]*"
                      r"|\b(?:(?=\w*(?i:auth|credentials|log_?in|permission|sign_?in))\w++(?<=[rR]equired)|[rR]equires?_?(?i:auth|log_?in|sign_?in)\w*+)[\"']?\s*(?::?=|:)\s*[fF]alse\b")
# Settings that make a sign-in optional from inside the call that asks for it, each with what may stand in front of it there: `expressjwt({ credentialsRequired: false })`,
# `passport.authenticate(["jwt", "anonymous"])`. Behind the strategies, `{ failureMessage: "anonymous" }`, that word lets nobody on.
SETTINGS = tuple((re.compile(setting), re.compile(call), re.compile(front)) for setting, call, front in (
    (r"\b(?:credentials|auth)Required[\"']?\s*:\s*false\b", r"\b\w*(?i:jwt|auth)\w*\s*\Z", r"[\s\S]*"),
    (r"[\"'`]anonymous[\"'`]", r"\b(?:\w+\.)*authenticate\s*\Z", r"[^,(){}\[\]]*(?:\[[^(){}\[\]]*)?")))
OVERRULES = re.compile(r"\.{3}|\b(?:credentials|auth)Required\b")
HELD = re.compile(r"\b\w*(?i:jwt|auth|authenticate)\s*\(\s*(?:[\"'`][\w-]+[\"'`]\s*,\s*)?(?P<name>[A-Za-z_$][\w$]*)\s*[,)]")  # The same where a constant holds them: `auth(config)`
# What lets everyone read and asks only whoever changes something, `IsAuthenticatedOrReadOnly`.
READS = re.compile(r"\b(?:\w+\.)*\w+Or(?:Anon)?ReadOnly\b(?:\(\s*\))?")
# NestJS's guide writes these guards so that they let everyone pass where no decorator, `@Roles("admin")`, says who may.
TOLD = re.compile(r"\b(?!\w*(?:[aA]dmin|[oO]wner))\w*(Role|Permission|Scope(?!d)|Polic(?=y|ies)|Abilit(?=y|ies)|[PR]bac)\w*Guard\b")
_INSIDE = r"[^()\[\]{}]*+"
for _ in range(12):  # Brackets in brackets, as deep as an example of an answer goes.
    _INSIDE = rf"(?:[^()\[\]{{}}]|[(\[{{]{_INSIDE}[)\]}}])*+"
# Words in the code that answers which ask nobody: what is switched off, `auth_required = False`, what another function refused, `errors.Is(err, ErrPermissionDenied)`, what an import
# brings, what sends everyone else on, `next(req.user ? "route" : undefined)`, what only describes an answer, `@ApiForbiddenResponse()` and `responses={403: …}`, and what a method is called.
ASKS_NOBODY = re.compile(r"\b\w+[\"']?(?:\s*:?=|:)\s*(?:[fF]alse|None|null|undefined)\b"
                         rf"|\b(?:[iI]s\w*Err(?:or)?|errors\.[AI]s)\({_INSIDE}\)"
                         r"|^[ \t]*from\s+[\w.]+\s+import\b.*"
                         r"|\bnext\(\s*(?!!)[^()?!=]*\?\s*[\"']route[\"'][^()]*\)"
                         rf"|@Api\w*Response\({_INSIDE}\)|#\[\s*utoipa::path\({_INSIDE}\)\s*\]|\bresponses\s*=\s*[\w.]*[(\[{{]{_INSIDE}[)\]}}]"
                         r"|^[ \t]*(?:(?:public|private|protected|async|static|override)\s+)*(?!(?:if|for|while|switch|catch|return|await)\b)\w+(?=\s*\((?:[^(){};]|\([^()]*\))*\)\s*(?::[^;{}=]*)?\{)", re.MULTILINE)
INNER = re.compile(r"^(?P<margin>[ \t]+)(?:async[ \t]+)?def[ \t]+(?P<name>\w+)[^\n]*(?:\n(?:(?P=margin)[ \t]+\S[^\n]*|[ \t]*(?=\n)))*", re.MULTILINE)
# What the function or class that answers is called, where it is written: at the left margin, or below its decorators.
CALLED = re.compile(r"^(?:(?:export|default|async|unsafe|pub(?:\([^)\n]*\))?)\s+)*(?:(?:function\b\s*\*?|def|class|fn|func(?:\s*\([^()\n]*\))?)\s+(\w+)"
                    r"|(?:const|let|var)\s+(\w+)(?=\s*(?::[^=\n]+)?=\s*(?:\w[\w.]*\(\s*)?(?:async\b|function\b|\(|\w+\s*=>)))"
                    r"|\A\s*@[\s\S]*?^[ \t]*(?:async[ \t]+)?def[ \t]+(\w+)", re.MULTILINE)
# Words that show it compares a record with the one who asks, once what the caller sent is taken out.
OWNER = re.compile(r"\b(?:user|owner|account|org|organi[sz]ation|tenant|team|workspace|author|creator|customer|member|company)_?id\b|\b(?:created|owned)_?by\b"
                   r"|\bauth\.uid\b|\b\w*owner(?:ship)?\b|=\s*(?:self\.)?request\.user\b|\b(?:session|user|claims|auth|current_?user)\??\.\w*(?:id|sub|email)\b", re.IGNORECASE)
SIGNED_IN = re.compile(r"!\s*[\w$.?]+(?=\s*(?:\)|\|\||&&))|\bnot\s+[\w.]+(?=\s*(?::|or\b|and\b))")  # `if (!user.id)` only asks whether there is one.
PARAMETER = re.compile(r":(\w+)|\[\.{0,3}(\w+)\]|(?<!\$)\{\*?(\w+)[^}]*\}|<(?:\w+:)?(\w+)>|\$(\w+)|\((\\[dw]|\[)")
# What the caller sent, by the name it is read under.
SENT = re.compile(r"\b(?:params|query|body|input|parsedInput|searchParams|form|formData|json|args|values|GET|POST|headers|query_params|(?:req|request)\.data)\b(?:\(\w*\))?\)?[?!]?"
                  r"(?:\??\.[gG]et\(\s*|\[\s*|\??\.)[\"'`]?([\w-]+)"
                  r"|\b(?:[pP]aram|[qQ]uery|[hH]eader|queries|FormValue|PostForm\w*|PathValue|QueryParam|DefaultQuery|URLParam|getRouterParam|getHeader|get_argument|field)"
                  r"\(\s*(?:\w+\s*,\s*)?[\"'`]([\w-]+)[\"'`]|\bVars\(\w+\)\[\"(\w+)\"")
TAKEN_APART = re.compile(r"\{([^{}]*)\}\s*(?::[^=\n]+)?=\s*(?=[^;\n]*(?:\b(?:body|query|params|searchParams|readBody|getQuery|parsedInput|input|formData|(?:req|request)\.data)\b|\.json\(\)|\bvalid\())")
ONE_ID = re.compile(r"\.input\(\s*z\.(?:string|number|uuid|guid|cuid2?|nanoid|coerce)\b")  # The whole of what is sent names one record.
ID = re.compile(r"(?:^|[_-])(?i:id|uuid|guid|pk)s?$|[a-z\d](?:Id|ID|Uuid|UUID)s?$")
NOT_THEIRS = re.compile(r"request|correlation|trace|span|vercel|session|svix|webhook|event|msg|message", re.IGNORECASE)  # Ids of a call, not of a record.
NAMED_ID = re.compile(r"\b(?:id|\w+Id|\w+_id)\b")
TAKES = re.compile(r"=>|\)\s*(?::[^{=]+)?\{|\.(?:query|mutation)\(")  # Where what a function takes ends and what it does begins.
# Where the function begins that answers. What stands in front of it are decorators, what a class says about all its methods, and other arguments.
FUNCTION = re.compile(r"\b(?:function|func|fn)\b|^[ \t]*(?:async[ \t]+)?def\b|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)\s*(?::[^=;{}()]+)?(?:=>|\{)|\b[\w$]+\s*=>", re.MULTILINE)


def _optional(text: str) -> bool:
    """Whether this can say that a sign-in is optional, which costs less to tell than what does."""
    return any(word in text for word in ("ptional", "public", "equire", "aybe", "passthrough", "Option<"))


def _settled(code: Code, opening: int, inner: int, setting: re.Match[str]) -> bool:
    """Whether nothing beside such a setting may say something else: `STRICT ? "session" : "anonymous"`, `Object.assign({ authRequired: false }, own)`, `{ authRequired: false, ...own }`."""
    beside = "".join(code.flat(at + 1, setting.start()).rpartition(",")[2] for at in (opening, inner))
    behind = code.flat(setting.end(), min(code.end(inner), setting.end() + 2_000))
    return not re.search(r"[?(]", beside) and bool(re.match(r"\s*(?:,|\Z)", behind)) and not (code.bare[inner] == "{" and OVERRULES.search(behind))


def settings(text: str, suffix: str) -> Iterator[tuple[int, int, str, bool]]:
    """Where a call stands that asks for a sign-in, what in it says that there need not be one, and whether that is sure."""
    if any(word in text for word in ("credentialsRequired", "anonymous", "authRequired")):
        code = Code(text, suffix)
        for setting, call, front in SETTINGS:
            done = 0  # Each call is weighed once.
            for match in setting.finditer(code.text):
                around = [*itertools.islice(code.around(match.start()), 4)] if match.start() >= done else []
                for opening in around:
                    if named := call.search(code.bare, max(0, opening - 80), opening):
                        if front.fullmatch(code.bare, opening + 1, match.start()):
                            done = code.end(opening) + 1
                            yield named.start(), done, match[0], _settled(code, opening, around[0], match)
                        break


def blank(match: re.Match[str]) -> str:
    return re.sub(r"[^\n]", " ", match[0])


def _idle(match: re.Match[str]) -> str:
    """Blanks for a function of Python inside another one that nothing there names, so that it never runs."""
    above, text = match.string[:match.start()], match.string
    holds = re.findall(rf"^(?!{match['margin']})[ \t]*(?:async[ \t]+)?(def|class)\b", above, re.MULTILINE)
    marked = above.rstrip().rpartition("\n")[2].lstrip().startswith(("@", ")"))
    return match[0] if marked or holds[-1:] != ["def"] or len(re.findall(rf"\b{match['name']}\b", text)) > 1 else blank(match)


def _whose(text: str, given: set[str]) -> tuple[bool, bool]:
    """Whether this code takes an id from the caller, and whether it says whose the record has to be. `given` are names from the address."""
    apart = {name for match in TAKEN_APART.finditer(text) for name in re.findall(r"[\w$]+", match[1])}
    sent = apart.union(name for match in SENT.finditer(text) for name in match.groups() if name)
    rest = SIGNED_IN.sub("", SENT.sub("", text))
    for name in given | apart:
        rest = re.sub(rf"\b{re.escape(name)}\b", "", rest)
    return any(ID.search(name) and not NOT_THEIRS.search(name) for name in sent), bool(OWNER.search(rest))


class Followed(NamedTuple):
    """What became of a request without a sign-in that was followed through the code of a door. The places are those in its text and, one line behind that, in what stands in front of it."""
    open: tuple[tuple[int, int], ...] = ()  # What sounds like a check there and turns nobody away,
    doubtful: tuple[tuple[int, int], ...] = ()  # and where nobody can tell from the project's own code. What is in both lets on whom the function that answers may turn away.
    optional: str = ""  # What makes the sign-in optional, or may do so.
    asks: str = ""  # What turns a stranger away although no word in it says so.


@dataclass
class Door:
    """One place a request can reach, with the code that answers it."""
    method: str
    path: str
    file: str
    line: int
    text: str
    front: str = ""  # Code that runs before it.
    missing: str | None = None
    sent: tuple[str, ...] = ()  # Names of what the caller sends that its text does not show.
    above: str = ""  # The checks further up its file that stand in front of it.
    opening: int | None = None  # Where the arguments begin of the call or the decorator that gives it its address,
    hung: tuple[int, ...] = ()  # and those of the calls in its file that hang up its router and whose address is in front of its own.
    followed: Followed = Followed()
    check: str | None = field(init=False)
    optional: str | None = field(init=False)  # What lets everyone through, or, beside a check, may do so.
    takes_id: bool = field(init=False)
    owner: bool = field(init=False)

    def __post_init__(self) -> None:
        told, suffix = self.followed, PurePosixPath(self.file).suffix.lower()
        if suffix == ".py" and (reads := [*READS.finditer(f"{self.text}\n{self.front}")]):
            spans = tuple(match.span() for match in reads)
            told = told._replace(optional=told.optional or reads[0][0], **({"open": told.open + spans} if self.method in ("GET", "HEAD", "OPTIONS") else {"doubtful": told.doubtful + spans}))
        self.check, loose = self._asked(suffix, (*told.open, *told.doubtful))
        self.optional = None if self.check else told.optional or (None if told.asks else loose)
        if not self.check and told.asks:
            self.check = told.asks
        elif not self.check and told.doubtful:
            self.check, loose = self._asked(suffix, tuple(span for span in told.open if span not in told.doubtful))
            self.optional = self.optional if self.check or told.open else loose
        named = {name for match in PARAMETER.finditer(self.path) for name in match.groups() if name}
        takes, self.owner = _whose(self.text.replace(self.path, ""), named)
        # A middleware that signs someone in names them too: it only compares a record's owner if it is given the id of one.
        takes_first, compares = _whose(self.front, named)
        self.owner = self.owner or takes_first and compares
        self.takes_id = bool(named or takes or takes_first or ONE_ID.search(self.text) or any(ID.search(name) and not NOT_THEIRS.search(name) for name in self.sent)
                             or not self.path.startswith("/") and NAMED_ID.search(TAKES.split(self.text, maxsplit=1)[0]))
        self.path = _redaction.redact(self.path)

    def _asked(self, suffix: str, idle: tuple[tuple[int, int], ...]) -> tuple[str | None, str | None]:
        """The code that turns someone away who is not signed in, and what says that nobody has to be. What is `idle` asks nobody."""
        whole = f"{self.text}\n{self.front}"
        text, begins, ends = f"{self._asking(suffix)}\n{self.front}", len(self.text), len(self.text)
        loose = [*((*span, "") for span in idle), *((*match.span(), "") for match in PUBLIC.finditer(whole)),
                 *((*span, said) for *span, said, sure in settings(whole, suffix) if sure and not any(start <= span[0] < end for start, end in self.followed.doubtful))]
        if loose or _optional(whole):
            begins = found.start() if (found := FUNCTION.search(self.text)) else ends
            loose += ((*match.span(), "") for match in (*OPTIONAL.finditer(whole, 0, begins), *MAYBE.finditer(whole, begins, ends)))
            for start, end, _ in (*loose, *((*match.span(), "") for match in OPTIONAL.finditer(whole, ends))):
                text = blanked(text, start, end)
        if "UseGuards(" in text:
            text = TOLD.sub(lambda match: match[0] if re.search(rf"@(?:\w*|SetMetadata\(\s*[^()\s]*)(?i:{match[1]})\w*[\"']?\s*[(,]", text) else " " * len(match[0]), text)
        code = _line_mutants.code(text, suffix)
        # Where not everyone has to be signed in, the function that answers has to turn someone away itself: `request.user` may be nobody there.
        named = CHECK.search(code, 0, begins) or TURNS_AWAY.search(code, begins, ends) or CHECK.search(code, ends) if loose else CHECK.search(code)
        asks = [found for found in (named, CHECK_TEXT.search(text)) if found]
        start, end, said = min(loose, default=(0, 0, ""))
        return short_code(whole[slice(*min(found.span() for found in asks))]) if asks else None, short_code(said or whole[start:end]) or None

    def _asking(self, suffix: str) -> str:
        """The code that answers, with blanks for the words in it that sound like a check and ask nobody."""
        text = ASKS_NOBODY.sub(blank, INNER.sub(_idle, self.text) if suffix == ".py" else self.text)
        own = [match.span(match.lastindex) for match in CALLED.finditer(text)]
        called, at = "|".join(text[start:end] for start, end in own), own[0][0] if own and self.opening is not None else 0
        for start, end in own:
            text = text[:start] + " " * (end - start) + text[end:]
        text = re.sub(rf"\b(?:{called})\b(?!\s*\()", blank, text[:at]) + text[at:]  # `app.get("/me", getUser)`
        names = [rf"\b{re.escape(self.missing)}\b"] if self.missing and "." in self.missing else []  # `m.Get("/login", auth.SignIn)`
        names += [rf"\breq\.{name}\b" for name in self.sent if suffix != ".py"]  # `app.param("user", find)` puts there whom the address names.
        return re.sub("|".join(names), blank, text) if names else text

    @property
    def changes(self) -> bool:
        return bool(CHANGES.search(self.method)) or ".mutation(" in self.text

    @property
    def name(self) -> str:
        return f"{self.method} {self.path}"

    @property
    def fingerprint(self) -> str:
        return hashed(self.text, self.front, self.above)

    def as_dict(self) -> dict[str, Any]:
        return {"method": self.method, "path": self.path, "file": self.file, "line": self.line, "check": self.check, "takes_id": self.takes_id, "owner": self.owner,
                **({"optional": self.optional} if self.optional else {}), **({"not_found": self.missing} if self.missing else {})}
