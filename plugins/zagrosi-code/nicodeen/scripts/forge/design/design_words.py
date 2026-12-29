"""What a page says, held against what its author was told: no invented proof, no filler, no stock phrases."""
from __future__ import annotations

import re
from typing import Any, Iterator, NamedTuple

PLACEHOLDER = re.compile(
    r"\blorem ipsum\b|\b(?:john|jane) (?:doe|smith)\b|\bacme\b|\byour (?:text|headline|company|logo|tagline) here\b|\bplaceholder\b"
    r"|(?-i:\bTODO\b|\bTBD\b|\bNaN\b)|\bundefined\b|\[object Object\]|\{\{.*?\}\}|\bcoming soon\b", re.I)

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen").split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
FRACTIONS = {"half": 0.5, "quarter": 0.25, "three quarters": 0.75, "½": 0.5, "¼": 0.25, "¾": 0.75}
VALUES = {**{word: float(value) for value, word in enumerate(ONES)}, **{word: at * 10.0 for at, word in enumerate(TENS, 2)}, **FRACTIONS}
SCALES = {"trillion": 1e12, "billion": 1e9, "million": 1e6, "thousand": 1e3, "hundred": 100.0, "dozen": 12.0}  # The largest first.
SUFFIXES = {"k": 1e3, "mn": 1e6, "mil": 1e6, "MM": 1e6, "M": 1e6, "bn": 1e9, "B": 1e9, "tn": 1e12, "trn": 1e12}
LOOSE = {"m": 1e6, "b": 1e9, "T": 1e12}  # Right behind the figure, where they can be metres, bits and tonnes as well.
_WORDS = "|".join(word.replace(" ", r"[\s-]") for word in sorted([*VALUES, *SCALES], key=len, reverse=True) if word.isascii())
TOKEN = re.compile(
    r"(?P<money>[£$€¥]\s?)?(?<![\w.])(?P<digits>(?:\d{1,3}(?:,\d{2,3})*,\d{3}(?!\d)|\d{1,3}(?:[ \u00a0\u2009\u202f]\d{3})+(?!\d)|\d+)(?:\.\d+)?|\.\d+)"
    r"(?:\s?(?P<part>[½¼¾])| (?P<half>1/2)\b)?(?:(?:\s?(?P<suffix>(?i:k|mn|mil|bn|trn|tn)|MM|M|B)|(?P<loose>[mbT]))\b)?(?:\s?(?P<sign>%|[xX×](?!\w)|\+))?"
    rf"|(?P<lone>[½¼¾])|\b(?P<word>(?i:{_WORDS}|point))\b")
# Figures in copy that count nothing: a clock, an ordinal, the year of a copyright, 24/7 or page 1/3.
ASIDE = re.compile(
    r"\b\d{1,2}(?::\d\d)+(?:\s?[ap]\.?m\b)?|\b\d{1,2}(?:\.\d\d)?\s?(?:[ap]\.?m\b|o['’]clock)|\b\d+(?:st|nd|rd|th)\b"
    rf"|\b(?:{'|'.join(TENS)})[\s-](?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth)\b"
    r"|(?:©|\(c\)|\bcopyright)\D{0,3}\d{4}(?:\s?[-–]\s?\d+)?|(?<![\d./])(?<!\d )\d{1,2}\s?/\s?\d{1,2}(?![\d/])", re.I)
MEASURE = re.compile(
    r"\s?(?:(?P<share>per\s?cent\b|out of\b|(?<=\.\d)/\d)|(?P<times>-?fold\b|times (?:faster|quicker|cheaper|more|fewer|less|better|higher|as|the)\b)"
    r"|(?P<money>[£$€]|(?:USD|GBP|EUR|pounds|dollars|euros)\b)|(?P<time>-?(?:hours?|hrs?|minutes?|mins?|days?|weeks?|months?|years?)\b))", re.I)

CROWD = (r"(?:customers?|clients?|users?|members?|subscribers?|people|teams?|companies|businesses|brands|organi[sz]ations|startups|developers|founders"
         r"|restaurants?|shops?|stores?|hospitals?|schools?|patients?|downloads?|installs?|countries|cities|projects|orders|reviews?|ratings?|stars?|awards?)\b")
# A crowd is counted by the figure before it, with at most two words between that lead nowhere else.
COUNTED = re.compile(r"(?:\s+of (?:the|our)\b)?(?:\s+(?!(?:a|an|and|are|as|at|by|for|from|in|is|it|of|on|or|per|than|to|we|with|you|your"
                     rf"|(?:second|minute|hour|day|week|month|year)s?)\b)[\w'’-]+){{0,2}}\s+{CROWD}", re.I)
LISTED = re.compile(rf"\b(?=\w+s\b|people\b){CROWD}\s*[:–—]?\s*$", re.I)
# Words that turn a figure into proof of something about the business behind the page: a score with any figure, a gain with a measured one.
SCORE = re.compile(r"★|\b(?:rated|ratings?|uptime|availability|satisfaction|accura\w+|NPS)\b", re.I)
GAIN = re.compile(r"\b(?:sav(?:e|es|ed|ing|ings)|cuts?|boosts?|reduc\w+|increas\w+|grow\w*|rais(?:e|es|ed)|faster|slower|cheaper|quicker|fewer|sooner"
                  r"|more (?:revenue|sales|time|leads)|less (?:time|waste|cost))\b", re.I)
START = re.compile(r"\b(?:since|founded|established|est)\b", re.I)
VAGUE = re.compile(r"\b(?:(tens|hundreds) of )?(hundreds|thousands|millions|billions) of (?!(?:years|miles|colou?rs|ways|times)\b)\w+", re.I)
READERS_OWN = re.compile(r"\byou(?:['’]ve| have)\b|\b(?:demo|example|sample)\b", re.I)
PRAISE = re.compile(
    r"\b(?:trusted|loved) by\b|\b(?:used|chosen|backed|funded|recommended) by (?:some of )?the (?:best|leading|top|biggest|largest|world['’]s)\b"
    r"|\bas (?:seen|featured) (?:in|on)\b|\baward[- ]winning\b|\b(?:world|industry|market)(?:['’]s)?[- ]lead(?:ing|er)\b|\brated (?:excellent|outstanding|best)\b"
    r"|\bvoted (?:the |[\w-]+['’]s )*(?:(?:#\s?|no\.? ?)1|number one|best|top|favou?rite)\b|\bthe leading\b|\bnumber one\b"
    r"|(?:^|(?<=\bthe )|(?<=\bour )|(?<=\brated )|(?<=\branked )|(?<=['’]s ))(?:#\s?|no\.? ?)1\b(?-i:(?! [A-Z]))", re.I)
NAMED = re.compile(r"(?i:\b(?:used|chosen|backed|funded|recommended) by|\bfeatured (?:in|on)) ((?!(?:You|Research|Science|Data)\b)(?:The )?[A-Z][\w&.'’-]*(?: [A-Z][\w&.'’-]*)*)(?! to\b)")
JOIN = re.compile(r"\bjoin(?:ed)?(?: over| more than| the| our)*\s*$", re.I)
ROUGH = re.compile(r"\b(?:over|more than|nearly|almost)\s*$", re.I)  # As good as a plus behind the figure.
SEAL = re.compile(r"\bSOC[ -]?2\b|\bISO(?:/IEC)?[ -]?(?!8601|4217|3166)\d{4,5}\b|\bHIPAA\b|\bPCI(?:[- ]DSS)?\b|\bGDPR[- ](?:compliant|certified|ready)\b|\bB[ -]Corp\b"
                  r"|\bcertified\b|\bFDA\b|\bFCA\b|\bregulated by\b|\bpatented\b|\bclinically (?:proven|tested)\b", re.I)
QUOTED = re.compile(r"“([^”]+)”|\"([^\"]+)\"|«([^»]+)»|‘((?:[^’]|’(?=\w))+)’")
# Somebody's words, also after a name, stars or “says”, but not what a visitor may ask or type.
SPOKEN = re.compile(r"(?:[★☆⭐\s]+|(?!(?:ask|try|say|type|search|write)\b)[^“”\"«‘]{2,60}(?:[:—–]|\b(?:says|said|writes),?)\s*)?[“\"«‘].{24,}[”\"»’](?!\w)", re.S | re.I)


class Figure(NamedTuple):
    written: str
    start: int
    end: int
    measure: str  # A share, times, money, time or nothing in particular.


def _plain(text: str) -> str:
    """The words alone, with one spelling for the first place."""
    text = re.sub(r"(?:#\s?|\bno\.? ?|\bnumber )(?:1|one)\b", " number one ", text.casefold().replace(",", "").replace("’", "'"))
    return re.sub(r"[^\w%£$€]+", " ", text).strip()


def _seal(text: str) -> str:
    """SOC 2, SOC-2 and SOC2 are one approval, and so are ISO/IEC 27001 and ISO 27001."""
    return re.sub(r"(?<=[a-z]) (?=\d)", "", _plain(text).replace("iso iec", "iso"))


def _figures(text: str, *, copy: bool = False) -> dict[Figure, set[str]]:
    """Every quantity once, with the values it can stand for. A brief is read generously, the copy of a page strictly."""
    text = text.translate({0x2010: "-", 0x2011: "-"})
    if copy:
        text = ASIDE.sub(lambda aside: "\0" * len(aside[0]), text)
    flat = lambda part: " ".join(re.split(r"[\s-]+", part.lower())).strip()
    tokens = [(found, flat(found["word"] or found["lone"] or "")) for found in TOKEN.finditer(text)]
    runs: list[list[tuple[re.Match[str], str]]] = []
    links: list[str | None] = []
    for at, (found, word) in enumerate(tokens):
        link = flat(text[tokens[at - 1][0].end():found.start()]) if at else None
        words = [part for _, part in runs[-1]] if runs else []
        after = SCALES.get(tokens[at + 1][1], 0) if at + 1 < len(tokens) else 0
        if not words or not _joins(words, word, link, after):
            runs.append([(found, word)])
            links.append(link)
            continue
        # Between one hundred and two hundred: the two belongs to the hundred behind it.
        size, cut = SCALES.get(word, 0), 0
        for place, part in enumerate(words):
            if size and SCALES.get(part, 0) > size:
                cut = 0
            elif size and (part == word or SCALES.get(part, 0) >= 1e3):
                cut = place + 1
        if 0 < cut < len(words):
            runs[-1:] = [runs[-1][:cut], runs[-1][cut:]]
            links.append("and")
        runs[-1].append((found, word))
    read: dict[Figure, set[str]] = {}
    before: tuple[Figure, float] | None = None
    for run, link in zip(runs, links):
        first, last, words = run[0][0], run[-1][0], [word for _, word in run]
        if all(word in FRACTIONS or word == "point" for word in words):
            continue
        value = _worth([_digits(first) if first["digits"] else VALUES.get(words[0], words[0]), *(VALUES.get(word, word) for word in words[1:])])
        by = SUFFIXES.get(first["suffix"] or "") or SUFFIXES.get((first["suffix"] or "").lower())
        loose = LOOSE.get(first["loose"] or "")
        values = {value * by} if by else {value * loose} if loose and first["money"] else {value, value * (loose or 1)}
        beside = MEASURE.match(text, last.end())
        sign = {"%": "share", "+": ""}.get(last["sign"] or first["sign"] or "+", "times")
        figure = Figure(flat(text[first.start():last.end()]), first.start(), last.end(), sign or (beside.lastgroup or "" if beside else "") or ("money" if first["money"] else ""))
        pair = before is not None and link == "" and not first["digits"] and 10 <= before[1] < 100 and 10 <= value < 100
        if pair:  # Nineteen ninety-eight.
            read.pop(before[0], None)
            values |= {before[1], before[1] * 100 + value}
            figure = Figure(flat(text[before[0].start:last.end()]), before[0].start, last.end(), "")
        before = None if first["digits"] else (figure, value)
        # Small numbers in words are mostly no figures at all: one of our teams, two at a time.
        if not copy or first["digits"] or max(values) >= 20 or figure.measure in ("share", "times"):
            read[figure] = {f"{number:.15g}" for number in values}
    return read


def _digits(token: re.Match[str]) -> float:
    return float(re.sub(r"[^\d.]", "", token["digits"])) + FRACTIONS.get(token["part"] or "", 0.5 if token["half"] else 0)


def _joins(words: list[str], word: str, link: str | None, after: float) -> bool:
    """Whether a word goes on with the number before it, given what stands between them and the scale behind it."""
    last = words[-1]
    if word in SCALES:
        return link in ("", "a", "an", "of a") if last in FRACTIONS else link == "" and SCALES.get(last, 0) < SCALES[word]
    if word == "point" or not word:
        return word == "point" and link == "" and last in ONES + TENS
    if "point" in words:
        return link == "" and word in ONES[:10]
    if word in FRACTIONS:
        return link in ("and a", "and") and last not in FRACTIONS
    if last in SCALES:  # “And” belongs to one quantity after a scale; a comma does only before a smaller one: one thousand, two hundred.
        return VALUES[word] < 100 and (link in ("", "and") or link in (",", ", and") and 0 < after < SCALES[last])
    return link == "" and last in TENS and word in ONES[1:10]


def _worth(parts: list[float | str]) -> float:
    """One hundred and twenty thousand three hundred and six is 120,306. The first part may be written in digits, as in 1.5 million."""
    for scale, by in SCALES.items():
        if scale in parts:
            at = parts.index(scale)
            return (_worth(parts[:at]) or 1) * by + _worth(parts[at + 1:])
    if "point" in parts:
        at = parts.index("point")
        return _worth(parts[:at]) + float("0." + "".join(f"{part:.0f}" for part in parts[at + 1:]))
    return sum(parts)


def _proves(text: str, figure: Figure, values: set[str], size: float) -> bool:
    """Whether a figure says something about the business behind the page."""
    # No sentence is longer, and a page may hold thousands of figures in one block.
    before, after = (re.split(r"(?<=[.!?;•|])\s", part) for part in (text[max(0, figure.start - 400):figure.start], text[figure.end:figure.end + 400]))
    before, after = before[-1], after[0]
    sentence, value = f"{before}{figure.written}{after}", min(map(float, values))
    if READERS_OWN.search(sentence) or JOIN.search(before) or any(seal.start() <= figure.start < seal.end() for seal in SEAL.finditer(text, max(0, figure.start - 20), figure.end + 20)):
        return False
    if figure.measure in ("share", "times") and value != 100 or SCORE.search(sentence) or PRAISE.search(sentence) or SEAL.search(sentence):
        return True
    if COUNTED.match(text, figure.end) or LISTED.search(before) or figure.written.endswith("+") and value >= 100 or value >= 1000 and ROUGH.search(before):
        return True
    if START.search(f"{sentence} {text[max(0, figure.start - 5):figure.start]}") and any(1000 <= float(number) <= 2100 for number in values):
        return True
    big = value >= 1e6 and not figure.written.isdigit()
    if big or GAIN.search(sentence) and (figure.measure or value >= 1000) and not re.search(r"\b(?:every|within|after|for)\s*$", before):
        return True
    bare = re.fullmatch(r"[1-9]\d+", text.strip()) and not re.fullmatch(r"[45]0\d|(?:19|20)\d\d", text.strip())
    return size >= 28 and len(text) <= 14 and bool(figure.measure == "money" or value >= 1000 and not 1900 <= value < 2100 or bare)


def claims(blocks: list[dict[str, Any]], sources: str) -> Iterator[tuple[dict[str, Any], str]]:
    """Each block that states proof the sources do not hold, and why it was picked out."""
    told, known = set().union(*_figures(sources).values(), {"0"}), f" {_plain(sources)} "  # Zero is a counter that has not begun.
    sealed = f" {_seal(sources)} "
    holds = lambda phrase: f" {_plain(phrase)} " in known
    most = max((float(number) for number in told if not 1900 <= float(number) <= 2100), default=0)
    for block in blocks:
        text, kind = block["text"], block["kind"]
        if block["sample"] or kind == "data":
            continue
        figures = {figure: values for figure, values in _figures(text, copy=True).items() if not values & told}
        crowds = [found for found in VAGUE.finditer(text) if not holds(f"{found[2]} of")
                  and most < 2 * {"tens": 10, "hundreds": 100}.get((found[1] or "").lower(), 1) * SCALES[found[2].lower()[:-1]]]
        joined = [figure for figure, values in figures.items() if JOIN.search(text[:figure.start]) and max(map(float, values)) >= 20]
        joined += [found for found in crowds if JOIN.search(text[:found.start()])]
        shown = f"“{text[:90]}{'…' if len(text) > 90 else ''}”"
        marked = [part for found in QUOTED.finditer(text) for part in found.groups() if part] if kind == "quote" or SPOKEN.match(text) else []
        # A phrase the sources hold says nothing about the number beside it, so each of these is asked in its turn.
        if any(_plain(piece) and not holds(piece) for part in marked or [text] * (kind == "quote") for piece in re.split(r"\[?(?:…|\.{3})\]?", part)):
            yield block, f"{shown} quotes someone the sources do not"
        elif joined or any(not holds(found[0]) for found in PRAISE.finditer(text)) or any(not holds(found[1]) for found in NAMED.finditer(text)):
            yield block, f"{shown} claims a standing the sources do not give"
        elif any(f" {_seal(found[0])} " not in sealed for found in SEAL.finditer(text)):
            yield block, f"{shown} names an approval the sources do not"
        elif kind != "control" and (stated := {figure.written for figure, values in figures.items() if _proves(text, figure, values, block["size"])}
                                    | {found[0].casefold() for found in crowds}):
            yield block, f"{shown} states {', '.join(sorted(stated))}, which the sources do not"
