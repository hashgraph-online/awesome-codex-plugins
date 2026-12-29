"""Say how each language writes its comments and strings, so that what stands between them can be read as code.

One pattern finds both from the start of a file on, as a compiler does. A string may hold code with strings of its own, go
over several lines or, behind a sign such as Rust's `r#`, take a backslash for what it is."""

from __future__ import annotations

import functools
import re

# Languages in which '…' is a string. Elsewhere it holds one letter, and in Rust 'a names a lifetime.
QUOTED = frozenset({".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte", ".astro", ".php", ".rb", ".dart", ".groovy"})
SUFFIXES = QUOTED | {".java", ".kt", ".kts", ".scala", ".go", ".rs", ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".swift"}
MARKUP = frozenset({".html", ".vue", ".svelte", ".astro"})
_TEMPLATES = (".html", ".htm", ".jinja", ".jinja2", ".j2", ".twig", ".njk", ".liquid", ".erb", ".ejs", ".eex", ".heex", ".hbs", ".handlebars", ".cshtml", ".razor", ".jsp", ".tmpl")
_RUBY, _SHELL, _ELIXIR = (".rb", ".rake", ".ru", ".gemspec", ".cr"), (".sh", ".bash", ".zsh"), (".ex", ".exs")

_SLASHES = r"/\*[\s\S]*?\*/|(?<!:)//[^\n]*"
_NESTED = functools.reduce(lambda inside, _: rf"/\*(?>[^*/]++|\*(?!/)|/(?!\*)|{inside})*+\*/", range(4), "(?!)") + f"|{_SLASHES}"  # A comment may hold another there.
_JSX = r"(?:^[ \t]*|(?<=[^=]>)|(?<=\}))\{\s*/\*(?:(?!\*/)[\s\S])*\*/\s*\}"  # Between two tags; behind a condition or an arrow, the braces are an empty block.
_THREE = r'"{3}(?>[^"\\]++|\\[\s\S]|"(?!""))*+"{3}'
_ONE = r'"(?>[^"\\\n]++|\\.)*+"'
_THREE_SMALL, _ONE_SMALL = _THREE.replace('"', "'"), _ONE.replace('"', "'")
_COMMENT = {**dict.fromkeys(_RUBY, r"#(?!\{)[^\n]*|^=begin[\s\S]*?^=end"), ".php": r"/\*[\s\S]*?\*/|(?://|#(?!\[))(?:(?!\?>)[^\n])*", ".sql": r"/\*[\s\S]*?\*/|--[^\n]*",
            ".py": rf"#[^\n]*|^[ \t]*[rRuU]?(?:{_THREE}|{_THREE_SMALL}|{_ONE}|{_ONE_SMALL})(?=[ \t]*(?:#|$))",  # A string that stands alone says what the code is for.
            **dict.fromkeys((".rs", ".swift", ".kt", ".kts", ".scala", ".dart"), _NESTED),
            **dict.fromkeys((".js", ".jsx", ".tsx"), rf"{_JSX}|{_SLASHES}"), **dict.fromkeys(MARKUP, rf"<!--[\s\S]*?-->|{_SLASHES}"),
            **dict.fromkeys(_TEMPLATES, r"<!--[\s\S]*?-->|<%(?:#|!?--)[\s\S]*?%>|\{\{!?--[\s\S]*?--\}\}|\{#[\s\S]*?#\}|@\*[\s\S]*?\*@|/\*[\s\S]*?\*/|(?:^|(?<=[;,){}]))[ \t]*//[^\n]*"),
            **dict.fromkeys((".graphql", ".graphqls", ".gql"), r'#[^\n]*|"""[\s\S]*?"""'), ".lua": r"--\[\[[\s\S]*?\]\]|--[^\n]*", **dict.fromkeys((".hs", ".elm"), r"\{-[\s\S]*?-\}|(?<!\S)--[^\n]*"),
            **dict.fromkeys(_SHELL, r"(?<![^\s;])#[^\n]*"),
            **dict.fromkeys((*_ELIXIR, ".toml", ".yml", ".yaml", ".txt", ".ps1", ".tf", ".r", ".jl", ".nim", ".nix", ".pl", ".pm", ".fish", ".env", ".conf", ".cmake", ".mk", ".dockerfile", ""),
                            r"(?<!\S)#[^\n]*")}  # No suffix: Makefile, Gemfile.
KEPT = {".go": re.compile(r"^[ \t]*//go:(?!generate\b)[a-z][^\n]*", re.MULTILINE)}  # What reads like a comment and tells the compiler what to build.

_INNER = rf"\\[\s\S]|{_ONE}|{_ONE_SMALL}|`(?>[^`\\]++|\\[\s\S])*+`"
_PATTERN = r"/(?![/*])(?>\\.|\[(?>\\.|[^\]\\\n])*+\]|[^/\\\[\n])++/"
_SIGIL = r"~(?:[a-z]|[A-Z][A-Z\d]*)"  # Of Elixir's ~r/…/ and ~s(…), whose brackets end at the first that closes


def _held(hole: str = "(?!)") -> str:
    """What stands behind the sign of such a sigil."""
    return "(?:" + "|".join([_THREE, _THREE_SMALL, *(rf"{opens}(?=[^{closes}]*{closes})(?>{hole}|[^{closes}\\]|\\[\s\S])*+{closes}" for opens, closes in (
        ('"', '"'), ("'", "'"), ("/", "/"), (r"\|", r"\|"), (r"\(", r"\)"), (r"\[", r"\]"), (r"\{", r"\}"), ("<", ">")))]) + ")"


_BEGUN = {"/": rf"(?:(?<=[=(,:\[!&|?{{;~>])|(?<=[=(,:\[!&|?{{;~>] )|(?<=\breturn )){_PATTERN}", "~": _SIGIL + _held()}  # What a sign begins where a value may stand


def _nested(opens: str, closes: str, sign: str = "", deep: int = 3) -> str:
    """Code in a string: between two brackets, with strings and brackets of its own, and with what `sign` begins.

    One of thousands of pieces is taken for plain text, so that one which nothing closes is not followed to the end of the file each time."""
    inside = _nested(opens, closes, sign, deep - 1) if deep else "(?!)"
    return rf"{opens}(?>[^{opens}{closes}\"'`\\{sign}]++|{_INNER}|{inside}{f'|{_BEGUN[sign]}|{sign}' if sign else ''}){{0,2000}}+{closes}"


_BRACES, _BRACES_ON, _ROUND = _nested(r"\{", r"\}"), _nested(r"\{", r"\}", "/"), _nested(r"\(", r"\)")
_HOLE = {**dict.fromkeys((".kt", ".kts", ".scala", ".dart"), rf"\${_BRACES}"), ".groovy": rf"\${_BRACES_ON}", **dict.fromkeys(_RUBY, rf"#{_BRACES_ON}"),
         **dict.fromkeys(_ELIXIR, "#" + _nested(r"\{", r"\}", "~")), ".php": rf"(?=\{{\$){_BRACES}", ".swift": rf"\\{_ROUND}", **dict.fromkeys(_SHELL, rf"\${_ROUND}")}
_LONG = frozenset({".php", ".rs", *_RUBY, *_ELIXIR, *_SHELL})  # Any string may go over several lines there.


def _between(mark: str, hole: str = "", long: bool = False) -> str:
    """A string between two of these marks."""
    return rf"{mark}(?>{f'{hole}|' if hole else ''}[^{mark}\\{'' if long else chr(92) + 'n'}]|\\[\s\S])*+{mark}"


_FILLED = rf"\{{\{{|{_BRACES}"  # `{{` stands for the sign itself.
_SIGNED = {".rs": r"(?P<sign>(?<!\w)[bc]?r(?P<fence>#*))\"[\s\S]*?\"(?P=fence)", ".swift": r"(?P<sign>(?<!#)(?P<fence>#+))\"[\s\S]*?\"(?P=fence)",
           ".cs": rf"(?P<sign>\$@|@\$?|\$)(?!\"{{3}})(?:(?<=\$@)\"(?>\"\"|{_FILLED}|[^\"])*+\"|(?<=@\$)\"(?>\"\"|{_FILLED}|[^\"])*+\"|(?<=@)\"(?>\"\"|[^\"])*+\"|(?<!@)(?<!@\$){_between(chr(34), _FILLED)})",
           ".py": rf"(?P<sign>(?<!\w)(?:[fFtT][rR]?|[rR][fFtT]))(?!\"{{3}}|'{{3}})(?:{_between(chr(34), _FILLED)}|{_between(chr(39), _FILLED)})",
           **dict.fromkeys((".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"), r"(?P<sign>R)\"(?P<fence>[^()\\\s]{0,16})\([\s\S]*?\)(?P=fence)\""),
           **dict.fromkeys(_SHELL, rf"(?P<sign>\$){_between(chr(39), long=True)}"), **dict.fromkeys(_ELIXIR, rf"(?P<sign>{_SIGIL}){_held(_HOLE['.ex'])}|(?<!\w)\?(?:\\.|[^\s\w])")}  # and ?"
_LETTER = r"'(?:\\.[^'\n]{0,10}|[^'\\\n])'"

# Behind a closing brace or on a line of its own, `/>` ends an element.
_OPENS = r"(?:(?<=[=(,:\[!&|?{;~])[ \t]*|(?<=[}\n])[ \t]*(?!/>(?:[\s<)};,]|$))|(?<==>)[ \t]*|(?<=\breturn )|(?<=\bif )|(?<=\bunless )|(?<=\bwhen )|(?<=\band )|(?<=\bor ))"
_PATTERN_ON = _PATTERN.replace(r"\\.", r"\\[\s\S]")  # In Ruby a backslash carries one on to the next line,
_PATTERN_SPACED = r"/(?>\\[\s\S]|\[(?>\\[\s\S]|[^\]\\])*+\]|[^/\\\[])++/[a-z]*x"  # and an `x` lets it stand on many.
_PAIRS = "|".join(_nested(opens, closes).replace(f"|{_INNER}", r"|[\"'`]|\\[\s\S]") for opens, closes in ((r"\{", r"\}"), (r"\[", r"\]"), (r"\(", r"\)"), ("<", ">")))
_PERCENT = rf"(?<![\w)\]])%[rqQwWiIx](?:{_PAIRS}|(?P<mark>[|!/^%@,+~\"'-])(?>\\[\s\S]|(?!(?P=mark))[\s\S])*+(?P=mark))|(?:{_OPENS}|(?<=[a-z_?!<] ))%(?:{_PAIRS})|{_OPENS}%(?P<same>[|!])(?>\\[\s\S]|(?!(?P=same))[\s\S])*+(?P=same)"  # Ruby's %r{…}, %w[…] and %(…)
_OF_RUBY = rf"|{_OPENS}(?:{_PATTERN_ON}|{_PATTERN_SPACED})|(?<=[a-z_?!] )(?=/[^\s=/]){_PATTERN}|{_PERCENT}|(?<=[\s(,\[=!{{|])\?(?:[#\"'`/](?![\w\"'`])|[()\[\]{{}}](?=[,)\]}}]|[ \t]*$))|\$[\"'`/](?!\w)"  # and ?# and $'
_TAGS = r"(?P<quote>[\"'`])?(?P<tag>(?(quote)[^\"'`\n]+|[A-Za-z_]\w*))"
_TAGGED = {**dict.fromkeys(_RUBY, rf"<<(?=[~\"'`A-Z-])[~-]?{_TAGS}"), ".php": rf"<<<[ \t]*{_TAGS}", **dict.fromkeys(_SHELL, rf"(?<!<)<<-?[ \t]*\\?{_TAGS}")}
_TAG_ENDS = r"[^\n]*\n[\s\S]*?^[ \t]*(?P=tag)"  # Such a text runs from the next line to the one with its tag.


def _strings(suffix: str) -> str:
    """The strings of a language that no sign announces."""
    hole, long = _HOLE.get(suffix, ""), suffix in _LONG
    double, single = _between('"', hole), _between("'", hole if suffix == ".dart" else "")
    if long:  # A quote inside a word is an apostrophe.
        free = "" if suffix == ".rs" or suffix in _SHELL else r"(?<!\w)"
        double, single = f"{double}|{free}{_between(chr(34), hole, True)}", f"{single}|{free}{_between(chr(39), long=True)}"
    if suffix in _SHELL:
        single = r"'[^']*'|\\[\s\S]"
    elif suffix in (".py", ".dart", ".groovy", ".toml"):
        single = f"{_THREE_SMALL}|{single}"
    elif suffix in SUFFIXES - QUOTED:
        single = _LETTER
    three = r'"{3}[\s\S]*?"{3,}' if suffix in (".kt", ".kts", ".scala", ".cs") else _THREE
    back = "`[^`]*`" if suffix == ".go" else "(?!)" if suffix == ".ps1" else _between("`", rf"\${_BRACES_ON}" if suffix in QUOTED - {".php", ".rb", ".dart", ".groovy"} else "", True)
    return f"{three}|{double}|{back}|{single}"


@functools.cache
def marks(suffix: str) -> re.Pattern[str]:
    """The comments and the strings of a language. A string's `sign` stands before its first mark, and `kept` is neither."""
    patterns = _OF_RUBY if suffix in _RUBY else f"|{_OPENS}{_PATTERN}" if suffix in QUOTED else ""
    ends = r"\b" if suffix == ".php" else r"[ \t\r]*$"
    tagged = f"{_TAGGED[suffix]}{_TAG_ENDS}{ends}" if suffix in _TAGGED else "(?P<tag>(?!))"
    return re.compile(rf"(?P<kept>{KEPT[suffix].pattern if suffix in KEPT else '(?!)'})|(?P<comment>{_COMMENT.get(suffix, _SLASHES)})|{_SIGNED.get(suffix, '(?P<sign>(?!))')}|{_strings(suffix)}{patterns}|{tagged}", re.MULTILINE)
