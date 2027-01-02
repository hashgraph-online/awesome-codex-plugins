"""Read what the user answered: an option, by its letter or its own text, the recommendation, or words of their own.

An answer goes into the brief as it stands, and its question then counts as settled. So what settles nothing is refused, and so
is what tells a reader nothing who does not see the options.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import re
from typing import Any
import unicodedata

from .question_commands import LETTERS

NOTES = ("recommended", "assumed for now")  # What stands behind the first option where the user reads it.
ENDS = " .!,;:\"'`*_()[]“”„‘’»«"
WORD = re.compile(r"\w+(?:'\w+)*")
GLAD = "✅✔✓☑👍👌🙂😀😃😄😊😉🙏💯🎉🚀❤"  # What agrees with the letter it stands beside. Any other sign may doubt it.
_YES = (r"yes|yep|yeah|yup|ok|okay|sure|fine|right|correct|agreed|good|great|perfect|exactly|definitely|absolutely|of course|please"
        r"|thanks|thank you|(?:that |it )?(?:sounds|looks|works|is)(?: good| fine| ok| okay| right| great| perfect| best| better)?"
        r"|(?:that|it)'s (?:good|fine|ok|okay|right|great)|go (?:ahead|on|for it|with it)|continue|proceed|do(?: it| that| so)?"
        r"|keep (?:it|that)|i agree|i (?:think|guess)(?: so)?|then|for now|(?:for|to) me|instead")
_BEFORE = (r"no(?=\s*[^\w\s'])|i|i'd|i'll|we|we'll|let's|would|will|choose|pick|take|want|prefer|like|say|go|use|to|with|for|on|my|the"
           r"|your|option|answer|choice|letter|number|it|it's|that|that's|just|and|so")


def _says(words: str, around: str = _YES) -> re.Pattern[str]:
    """What says no more than one of these things, however politely. It is held against the bare words of an answer."""
    return re.compile(rf"(?:(?:{around}) )*(?:{words})(?: (?:{around}|{words}))*")


LETTER = re.compile(rf"(?:(?:{_YES}|{_BEFORE})[^\w']+)*[^\w]*([a-z]|\d)[^\w\s]*(?:\s+(.*))?", re.S)
FILLER = re.compile(rf"(?:(?:{_YES}|one|option|answer)(?: |$))*")
YES = _says(_YES)
RECOMMENDED = _says(r"(?:as|what|whatever) (?:you )?(?:recommend|suggest)(?:ed)?|(?:recommend|suggest)ed(?: one| option| answer)?"
                    r"|recommendation|suggestion", rf"{_YES}|{_BEFORE}")
# These leave a question open: silence is no yes, and nor is a shrug.
UNSURE = _says(r"i (?:don't|do not|dont) (?:know|care|mind)|(?:i have )?no (?:idea|clue)|(?:i'm |i am )?(?:not sure|unsure)|idk|dunno"
               r"|(?:it's |it is )?(?:up to you|your (?:call|choice|pick))|you (?:decide|choose|pick)|(?:i )?trust you(?:r judge?ment)?"
               r"|(?:do )?(?:what|whatever)(?: you (?:think|like|want))?(?: is|'s)?(?: best| right)?|as you (?:like|want|wish)|surprise me"
               r"|(?:it )?(?:doesn't|does not) matter|(?:ask me |ask |maybe |decide )?(?:later|tomorrow)|not (?:now|yet)|maybe|perhaps"
               r"|(?:let me|i'll|i will|i (?:have|need|want) to|need to) (?:check|think|look|decide)(?: (?:about|into|at) (?:it|this|that))?"
               r"|(?:i )?need more (?:info|information|details|time)|tbd|tbc|to be (?:decided|confirmed)|unclear|good question|h+m+"
               r"|skip(?: it| this)?|pass", rf"{_YES}|yet|still|really|sorry|honestly")
# And these point at options that the brief does not show.
PICKS = _says(r"(?:first|second|third|fourth|last|former|latter|other|1st|2nd|3rd|4th|both|all|none|neither|either|any)"
              r"(?: one| option| answer| of (?:them|it|these|those))?|no|nope|not|do(?:n't|nt| not)|something else|default|as before"
              r"|same(?: as before)?|n a|na", rf"{_YES}|{_BEFORE}")
LEANS = re.compile(r"\b(?:you|your|you've|as|what|than|not) (?:(?:do|did)(?:n't| not) )?(?:recommend|suggest)(?!\w* by\b)"
                   r"|\b(?:recommend|suggest)ed (?:one|option|answer|choice)\b|^(?:yes|ok|okay|sure|agreed) (?:but|only|except|unless|if)\b")
# So does a letter by itself, wherever it stands. “A” is a word of its own only in front of what it can belong to.
LONE = re.compile(r"(?<![\w/#+&'.°-])(?:[b-i](?![\w/#+&'-]|\.\w)|a(?=\W*\Z|[,;:)!…]|\.(?!\w)|\s+(?:[–—-]\s|(?:and|or|but|not|no|then|if"
                  r"|unless|until|when|because|since|as|with|without|for|after|before|in|on|at|from|to|only|except|is|was|would)(?![\w/-]))))")
ASKS = re.compile(r"\?\s*\Z")  # But a text to be shown, which stands in quotes, may end so.


def _bare(text: str) -> str:
    return " ".join(text.split()).casefold().strip(ENDS)


def _own_text(said: str, letter: str, option: Mapping[str, str]) -> bool:
    """Whether this is an option as it stands, or as the page shows it: behind its letter, and with its notes after it."""
    said, forms = _bare(said), set[str]()
    for end in ("", option["changes"], *NOTES):
        said = _bare(said.removesuffix(_bare(end)))
        forms |= {said, re.sub(rf"^{letter}\W+", "", said)}
    return _bare(option["answer"]) in forms


def chosen(question: Mapping[str, Any], words: Sequence[str]) -> str:
    """The option that the user means, or their own words."""
    said, options = " ".join(" ".join(words).split()), dict(zip(LETTERS, question["options"], strict=False))
    plain = unicodedata.normalize("NFKC", said).replace("’", "'").casefold()
    bare = " ".join(WORD.findall(plain))
    if not bare:
        raise ValueError("Answer with a letter, or in your own words.")
    if same := next((option for letter, option in options.items() if _own_text(said, letter, option)), None):
        return str(same["answer"])
    if not options:
        if UNSURE.fullmatch(bare) or RECOMMENDED.fullmatch(bare) or ASKS.search(plain):
            raise ValueError(f"“{said}” does not say what to build: answer {question['name']} in your own words. "
                             "A text that ends in a question mark goes in quotes.")
        return said
    letter, more = found.groups() if (found := LETTER.fullmatch(plain)) else (None, "")
    more = " ".join(WORD.findall(more or ""))
    if RECOMMENDED.fullmatch(bare) or YES.fullmatch(bare) and (len(options) == 1 or question["state"] == "assumed"):
        letter, more = "a", ""
    doubted = "?" in plain or any(unicodedata.category(sign) == "So" and sign not in GLAD for sign in plain)
    if letter in options and not doubted and (
            FILLER.fullmatch(more) or letter == "a" and (more in NOTES or RECOMMENDED.fullmatch(more))
            or " ".join(WORD.findall(options[letter]["answer"].casefold())).startswith(more)):
        return str(options[letter]["answer"])
    several = {*bare.split()} - {"and", "or"} <= {*options} or {*bare} <= {*options} and [*bare] == sorted({*bare})
    alone = len(bare) == 1 or found and (not more or letter not in options and FILLER.fullmatch(more))
    lone = next((one for one in LONE.findall(plain) if one in options), None)
    if (several or alone or lone or LEANS.search(bare) or ASKS.search(plain)
            or any(open_still.fullmatch(bare) for open_still in (YES, UNSURE, PICKS, RECOMMENDED))):
        raise ValueError(f"{question['name']} has the answers {', '.join(options)}, and a is the recommendation. Give one letter alone or, "
                         "since nobody who reads the brief sees the options, all of it in your own words, such as "
                         f"“{options[lone or 'a']['answer'].rstrip('.')}, …”.")
    return said
