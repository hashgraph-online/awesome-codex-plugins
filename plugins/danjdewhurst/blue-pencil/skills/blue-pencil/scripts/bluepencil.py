#!/usr/bin/env python3
"""Count the countable parts of a prose edit. Standard library only.

Three commands:

  scan FILE        Find near-conclusive artefacts and pattern hits, with
                   pattern IDs from references/patterns.md, and print the
                   style metrics that a model judges badly by eye.
  profile FILE     Print the voice profile of one text: sentence lengths,
                   contractions, pronouns, hedges, punctuation.
  compare OLD NEW  Compare a source with its rewrite: voice drift, facts
                   (numbers, dates, names, quotes, inline and fenced code,
                   links) that the rewrite dropped or added, and clauses whose
                   meaning may have changed, such as "must" to "should".

FILE can be "-" for standard input. Add --json for machine-readable output.
For scan, --guide MODE GENRE appends the relevant skill rules ("none"
skips the genre card). JSON scans return those rules in a guide field.
In JSON, "em_dashes" and "em_dashes_per_1000" count every dash: an em dash, or
a double hyphen used as one ("word--word").
compare --context FILE names other source material, such as the brief or
the notes for a draft, so that facts from it do not count as new.

Exit codes: 0 when the command ran, 1 when --fail-on found something, and 2
for bad usage or a file that cannot be read. When the reader closes the
output early, as in "scan FILE | head", the script stops writing quietly and
keeps the same exit code.

The script reports. It does not decide. A pattern hit is a place to look,
not a reason to edit: references/patterns.md says what to do about each one
and when a pattern is fine. Only artefacts (A-codes) are reliable alone.
"""

from __future__ import annotations

import argparse
import bisect
import collections
import decimal
import difflib
import errno
import functools
import itertools
import json
import math
import os
import re
import statistics
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

# Texts shorter than this get no rhythm notes: they have too few sentences for
# whole-text signals to mean anything, and lists of three (R1) do not count
# towards a cluster. Phrase patterns (the A, P, E, W, S and F families, and R7)
# still count; the V patterns need a longer text or compare. A reads-as-AI
# verdict is given only when the user asks for one, from phrase patterns, with
# a note that the length limits confidence.
SHORT_TEXT_WORDS = 200

# A paragraph with this many distinct non-artefact pattern IDs is a cluster.
CLUSTER_MIN_IDS = 3

# Whole-text notes. Each threshold sits at or beyond what 574 chunks of
# public-domain human prose (Strunk, Thoreau, Twain, Swift; about 306,000
# words) reach 95 to 99 times in 100, so a note on ordinary human prose is rare.
SENTENCE_CV_NOTE = 0.3  # human 1st percentile: 0.38
TRICOLON_NOTE_PER_1000 = 16  # human 95th percentile: 16
# Dashes count "—" and a double hyphen used as one ("word--word"), which is
# how the corpus writes most of its dashes.
DASH_NOTE_PER_1000 = 19  # human 95th percentile: 18.7

# ---------------------------------------------------------------------------
# Rules. Each ID matches a heading in references/patterns.md, and
# tests/test_repo.py checks that they stay in step.
# Phrase rules are multi-word on purpose: single words are too often fine.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    pattern: str
    flags: int = re.IGNORECASE


def _words(*phrases: str) -> str:
    """Alternation of phrases with word boundaries and flexible spaces."""
    parts = []
    for p in phrases:
        esc = re.escape(p).replace(r"\ ", r"\s+")
        esc = esc.replace("'", "['’]")
        parts.append(esc)
    return r"(?<![\w-])" + _starts(phrases) + "(?:" + "|".join(parts) + r")(?![\w-])"


def _starts(phrases) -> str:
    """A cheap first check: the next character can start one of the phrases."""
    return "(?=[%s])" % re.escape("".join(sorted({p[0] for p in phrases}))).replace("'", "'’")


# Where a sentence starts: at the start of a line or a list item, or after a
# full stop, question mark or exclamation mark, one or two spaces, and maybe a
# closing quote or bracket. Python needs a fixed width in each look-behind, so
# each form is its own look-behind. The first check is cheap: all but "^" need
# a space before the match.
_SENT_START = (
    r"(?:^|(?<=\s)(?:"
    + "|".join(
        [r"(?<=[.!?]%s%s)" % (close, space) for close in ("", "[\"'”’)]") for space in (r"\s", r"\s\s")]
        + [
            r"(?<=^%s%s[ \t])" % (indent, mark)
            for indent in ("", "  ", "    ", r"\t")
            for mark in (r"[-*+]", r"\d[.)]", r"\d\d[.)]")
        ]
    )
    + "))"
)

# Words that start a template placeholder such as [Your Name]. A placeholder
# can also be in capitals, [YOUR NAME], or in lower case when it starts with
# "your" or "insert" and has more words, [your name]. A lower-case single
# word, such as [link], is too often a link label to count.
_PLACEHOLDER_WORDS = (
    "Your", "Insert", "Company", "Recipient", "Client", "Customer", "First", "Last", "Date", "Name",
    "Title", "Position", "Link", "URL", "Product", "Phone", "Email", "Address",
)
_PLACEHOLDER = (
    r"\[(?:(?:%s)(?:\s+[A-Za-z']+){0,4}|(?:%s)(?:\s+[A-Z']+){0,4}|(?:your|insert)(?:\s+[a-z']+){1,4})\]"
    % ("|".join(_PLACEHOLDER_WORDS), "|".join(w.upper() for w in _PLACEHOLDER_WORDS))
)

# What a chat assistant offers to do next. "Would you like me to" plus one of
# these is A4; plus anything else ("bring the projector") is a person.
# Verbs that people also use ("include the slides", "add a slot for Priya")
# count only with an object that is more text.
_CHAT_VERBS = (
    r"(?:make\s+any|revise|rewrite|adjust|expand|shorten|tweak|refine|elaborate|polish|summari[sz]e|translate"
    r"|reformat|go\s+deeper|break\s+(?:this|it)\s+down|help\s+with\s+anything"
    r"|continue(?=\s*[?.!]|\s+with\s+the\s+next|\s+where)"
    r"|(?:add|include)\s+(?:more|some|additional|a\s+few)\s+(?:examples|details?|information|sections?|context)"
    r"|add\s+(?:a|an)\s+(?:section|paragraph|conclusion|introduction|summary|example)"
    r"|explain\s+(?:further|(?:this|that|it|any\s+of\s+these)\s+(?:further|in\s+more\s+detail))"
    r"|(?:write|create|draft|generate|provide)\s+(?:a|an|another)\s+(?:[\w-]+\s+)?(?:version|draft|summary|outline|example|template))"
)

ARTEFACT_RULES = [
    Rule(
        "A1",
        "leaked tool or citation markup",
        r"oaicite|oai_citation|contentReference|turn\d+(?:search|view|news)\d+"
        r"|citeturn\d|attributableIndex|grok_card|grok_render_citation"
        r"|\[cite:\s*\d+\]|\[span_\d+\]\(start_span\)|\[web:\d+\]"
        r"|ppl-ai-file-upload|【\d+†[^】]*】"
        r"|:::writing\{",
        0,
    ),
    Rule(
        "A3",
        "tracking parameter from a chat tool",
        r"[?&](?:utm_source=(?:chatgpt\.com|openai|copilot\.com|perplexity|claude\.ai|gemini)"
        r"|referrer=(?:grok\.com|chatgpt\.com))",
    ),
    Rule(
        "A4",
        "chatbot scaffolding",
        _words(
            "I hope this helps",
            "hope this helps!",
            "Let me know if you need any further",
            "Let me know if you need any changes",
            "Let me know if you need any adjustments",
            "if you'd like me to make any changes",
            "if you would like me to make any changes",
            "if you need any further modifications",
            "if you'd like any further modifications",
            "Here is the revised",
            "Here's the revised",
            "Here is a revised",
            "Here's a revised",
            "Here is an improved",
            "Here's an improved",
            "Here is the rewritten",
            "Here's the rewritten",
            "Certainly! Here",
            "Sure! Here",
            "Absolutely! Here",
            "Great question!",
            "Claude responded:",
            "ChatGPT said:",
        )
        # Offers that a person also makes in a real email ("Would you like me
        # to bring the projector?") count only when they offer more of the
        # chat: a change, more text, another version, more help.
        + r"|(?<![\w-])(?:Let\s+me\s+know|Feel\s+free\s+to\s+let\s+me\s+know)\s+if\s+you(?:['’]d|\s+would)\s+like\s+"
        r"(?:me\s+to\s+" + _CHAT_VERBS + r"|any\s+(?:other\s+|more\s+|further\s+)?(?:changes|adjustments|edits|tweaks|revisions|modifications|further)"
        r"|more\s+(?:detail|details|information|examples|options)"
        r"|(?:a|another)\s+(?:different|revised|shorter|longer|more\s+\w+)\s+(?:version|tone|draft))\b"
        r"|(?<![\w-])Let\s+me\s+know\s+if\s+you\s+need\s+any\s+(?:more|other|additional)\s+changes\b"
        r"|(?<![\w-])Would\s+you\s+like\s+me\s+to\s+" + _CHAT_VERBS + r"\b"
        r"|(?<![\w-])I['’]d\s+be\s+(?:happy|glad)\s+to\s+help"
        r"(?:!|\s+with\s+anything\s+else\b|\s+with\s+(?:that|this)[.!]\s+Here)",
    ),
    Rule(
        "A5",
        "unfilled template placeholder",
        _PLACEHOLDER
        # Not link text: [Email](mailto:...) or [Email][1]. A link to
        # nowhere, [Insert link](#), is still a placeholder. scan() skips a
        # link definition, [Email]: https://..., and a reference link whose
        # label the text defines, such as [Product guide][Guide].
        + r"(?!\((?!#?\))|\[(?:[^\]\nA-Z][^\]\n]*)?\])"
        r"|\b\d{4}-[xX]{2}-[xX]{2}\b|\b[xX]{2}/[xX]{2}/\d{2,4}\b",
        0,
    ),
    Rule(
        "A6",
        "model disclaimer",
        _words(
            "As an AI language model",
            "As a large language model",
            "As an AI developed by",
            "As of my last knowledge update",
            "As of my last update",
            "as of my knowledge cutoff",
            "I don't have access to real-time",
            "I do not have access to real-time",
            "I cannot browse the internet",
        ),
    ),
    Rule(
        "A7",
        "reasoning or tool syntax as text",
        r"</?(?:thinking|antml:[a-z_]+|function_calls|tool_use|reasoning)(?:\s[^<>\n]{0,200})?>"
        r"|<invoke\s+name=[^<>\n]{1,200}>",
        0,
    ),
]

# Hidden characters are not a Rule, because their report names each one.
ZERO_WIDTH = {
    "​": "ZERO WIDTH SPACE",
    "‌": "ZERO WIDTH NON-JOINER",
    "‍": "ZERO WIDTH JOINER",
    "⁠": "WORD JOINER",
    "﻿": "ZERO WIDTH NO-BREAK SPACE",
    "­": "SOFT HYPHEN",
}
# Bidirectional controls. The marks (LRM, RLM, ALM) are normal in right-to-left
# text, so they count only on a line with no right-to-left letters. The
# embeddings, overrides and isolates can make code or text read differently
# from how it displays, so they always count.
BIDI_MARKS = "\u200e\u200f\u061c"
BIDI_CONTROLS = "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
# Tag characters (U+E0000 to U+E007F) are invisible and can carry hidden ASCII
# text. The only correct use is in a subdivision flag such as England's: a
# waving black flag, four to six tag letters or digits, then one CANCEL TAG.
# Any other run is flagged, even one that follows a flag.
TAG_FIRST, TAG_LAST, TAG_CANCEL = 0xE0000, 0xE007F, "\U000E007F"
FLAG_BASE = "\U0001F3F4"
# A run of tag characters, or any one other character that can count.
_HIDDEN_RE = re.compile(
    "[%c-%c]+|[%s\ue000-\uf8ff]" % (TAG_FIRST, TAG_LAST, "".join(ZERO_WIDTH) + BIDI_MARKS + BIDI_CONTROLS)
)

PATTERN_RULES = [
    # Content
    Rule(
        "P1",
        "significance inflation",
        _words(
            "serves as a testament",
            "stands as a testament",
            "is a testament to",
            "a testament to",
            "plays a pivotal role",
            "plays a crucial role",
            "plays a vital role",
            "plays a key role",
            "plays a significant role",
            "underscores the importance",
            "highlights the importance",
            "reflects broader",
            "marks a significant",
            "marks a pivotal",
            "a pivotal moment",
            "a key turning point",
            "left an indelible mark",
            "leaves a lasting",
            "deeply rooted",
            "paving the way",
            "paves the way",
            "setting the stage for",
            "in the ever-evolving",
            "ever-changing landscape",
            "evolving landscape",
            "shaping the future",
        ),
    ),
    Rule(
        "P3",
        "promotional tone",
        _words(
            "nestled in",
            "in the heart of",
            "boasts a",
            "boasts an",
            "treasure trove",
            "a myriad of",
            "a plethora of",
            "breathtaking",
            "must-visit",
            "game-changer",
            "game changer",
            "groundbreaking",
            "cutting-edge",
            "state-of-the-art",
            "world-class",
            "unlock the power",
            "unlock the potential",
            "unlock seamless",
            "empowers you to",
            "empowering you to",
            "harness the power",
            "supercharge",
            "take it to the next level",
            "elevate your",
            "revolutionize the way",
            "revolutionise the way",
            "transform the way",
            "transform your",
            "seamless experience",
            "seamlessly integrates",
            "commitment to excellence",
        ),
    ),
    Rule(
        "E1",
        "vague attribution",
        _words(
            "experts say",
            "experts agree",
            "experts argue",
            "experts believe",
            "observers note",
            "observers have noted",
            "critics argue",
            "some critics say",
            "industry reports suggest",
            "industry experts",
            "studies have shown",
            "studies show",
            "research suggests",
            "research shows",
            "research has shown",
            "it is widely believed",
            "it is widely recognized",
            "it is widely recognised",
            "many believe",
            "some argue",
        ),
    ),
    Rule(
        "P2",
        "participle tail",
        r",\s+(?:thereby\s+|further\s+|ultimately\s+)?"
        r"(?:highlighting|underscoring|reflecting|showcasing|emphasizing|emphasising"
        r"|demonstrating|illustrating|fostering|contributing\s+to|ensuring|cementing"
        r"|solidifying|signaling|signalling|marking|paving|reinforcing|enhancing)\b",
    ),
    Rule(
        "E3",
        "vague connection",
        _words(
            "has been associated with",
            "is associated with",
            "in connection with",
            "has been linked to",
            "has been involved in",
        ),
    ),
    Rule(
        "E2",
        "speculation from absence",
        r"\b(?:is|are|was|were)\s+not\s+(?:publicly\s+)?(?:available|documented|known)[^.]{0,40},\s+(?:suggesting|indicating|which\s+suggests)\b",
    ),
    Rule(
        "P8",
        "challenges and outlook formula",
        _words(
            "despite these challenges",
            "despite its challenges",
            "challenges and opportunities",
            "the future looks bright",
            "exciting times lie ahead",
            "exciting times ahead",
            "remains to be seen",
            "only time will tell",
            "the road ahead",
        ),
    ),
    Rule(
        "E5",
        "process narration",
        _words(
            "after reviewing available sources",
            "upon examination",
            "upon closer inspection",
            "a closer look reveals",
            "a closer examination reveals",
        ),
    ),
    # Language
    Rule(
        "W5",
        "nominalisation",
        r"\bthe\s+(?:implementation|utili[sz]ation|optimi[sz]ation|facilitation|enhancement"
        r"|establishment|development|improvement|management)\s+of\s+the\b",
    ),
    Rule(
        "W4",
        "copula avoidance",
        _words("serves as", "stands as", "functions as a", "acts as a testament"),
    ),
    Rule(
        "W7",
        "posture adverb",
        _SENT_START + r"(?:Interestingly|Importantly|Crucially|Notably|Fundamentally|Undeniably|Inevitably),",
        re.MULTILINE,
    ),
    Rule(
        "W3",
        "business jargon",
        _words(
            "navigate the complexities",
            "navigate challenges",
            "lean into",
            "deep dive",
            "moving forward",
            "circle back",
            "touch base",
            "move the needle",
            "low-hanging fruit",
            "actionable insights",
            "drive value",
            "best-in-class",
            "synergy",
            "synergies",
            "paradigm shift",
            "holistic approach",
            "robust framework",
        ),
    ),
    Rule(
        "W6",
        "filler phrase",
        _words(
            "it is important to note",
            "it's important to note",
            "it is worth noting",
            "it's worth noting",
            "worth noting that",
            "it should be noted",
            "it goes without saying",
            "needless to say",
            "due to the fact that",
            "at this point in time",
            "when it comes to",
            "in terms of",
            "at its core",
            "at the heart of",
            "the heart of the matter",
            "the real question is",
            "in today's world",
            "one might argue",
            "it could be argued",
            "it can be argued",
        ),
    ),
    Rule(
        "E6",
        "false agency",
        _words(
            "the data tells us",
            "the data shows us",
            "the numbers tell",
            "the market rewards",
            "the decision emerged",
            "the culture shifted",
            "history teaches us",
        ),
    ),
    Rule(
        "P5",
        "vague declarative",
        r"\bThe\s+(?:implications|stakes|consequences|ramifications)\s+(?:are|could\s+be)\s+(?:significant|high|enormous|profound|real|huge)\b"
        r"|\bThe\s+reasons?\s+(?:are|is)\s+(?:structural|complex|simple|clear)\b"
        r"|\bThis\s+is\s+the\s+(?:deeper|real|bigger|underlying)\s+(?:issue|problem|story|point)\b"
        r"|\bThat['\u2019]s\s+the\s+(?:real|whole)\s+(?:point|story)\b",
        re.IGNORECASE,
    ),
    Rule(
        "P6",
        "comparison with no baseline",
        r"\b(?:significantly|dramatically|substantially|much|far|vastly|considerably)\s+(?:faster|slower|better|cheaper|easier|safer|more\s+(?!than\b)\w+|less\s+(?!than\b)\w+)\b(?!(?:[^.!?\n]|\n(?![ \t]*(?:\n|[-*+#>|]|\d+[.)][ \t])|[^|\n]*\|)){0,60}\bthan\b)"
        r"|\b(?:a\s+)?(?:healthy|strong|solid|impressive)\s+(?:margin|growth|uptake|adoption|increase)\b"
        r"|\bwell\s+within\s+(?:range|limits|budget)\b",
        re.IGNORECASE,
    ),
    Rule(
        "P7",
        "aphorism formula",
        r"\b(?:is|are)\s+the\s+new\s+(?:oil|gold|black|currency)\b"
        r"|\bis\s+the\s+(?:currency|language|lifeblood|heartbeat|backbone|engine)\s+of\b",
    ),
    # Structure
    Rule(
        "S1",
        "binary contrast",
        r"\b(?:not\s+(?:just|only|merely|simply)|isn['’]t\s+(?:just|only|merely|simply)"
        r"|aren['’]t\s+(?:just|only|merely)|wasn['’]t\s+(?:just|only))\b[^.!?;]{1,80}?"
        r"(?:\bbut\b|[,;—–-]\s*(?:it['’]s|it\s+is|they['’]re|this\s+is)\b)"
        r"|\bit['’]s\s+not\s+(?:about\s+)?[^.!?;]{1,60}?[,;—]\s*it['’]s\b"
        r"|\b(?:this|it)\s+is\s+not\s+about\s+[^.!?;]{1,60}?[,;.—]\s*(?:it\s+is|it['’]s)\s+about\b"
        r"|\bnot\s+because\s+[^.!?]{1,60}\.\s+because\b"
        r"|\b(?:less|not)\s+(?:like\s+)?an?\s+\w+[^.!?]{0,30}?\b(?:and\s+)?more\s+like\s+an?\b",
    ),
    Rule(
        "S4",
        "throat-clearing or stock opener",
        _SENT_START
        + r"(?:"
        + "|".join(
            [
                r"Here['’]s the thing",
                r"Here['’]s why",
                r"Here['’]s what(?:['’]s)?",
                r"Let me be clear",
                r"Let['’]s dive in",
                r"Let['’]s dive into",
                r"Let['’]s break (?:this|it) down",
                r"Let['’]s face it",
                r"Let['’]s be honest",
                r"The truth is",
                r"The uncomfortable truth is",
                r"In today['’]s (?:fast-paced|digital|rapidly)",
                r"In a world where",
                r"In an era (?:where|of)",
                r"In the (?:ever-)?evolving (?:world|landscape)",
                r"In the realm of",
                r"Welcome to (?:our|the) (?:comprehensive|ultimate)",
                r"In this (?:article|post|guide),? we(?:['’]ll| will)",
                r"Have you ever wondered",
                r"Picture this",
                r"Buckle up",
                r"Without further ado",
                r"It['’]s no secret that",
                r"I hope this (?:email|message) finds you well",
                r"I hope you['’]re (?:doing )?well",
                r"I wanted to reach out",
                r"I just wanted to",
                r"I am writing to",
            ]
        )
        # Whole words: "The truth isn't" and "In an era often" are not openers.
        + r")(?!\w|['’]\w)",
        re.IGNORECASE | re.MULTILINE,
    ),
    Rule(
        "S8",
        "summary closer",
        _SENT_START + r"(?:In conclusion|To summari[sz]e|In summary|To sum up|All in all|At the end of the day|Overall,|Ultimately,)",
        re.IGNORECASE | re.MULTILINE,
    ),
    Rule(
        "S2",
        "negative listing",
        # Two or more "No X." in a row, maybe then "Just" or "Only"; the
        # last one can end the text or the paragraph.
        # Each full stop ends the sentence, not a token: "Not 3.5 percent"
        # and "No setup.py" are not fragments, but "No mess..." is.
        r"(?:^|(?<=\s))(?:No|Not)\s+[\w'-]+(?:\s+[\w'-]+)?\.(?!\w)"
        r"(?:\s+(?:No|Not)\s+[\w'-]+(?:\s+[\w'-]+)?\.(?!\w))+(?:\s+(?:Just|Only)\b)?"
        r"|\bNo\s+[\w-]+,\s+no\s+[\w-]+,\s+(?:no\s+[\w-]+,\s+)?just\b",
        re.MULTILINE,
    ),
    Rule(
        "S3",
        "dramatic fragmentation",
        r"(?:^|(?<=\s))[A-Z][a-z]{1,10}\.\s+[A-Z][a-z]{1,10}\.\s+[A-Z][a-z]{1,10}\.(?=\s|$)"
        r"|\bRead that again\b|\bLet that sink in\b|\bFull stop\.|(?<=\.\s)Period\.(?=\s|$)",
        re.MULTILINE,
    ),
    Rule(
        "S7",
        "staged candour",
        _SENT_START + r"(?:Honestly|Frankly|Truthfully|Real talk|Candidly)[?:]"
        r"|\b(?:I['’]ll be honest(?: with you)?|to be (?:completely |totally )?honest|let['’]s be real)\b",
        re.IGNORECASE | re.MULTILINE,
    ),
    Rule(
        "S5",
        "rhetorical self-answer",
        _SENT_START
        + r"(?:The|Their|My|Our|Your)\s+(?:\w+\s+){0,2}?(?:result|kicker|catch|twist|answer|secret|reason|truth|problem|best\s+part|good\s+news|bad\s+news|takeaway)\?(?!\S)",
        re.IGNORECASE | re.MULTILINE,
    ),
    Rule(
        "S12",
        "signposting transition",
        _SENT_START + r"(?:Moreover|Furthermore|Additionally|Subsequently|That being said|With that in mind|In essence|Firstly|Secondly|Thirdly|Lastly)\b",
        re.MULTILINE,
    ),
    Rule(
        "W8",
        "stacked hedge",
        r"\b(?:may|might|could)\s+(?:potentially|possibly|perhaps)\b"
        r"|\bpotentially\s+(?:could|may|might)\b",
    ),
    Rule(
        "S13",
        "false balance",
        r"\bon\s+(?:the\s+)?one\s+hand\b[^.]{0,200}?\bon\s+the\s+other(?:\s+hand)?\b"
        r"|\b(?:it['’]s|it\s+is)\s+(?:a\s+)?(?:complex|nuanced|multifaceted)\s+(?:issue|question|topic|picture)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    Rule(
        "S6",
        "shadowboxing or phantom alternative",
        _words(
            "don't get me wrong",
            "to be clear, I'm not",
            "I'm not saying that",
            "this isn't really about",
            "a tempting approach would be",
            "one might be tempted to",
            "it would be easy to assume",
            "you might be thinking",
            "you may be wondering",
        ),
    ),
    Rule(
        "S10",
        "engagement bait",
        r"(?:^|(?<=\s))(?:Agree\?|Thoughts\?|Who['’]s with me\?|Am I wrong\?|What do you think\?)[ \t]*$"
        r"|\bHere['’]s what nobody (?:tells you|is saying|talks about)\b"
        r"|\bUnpopular opinion:"
        r"|\bNot all \w+ are created equal\b"
        r"|\bWhether you['’]re an? [\w-]+(?: [\w-]+)? or an? \b"
        r"|\bThat['’]s where \w+ comes in\b",
        re.IGNORECASE | re.MULTILINE,
    ),
    Rule(
        "S11",
        "announced count",
        r"\b(?:There\s+are|Here\s+are)\s+(?:two|three|four|five|six|seven)\s+(?:key\s+|main\s+|important\s+|critical\s+)?(?:reasons|things|ways|lessons|pillars|takeaways|factors|steps)\b"
        r"|\b(?:two|three|four|five)\s+(?:key\s+)?(?:pillars|takeaways)\b",
        re.IGNORECASE,
    ),
    Rule(
        "S9",
        "stated moral",
        _words(
            "which is why it matters",
            "and that's what matters",
            "and that is what matters",
            "and that makes all the difference",
            "that's the real lesson",
            "the lesson here is",
            "this is what leadership looks like",
            "and that's okay",
            "and that is okay",
        ),
    ),
    # Formatting
    Rule(
        "F1",
        "bold-label bullet",
        r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+\*\*[^*\n]{1,40}?(?::\*\*|\*\*:)",
        re.MULTILINE,
    ),
    Rule(
        "F3",
        "teaser or stock heading",
        r"^#{1,6}[ \t]+(?:The[ \t]+(?:Hidden|Real|Secret|Quiet|Silent|True|Untold)[ \t]+\w+"
        r"|Why[ \t]+.{3,40}[ \t]+Matters[ \t]*$"
        r"|.{0,40}\b(?:and|&)[ \t]+(?:Recognition|Opportunities|Challenges|Legacy|Impact|Beyond|Future[ \t]+Outlook)[ \t]*$"
        r"|(?:Future[ \t]+Outlook|Key[ \t]+Takeaways|Final[ \t]+Thoughts|Conclusion)[ \t]*$)",
        re.IGNORECASE | re.MULTILINE,
    ),
    Rule(
        "F5",
        "emoji as bullet or heading marker",
        r"^[ \t]*(?:#{1,6}[ \t]+|[-*+][ \t]+)?[\U0001F300-\U0001FAFF☀-➿✅❌⭐]",
        re.MULTILINE,
    ),
    Rule(
        "F7",
        "over-compression (arrow chain)",
        r"\S\s*(?:→|->|=>)\s*\S[^\n]{0,40}?(?:→|->|=>)",
        0,
    ),
    Rule(
        "W2",
        "abstract metaphor noun",
        r"\b(?:regulatory|digital|competitive|business|tech(?:nology)?|AI|media|political|evolving|ever-changing|modern|current)\s+landscape\b"
        r"|\b(?:rich|intricate|vibrant|complex)\s+tapestry\b|\btapestry\s+of\b"
        r"|\b(?:the|this|our|a)\s+(?:broader\s+)?ecosystem\s+of\b"
        r"|\b(?:load-bearing|north\s+star|flywheel)\b",
        re.IGNORECASE,
    ),
]

# Tiered vocabulary for L1. Single words are never findings on their own;
# the scan counts them and flags a paragraph with two or more tier-1 words.
TIER1 = [
    "delve", "delves", "delving", "tapestry", "testament", "intricate", "intricacies",
    "meticulous", "meticulously", "pivotal", "underscore", "underscores", "underscoring",
    "realm", "showcase", "showcases", "showcasing", "multifaceted", "myriad", "plethora",
    "commendable", "paramount", "burgeoning", "quintessential", "cornerstone", "beacon",
    "embark", "embarking", "unwavering", "indelible", "bustling", "vibrant", "nestled",
    "labyrinth", "symphony", "kaleidoscope", "enigmatic", "resonate", "resonates",
]
TIER2 = [
    "enhance", "enhances", "enhancing", "foster", "fosters", "fostering", "leverage",
    "leverages", "leveraging", "utilize", "utilise", "utilizing", "utilising",
    "facilitate", "facilitates", "streamline", "streamlines", "bolster", "bolsters",
    "amplify", "cultivate", "garner", "garnered", "exemplify", "exemplifies",
    "encompass", "encompasses", "robust", "seamless", "seamlessly", "comprehensive",
    "holistic", "scalable", "landscape", "ecosystem", "framework", "navigate",
    "navigating", "elevate", "empower", "empowers", "empowering", "unlock", "unlocks",
    "crucial", "vital", "invaluable", "noteworthy", "profound", "transformative",
]

# This many tier-2 words in a paragraph are dense enough for a W1 note.
TIER2_NOTE = 4

_TIER1_RE = re.compile(r"\b" + _starts(TIER1) + "(?:" + "|".join(TIER1) + r")\b", re.IGNORECASE)
_TIER2_RE = re.compile(r"\b" + _starts(TIER2) + "(?:" + "|".join(TIER2) + r")\b", re.IGNORECASE)

# ---------------------------------------------------------------------------
# Text preparation
# ---------------------------------------------------------------------------

_FENCE_RE = re.compile(r"\s*(`{3,}|~{3,})")
# A fence can open on the line of a list marker ("- ```bash") but not close there.
_FENCE_OPEN_RE = re.compile(r"\s*(?:(?:[-*+]|\d{1,9}[.)])[ \t]+)*(`{3,}|~{3,})")
# A short key, which may hold spaces ("Date created:") or quote marks, an
# indented line, a list item or a closing bracket.
_YAML_LINE_RE = re.compile(r"""(?:"[^"]*"|'[^']*'|[^\s:#].{0,40}?)\s*:(?:\s|$)|\s|-(?:\s|$)|[\]}]""")
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
# Inline code or the start of an HTML comment, whichever comes first.
_CODE_OR_COMMENT_RE = re.compile(r"`[^`\n]+`|<!--")
_URL_RE = re.compile(r"https?://[^\s)>\]]+")


@dataclass
class Prepared:
    raw: str
    prose: str  # code, front matter and (optionally) quotes blanked out
    lines: list = field(default_factory=list)
    code_lines: list = field(default_factory=list)  # lines inside fenced code
    unclosed_fence: int = 0  # line number of a fence that never closes, or 0
    line_starts: list = field(default_factory=list)  # offset of each line in raw


def line_starts(text: str) -> list:
    """The offset where each line of text starts, for line_col."""
    return [0] + [m.end() for m in re.finditer("\n", text)]


def _blank(s: str) -> str:
    return re.sub(r"[^\n]", " ", s)


def _indent(line: str) -> int:
    line = line.expandtabs(4)
    return len(line) - len(line.lstrip())


def _closes_fence(line: str, fence: str) -> bool:
    """A closing fence has the same mark, at least as long, and no info string (CommonMark)."""
    m = _FENCE_RE.match(line)
    return bool(m) and m.group(1).startswith(fence) and not line[m.end():].strip()


def _opens_fence(line: str):
    """The match for a line that opens a fence. A backtick fence cannot have a
    backtick in its info string, so "```pip install foo```" is inline code."""
    m = _FENCE_OPEN_RE.match(line)
    return None if not m or (m.group(1)[0] == "`" and "`" in line[m.end():]) else m


def _list_fence_indent(lines: list, i: int, m: re.Match) -> int:
    """The least indent of the code in a fence that opens on the list marker
    of line i. It is the column of the fence, as in CommonMark. Code indented
    less, but more than the marker, is also read if the fence closes later in
    the list item, because many writers indent by two."""
    least = _indent(lines[i]) + 1
    for j in range(i + 1, len(lines)):
        line = lines[j]
        if _closes_fence(line, m.group(1)):
            return least
        # Stopping at the next such fence also keeps the scan linear.
        other = _opens_fence(line)
        if line.strip() and (_indent(line) < least or other and line[: other.start(1)].strip()):
            break
    return len(lines[i][: m.start(1)].expandtabs(4))


def prepare(text: str, keep_quotes: bool = False, *, mark_inline: bool = False) -> Prepared:
    """Blank out text that is not the writer's prose, keeping offsets.

    Front matter, fenced code and inline code are never prose. Block quotes
    are quoted text (often the "before" side of an example), so they are
    left out unless keep_quotes is set.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("\ufeff"):
        text = text[1:]
    out = []
    lines = text.split("\n")
    in_fence = None
    fence_line = 0
    fence_indent = 0  # the least indent of text in a list item that opens with a fence
    code_lines = []
    # A first line of "---" opens front matter only when a YAML key follows
    # it, a closing "---" or "..." comes later, and every line between them
    # looks like YAML. Otherwise it is a horizontal rule, and the text after it
    # is prose that must be scanned, such as an email that starts "Subject: ...".
    in_front = False
    if len(lines) > 2 and lines[0].strip() == "---":
        close = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), 0)
        body = [l for l in lines[1:close] if l.strip() and not l.lstrip().startswith("#")]
        in_front = bool(body and re.match(r"(?:[\w.-]+|\"[^\"]*\"|'[^']*')\s*:", body[0]) and all(map(_YAML_LINE_RE.match, body)))
    for i, line in enumerate(lines):
        if in_front:
            out.append(_blank(line))
            if i > 0 and line.strip() in ("---", "..."):
                in_front = False
            continue
        closes = in_fence and _closes_fence(line, in_fence)
        if in_fence and not closes and line.strip() and _indent(line) < fence_indent:
            in_fence = None  # the list item has ended, and its fence with it
        if in_fence:
            out.append(_blank(line))
            if closes:
                in_fence = None
            else:
                code_lines.append(line)
            continue
        m = _opens_fence(line)
        if m:
            in_fence = m.group(1)
            fence_line = i + 1
            fence_indent = _list_fence_indent(lines, i, m) if line[: m.start(1)].strip() else 0
            out.append(_blank(line))
            continue
        if not keep_quotes and line.lstrip().startswith(">"):
            out.append(_blank(line))
            continue
        out.append(line)
    prose = _blank_code_and_comments("\n".join(out), mark_inline)

    def hide_url(m: re.Match) -> str:
        # The URL pattern also takes the punctuation that ends the sentence or
        # clause. Keep it, so that what follows a bare URL is not joined to it.
        end = len(m.group().rstrip(".,;!?"))
        return ("\ufffc" if mark_inline else " ") * end + m.group()[end:]

    prose = _URL_RE.sub(hide_url, prose)
    return Prepared(
        raw=text,
        prose=prose,
        lines=lines,
        code_lines=code_lines,
        unclosed_fence=fence_line if in_fence else 0,
        line_starts=line_starts(text),
    )


def _blank_code_and_comments(prose: str, mark_inline: bool = False) -> str:
    """Blank inline code and HTML comments in one pass, left to right.

    Whichever starts first wins: `<!--` in code does not open a comment, and
    a backtick in a comment does not open code. An HTML comment that never
    closes is left as it is, and so is every "<!--" after it.
    """
    parts, pos, done = [], 0, 0
    code_only = False
    while True:
        m = (_INLINE_CODE_RE if code_only else _CODE_OR_COMMENT_RE).search(prose, pos)
        if not m:
            break
        if m.group(0) == "<!--":
            close = prose.find("-->", m.end())
            if close == -1:
                code_only = True
                pos = m.end()
                continue
            end = close + 3
        else:
            end = m.end()
        parts.append(prose[done : m.start()])
        if mark_inline and m.group(0) != "<!--":
            parts.append("\ufffc" * (end - m.start()))
        else:
            parts.append(_blank(prose[m.start() : end]))
        pos = done = end
    parts.append(prose[done:])
    return "".join(parts)


def line_col(text: str, offset: int, starts: list = None) -> tuple:
    """Line and column (both from 1) of offset in text. starts is
    line_starts(text), which a caller with many offsets computes once."""
    if not starts:
        line = text.count("\n", 0, offset)
        return line + 1, offset - (text.rfind("\n", 0, offset) + 1) + 1
    i = bisect.bisect_right(starts, offset) - 1
    return i + 1, offset - starts[i] + 1


_WORD_RE = re.compile(r"[A-Za-zÀ-ɏ]+(?:['’][A-Za-z]+)*(?:-[A-Za-z]+)*|\d+(?:[.,]\d+)*")
# Abbreviations that never end a sentence.
_ABBREV_ALWAYS = {"mr", "mrs", "ms", "dr", "prof", "vs", "e.g", "i.e", "eg", "ie", "fig", "vol", "approx", "cf"}
# Abbreviations, and single capitals such as the J in "J. Smith", that also
# end sentences ("We met at Acme Inc. Then we left.", "Plan B. Then C."). They
# end one when the next word is a common way to start a sentence.
_ABBREV_ENDS = {"st", "etc", "inc", "ltd", "co", "jr", "sr", "al"}
# "No. 5" is an abbreviation, but "The answer was no. Eventually..." is not.
_ABBREV_NUMBER = {"no"}
_ABBREV = _ABBREV_ALWAYS | _ABBREV_ENDS | _ABBREV_NUMBER
_SENT_OPENERS = set(
    """a an the this that these those it its i we he she they you there then but and so or yet if unless when while
    after before as in on at for with by from to of our my his her their your what why how who which where
    some many most all each every no not now later still also however here today next first finally
    eventually instead meanwhile soon once since until because although though""".split()
)
_LIST_MARK_RE = re.compile(r"(?:[-*+]|\d+[.)])\s+")
_HEADING_RE = re.compile(r"[ \t]{0,3}#{1,6}(?:[ \t]|$)")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])[\"'”’)]*\s+")
_SENT_TRAIL = ".!?\"'”’)"
# The next word without opening quotes, cut at an apostrophe: "It's" -> "It".
_NEXT_WORD_RE = re.compile(r"[\"'“‘(]*(\w*)")
_INITIAL_RE = re.compile(r"[A-Z]\.")


def words(text: str) -> list:
    return _WORD_RE.findall(text)


def paragraphs(prose: str) -> list:
    """(start_offset, text) for each block of prose, headings excluded.

    A block is a run of lines that are not blank. Each line keeps its newline.
    A heading line (CommonMark: one to six #, then a space or the end of the
    line) ends a block, as a blank line does. "#1 customer" is prose.
    """
    out = []
    pos, start, block_end = 0, None, 0
    for line in prose.split("\n"):
        end = pos + len(line)
        if line.strip() and not _HEADING_RE.match(line):
            if start is None:
                start = pos
            block_end = min(end + 1, len(prose))
        elif start is not None:
            out.append((start, prose[start:block_end]))
            start = None
        pos = end + 1
    if start is not None:
        out.append((start, prose[start:block_end]))
    return out


def sentences(prose: str) -> list:
    """Split prose into sentences. Headings and list items end a sentence."""
    return [sent for _, para in paragraphs(prose) for sent in _block_sentences(para)]


def _block_sentences(para: str) -> list:
    units = []  # each unit is a list of lines: a list item or a run of text
    for line in para.split("\n"):
        s = line.strip()
        if not s or set(s) <= {"|", "-", ":", " "}:
            continue
        mark = _LIST_MARK_RE.match(s)
        if mark:
            units.append([s[mark.end() :]])
        elif units:
            units[-1].append(s)
        else:
            units.append([s])
    return [sent for unit in units for sent in _split_unit(" ".join(unit))]


def _split_unit(unit: str) -> list:
    out = []
    tokens = _SENT_SPLIT_RE.split(unit)
    buf, last = [], ""
    for i, tok in enumerate(tokens):
        buf.append(tok)
        tail = tok.rstrip(_SENT_TRAIL).split()
        if tail:
            last = tail[-1]
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        if nxt:
            key = last.lower().rstrip(".")
            opener = nxt
            if nxt.startswith(("_", "*")):
                plain = nxt.lstrip(nxt[0])
                marker = nxt[:len(nxt) - len(plain)]
                if len(marker) <= 3 and marker in plain:
                    opener = plain.replace(marker, "", 1)
            nxt_word = _NEXT_WORD_RE.match(opener).group(1).lower()
            initial = len(last) == 1 and "A" <= last <= "Z"
            # Only a full stop marks an abbreviation: "Vitamin C? Ask a doctor."
            stop = tok.rstrip("\"'”’)").endswith(".")
            if (
                # "9 a.m. on Monday": a full stop followed by a lowercase
                # word does not end the sentence.
                nxt[:1].islower()
                or stop and (
                    key in _ABBREV_ALWAYS
                    or (key in _ABBREV_NUMBER and nxt[:1].isdigit())
                    # A run of initials: "A. A. Milne", "L. A.", "U. S. A.". The
                    # next initial ("A.", "I.") looks like a sentence opener.
                    or (initial and _INITIAL_RE.fullmatch(nxt))
                    or ((key in _ABBREV_ENDS or initial) and nxt_word not in _SENT_OPENERS)
                )
            ):
                continue
        sent = " ".join(buf)
        if _WORD_RE.search(sent):
            out.append(sent)
        buf = []
    return out


# ---------------------------------------------------------------------------
# Scan
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    id: str
    name: str
    line: int
    col: int
    text: str
    kind: str  # "artefact" or "pattern"
    offset: int = 0
    end: int = 0  # end offset of the match; used for overlaps, not printed


def _finding(rule_id: str, name: str, prep: Prepared, offset: int, text: str, kind: str, end: int = 0) -> Finding:
    line, col = line_col(prep.raw, offset, prep.line_starts)
    return Finding(rule_id, name, line, col, text, kind, offset, end or offset + len(text))


def _public(f: Finding) -> dict:
    d = vars(f).copy()
    d.pop("end")
    return d


def _is_subdivision_flag(raw: str, i: int, end: int) -> bool:
    """True when the tag run raw[i:end] is the tail of a subdivision flag:
    a waving black flag, four to six tag letters or digits, one CANCEL TAG."""
    if not (i and raw[i - 1] == FLAG_BASE and raw[end - 1] == TAG_CANCEL and 5 <= end - i <= 7):
        return False
    return all(0xE0061 <= ord(c) <= 0xE007A or 0xE0030 <= ord(c) <= 0xE0039 for c in raw[i : end - 1])


def _hidden_chars(prep: Prepared) -> list:
    raw = prep.raw
    found = []
    rtl_lines = {}  # line index -> True when the line has right-to-left letters
    for m in _HIDDEN_RE.finditer(raw):
        i, end = m.span()
        ch = raw[i]
        cp = ord(ch)
        if TAG_FIRST <= cp <= TAG_LAST:
            # Report a run of tag characters once, not once for each letter.
            if _is_subdivision_flag(raw, i, end):
                continue
            name = unicodedata.name(ch, "TAG CHARACTER")
            if end - i > 1:
                name += " and %d more tag characters" % (end - i - 1)
        elif 0xE000 <= cp <= 0xF8FF:
            name = "PRIVATE USE U+%04X" % cp
        elif ch in BIDI_CONTROLS:
            name = unicodedata.name(ch, "BIDI CONTROL")
        else:
            # A joiner that is not between two ASCII characters is correct:
            # emoji sequences and scripts such as Persian and Devanagari need
            # them. So is a bidi mark on a line with right-to-left text.
            if ch in BIDI_MARKS:
                line = bisect.bisect_right(prep.line_starts, i) - 1
                if line not in rtl_lines:
                    # RLM and ALM are right-to-left themselves, so skip the marks.
                    rtl_lines[line] = any(
                        unicodedata.bidirectional(c) in ("R", "AL") for c in prep.lines[line] if c not in BIDI_MARKS
                    )
                if rtl_lines[line]:
                    continue
            elif ch in "\u200d\u200c" and not (raw[i - 1 : i].isascii() and raw[end : end + 1].isascii()):
                continue
            name = ZERO_WIDTH.get(ch) or unicodedata.name(ch, "BIDI MARK")
        found.append(_finding("A2", "hidden character", prep, i, "U+%04X %s" % (cp, name), "artefact", end))
    return found


_TITLE_SMALL_WORDS = {"a", "an", "the", "and", "or", "but", "nor", "of", "in", "on", "to", "for", "with", "at", "by", "vs", "via", "from", "into", "as", "is"}


def _title_case_headings(prep: Prepared) -> list:
    found = []
    for m in re.finditer(r"^#{1,6}[ \t]+(.+)$", prep.prose, re.MULTILINE):
        ws = re.findall(r"[A-Za-z][\w'-]*", m.group(1))
        content = [w for w in ws[1:] if w.lower() not in _TITLE_SMALL_WORDS]
        # Three or more capitalised words after the first, none of them
        # acronyms only, reads as title case rather than proper nouns.
        if len(content) >= 3 and all(w[0].isupper() for w in content) and not all(w.isupper() for w in content):
            found.append(_finding("F2", "title-case heading", prep, m.start(), m.group(0).strip(), "pattern", m.end()))
    return found


def _heading_echo(prep: Prepared) -> list:
    found = []
    for m in re.finditer(r"^#{1,6}[ \t]+(\S.*)\n+([^\n#][^\n]*)", prep.prose, re.MULTILINE):
        head, body = m.group(1).strip().lower(), m.group(2).strip()
        announce = re.match(r"(?i)(?:this|the following|in this)\s+(?:section|chapter|page|guide|part|article|post)\b", body)
        # "# Blue Pencil" then "Blue Pencil is a skill that..." defines the
        # subject; only an echo that says nothing new is a pattern.
        echo = (
            len(head.split()) >= 2
            and body.lower().startswith(head)
            and not re.match(r"\s+(?:is|are|was|were|has|have|lets|helps)\b", body[len(head):], re.IGNORECASE)
        )
        if announce or echo:
            found.append(_finding("F4", "heading echo", prep, m.start(2), body[:80], "pattern", m.end(2)))
    return found


_EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\U0001F000-\U0001F2FF\u2600-\u27BF\u2B50\u2705\u274C]")
# A match starts only at the start of a token, never inside "well-known" or
# "it's": a start inside a long hyphenated run would rescan the whole run
# from each hyphen, which is quadratic. A token can start with a quote, as in
# "'eggs, ham and toast'".
_TRICOLON_RE = re.compile(
    r"(?<![\w'-])[\w'-]+(?:\s+[\w'-]+){0,3},\s+[\w'-]+(?:\s+[\w'-]+){0,3},?\s+(?:and|or)\s+[\w'-]+",
    re.IGNORECASE,
)
# A dash: an em dash, or two hyphens used as one. Plain-text writers and old
# books (most of the calibration corpus) write "word--word", "said,--and" or
# "word -- word". A double hyphen counts after a letter, a digit or closing
# punctuation, or with a space on each side between two words. So these do
# not count: "---" (a rule), an arrow ("-->", "<--"), an HTML comment
# ("<!--"), a table row ("|:--|--:|"), a range ("pp. 12--15"), a
# command-line option ("--verbose", "(--all", '"--all') and a sign-off
# ("-- Dan" at the start of a line). Emphasis marks count as word edges:
# "**Note** -- this" has one dash, and "12 -- 15" is a range, not a dash.
_DASH_BEFORE = r"(?<!<!)(?:(?<=[^\W\d_])|(?<=\d)(?!--\d)|(?<=[.,;!?”’)\]*_])|(?<=[\w.,;!?][\"']))"
_DASH_AFTER = r"(?=[^\W_]|[\"'“‘”’()\[\]_*.,;!?]|\s|$)"
_DASH_RE = re.compile(
    r"—|" + _DASH_BEFORE + "--" + _DASH_AFTER
    + r"|(?<=[\w.,;!?\"'”’)*])(?:(?<!\d)|(?![ \t]--[ \t]\d))[ \t]--[ \t](?=[\w\"'“‘(*])"
)
# A link reference definition, [label]: url "title". The label is matched
# without case, as CommonMark does. It counts only with a destination that
# looks like a link (a URL, www., <...>, a path that starts with / or ./, a
# file name such as docs/guide.md, or #anchor) and then the end of the line or a title. So "[Client Name]: please
# confirm", "[Date]: 12/03/2025" and "[Your Name]: J.Smith" are not one.
_LINK_LABEL_RE = re.compile(
    r"^[ \t]{0,3}\[([^\]\n]+)\]:[ \t]*"
    r"(<[^>\n]*>|(?:[a-z][a-z0-9+.-]*://|mailto:|www\.|#|\.{0,2}/)\S*"
    r"|[\w./-]+\.(?:md|markdown|html?|pdf|txt|png|jpe?g|gif|svg|webp)(?:[#?]\S*)?)"
    r"[ \t]*(?:$|[ \t](?:\"[^\"\n]*\"|'[^'\n]*'|\([^)\n]*\))[ \t]*$)",
    re.MULTILINE | re.IGNORECASE,
)
# What follows the bracket in a link definition that is not on its own line.
_LINK_DEF_RE = re.compile(r":[ \t]*(?:https?://|mailto:|<|/|#)")
# Deliberate gaps a writer or editor left on purpose, such as
# [churn figure needed]. These are not placeholders to flag.
_GAP_RE = re.compile(r"\[(?:[a-z][^\]\n]{2,80}?\b(?:needed|missing|TBC|TBD|to confirm)|TK|\?+)\]", re.IGNORECASE)

# Abbreviations that look like a run of one-word fragments ("Proc. Natl.
# Acad.", "Jan. Feb. Mar.") but are not S3.
_FRAGMENT_ABBREV = {
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
    "mon", "tue", "tues", "wed", "thu", "thurs", "fri", "sat", "sun",
    "proc", "natl", "acad", "sci", "dept", "univ", "assoc", "corp", "govt", "intl", "rev",
    "ed", "eds", "pp", "ch", "sec", "mt", "ave", "rd", "blvd",
}
_ARROW_SPLIT_RE = re.compile(r"→|->|=>")
_MENU_NAME = r"[A-Z0-9][\w.&'’]*(?:\s+[A-Z0-9&][\w.&'’]*){0,2}"
_MENU_SEGMENT_RE = re.compile(_MENU_NAME)
# "Idea → Prototype → Launch" is the over-compression F7 is about; a menu
# path is introduced by what the reader does with it.
_MENU_LEAD_RE = re.compile(
    r"(?i:\b(?:choose|select|click|tap|open|press|pick|go\s+to|navigate\s+to|under|in|from|via|use))"
    r"\s+(?:the\s+)?" + _MENU_NAME + r"\s*$"
)


def _is_menu_path(line: str) -> bool:
    """True for "choose File → Export → PDF": a path of capitalised menu names."""
    parts = _ARROW_SPLIT_RE.split(line)
    if len(parts) < 3:
        return False
    last = (parts[-1].split() or [""])[0].rstrip(".,;:")
    mids = [p.strip() for p in parts[1:-1]]
    return bool(
        _MENU_LEAD_RE.search(parts[0].rstrip())
        and last[:1].isupper()
        and all(_MENU_SEGMENT_RE.fullmatch(m) for m in mids)
    )


_SOURCE_GAP = re.compile(
    r"[^.?!\n\[]{0,180}\[(?:(?:source|citation|reference|attribution|evidence|expert names?)"
    r" (?:needed|missing)|(?:who|which experts?|source)\?)\](?!\()", re.I,
)


def _skip_pattern(rule_id: str, m: re.Match, prose: str, menu_lines: dict) -> bool:
    """Known false positives of a pattern rule that a regex cannot express."""
    if rule_id == "E1":
        # The writer has already marked the missing attribution.
        return bool(_SOURCE_GAP.match(prose, m.end()))
    if rule_id == "S3" and m.group(0)[:1].isupper() and m.group(0).count(".") >= 3:
        # "Proc. Natl. Acad." is a citation, but "No. Just. Stop." is S3.
        tokens = [t.rstrip(".").lower() for t in m.group(0).split()]
        return sum(1 for t in tokens if t in _FRAGMENT_ABBREV or t in _ABBREV) >= 2
    if rule_id == "F7":
        start = prose.rfind("\n", 0, m.start()) + 1
        if start not in menu_lines:
            end = prose.find("\n", m.end())
            menu_lines[start] = _is_menu_path(prose[start : end if end != -1 else len(prose)])
        return menu_lines[start]
    if rule_id == "F1":
        # A bold lead-in with new information is normal documentation style.
        # Flag only a body that restates its label: "**Speed:** Speed improves."
        line_end = prose.find("\n", m.end())
        body = prose[m.end() : line_end if line_end != -1 else len(prose)]
        label = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+\*\*", "", m.group(0)).rstrip(":*").strip()
        # Compare stems, so "**Safe:** Safety is built in." also counts.
        label_words = words(label)
        stems = {w.lower()[:5] for w in label_words if len(w) > 3} or {w.lower() for w in label_words}
        body_words = [w.lower() for w in words(body)]
        return not any(b.startswith(st) for st in stems for b in body_words)
    return False


def scan(text: str, keep_quotes: bool = False, plain: bool = False) -> dict:
    prep = prepare(text, keep_quotes=keep_quotes)
    return _scan(prep, style_metrics(prep.prose), plain)


def _scan(prep: Prepared, metrics: dict, plain: bool = False) -> dict:
    metrics = metrics.copy()
    findings = []

    # Block quotes are someone else's words, so they are skipped unless
    # --quotes is set. Hidden characters are searched everywhere, and tracking
    # parameters live in URLs, so they use the raw text.
    # Definitions are found in the raw text, because the prose has its URLs
    # blanked. A definition inside code or a quote does not count.
    link_labels = {
        _label_key(m.group(1)) for m in _LINK_LABEL_RE.finditer(prep.raw) if prep.prose[m.start() : m.start(1)].strip()
    }
    for rule in ARTEFACT_RULES:
        src = prep.raw if rule.id == "A3" else prep.prose
        for m in re.finditer(rule.pattern, src, rule.flags):
            if rule.id == "A5" and (
                _GAP_RE.fullmatch(m.group(0))
                or _LINK_DEF_RE.match(prep.raw, m.end())
                or _is_reference_link(m, src, link_labels)
            ):
                continue
            findings.append(_finding(rule.id, rule.name, prep, m.start(), m.group(0), "artefact", m.end()))
    findings.extend(_hidden_chars(prep))
    if plain:
        for m in re.finditer(r"\*\*[^*\n]+\*\*|^#{1,6}(?:[ \t]|$)|^\|.*\|[ \t]*$", prep.prose, re.MULTILINE):
            findings.append(_finding("A8", "markdown in a plain-text destination", prep, m.start(), m.group(0).strip()[:40], "artefact"))

    menu_lines = {}
    for rule in PATTERN_RULES:
        for m in re.finditer(rule.pattern, prep.prose, rule.flags):
            if _skip_pattern(rule.id, m, prep.prose, menu_lines):
                continue
            findings.append(_finding(rule.id, rule.name, prep, m.start(), m.group(0).strip()[:80], "pattern", m.end()))
    findings.extend(_title_case_headings(prep))
    findings.extend(_heading_echo(prep))

    tricolons = list(_TRICOLON_RE.finditer(prep.prose))
    tier1 = list(_TIER1_RE.finditer(prep.prose))
    tier2 = list(_TIER2_RE.finditer(prep.prose))

    # A cluster is several different patterns in one paragraph. Tier-1 words
    # and lists of three count only when a paragraph has two or more. Lists of
    # three are a rhythm pattern (R1), so a short text does not count them.
    # Each list is sorted by offset, so bisect finds a paragraph's share of it.
    long_enough = metrics["words"] >= SHORT_TEXT_WORDS
    clusters, vocabulary = [], []
    hits = sorted((f for f in findings if f.kind == "pattern"), key=lambda f: f.offset)
    hit_starts = [f.offset for f in hits]
    tier1_starts = [m.start() for m in tier1]
    tier2_starts = [m.start() for m in tier2]
    tricolon_starts = [m.start() for m in tricolons]
    for start, para in paragraphs(prep.prose):
        end = start + len(para)
        lo, hi = bisect.bisect_left(hit_starts, start), bisect.bisect_left(hit_starts, end)
        ids = _distinct_ids(hits[lo:hi])
        lo, hi = bisect.bisect_left(tier1_starts, start), bisect.bisect_left(tier1_starts, end)
        t1 = [m.group(0).lower() for m in tier1[lo:hi]]
        if len(t1) >= 2:
            ids.add("W1")
        lo, hi = bisect.bisect_left(tier2_starts, start), bisect.bisect_left(tier2_starts, end)
        t2 = [m.group(0).lower() for m in tier2[lo:hi]]
        listed = (t1 if len(t1) >= 2 else []) + (t2 if len(t2) >= TIER2_NOTE else [])
        if listed:
            line, _ = line_col(prep.raw, start, prep.line_starts)
            vocabulary.append("line %d (%s)" % (line, ", ".join(dict.fromkeys(listed))))
        if long_enough and bisect.bisect_left(tricolon_starts, end) - bisect.bisect_left(tricolon_starts, start) >= 2:
            ids.add("R1")
        if len(ids) >= CLUSTER_MIN_IDS:
            line, _ = line_col(prep.raw, start, prep.line_starts)
            clusters.append({"line": line, "ids": sorted(ids, key=_id_key), "tier1_words": t1})

    wc = max(metrics["words"], 1)
    metrics["tricolons"] = len(tricolons)
    metrics["tier1_words"] = len(tier1)
    metrics["tier2_words"] = len(tier2)
    metrics["tier1_per_1000"] = round(1000 * len(tier1) / wc, 1)
    metrics["tier2_per_1000"] = round(1000 * len(tier2) / wc, 1)

    findings.sort(key=lambda f: (f.kind != "artefact", f.offset))
    artefacts = [f for f in findings if f.kind == "artefact"]
    patterns = [f for f in findings if f.kind == "pattern"]
    notes = _rhythm_notes(prep.prose, metrics)
    if vocabulary:
        more = "; and %d more" % (len(vocabulary) - 10) if len(vocabulary) > 10 else ""
        notes.append("W1 vocabulary: paragraphs at %s%s." % ("; ".join(vocabulary[:10]), more))
    if prep.unclosed_fence:
        notes.insert(
            0,
            "The code fence at line %d never closes, so the scan treats the rest of the file as code."
            % prep.unclosed_fence,
        )
    return {
        "artefacts": [_public(f) for f in artefacts],
        "patterns": [_public(f) for f in patterns],
        "clusters": clusters,
        "metrics": metrics,
        "notes": notes,
    }


def _label_key(label: str) -> str:
    return " ".join(label.split()).casefold()


def _is_reference_link(m: re.Match, text: str, labels: set) -> bool:
    """True when the bracket is a reference link whose label the text defines.

    "[Product guide][Guide]" with "[Guide]: https://..." elsewhere is a link,
    and so is "[Guide]" alone. "[Your Name][Your Title]" with no definitions
    is two placeholders.
    """
    if not labels or not m.group(0).startswith("["):
        return False
    if _label_key(m.group(0)[1:-1]) in labels:
        return True
    nxt = re.match(r"\[([^\]\n]+)\]", text[m.end() : m.end() + 1000])
    return bool(nxt and _label_key(nxt.group(1)) in labels)


def _distinct_ids(found: list) -> set:
    """Pattern IDs in a paragraph, with one phrase counted once.

    Some phrases match more than one rule ("In the ever-evolving landscape"
    is P1, S4 and W2). Two hits are the same phrase when their overlap is at
    least half of the longer one, so a long structural hit such as S13 does
    not swallow the different patterns inside it.
    """
    if len(found) < 2:
        return {f.id for f in found}
    found = sorted(found, key=lambda f: f.offset)
    parent = list(range(len(found)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(found):
        for j in range(i + 1, len(found)):
            b = found[j]
            if b.offset >= a.end:
                break
            overlap = min(a.end, b.end) - b.offset
            if 2 * overlap >= max(a.end - a.offset, b.end - b.offset):
                parent[root(j)] = root(i)
    groups = {}
    for i, f in enumerate(found):
        groups.setdefault(root(i), []).append(f.id)
    return {min(g, key=_id_key) for g in groups.values()}


def _rhythm_notes(prose: str, m: dict) -> list:
    """Whole-text signals. Each is a reason to look, never a verdict."""
    notes = []
    long_enough = m["words"] >= SHORT_TEXT_WORDS
    if not long_enough:
        notes.append(
            "Short text (%d words): too short for rhythm notes. Phrase patterns and artefacts still apply. "
            "Give a reads-as-AI verdict only if the user asks, and say the length limits confidence." % m["words"]
        )
    if long_enough and m["sentences"] >= 8 and m["sentence_cv"] is not None and m["sentence_cv"] < SENTENCE_CV_NOTE:
        notes.append("R2 uniform sentence length: CV %.2f (human prose is usually above 0.4)." % m["sentence_cv"])
    if long_enough and m["paragraphs"] >= 5 and m["paragraph_cv"] is not None and m["paragraph_cv"] < 0.3:
        notes.append("R3 uniform paragraphs: paragraph-length CV %.2f." % m["paragraph_cv"])
    if long_enough and m["sentences"] >= 12 and m["varied_punctuation"] == 0:
        notes.append("R4 punctuation monotony: no colon, semicolon, bracket, question, exclamation or dash in %d sentences." % m["sentences"])
    if long_enough and m["em_dashes"] >= 3 and m["em_dashes_per_1000"] >= DASH_NOTE_PER_1000:
        notes.append("R5 dashes: %.1f dashes (em dashes or --) per 1,000 words. Compare with the writer's own rate before you change any." % m["em_dashes_per_1000"])
    if long_enough and m["tricolons"] >= 4 and 1000 * m["tricolons"] / m["words"] >= TRICOLON_NOTE_PER_1000:
        notes.append("R1 rule of three: %d lists of three in %d words." % (m["tricolons"], m["words"]))
    for word, first in m["repeated_openers"] if long_enough else []:
        notes.append("R6 repeated openers: several sentences in a row start with %r, from %r." % (word, first[:60]))
    gaps = [g.group(0) for g in _GAP_RE.finditer(prose)]
    if gaps:
        notes.append("Gap markers for the writer to fill: %s" % ", ".join(gaps[:5]))
    return notes


def _id_key(i: str):
    return (i[0], int(i[1:]) if i[1:].isdigit() else 0)


# ---------------------------------------------------------------------------
# Metrics and voice profile
# ---------------------------------------------------------------------------

_CONTRACTION_RE = re.compile(
    r"\b\w+n['’]t\b|\b\w+['’](?:re|ve|ll|d|m)\b"
    r"|\b(?:it|he|she|that|there|here|what|who|where|how|let|this)['’]s\b",
    re.IGNORECASE,
)
# "I" is always a capital and "US" is usually the country, so only the other
# pronouns ignore case.
_FIRST_PERSON = re.compile(r"\bI\b|\b(?i:me|my|mine|myself|we|our|ours|ourselves)\b|\b[Uu]s\b")
_SECOND_PERSON = re.compile(r"\b(?:you|your|yours|yourself|yourselves)\b", re.IGNORECASE)
_HEDGES = re.compile(
    r"\b(?:I\s+think|I\s+guess|I\s+suspect|I\s+suppose|I\s+reckon|I['’]m\s+not\s+sure|probably|maybe|perhaps"
    r"|sort\s+of|kind\s+of|a\s+bit|seems?|seemed|likely|unlikely|possibly|might|tends?\s+to|roughly)\b",
    re.IGNORECASE,
)
_STANCE = re.compile(
    r"\b(?:really|just|actually|very|pretty|quite|totally|definitely|of\s+course|surely|honestly|frankly)\b",
    re.IGNORECASE,
)
_LIST_LINE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")


def _per(n: int, d: int, scale: int = 100) -> float:
    return round(scale * n / d, 2) if d else 0.0


def _cv(values: list):
    if len(values) < 2:
        return None
    mean = statistics.mean(values)
    return round(statistics.pstdev(values) / mean, 2) if mean else None


def _is_running_prose(para: str) -> bool:
    """False for a paragraph that is mostly a list or a table."""
    lines = [l for l in para.split("\n") if l.strip()]
    return sum(1 for l in lines if _LIST_LINE.match(l) or l.lstrip().startswith("|")) * 2 < len(lines)


def _repeated_openers(blocks: list) -> list:
    """Runs of sentences that start alike. blocks holds the sentences of each
    paragraph of running prose."""
    found = []
    for sents in blocks:
        run_word, run, first = None, 0, ""
        for sent in sents:
            w = _WORD_RE.search(sent).group().lower()
            if w == run_word:
                run += 1
            else:
                if run >= _run_needed(run_word):
                    found.append((run_word, first))
                run_word, run, first = w, 1, sent
        if run >= _run_needed(run_word):
            found.append((run_word, first))
    return found


def _run_needed(word) -> int:
    # Personal writing often runs "I ... I ... I", so pronouns and articles
    # need a longer run before it is worth a look.
    return 5 if word in {"i", "we", "he", "she", "it", "they", "you", "the", "a"} else 3


def style_metrics(prose: str) -> dict:
    return _style(prose)[0]


def _style(prose: str) -> tuple[dict, list, str]:
    paras = [para for _, para in paragraphs(prose)]
    blocks = [_block_sentences(para) for para in paras]
    sents = [s for block in blocks for s in block]
    body = " ".join(sents)
    sent_words = [words(s) for s in sents]
    lens = [len(ws) for ws in sent_words]
    wlist = [w for ws in sent_words for w in ws]
    wc = len(wlist)
    letters = [len(w) for w in wlist if not w[0].isdigit()]
    # "em_dashes" keeps its name in the JSON output, but it counts every
    # dash that _DASH_RE finds: em dashes and "--" used as one.
    em = len(_DASH_RE.findall(prose)) if "—" in prose or "--" in prose else 0
    en_hinge = len(re.findall(r"(?<!\d)\s–\s(?!\d)", prose))
    running = [(para, block) for para, block in zip(paras, blocks) if block and _is_running_prose(para)]
    para_words = [len(words(para)) for para, _ in running]
    # A dash for R4 is the same as a dash for R5, so "--" counts in both.
    # Count the dashes in the prose, not in the joined sentences, so a
    # "-- Dan" sign-off on its own line counts for neither rule.
    varied = len(re.findall(r"[;()?!–]|:(?!//)", body)) + em
    mean = statistics.mean(lens) if lens else 0.0
    metrics = {
        "words": wc,
        "sentences": len(lens),
        "paragraphs": len(para_words),
        "sentence_mean": round(mean, 1),
        "sentence_median": round(statistics.median(lens), 1) if lens else 0.0,
        "sentence_cv": _cv(lens),
        "short_sentence_share": round(sum(1 for n in lens if n < 8) / len(lens), 2) if lens else 0.0,
        "long_sentence_share": round(sum(1 for n in lens if n > 30) / len(lens), 2) if lens else 0.0,
        "paragraph_cv": _cv(para_words),
        "mean_word_length": round(statistics.mean(letters), 2) if letters else 0.0,
        "em_dashes": em,
        "en_dash_hinges": en_hinge,
        "em_dashes_per_1000": round(1000 * em / wc, 1) if wc else 0.0,
        "varied_punctuation": varied,
        "emoji": len(_EMOJI_RE.findall(prose)),
        "repeated_openers": _repeated_openers([block for _, block in running]),
    }
    return metrics, sents, body


def profile(text: str) -> dict:
    return _profile(*_style(prepare(text).prose))


def _profile(m: dict, sents: list, body: str) -> dict:
    wc = m["words"] or 1
    sc = m["sentences"] or 1
    m.update(
        {
            "contractions_per_100w": _per(len(_CONTRACTION_RE.findall(body)), wc),
            "first_person_per_100w": _per(len(_FIRST_PERSON.findall(body)), wc),
            "second_person_per_100w": _per(len(_SECOND_PERSON.findall(body)), wc),
            "hedges_per_100w": _per(len(_HEDGES.findall(body)), wc),
            "stance_words_per_100w": _per(len(_STANCE.findall(body)), wc),
            "questions_per_100s": _per(body.count("?"), sc),
            "exclamations_per_100s": _per(body.count("!"), sc),
            "parentheses_per_100s": _per(body.count("("), sc),
            "semicolons_per_100s": _per(body.count(";"), sc),
            "colons_per_100s": _per(len(re.findall(r":(?!//)", body)), sc),
            "openers": _openers(sents),
        }
    )
    return m


def _openers(sents: list) -> dict:
    kinds = {"pronoun": 0, "conjunction": 0, "article": 0, "other": 0}
    for s in sents:
        w = (words(s)[:1] or [""])[0].lower()
        if w in {"i", "we", "you", "he", "she", "it", "they", "this", "that", "these", "those"}:
            kinds["pronoun"] += 1
        elif w in {"and", "but", "so", "or", "yet", "because"}:
            kinds["conjunction"] += 1
        elif w in {"the", "a", "an"}:
            kinds["article"] += 1
        else:
            kinds["other"] += 1
    n = len(sents) or 1
    return {k: round(v / n, 2) for k, v in kinds.items()}


# ---------------------------------------------------------------------------
# Compare: voice drift and fact preservation
# ---------------------------------------------------------------------------

# Measures that move together when an edit pulls a writer towards model house
# style: fewer contractions, first person, hedges and stance words, and longer
# words. "any" means a big move in either direction is worth a look.
DRIFT_KEYS = [
    ("contractions_per_100w", "down"),
    ("first_person_per_100w", "down"),
    ("hedges_per_100w", "down"),
    ("stance_words_per_100w", "down"),
    ("mean_word_length", "up"),
    ("sentence_mean", "any"),
    ("questions_per_100s", "any"),
    ("exclamations_per_100s", "any"),
    ("parentheses_per_100s", "any"),
]

# -- Fact extraction --

_MONTHS = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?"
    r"|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
_FULL_MONTHS = (
    "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
    "November", "December",
)
_MONTH_NUM = {m[:3].lower(): i + 1 for i, m in enumerate(_FULL_MONTHS)}
_DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_DAYS = "(?:" + "|".join(_DAY_NAMES) + ")"
# A month with no day or year counts as a date only in a date context: after
# a word such as "in", "by" or "since" ("It ships in March"), after another
# month ("March and April"), or at the start of a sentence or list item ("-
# May: launch"). Elsewhere it is usually a name ("Ask June", "Brian May").
_DATE_PREP_RE = re.compile(
    r"(?:\b(?:in|on|by|since|until|till|from|during|last|next|this|early|late|mid|before|after|of|for"
    r"|between|through|throughout|around)[\s-]+"
    r"|\b" + _MONTHS + r"\b,?\s+(?:and|or|to|through|until|till)\s+"
    r"|\b" + _MONTHS + r"\b\s*(?:,|-|–|to)\s*)$",
    re.IGNORECASE,
)
# At the start of a sentence, "May" before one of these words is the verb
# ("May I ask"), and "March" before one of these is the verb too.
_MONTH_VERB_NEXT = {
    "May": {"i", "we", "you", "they", "he", "she", "it", "the", "this", "that", "these", "those", "all",
            "your", "our", "his", "her", "their", "its", "god", "everyone"},
    "March": {"forward", "forwards", "on", "onward", "onwards", "ahead", "in", "into", "out", "to", "through",
              "past", "with", "along", "up", "down", "back", "off", "together", "toward", "towards", "across"},
}
_ORD = r"(?:st|nd|rd|th)?"
_YEAR = r"(?:,?\s+(\d{4})\b)?"
# Each form of date has its own groups, so dates compare by value: "4 March",
# "4th March" and "March 4" are one date, and so are "March 4, 2026" and "4
# March 2026". A month with no day ("March", "March 2025") is a date too.
# The lookahead only makes it fast: most words cannot start a date.
_DATE_PATTERN = (
    r"\b(?=[\dQ" + "".join({m[0] for m in _FULL_MONTHS}) + r"]|(?i:[" + "".join({d[0] for d in _DAY_NAMES}) + r"]))"
    r"(?:(\d{1,2})(?:" + _ORD + r"\s+|(?:st|nd|rd|th)\s+of\s+)(" + _MONTHS + r")\b" + _YEAR  # 1 day, 2 month, 3 year
    + r"|(" + _MONTHS + r")\s+(\d{1,2})" + _ORD + r"\b" + _YEAR  # 4 month, 5 day, 6 year
    + r"|(" + _MONTHS + r")\b" + _YEAR  # 7 month, 8 year
    + r"|((?i:" + _DAYS + r"s?))\b"  # 9 weekday, in any case: no other word is spelt so
    + r"|Q([1-4])(?:\s+(\d{4}))?\b"  # 10 quarter, 11 year
    + r"|(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b"  # 12 year, 13 month, 14 day
    # Other slashed dates are kept as written, so a day and month swap shows up.
    + r"|(\d{1,2}/\d{1,2}/\d{2,4})\b)"  # 15
)
_DATE_RE = re.compile(_DATE_PATTERN)
# To decide whether a date is still there, any case will do: a proofread
# that capitalises "tuesday" has not added a date.
_DATE_RE_ANY_CASE = re.compile(_DATE_PATTERN, re.IGNORECASE)
_CURRENCY = r"(?:US\$|(?:AU|NZ|HK|CA|A|C|S|R)\$|[$£€¥₹])"
# Units of measure. The unit is part of the fact, so "100GB" to "100TB", or
# "5 ms" to "5 s", is a change. "m" and "b" are left to the scale words
# below, because "5m" can be five million or five metres.
_MEASURE = (
    r"(?:(?:[kmgtp]i?b(?:ps)?|bytes?|ns|[µμ]s|ms|msecs?|milliseconds?|secs?|seconds?|s|mins?|minutes?"
    r"|hrs?|hours?|h|days?|weeks?|wks?|months?|years?|yrs?|mm|cm|km|kilomet(?:re|er)s?|met(?:re|er)s?"
    r"|ft|feet|foot|miles?|mg|kg|g|grams?|kilograms?|lbs?|oz|tonnes?|[kmg]?hz|kwh|kw|mah|px|fps|rpm|dpi)\b"
    r"|°[cf]\b)"
)
# A number keeps its sign, currency, scale and unit in its key, so "$5
# million" and "$5 billion", or "9am" and "9pm", do not compare as equal.
# _number_info decides whether a minus sign after a number and a space is a
# range dash ("5 -10 days") or a sign ("2024 -5%"). A unit of two or more
# letters may follow a hyphen: "7-day".
_NUMBER_RE = re.compile(
    r"(?<![\w.])(?:([-−])(?=" + _CURRENCY + r"|\.?\d))?(" + _CURRENCY + r")?(\d[\d,]*(?:\.\d+)?|\.\d+)"
    r"(\s?(?:%|per\s?cent\b|percent\b|thousand\b|million\b|billion\b|trillion\b|bn\b|tn\b"
    r"|a\.m\.|p\.m\.|am\b|pm\b|" + _MEASURE + r"|k\b|m\b|b\b)|-(?=[a-z]{2})" + _MEASURE + r")?",
    re.IGNORECASE,
)
# A clock time is one fact: "9:30am" is read whole, and "10am", "10 a.m."
# and "10:00" are the same time.
_TIME_RE = re.compile(
    r"(?<![\w.:])(\d{1,2}):([0-5]\d)(?::([0-5]\d))?(?:\s?(am|pm|a\.m\.|p\.m\.)(?!\w)|(?![\w:]))",
    re.IGNORECASE,
)
# "50 euros" is "€50". "Pounds" can also be a weight, but a number with no
# currency still matches one with a currency, so "5 pounds" keeps "5 lb".
# A symbol may come after the number too, "50€" or "50 €", but not when it
# belongs to the next one: "5 $10 vouchers".
_CURRENCY_AFTER_RE = re.compile(
    r"(?:\s|-)(?:US\s)?(dollar|euro|pound|yen|rupee)s?\b|\s?(" + _CURRENCY + r")(?!\.?\d)", re.IGNORECASE
)
_CURRENCY_WORDS = {"dollar": "$", "euro": "€", "pound": "£", "yen": "¥", "rupee": "₹"}
_SCALE = {"thousand": 3, "k": 3, "million": 6, "m": 6, "billion": 9, "bn": 9, "b": 9, "trillion": 12, "tn": 12}
_UNIT_ALIAS = {
    "msec": "ms", "msecs": "ms", "millisecond": "ms", "milliseconds": "ms", "μs": "µs",
    "sec": "s", "secs": "s", "second": "s", "seconds": "s", "mins": "min", "minute": "min", "minutes": "min",
    "hr": "h", "hrs": "h", "hour": "h", "hours": "h", "days": "day", "weeks": "week", "wk": "week",
    "wks": "week", "months": "month", "years": "year", "yr": "year", "yrs": "year",
    "kilometre": "km", "kilometres": "km", "kilometer": "km", "kilometers": "km", "metres": "metre",
    "meter": "metre", "meters": "metre", "feet": "ft", "foot": "ft", "mile": "mi", "miles": "mi",
    "gram": "g", "grams": "g", "kilogram": "kg", "kilograms": "kg", "lbs": "lb", "tonnes": "tonne",
    "byte": "B", "bytes": "B",
}
_SMALL_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_TENS_WORDS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_SCALE_WORDS = {"thousand": 3, "million": 6, "billion": 9, "trillion": 12}
_NUMBER_WORDS = {**_SMALL_WORDS, **_TENS_WORDS, "hundred": 100, "dozen": 12, **{w: 10**e for w, e in _SCALE_WORDS.items()}}
_NW = "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True))
# A run of number words, such as "two hundred and fifty" or "twenty-five".
# Each word needs a separator before it, so the run cannot backtrack badly.
_NUMBER_WORD_RE = re.compile(r"\b(?:%s)\b(?:(?:[\s-]+and\s+|[\s-]+)(?:%s)\b)*" % (_NW, _NW), re.IGNORECASE)
_UNIT_AFTER_WORDS_RE = re.compile(
    r"(?:\s(%|per\s?cent\b|percent\b|" + _MEASURE + r")|-(?=[a-z]{2})(" + _MEASURE + r"))", re.IGNORECASE
)
_LINK_RE = re.compile(r"https?://[^\s<>\"\[\]`]+")
_WWW_RE = re.compile(r"(?<![A-Za-z0-9/.@-])www\.\w[^\s<>\"\[\]`]*", re.IGNORECASE)
# The last part of the domain has letters only, so "react@18.2.0" is not an
# address, and nor is the image name "icon@2x.png". An underscore at either
# end is emphasis: "_jane@example.org_".
_EMAIL_RE = re.compile(
    r"(?<![^\W_])(?<![.+%-])[^\W_][\w.+%-]{0,63}@(?!\d+x\.)(?:(?:[^\W_]|-)+\.)+[^\W\d_]{2,}(?![^\W_]|-)"
)
# The target of an inline link or image: [text](./guide.md "title"). Brackets
# with prose after them, "[sic](as written)", are not a link.
_LINK_TARGET_RE = re.compile(r"\]\([ \t]*(<[^<>\n]+>|(?:[^\s()<>]|\([^\s()]*\))+)(?=[ \t]*\)|[ \t]+[\"'(])")
_CODE_RE = re.compile(r"`([^`\n]+)`")
_VERSION_RE = re.compile(r"\bv?\d+\.\d+(?:\.\d+)+\b|\bv\d+(?:\.\d+)?\b")
# A decimal after one of these words is a version, so "Python 3.1" and
# "Python 3.10" differ. Words that are also plain English ("Go", "Rust")
# count only when they do not open the sentence.
_VERSION_WORDS = {"version", "ver", "release", "build", "v"}
_PRODUCT_WORDS = {
    "Python", "Node", "Node.js", "iOS", "iPadOS", "Android", "macOS", "Ubuntu", "Debian", "Fedora", "Java",
    "PHP", "Perl", "Postgres", "PostgreSQL", "MySQL", "SQLite", "Django", "Kubernetes", "Docker", "TypeScript",
    "Kotlin", "Swift", "Scala", "Elixir", "Erlang", "Haskell", "Terraform", "npm", "pip", "Chrome", "Firefox",
}
_PLAIN_PRODUCT_WORDS = {"Go", "Rust", "Ruby", "Rails", "React", "Windows", "Angular", "Vue"}
# A version token in the other text, read once: "v3.10.2" and "3.10.2" are
# the same version, and "3.1" is not kept by "3.10".
# "version 2" keeps "v2", and "v2" keeps "version 2".
_VERSION_NAMED_RE = re.compile(r"\bversion\s+$", re.IGNORECASE)
_VERSION_TOKEN_RE = re.compile(r"(?<![\w.])v?(\d+(?:\.\d+)*)(?!\w|\.\d)")
# Latin, Greek and Cyrillic letters count as letters, so "José García",
# "Zoë" and "Иван Петров" are names too. sentences() keeps only sentences with
# a Latin word or a digit in them, so a sentence written wholly in another
# script is not checked for names.
_LETTER_RANGES = [range(0xC0, 0x250), range(0x370, 0x400), range(0x400, 0x530)]
_UP = "A-Z" + "".join(c for r in _LETTER_RANGES for c in map(chr, r) if c.isupper())
_LO = "a-z" + "".join(c for r in _LETTER_RANGES for c in map(chr, r) if c.islower())
_AL = _UP + _LO + "0-9"
_NAME_RE = re.compile(
    r"(?<!\w)[%s]+[%s][%s]*(?:[ -][%s][%s]+)*(?!\w)|\b[A-Z]{2,}[0-9]*\b"
    % (_UP, _LO + "0-9", _AL, _UP, _AL)
)
# A label ("Quick Update:", "**Action Items:**") or a sign-off ("Kind
# Regards,") ends in one of these words and then a colon or comma. A name
# before a colon or comma does not: "Sam Jones: please review".
_LABEL_WORDS = {
    "Regards", "Wishes", "Thanks", "Cheers", "Update", "Updates", "Items", "Steps", "Notes", "Summary",
    "Agenda", "Status", "Questions", "Takeaways", "Blockers", "Decisions",
}
_LABEL_END_RE = re.compile(r"(?:\*\*|__|[*_])?[ \t]*[:,]")
# Whom a greeting is to, when that is not a name: "Hi Team", "Dear Sir".
_GREETINGS = {"hi", "hey", "hello", "dear"}
_GREETING_TARGETS = {"Team", "All", "Everyone", "Folks", "There", "Sir", "Madam", "World"}
# What may come before the first word of a sentence: quote marks, brackets,
# emphasis, block quote and heading marks, list markers and task boxes.
_START_PREFIX_RE = re.compile(r"(?:[\s>\"'“”‘’(*_~#]|\[[ xX]\]|[-+]\s|\d+[.)]\s)*")
_HEADING_TEXT_RE = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+(.*)$", re.MULTILINE)
_COMMON_CAPS = {
    "I", "The", "A", "An", "This", "That", "It", "We", "You", "They", "He", "She", "If", "In", "On",
    "At", "For", "And", "But", "So", "Or", "To", "Our", "My", "Your", "Its", "Their", "There", "Here",
    "What", "When", "Where", "Why", "How", "Who", "Please", "Thanks", "Hi", "Hello", "Dear", "Yes", "No",
    "OK", "AI", "FAQ", "PS", "TL", "DR", "TLDR", "UK", "US", "EU", "AM", "PM",
}


# Common words that start sentences. A capitalised run of words at the start
# of a sentence whose first word is not on this list is treated as a possible
# new name ("Acme Corp signed"). A single capitalised first word is not, so
# compare does not see a one-word name such as "Sarah" there.
_COMMON_OPENERS = set(
    """a about above after again against all also although always an and another any anyone anything are as
    at be because before being below best better between both but by can could did do does doing done down
    during each either even every everyone everything few first for from further get gets getting give go
    going had has have having he her here hers him his how however i if in instead into is it its just keep
    last later let like make many may maybe me more most much must my never next no none nor not nothing now
    of off often on once one only or other others our out over own perhaps please rather read run see she
    should since so some someone something soon start still such take than thank thanks that the their them
    then there these they this those though through to today together tomorrow too try two under unless until
    up us use used using very was we well were what whatever when where whether which while who whoever why
    will with within without would yes yesterday yet you your yours open log click select choose set check
    add remove update install note see sign send ask call email write hi hey hello dear""".split()
)


def _norm_quotes(text: str) -> str:
    return (
        text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
        .replace(" ", " ")
    )


# When a pattern ignores case, "s" and "i" match these letters too, and lower()
# does not turn them into "s" and "i".
_ODD_CASE = str.maketrans("ſİı", "sii")


def _low(text: str) -> str:
    """text in lower case, to look up what a pattern matched in any case."""
    return text.translate(_ODD_CASE).lower()


def _plain(value: decimal.Decimal) -> str:
    """Exact digits with no trailing zeros, at any length."""
    with decimal.localcontext() as ctx:
        ctx.prec = max(28, len(value.as_tuple().digits) + 16)
        return format(value.normalize(), "f")


def _scaled(value: decimal.Decimal, unit: str) -> decimal.Decimal:
    with decimal.localcontext() as ctx:
        ctx.prec = len(value.as_tuple().digits) + 16
        return value.scaleb(_SCALE[unit])


# Underscores that open or close emphasis, as in "_20_" and "__Sarah Jones__".
# Those inside a word, such as "snake_case", stay.
_UNDERSCORES_RE = re.compile(r"(?<!\w)_{1,3}(?=[^\s_])|(?<=[^\s_])_{1,3}(?!\w)")


_CODE_OR_UNDERSCORES_RE = re.compile(r"(`[^`\n]+`)|" + _UNDERSCORES_RE.pattern)


def _mask_underscores(text: str) -> str:
    """text with spaces for emphasis underscores, but not those in inline
    code. An underscore counts as part of a word, so the patterns for facts
    do not see "_20_"."""
    return _CODE_OR_UNDERSCORES_RE.sub(lambda m: m.group(1) or " " * len(m.group(0)), text) if "_" in text else text


_EMPHASIS_RE = re.compile(r"`[^`\n]+`|\n[ \t]*\n|" + _UNDERSCORES_RE.pattern)


def _mask_emphasis(text: str) -> str:
    """_mask_underscores, but an underscore with no partner in its paragraph
    stays: "_make_" keeps the code `make`, and "_id" does not keep `id`."""
    if "_" not in text:
        return text
    spans, opened = [], []
    for m in _EMPHASIS_RE.finditer(text):
        start, end = m.span()
        if text[start] == "\n":
            opened = []
        elif text[start] == "_":
            # Between two punctuation marks, as in "_Done!_.", a run can open
            # or close. One run can close several: "_see __this___".
            if not text[max(0, start - 1)].isspace():
                while opened and start < end:
                    left, right = opened.pop()
                    size = min(right - left, end - start)
                    spans += [(right - size, right), (start, start + size)]
                    start += size
                    if left < right - size:
                        opened.append((left, right - size))
            if start < end < len(text) and not text[end].isspace():
                opened.append((start, end))
    out, done = [], 0
    for start, end in sorted(spans):
        out += [text[done:start], " " * (end - start)]
        done = end
    return "".join(out) + text[done:]


def _fact_prep(text: str) -> Prepared:
    """Text as compare reads it for facts: straight quotes, and NFC, so a
    name typed with combining accents matches the same name typed whole."""
    return prepare(unicodedata.normalize("NFC", _norm_quotes(text)), keep_quotes=True)


def _at_sentence_start(text: str, i: int) -> bool:
    j = i
    while j > 0 and text[j - 1] in " \t\"'(*_>#[]-+":
        j -= 1
    return j == 0 or text[j - 1] in ".!?:|\n"


def _year(digits):
    return int(digits) if digits else None


def _bare_month_is_date(text: str, start: int, end: int) -> bool:
    """A month with no day or year, at text[start:end], is a date only when
    spelt out in full, capitalised, and in a date context (see
    _DATE_PREP_RE). At the start of a sentence it is a date unless a name
    ("April Jones said") or a verb ("May I ask", "March on") reads better."""
    word = text[start:end]
    if word not in _FULL_MONTHS:
        return False
    if _DATE_PREP_RE.search(text, max(0, start - 40), start):
        return True
    if not _at_sentence_start(text, start):
        return False
    nxt = re.match(r"[ \t]+([^\W\d_][\w'’]*)", text[end : end + 40])
    if nxt:
        w = nxt.group(1)
        if w[0].isupper() or w.lower() in _MONTH_VERB_NEXT.get(word, ()):
            return False
    return True


def _date_matches(text: str, loose: bool = False):
    """(match, key) for each date in text.

    The key is ("d", day, month, year) for a calendar date, with None for
    a part the text leaves out, ("w", day) for a weekday, ("q", quarter,
    year) for a quarter, and ("s", text) for a slashed date. loose reads
    any case and takes a capitalised month with no day in any context: it
    decides whether a date is still there, not whether one is new.
    """
    for m in (_DATE_RE_ANY_CASE if loose else _DATE_RE).finditer(text):
        g = m.groups()
        if g[1]:
            key = ("d", int(g[0]), _MONTH_NUM[_low(g[1][:3])], _year(g[2]))
        elif g[3]:
            key = ("d", int(g[4]), _MONTH_NUM[_low(g[3][:3])], _year(g[5]))
        elif g[6]:
            word = g[6]
            if not g[7]:
                # A month alone must be spelt out and capitalised: "Jan" may
                # be a name, and "march" and "may" are verbs.
                if loose:
                    if word not in _FULL_MONTHS:
                        continue
                elif not _bare_month_is_date(text, m.start(7), m.end(7)):
                    continue
            key = ("d", None, _MONTH_NUM[_low(word[:3])], _year(g[7]))
        elif g[8]:
            key = ("w", _low(g[8]))
        elif g[9]:
            key = ("q", int(g[9]), _year(g[10]))
        elif g[11]:
            y, mo, d = int(g[11]), int(g[12]), int(g[13])
            key = ("d", d, mo, y) if 1 <= mo <= 12 and 1 <= d <= 31 else ("s", m.group(0))
        else:
            key = ("s", m.group(0))
        yield m, key


def _date_facts(text: str, loose: bool = False) -> dict:
    """Map each date's value (see _date_matches) to the first way the text
    wrote it."""
    out = {}
    for m, key in _date_matches(text, loose):
        out.setdefault(key, m.group(0))
    return out


def _date_masks(keys) -> set:
    """Each date key with any of its parts left out, so a date with less
    detail is found by set lookup: "March" is kept by "4 March", but "4
    March 2025" is not kept by "4 March"."""
    out = set()
    for k in keys:
        for mask in itertools.product((False, True), repeat=len(k) - 1):
            out.add((k[0],) + tuple(None if hide else x for hide, x in zip(mask, k[1:])))
    return out


def _measure_unit(unit: str) -> str:
    low = _low(unit)
    m = re.fullmatch(r"([kmgtp])(i?)b(ps)?", low)
    if m:
        if m.group(3):
            # "Mbps" is megabits and "MBps" megabytes a second; all lower
            # case is read as bits, as it usually means.
            b = unit[-3]
            return m.group(1).upper() + m.group(2) + ("Bps" if b == "B" else "bps")
        # "Gb" is gigabits and "GB" gigabytes; all lower case is read as bytes.
        bits = unit.endswith("b") and unit != low
        return m.group(1).upper() + m.group(2) + ("b" if bits else "B")
    low = low.replace("μ", "µ")
    return _UNIT_ALIAS.get(low, low)


def _number_key(sign, cur, digits: str, unit, versioned: bool = False) -> tuple:
    """(key, currency, forms, unit) for one number.

    The key is what the report shows a difference by. forms are the bare
    quantities it may stand for: "5m" with no currency is five metres or
    minutes, or five million, so it has two. unit is a unit of measure, such
    as "ms" or "GB"; scale words and percent are part of the forms instead.
    """
    try:
        value = decimal.Decimal(digits.replace(",", ""))
    except decimal.InvalidOperation:
        return "", "", frozenset(), ""
    sign = "-" if sign else ""
    cur = (cur or "").upper()
    if cur == "US$":
        cur = "$"
    raw_unit = (unit or "").strip().lstrip("-")
    u = re.sub(r"\s+", "", _low(raw_unit)).replace(".", "")
    forms, measure = set(), ""
    if u in ("%", "percent"):
        bare = sign + _plain(value) + "%"
    elif u in ("am", "pm"):
        if value == value.to_integral_value() and 1 <= value <= 12:
            bare = "%02d:00" % (int(value) % 12 + (12 if u == "pm" else 0))
        else:
            bare = sign + _plain(value) + u
    elif u in ("m", "b") and not cur:
        bare = sign + _plain(value) + u
        forms.add(sign + _plain(_scaled(value, u)))
    elif u in _SCALE:
        bare = sign + _plain(_scaled(value, u))
    else:
        measure = _measure_unit(raw_unit) if u else ""
        bare = sign + _plain(value)
    forms.add(bare)
    if "." in digits and not u and not cur:
        # "2.5" and "2.50" are one number, but "Python 3.1" and "Python
        # 3.10" are two versions: a number written after a product name or
        # "version" matches only its own digits.
        literal = "v" + sign + digits.replace(",", "")
        forms.add(literal)
        if versioned:
            forms.discard(bare)
            bare = literal
    key = cur + bare + ("|" + measure if measure else "")
    if measure and bare == "1" and not cur:
        forms.add("a|" + measure)  # "one hour" and "an hour"; see _number_info
    if cur and bare == "1":
        forms.add("a|" + cur)  # "one dollar" and "a dollar"
    return key, cur, frozenset(forms), measure


def _versioned(text: str, start: int) -> bool:
    """The number at start follows a word such as "version" or a product
    name in _PRODUCT_WORDS: "Python 3.10", "iOS 17.0". Any other capitalised
    word does not make a version: "Rated 4.0", "EPS 2.50"."""
    lo = max(0, start - 40)
    m = re.search(r"([A-Za-z][\w+#.-]*)\s+$", text[lo:start])
    if not m:
        return False
    w = m.group(1)
    if w.lower() in _VERSION_WORDS or w in _PRODUCT_WORDS:
        return True
    return w in _PLAIN_PRODUCT_WORDS and not _at_sentence_start(text, lo + m.start(1))


def _word_numbers(text: str, start: int, end: int) -> list:
    """(value, start, end, weak) for each number in a run of number words.

    "two hundred and fifty" is one number; "five six" is two. "one" or
    "zero" alone is weak: it can keep a "1" from looking lost, but it is too
    often not a number ("one of the", "no one") to count as a fact itself.
    _number_info makes it strong again when a unit follows ("one year"),
    unless the two make an idiom (see _one_unit_is_fact).
    """
    toks = [(_low(t.group(0)), start + t.start(), start + t.end()) for t in re.finditer(r"[^\W\d_]+", text[start:end])]
    out, i = [], 0
    while i < len(toks):
        if toks[i][0] == "and":
            i += 1
            continue
        total = cur = 0
        last = last_scale = None
        j = i
        while j < len(toks):
            w = toks[j][0]
            if w == "and":
                nxt = toks[j + 1][0] if j + 1 < len(toks) else ""
                if last in ("hundred", "scale") and (nxt in _SMALL_WORDS or nxt in _TENS_WORDS):
                    last = "and"
                    j += 1
                    continue
                break
            if w in _SMALL_WORDS and 1 <= _SMALL_WORDS[w] <= 9:
                if last not in (None, "tens", "hundred", "scale", "and"):
                    break
                cur += _SMALL_WORDS[w]
                last = "small"
            elif w in _SMALL_WORDS or w in _TENS_WORDS:
                if last not in (None, "hundred", "scale", "and"):
                    break
                cur += _SMALL_WORDS.get(w) or _TENS_WORDS.get(w, 0)
                last = "tens" if w in _TENS_WORDS else "teen"
            elif w == "hundred":
                if last is None:
                    cur = 100
                elif last in ("small", "teen", "tens") and cur < 100:
                    cur *= 100
                else:
                    break
                last = "hundred"
            elif w == "dozen":
                if last is None:
                    cur = 12
                elif last in ("small", "teen"):
                    cur *= 12
                else:
                    break
                last = "dozen"
            else:  # thousand, million, billion, trillion
                e = _SCALE_WORDS[w]
                if last not in (None, "small", "teen", "tens", "hundred", "dozen") or (
                    last_scale is not None and e >= last_scale
                ):
                    break
                total += (cur if last is not None else 1) * 10**e
                cur, last, last_scale = 0, "scale", e
            j += 1
        # Any word but "and" can start a number, so j is past i here.
        weak = j - i == 1 and toks[i][0] in ("one", "zero")
        out.append((total + cur, toks[i][1], toks[j - 1][2], weak))
        i = j
    return out


# One number: the text as written, its currency, forms, unit, weak, offer
# and parts. forms are the bare quantities it may stand for (see
# _number_key). weak is False for a fact, True for a number that is not
# reported itself but keeps another from looking lost ("one", the year of a
# date), and "date" for a day inside a date, which is neither. offer is
# extra forms that keep another number ("2:15" keeps "2" and "15"); parts
# are forms that together keep this one ("2 to 15" keeps "2:15").
_Num = collections.namedtuple("_Num", "text cur forms unit weak offer parts", defaults=(False, frozenset(), ()))


_WEAK_RANK = {False: 0, True: 1, "date": 2}


def _join_num(a: _Num, b: _Num) -> _Num:
    """Two writings of one number key: keep the stronger, with every form
    of both, so "2.5" and "2.50" both match whatever either one matches."""
    best = a if _WEAK_RANK[a.weak] <= _WEAK_RANK[b.weak] else b
    parts = a.parts if a.parts == b.parts else ()
    return best._replace(forms=a.forms | b.forms, offer=a.offer | b.offer, parts=parts)


def _currency_after(text: str, end: int, symbol, unit) -> tuple:
    """(symbol, end) for a number that ends at end. With no symbol of its own
    and no unit but a scale, the number takes the currency that follows:
    "50 euros", "5 million dollars", "50€"."""
    if not symbol and (not unit or _low(unit.strip()) in _SCALE):
        m = _CURRENCY_AFTER_RE.match(text, end)
        if m:
            return m.group(2) or _CURRENCY_WORDS[_low(m.group(1))], m.end()
    return symbol, end


def _number_info(text: str, date_spans: tuple = ()) -> dict:
    """Map each number key to a _Num.

    A number inside one of date_spans is weak: the date is the fact, so "4
    March" to "5 March" is one changed date, not a changed number as well.
    A day in a date does not keep a plain number ("12 staff on 12 May" to
    "staff on 12 May" loses "12"), but a year does ("in 2025" and "in March
    2025").
    """
    out = {}
    starts, ends = [], []
    d_starts = [s for s, _ in date_spans]

    def put(key: str, num: _Num, pos: int) -> None:
        i = bisect.bisect_right(d_starts, pos) - 1
        if i >= 0 and pos < date_spans[i][1]:
            year = re.fullmatch(r"[12]\d{3}", key) is not None
            num = num._replace(weak=True if year else "date")
        out[key] = _join_num(out[key], num) if key in out else num

    for m in _TIME_RE.finditer(text):
        h, mi, ampm = int(m.group(1)), int(m.group(2)), (m.group(4) or "").replace(".", "").lower()
        if ampm and 1 <= h <= 12:
            h = h % 12 + (12 if ampm == "pm" else 0)
        if (ampm and h > 23) or h > 24:
            continue
        key = "%02d:%02d" % (h, mi) + (":" + m.group(3) if m.group(3) else "")
        forms, parts = {key}, ()
        if not ampm and not m.group(3):
            # With no am or pm, "2:15" may be a score or a verse ("John
            # 3:16"), so it is kept by its hour and minute written apart,
            # and "meet at 10" and "meet at 10:00" are one time. These parts
            # are offered, not forms: see _number_index.
            parts = (str(h),) if mi == 0 else (str(h), str(mi))
        put(key, _Num(m.group(0).strip(), "", frozenset(forms), "", False, frozenset(parts), parts), m.start())
        starts.append(m.start())
        ends.append(m.end())

    def covered(pos: int) -> bool:
        i = bisect.bisect_right(starts, pos) - 1
        return i >= 0 and pos < ends[i]

    spans = []
    prev = None
    for m in _NUMBER_RE.finditer(text):
        if covered(m.start()):
            prev = None
            continue
        # "3.10" in "3.10.2" is part of a version, which is compared whole.
        if text.startswith(".", m.end()) and text[m.end() + 1 : m.end() + 2].isdigit():
            prev = None
            continue
        sign, unit = m.group(1), m.group(4)
        if sign and prev is not None and _is_range(text, prev, m):
            sign = None
        prev = m
        symbol, end = _currency_after(text, m.end(), m.group(2), unit)
        versioned = "." in m.group(3) and not symbol and not unit and _versioned(text, m.start())
        key, cur, forms, measure = _number_key(sign, symbol, m.group(3), unit, versioned)
        plain = m.group(3).isdigit() and not (sign or symbol or unit)
        if key and plain and _VERSION_NAMED_RE.search(text, max(0, m.start() - 12), m.start()):
            # "version 2" is "v2", and has its own key, so it neither keeps
            # nor is kept by the "2" of "2 servers".
            key, forms = "v" + m.group(3), frozenset({"v" + m.group(3)})
        if key:
            shown = text[m.start() : end].strip()
            if m.group(1) and not sign:
                shown = shown[1:]  # the dash of a range
            put(key, _Num(shown, cur, forms, measure), m.start())
            spans.append((m.start(), m.end()))
    # "v2" is not a number, but it keeps the "2" of "version 2".
    for m in re.finditer(r"(?<![\w.])v(\d+)(?![\w.])", text):
        put("v" + m.group(1), _Num(m.group(0), "", frozenset({m.group(0)}), "", True), m.start())
    # Times and numbers were found in two passes, so sort their spans together.
    spans = sorted(spans + list(zip(starts, ends)))
    starts[:], ends[:] = [s for s, _ in spans], [e for _, e in spans]
    for run in _NUMBER_WORD_RE.finditer(text):
        for value, s, e, weak in _word_numbers(text, run.start(), run.end()):
            # "5 thousand" was read above as one number.
            if covered(s):
                continue
            unit = ""
            u = _UNIT_AFTER_WORDS_RE.match(text, e)
            word_unit = u and (u.group(1) or u.group(2))
            if word_unit and (len(word_unit) > 1 or word_unit == "%"):
                unit, e = word_unit, u.end()
                if weak and _one_unit_is_fact(text, s, e):
                    weak = False
            symbol, e = _currency_after(text, e, None, unit)
            if symbol:
                weak = False  # "one dollar" is a price
            key, cur, forms, measure = _number_key(None, symbol, str(value), unit)
            if key:
                put(key, _Num(text[s:e], cur, forms, measure, weak), s)
    # "a year" and "an hour" keep "one year" and "one hour", but are not
    # facts of their own. Their only form is "a|year", so they keep no "1"
    # that has no unit: "1 server" is not kept by "a year".
    for m in re.finditer(r"\b(?:a|an)(?=\s)", text, re.IGNORECASE):
        u = _UNIT_AFTER_WORDS_RE.match(text, m.end())
        if u and u.group(1) and len(u.group(1)) > 1 and "%" not in u.group(1):
            measure = _measure_unit(u.group(1))
            put("a|" + measure, _Num(text[m.start() : u.end()], "", frozenset({"a|" + measure}), measure, True), m.start())
        symbol, end = _currency_after(text, m.end(), None, None)
        if symbol:
            put("a|" + symbol, _Num(text[m.start() : end], symbol, frozenset({"a|" + symbol}), "", True), m.start())
    return out


# Words before "one day" that make it a length of time: "lasts one day".
_DURATION_BEFORE_RE = re.compile(
    r"\b(?:for|in|within|after|every|per|lasts?|lasted|takes?|took|up\s+to)[ \t]+$", re.IGNORECASE
)
# Words before "one minute" or "one second" that make it an idiom: "give me
# one minute", "just one second".
_WAIT_BEFORE_RE = re.compile(r"\b(?:give\s+me|wait|just|hang\s+on|hold\s+on)[ \t]+$", re.IGNORECASE)


def _one_unit_is_fact(text: str, start: int, end: int) -> bool:
    """"one" and a unit, at text[start:end], is a fact ("The warranty is one
    year"), except in an idiom: "one day" with no word of duration before
    it ("We will get there one day"), and "one minute" or "one second"
    after "give me", "wait", "just", "hang on" or "hold on", or opening a
    sentence before a comma ("One second, I will check")."""
    phrase, before = text[start:end], text[max(0, start - 20) : start]
    if re.fullmatch(r"one\s+day", phrase, re.IGNORECASE):
        return _DURATION_BEFORE_RE.search(before) is not None
    if re.fullmatch(r"one\s+(?:minute|min|second|sec)", phrase, re.IGNORECASE):
        if text.startswith(",", end) and _at_sentence_start(text, start):
            return False
        return _WAIT_BEFORE_RE.search(before) is None
    return True


def _is_range(text: str, prev, m) -> bool:
    """A minus sign after a number and a space is a range dash ("5 -10
    days") when the first number is the smaller, in the same currency and
    unit, and neither is a percentage. Otherwise it is a sign: "2024 -5%",
    "3% -2%"."""
    if m.group(1) == "\u2212":
        return False  # a true minus sign, not a hyphen
    symbol, end = _currency_after(text, prev.end(), prev.group(2), prev.group(4))
    # A line break is not a range: "Step 1\n-5 points".
    if prev.end() == m.start() or text[end : m.start()].strip(" \t"):
        return False
    pu, u = (prev.group(4) or "").strip().lower(), (m.group(4) or "").strip().lower()
    if "%" in pu + u or "cent" in pu + u or (pu and pu != u) or prev.group(1):
        return False
    if symbol and symbol.upper() != (_currency_after(text, m.end(), m.group(2), m.group(4))[0] or "").upper():
        return False
    try:
        return decimal.Decimal(prev.group(3).replace(",", "")) < decimal.Decimal(m.group(3).replace(",", ""))
    except decimal.InvalidOperation:
        return False


def _number_index(other: dict, mine: dict = None) -> dict:
    """Map each form of the numbers in other to their (currency, unit). A
    day inside a date keeps no plain number, so it is left out.

    A time with no am or pm offers its hour and minute ("2:15" keeps "2"
    and "15") only when mine, the text being checked, does not have that
    time too: then the time was written apart, as "2 to 15". When both
    texts have "9:45", a plain "9" elsewhere in mine is a fact of its own.
    """
    idx = collections.defaultdict(list)
    for key, o in other.items():
        if o[4] == "date":
            continue
        offer = o[5] if not mine or key not in mine else frozenset()
        for f in o[2] | offer:
            idx[f].append((o[1], o[3]))
    return idx


def _number_present(info: tuple, idx: dict) -> bool:
    """A number is kept when the other text has one of its forms in the same
    currency and unit. One side with no currency or unit also matches ("5
    dollars" and "$5", "5 seconds" and "5"), unless the other text has the
    number in a different one: "$20" to "€20" is a change even when "20
    users" is there too. idx is _number_index of the other text."""
    _, cur, forms, unit, _, _, parts = info
    same = [cu for f in forms for cu in idx.get(f, ())]
    if not same:
        return bool(parts) and all(p in idx for p in parts)

    def fits(mine: str, theirs: list) -> bool:
        if not mine or mine in theirs:
            return True
        return "" in theirs and not any(t and t != mine for t in theirs)

    return fits(cur, [c for c, _ in same]) and fits(unit, [u for _, u in same])


def _one_script(word: str) -> bool:
    """word is written in one script, and a Greek or Cyrillic word has two
    letters or more: "Δt" and "Δ1" are symbols, not names."""
    scripts = {"L" if c < "\u0250" else "G" if c < "\u0400" else "C" for c in word if c.isalpha()}
    if len(scripts) != 1:
        return False
    return scripts == {"L"} or sum(c.isalpha() for c in word) >= 2


@functools.lru_cache(maxsize=8)
def _split(prose: str) -> tuple:
    """sentences(), kept for a short time: compare runs several checks on
    each text, and most of them split the same prose."""
    return tuple(sentences(prose))


def _name_runs(sent: str):
    """(offset, text) of each run of capitalised words in sent. A word that
    is part of a date ("In March Acme Corp launched") or that mixes scripts
    is split off. A month that is not a date stays: "Brian May", "Jan
    Smith"."""
    spans = [m.span() for m, _ in _date_matches(sent)]
    d_starts = [s for s, _ in spans]

    def in_date(a: int, b: int) -> bool:
        i = bisect.bisect_right(d_starts, a) - 1
        return i >= 0 and b <= spans[i][1]

    for m in _NAME_RE.finditer(sent):
        text, base = m.group(0), m.start()
        run = None
        for w in re.finditer(r"[^ -]+", text):
            if in_date(base + w.start(), base + w.end()) or not _one_script(w.group(0)):
                if run:
                    yield base + run[0], text[run[0] : run[1]]
                run = None
            else:
                run = (run[0] if run else w.start(), w.end())
        if run:
            yield base + run[0], text[run[0] : run[1]]


def _headings(prose: str) -> list:
    """The text of each ATX heading, which sentences() leaves out."""
    out = []
    for m in _HEADING_TEXT_RE.finditer(prose):
        t = m.group(1).rstrip()
        # A closing run of "#" goes, but not the "#" of "C#".
        if t.endswith("#"):
            bare = t.rstrip("#")
            if not bare or bare[-1] in " \t":
                t = bare.rstrip()
        if t:
            out.append(t)
    return out


# A line that starts a list item, table row or heading. A quote does not run
# on to one.
_BLOCK_START_RE = re.compile(r"[ \t>]*(?:[-*+][ \t]|\d+[.)][ \t]|\||#)")


def _can_open(line: str, i: int) -> bool:
    """The mark at line[i] may open a quote: a word, or an ellipsis and a
    word ("...and then", "... and then"), follows it, and no letter or digit comes before
    it, as in the inch mark of 12"."""
    nxt = line[i + 1 : i + 2]
    ellipsis = re.match(r"\.\.\.[ \t]?\w", line[i + 1 : i + 6]) is not None
    if not nxt or nxt.isspace() or (nxt in ".,;:!?)]}" and not ellipsis):
        return False
    return i == 0 or not line[i - 1].isalnum()


def _quotes(prose: str, raw: str) -> set:
    """Text between pairs of double quote marks, as raw has it, so inline
    code and links in a quote stay. Marks pair within a line first. A quote
    left open at the end of a line may close on a later one, so a
    re-wrapped quote is the same quote, but not across a blank line or into
    a new list item or table row. A mark after a space and before a word
    always opens, so a quote that never closes does not run into the next."""
    out = set()

    def add(body: str) -> None:
        q = _flat(body)
        if 3 <= len(q) <= 2000:
            out.add(q)

    pos, carry = 0, None
    for line in prose.split("\n"):
        off, pos = pos, pos + len(line) + 1
        if not line.strip(" \t>") or (carry is not None and _BLOCK_START_RE.match(line)):
            carry = None
            if not line.strip(" \t>"):
                continue
        opener = None
        for i in (i for i, c in enumerate(line) if c == '"'):
            if line[max(0, i - 1) : i] in ("", " ", "\t", "(", "[") and _can_open(line, i):
                opener, carry = i, None
            elif opener is not None:
                add(raw[off + opener + 1 : off + i])
                opener = None
            elif carry is not None:
                # A quote left open on a line before closes here first:
                # 'the build\non Friday!"... then' ends at this mark.
                add(raw[carry + 1 : off + i])
                carry = None
            elif _can_open(line, i):
                opener = i
        if opener is not None:
            carry = off + opener
    return out


def _flat(text: str) -> str:
    """text with each line break, and any block quote marks after it, read as one space."""
    return " ".join(re.sub(r"\n[ \t]*(?:>[ \t]*)*", " ", text).split())


def _trim_url(url: str) -> str:
    """url without the sentence punctuation, emphasis marks or unbalanced
    closing bracket that follow it in the text. Brackets that balance are
    part of the URL: "https://example.org/wiki/Foo_(bar)"."""
    depth = 0
    for i, c in enumerate(url):
        depth += (c == "(") - (c == ")")
        if depth < 0:  # "[text](https://example.org)."
            url = url[:i]
            break
    return url.rstrip(".,;:!?'\"*_~")


def _lower_host(url: str) -> str:
    """url with its scheme and host in lower case, where case means nothing."""
    host = re.match(r"(?:https?://)?[^/?#]*", url, re.IGNORECASE).group(0)
    return host.lower() + url[len(host):]


def _links(raw: str) -> set:
    """Each URL, "www." address and email address. Hosts and email addresses
    are in lower case, so a change of case there is not a change of address."""
    out = {_lower_host(url) for url in (_trim_url(m.group(0)) for m in _LINK_RE.finditer(raw)) if len(url) > len("https://")}
    rest = _LINK_RE.sub(" ", raw)
    # Both patterns are slow to fail, and most texts have no such address.
    if "www." in rest.lower():
        out.update(_lower_host(_trim_url(m.group(0))) for m in _WWW_RE.finditer(rest))
    if "@" in rest:
        out.update(m.group(0).lower() for m in _EMAIL_RE.finditer(rest))
    return out


def _link_targets(prose: str) -> set:
    """The target of each Markdown link, image or link definition that
    _links does not read: a path or an anchor. prose has code and URLs
    blanked."""
    found = [m.group(1) for m in _LINK_TARGET_RE.finditer(prose)]
    found += [m.group(2) for m in _LINK_LABEL_RE.finditer(prose)]
    targets = {x.strip("<>").strip() for x in found}
    return {x for x in targets if x and not re.match(r"(?:https?:|mailto:|www\.)", x, re.IGNORECASE)
            and not _EMAIL_RE.fullmatch(x)}


def _name_ok(sent: str, start: int, name: str) -> bool:
    if name in _COMMON_CAPS:
        return False
    # "GB" in "5 GB" is a unit, which the number keeps.
    return not (re.fullmatch(_MEASURE, name, re.IGNORECASE) and re.search(r"\d\s?$", sent[max(0, start - 2) : start]))


def _mask_step_numbers(prose: str) -> str:
    """Ignore 1, 2, ... in Markdown lists, retaining offsets for date spans.

    Loose lists can have blank lines, subitems or wrapped text. Keep isolated
    numbers and runs such as error codes 401 and 403 or clauses 14 and 15.
    """
    lines = prose.splitlines(keepends=True)
    # Each active indent has its own sequence. A nested list or a wrapped
    # line leaves its parent's sequence intact.
    levels = []
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" \t"))
        while levels and levels[-1][0] > indent:
            levels.pop()
        previous = levels.pop() if levels and levels[-1][0] == indent else None
        # A command after the marker may already be blanked as inline code.
        mark = re.match(r"[ \t]*([1-9]\d{0,2})([.)])[ \t]+", line)
        if not mark:
            continue
        number = int(mark[1])
        if number == 1:
            levels.append((indent, mark[2], number, i))
            continue
        if not previous or previous[1:3] != (mark[2], number - 1):
            continue
        if number == 2:
            first = previous[3]
            lines[first] = " " * (indent + 1) + lines[first][indent + 1:]
        lines[i] = " " * mark.end(1) + line[mark.end(1):]
        levels.append((indent, mark[2], number, i))
    return "".join(lines)


def _cell_label(sent: str, start: int, name: str) -> bool:
    """Discount likely sentence-case labels, but keep names before verbs."""
    if not sent.startswith("|") or not re.search(r"\|[ \t]*$", sent[max(0, start - 32):start]):
        return False
    if name.isupper() or " " in name:
        return False
    if name.lower() in _COMMON_OPENERS or name in {"Owner", "Status", "Neither"}:
        return True
    # Descriptions like "Writes the file", "Effect on disk" or "Sent by Jo".
    tail = sent[start + len(name):start + len(name) + 80]
    if re.match(r"[ \t]+(?:a|an|the|both|each|by|on|to|with)\b", tail):
        return True
    # A two-word label like "Fresh export" differs from "Sarah approved".
    label = re.match(r"[ \t]+([a-z]+)[ \t]*(?:\||$)", tail)
    return bool(label and not label[1].endswith(("ed", "s")))


def anchors(text: str) -> dict:
    """Facts that a rewrite should keep: numbers, dates, names, quotes, code, links."""
    return _anchors(_fact_prep(text))


def _anchors(prep: Prepared) -> dict:
    prose, raw = _mask_underscores(prep.prose), prep.raw
    names, openers = set(), set()
    for sent in _split(prose):
        lead = _START_PREFIX_RE.match(sent).end()
        for start, name in _name_runs(sent):
            if not _name_ok(sent, start, name):
                continue
            if _cell_label(sent, start, name):
                continue
            if start <= lead:
                first = name.split()[0]
                if first.lower() in _COMMON_OPENERS:
                    rest = name[len(first):].strip()
                    if rest and not (first.lower() in _GREETINGS and rest in _GREETING_TARGETS):
                        names.add(rest)
                    continue
                # A lone capitalised first word is usually an ordinary word
                # ("Eventually", "Fixes"), so only a run of capitalised words
                # counts. It is kept by the run without its first word too:
                # "Eventually Sarah" by "Sarah". A label or sign-off ("Quick
                # Update:", "**Action Items:**", "Kind Regards,") is not a
                # name, unless it opens with a month: "March Update:".
                label = name.rsplit(" ", 1)[-1] in _LABEL_WORDS and _LABEL_END_RE.match(sent, start + len(name))
                if " " in name and (first in _FULL_MONTHS or not label):
                    openers.add(name)
                continue
            names.add(name)
    # A heading capitalises its first words, or all of them in title case
    # ("## Next Steps"), so in a heading only acronyms count, and words that
    # follow a lower-case word: "# Report for Acme" names "Acme".
    for head in _headings(prose):
        for start, name in _name_runs(head):
            if not _name_ok(head, start, name):
                continue
            before = re.search(r"([^\W\d_][\w'’]*)\W*$", head[max(0, start - 60) : start])
            if before and before.group(1)[0].islower():
                names.add(name)
            elif not before and " " in name and name.split(" ", 1)[0] in _FULL_MONTHS:
                # "## March Update" is neither a date nor a name, but
                # "## April Update" changes it.
                openers.add(name)
            else:
                names.update(a for a in re.findall(r"\b[A-Z]{2,}[0-9]*\b", name) if a not in _COMMON_CAPS)
    dates = {}
    spans = []
    for m, key in _date_matches(prose):
        dates.setdefault(key, m.group(0))
        spans.append(m.span())
    info = _number_info(_mask_step_numbers(prose), tuple(spans))
    return {
        "number_info": info,
        "date_info": dates,
        "names": sorted(names),
        "opening_names": sorted(openers - names),
        "quotes": sorted(_quotes(prep.prose, raw)),
        "code": sorted({m.group(1) for m in _CODE_RE.finditer(raw)}),
        "code_lines": sorted({l.strip() for l in prep.code_lines if l.strip()}),
        "links": sorted(_links(raw) | _link_targets(prep.prose)),
        "versions": sorted(set(_VERSION_RE.findall(prose))),
    }


# -- Fact diff --


def _merge_anchors(a: dict, b: dict) -> dict:
    """The anchors of two texts together, as if they were one text."""
    out = {}
    for key, value in a.items():
        if key == "number_info":
            out[key] = dict(b[key])
            for k, num in value.items():
                out[key][k] = _join_num(out[key][k], num) if k in out[key] else num
        elif isinstance(value, dict):
            out[key] = {**b[key], **value}
        else:
            out[key] = sorted(set(value) | set(b[key]))
    return out


def _word_index(text: str) -> dict:
    """Map each lower-cased word of text to the places it starts, so a name
    is looked up there, not searched for through the whole text."""
    idx = collections.defaultdict(list)
    for m in re.finditer(r"\w+", text):
        idx[m.group(0).lower()].append(m.start())
    return idx


def _contains_word(text: str, words: dict, phrase: str, suffix: str = "") -> bool:
    """phrase occurs in text as whole words, in any case: "Sam" is not in
    "same". suffix is an ending the other text may add ("API" and "APIs").
    words is _word_index(text): the pattern is tried only where the first
    word of phrase, or that word with an "s", starts, and phrase written
    the same way is tested first, with no pattern to build."""
    pat = r"\s+".join(re.escape(w) for w in phrase.split()) + ("(?:" + suffix + ")?" if suffix else "")
    first = re.match(r"\w+", phrase)
    if not first:
        return re.search(r"(?<!\w)" + pat + r"(?!\w)", text, re.IGNORECASE) is not None
    key = first.group(0).lower()
    places = words.get(key, []) + words.get(key + "s", [])
    for pos in places:
        end = pos + len(phrase)
        if text.startswith(phrase, pos) and (end == len(text) or not (text[end].isalnum() or text[end] == "_")):
            return True
    if not places:
        return False
    pat = re.compile(r"(?<!\w)" + pat + r"(?!\w)", re.IGNORECASE)
    return any(pat.match(text, pos) for pos in places)


# Letters of scripts that put spaces between words, digits and "_".
_JOINED_RE = re.compile(r"[0-9A-Za-z_\u00c0-\u052f]{2}")
_WORD_RUN_RE = re.compile(r"[0-9A-Za-z_\u00c0-\u052f]*")
_PLURAL_END_RE = re.compile(r"e?s\b(?!`)")  # "`tests`" is other code than "`test`"


def _contains(text: str, item: str) -> bool:
    """item occurs in text as written, and not as part of a longer word:
    "ls" is not in "false", but "PR" is in "PRs"."""
    i = text.find(item)
    while i >= 0:
        end = i + len(item)
        if not (i and _JOINED_RE.match(text, i - 1)) and (
                not _JOINED_RE.match(text, end - 1) or _PLURAL_END_RE.match(text, end)):
            return True
        # No other place in the same word can start the item.
        i = text.find(item, max(i + 1, _WORD_RUN_RE.match(text, i).end()))
    return False


def _name_present(text: str, words: dict, name: str) -> bool:
    """A name may gain a possessive; an acronym may gain or lose a plural
    ("API" and "APIs"). An ordinary word does not stand in for a name: "Mark"
    is not kept by "marks"."""
    if re.fullmatch(r"[A-Z]{2,}[0-9]*", name):
        return _contains_word(text, words, name, r"['’]?s")
    if re.fullmatch(r"[A-Z]{2,}[0-9]*['’]?s", name):
        return _contains_word(text, words, re.sub(r"['’]?s$", "", name), r"['’]?s")
    return _contains_word(text, words, name, r"['’]s")


def _diff_anchors(a: dict, b: dict, b_raw: str) -> dict:
    """Anchors in a that b does not contain."""
    out = {}
    b_plain = _mask_underscores(b_raw)
    idx = _number_index(b["number_info"], a["number_info"])
    gone = [info[0] for info in a["number_info"].values() if not info[4] and not _number_present(info, idx)]
    if gone:
        out["numbers"] = gone
    # A date may be written another way ("4 March" and "March 4th"), and in
    # any case: a proofread that capitalises "tuesday" has not added a date.
    b_dates = _date_masks(set(b["date_info"]) | set(_date_facts(b_plain, loose=True)))
    gone = sorted({w for key, w in a["date_info"].items() if key not in b_dates})
    if gone:
        out["dates"] = gone
    # Whole words, but any case: a proofread that capitalises "hey priya"
    # has not added a name. A name may gain or lose a plural or possessive.
    # A run that opens a sentence is kept by the run without its first word.
    # When that word is a month or weekday, it must be there too: "March
    # Update" is kept by "Update for March", but not by "April Update".
    words = _word_index(b_plain) if a["names"] or a["opening_names"] else {}
    gone = [x for x in a["names"] if not _name_present(b_plain, words, x)]
    gone += [
        x for x in a["opening_names"]
        if not _name_present(b_plain, words, x)
        and not (
            _name_present(b_plain, words, x.split(" ", 1)[1])
            and (x.split(" ", 1)[0] not in _FULL_MONTHS + _DAY_NAMES or _name_present(b_plain, words, x.split(" ", 1)[0]))
        )
    ]
    if gone:
        out["names"] = sorted(gone)
    # A quote or code may move into the prose, in emphasis or not.
    flat = {_flat(text) for text in (b_raw, b_plain)} if a["quotes"] else ()
    gone = [x for x in a["quotes"] if not any(_contains(text, x) for text in flat)]
    if gone:
        out["quotes"] = gone
    texts = {b_raw, _mask_emphasis(b_raw)} if a["code"] else ()
    gone = [x for x in a["code"] if not any(_contains(text, x) for text in texts)]
    if gone:
        out["code"] = gone
    # A trailing slash does not make a different link, and a link is kept by
    # the same link with a query or fragment: removing "?utm_source=" from a
    # link does not add a new one.
    found = _links(b_raw) | set(b["links"])
    # "www.example.org" and "https://www.example.org" are one address.
    found |= {scheme + u for u in found if u.lower().startswith("www.") for scheme in ("https://", "http://")}
    found |= {u.split("://", 1)[1] for u in found if re.match(r"https?://www\.", u, re.IGNORECASE)}

    def bare(u: str) -> str:
        """u without a trailing slash, or the "./" that a path may start with."""
        return (u[2:] if u.startswith("./") else u).rstrip("/")

    b_links = sorted({bare(u) for u in found})
    b_set = set(b_links)

    def link_kept(x: str) -> bool:
        base = bare(x)
        if base in b_set:
            return True
        for p in (base + "?", base + "#", base + "/?", base + "/#"):
            i = bisect.bisect_left(b_links, p)
            if i < len(b_links) and b_links[i].startswith(p):
                return True
        return False

    gone = [x for x in a["links"] if not link_kept(x)]
    if gone:
        out["links"] = gone
    # "v3.1" is not kept by "v3.10", but "3.1" is kept by "v3.1". A "v" is
    # dropped only from a dotted version: "v2" is not kept by a bare "2",
    # but it is kept by "version 2".
    b_tokens = {m.group(0) for m in _VERSION_TOKEN_RE.finditer(b_plain)}
    b_tokens |= {"v" + n for n in re.findall(r"\bversion\s+(\d+)\b", b_plain, re.IGNORECASE)}
    b_dotted = {t.lstrip("v") for t in b_tokens if "." in t}
    gone = [x for x in a["versions"] if (x.lstrip("v") not in b_dotted if "." in x else x not in b_tokens)]
    if gone:
        out["versions"] = gone
    # Fenced code is compared line by line and exactly: a command that
    # changed is a changed fact. A line that moved into or out of a fence,
    # as inline code or a line of its own, is still there.
    b_lines = set(b["code_lines"]) | set(b["code"]) | {l.strip() for l in b_raw.split("\n")}
    gone = [x for x in a["code_lines"] if x not in b_lines]
    if gone:
        out["code_lines"] = gone
    return out


# -- Quantity warnings --


def _put(index: dict, frame, entry) -> None:
    """Add an entry. A repeated key is ambiguous, so it matches nothing."""
    index[frame] = None if frame in index else entry


# Every match of _NUMBER_RE has a digit, so this quickly rules out most sentences.
_DIGIT_RE = re.compile(r"\d")

# Match only explicit bounds. "Under" and "up to" differ at the endpoint.
_BOUNDS = {
    "up to": "<=", "at most": "<=", "no more than": "<=", "a maximum of": "<=",
    "at least": ">=", "no less than": ">=", "a minimum of": ">=",
    "not more than": "<=", "not less than": ">=", "no fewer than": ">=",
    "under": "<", "less than": "<", "fewer than": "<", "below": "<",
    "over": ">", "more than": ">", "above": ">", "exactly": "=",
    "not over": "<=", "not above": "<=", "not under": ">=", "not below": ">=",
    "not fewer than": ">=", "not exactly": "!=", "not up to": ">",
    "not at least": "<", "not at most": ">",
}
_BOUND_RE = re.compile(r"\b(" + "|".join(_BOUNDS) + r") (?:about |roughly |approximately )?$", re.I)
_BOUND_WINDOW = max(map(len, _BOUNDS)) + len(" approximately ")


_NUMBER_CLAUSE_RE = re.compile(r"[,;] (?:(?:and|but|while) )?| (?:and|but|while) ", re.IGNORECASE)


def _number_clauses(prose: str) -> list:
    """The clauses of each sentence that has a digit, with no emphasis marks."""
    out = []
    # Keep table rows separate even when they have no terminal punctuation.
    prose = re.sub(r"(?m)^(?=[ \t]*\|)", "\n", prose)
    for sentence in _split(prose):
        if _DIGIT_RE.search(sentence):
            line = " ".join(sentence.lstrip("> ").split())
            line = re.sub(r"\*+|~~|(?<=\d)_+|" + _UNDERSCORES_RE.pattern, "", line)
            out += _NUMBER_CLAUSE_RE.split(line)
    return out


def _quantity_contexts(number_clauses: list) -> tuple:
    """Index bounds by value and subject, and values by subject for swaps.
    Each bound keeps the text to show for it. Swaps have two indexes: in the
    first, a currency after the number is part of the value."""
    limits = collections.defaultdict(dict)
    amounts, clauses = collections.defaultdict(dict), collections.defaultdict(dict)
    for part in number_clauses:
        clause = part.rstrip(" .!?")
        plain = _norm_quotes(clause)  # the same length, and only for the keys
        numbers = list(_NUMBER_RE.finditer(clause))
        for i, m in enumerate(numbers):
            value = _number_key(*m.groups())[0]
            bound = _BOUND_RE.search(clause, max(0, m.start() - _BOUND_WINDOW), m.start())
            op = _BOUNDS[_low(bound[1])] if bound else "unspecified"
            # Neighbouring numbers delimit the context so we never
            # copy an entire long clause once per number.
            before = slice(numbers[i - 1].end() if i else 0, bound.start() if bound else m.start())
            after = slice(m.end(), numbers[i + 1].start() if i + 1 < len(numbers) else len(clause))
            subject = (plain[before].lower(), plain[after].lower())
            shown = clause[before].lower() + value.replace("|", " ") + clause[after].lower()
            limits[value].setdefault(subject, {})[op] = shown.strip()
            if len(numbers) == 1 and re.search(r"\w", plain[before] + plain[after]):
                head = plain[:m.start()].lower()
                clauses[head, subject[1]][value] = (clause, m.group())
                symbol, end = _currency_after(clause, m.end(), m.group(2), m.group(4))
                value = _number_key(m.group(1), symbol, m.group(3), m.group(4))[0]
                amounts[head, plain[end:].lower()][value] = (clause, clause[m.start():end])
    return limits, amounts, clauses


def _swaps(old: str, new: str) -> list:
    """(clause, new value) for values exchanged between otherwise unchanged clauses."""
    out = {}
    # "20€" and "30 pounds" swap as amounts. In "adults 20 euros and children
    # 10", only the numbers can.
    for original, edited in zip(_view(old).quantities[1:], _view(new).quantities[1:]):
        changes = {}
        for key, values in original.items():
            other = edited.get(key)
            if other and len(values) == len(other) == 1:
                a, b = next(iter(values)), next(iter(other))
                if a != b:
                    changes[key] = (a, b)
        pairs = set(changes.values())
        for key, (a, b) in changes.items():
            if (b, a) in pairs:
                out.setdefault(original[key][a][0], edited[key][b][1])
    return list(out.items())


def _quantity_warnings(old: str, new: str) -> list:
    """Compare matched subjects first. A repeated value may have several limits."""
    after = _view(new).quantities[0]
    warnings = []
    for value, subjects in _view(old).quantities[0].items():
        targets = after.get(value)
        if not targets:
            continue
        # A paraphrase can change the subject key. Pair only one unmatched
        # explicit bound on each side. Plain mentions are irrelevant here.
        removed = [k for k, v in subjects.items() if k not in targets and "unspecified" not in v]
        added = [k for k, v in targets.items() if k not in subjects and "unspecified" not in v]
        for subject, bounds in subjects.items():
            other = targets.get(subject)
            if other is None:
                if len(removed) != 1 or len(added) != 1 or subject != removed[0]:
                    continue
                other = targets[added[0]]
            if len(bounds) == len(other) == 1 and bounds.keys() != other.keys():
                (op, shown), = bounds.items()
                label = shown if len(subjects) > 1 or len(targets) > 1 else value.replace("|", " ")
                warnings.append("limit on %s: %s -> %s" % (label, op, next(iter(other))))
    return warnings + ["possible swap: %s -> %s" % swap for swap in _swaps(old, new)]


def _respelt(a: str, b: str) -> bool:
    """a and b, both in lower case, look like two spellings or forms of one
    word: "calender" and "calendar", "user" and "users". "paid" and "unpaid"
    do not."""
    return a[:1] == b[:1] and difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() > 0.75


# A number after one of these words is a label, not a count: "Phase 2 starts".
_NUMBERED_WORDS = set(
    """appendix article bug chapter clause error exercise figure floor gate grade group issue item layer
    level line note number option page paragraph part phase platform point question release room row rule section slide
    stage step table ticket tier unit version volume""".split()
)


def _is_label(clause: str, start: int) -> bool:
    """The number at start names a thing ("Chapter 3", "Windows 11") and
    counts nothing."""
    before = re.search(r"([^\W\d_][\w.'’-]*)\s+$", clause[max(0, start - 40) : start])
    if not before:
        return False
    word = before.group(1)
    return word.lower() in _NUMBERED_WORDS or word in _PRODUCT_WORDS or word in _PLAIN_PRODUCT_WORDS


def _is_plural(word: str) -> bool:
    low = word.lower()
    return (low.endswith("s") and not low.endswith("ss")) or low in {"people", "children", "men", "women", "staff"}


def _counted_words(number_clauses: list) -> dict:
    """Map the text before a number, and its value, to (the number, the words
    after it, whether the first is a unit)."""
    out = {}
    for clause in number_clauses:
        numbers = list(_NUMBER_RE.finditer(clause))
        # A clause full of numbers is a table or a list, and copying its
        # start once per number would be slow.
        if not 1 <= len(numbers) <= 4:
            continue
        dates = [m.span() for m, _ in _date_matches(clause)]
        for m in numbers:
            scale = _low((m.group(4) or "").strip()) in _SCALE
            unit = bool(m.group(4)) and not scale
            start = m.end() if scale else m.end(3)
            if m.group(2) or any(s <= m.start() < e for s, e in dates) or _CURRENCY_AFTER_RE.match(clause, m.end()):
                continue
            # "In 2024 sales grew": a year counts nothing.
            if not unit and (re.fullmatch(r"[12]\d{3}", m.group(3)) or _is_label(clause, m.start())):
                continue
            value = clause[m.start() : start].strip()
            key = (_norm_quotes(clause[: m.start()]).casefold(), value.replace(",", "").casefold())
            _put(out, key, (value, re.findall(r"[^\W_][\w'’]*", clause[start:]), unit))
    return out


def _noun_warnings(old: str, new: str) -> list:
    """What a number counts changed, in a clause that is otherwise the same:
    "7 days" to "7 business days", "30 days" to "30 users". A change from
    one unit to another is a changed number, so it is not repeated here."""
    after = _view(new).counted
    out = []
    for key, entry in _view(old).counted.items():
        other = after.get(key)
        if not entry or not other or (entry[2] and other[2]) or not entry[1] or not other[1]:
            continue
        a, b = ([_norm_quotes(w).casefold() for w in e[1]] for e in (entry, other))
        same = [x == y for x, y in zip(a, b)]
        head = same.index(False) if False in same else len(same)
        # "3 features" to "3 features early" counts the same thing, but "7
        # business days" to "7 business hours" does not.
        if any(map(_is_plural, a[:head])):
            continue
        tail = 0
        while tail < min(len(a), len(b)) - head and a[-1 - tail] == b[-1 - tail]:
            tail += 1
        cut_a, cut_b = a[head : len(a) - tail], b[head : len(b) - tail]
        if not (cut_a or cut_b) or max(len(cut_a), len(cut_b)) > 2:
            continue
        # With no unit, only a changed plural noun counts ("5 users" to "5
        # teams"), not an adjective: "20 shared calendars", "3 key reasons".
        if not (entry[2] or other[2]) and not (
                cut_a and cut_b and _is_plural(cut_a[-1]) and _is_plural(cut_b[-1])):
            continue
        # "Step 2 is" to "Step 2 was" does not count anything, and a second
        # number, as in "9-5", is compared as a number.
        if any(w in _COMMON_OPENERS or w[0].isdigit() for w in cut_a + cut_b):
            continue
        if len(cut_a) == len(cut_b) and all(map(_respelt, cut_a, cut_b)):
            continue
        # Show the noun after an adjective that came or went.
        more = not (cut_a and cut_b)
        out.append("counted noun: %s -> %s" % tuple(
            " ".join([e[0]] + e[1][: head + len(cut) + more]) for e, cut in ((entry, cut_a), (other, cut_b))))
    return out


# -- Subject and claim warnings --

# A sentence that opens with an adverb or an instruction has one of these
# next: "Finally we shipped", "Click the button".
_NOT_AFTER_SUBJECT = set(
    "i we you he she it they the a an this that these those my our your his her their its there".split()
)
# Other first words that are not a subject.
_NOT_SUBJECTS = set(
    """therefore thus hence consequently accordingly nevertheless nonetheless moreover furthermore besides overall
    otherwise additionally several multiple numerous various certain big major minor large small great
    restart reboot start stop launch begin submit send press tap choose pick enter delete
    create deploy download upload configure enable disable avoid ensure consider visit""".split()
)
# Names that look like adverbs.
_LY_NAMES = {"beverly", "billy", "carly", "emily", "holly", "italy", "kelly", "kimberly", "lily", "molly", "polly", "sally"}
_SUBJECT_RE = re.compile(r"([^\W\d_][\w'-]*)\s+([\w'-]+)(.*)", re.DOTALL)


def _subjects(prose: str) -> dict:
    """Map each sentence without its first word to (that word, the sentence),
    when the word may be a name. A repeated key is ambiguous."""
    out = {}
    for sentence in _split(prose):
        line = " ".join(sentence.split())
        plain = line[_START_PREFIX_RE.match(line).end():]
        if "*" in plain or "_" in plain:
            plain = re.sub(r"\*+|(?<!\w)_+|(?<!_)_+(?!\w)", "", plain)
        straight = _norm_quotes(plain)  # the same length, and only for the key
        m = _SUBJECT_RE.match(straight)
        if not m or "\ufffc" in plain or not m.group(3).strip(" .!?"):
            continue
        first = re.sub(r"'s$", "", m.group(1))
        low = first.lower()
        if low in _COMMON_OPENERS or low in _NOT_SUBJECTS or m.group(2).lower() in _NOT_AFTER_SUBJECT:
            continue
        if low.endswith("ly") and low not in _LY_NAMES:
            continue
        key = straight[m.end(1):].rstrip(" .!?").casefold()
        _put(out, key, (first, plain.rstrip(" .!?")))
    return out


def _subject_warnings(old: str, new: str) -> list:
    """Sentences that differ only in a capitalised first word: "Sarah approved
    it" to "Tom approved it", or "Users pay" to "Admins pay". anchors() cannot tell that such a word is a
    name, so it does not count one as a fact. "Team costs $20. Pro costs $50."
    with its prices swapped also reads as two changed subjects, but it is
    already a swap in the quantity warnings."""
    after = _view(new).subjects
    changed = []
    for key, entry in _view(old).subjects.items():
        other = after.get(key)
        if entry and other and entry[0][0].isupper() and other[0][0].isupper() and entry[0].casefold() != other[0].casefold():
            # The sentence with its first amount left out, and the two subjects.
            m = _NUMBER_RE.search(key)
            rest = (key[: m.start()], key[_currency_after(key, m.end(), m.group(2), m.group(4))[1]:].lstrip(", ")) if m else key
            changed.append((rest, entry[0].casefold(), other[0].casefold(), entry[1], other[1]))
    # A swap makes two such changes, one the reverse of the other.
    swapped = {clause for clause, _ in _swaps(old, new)}
    pairs = {change[:3] for change in changed}
    return [{"before": a, "after": b} for rest, was, now, a, b in changed
            if not (_NUMBER_CLAUSE_RE.split(a, maxsplit=1)[0] in swapped and (rest, now, was) in pairs)]


# Expand only unambiguous forms in the comparison key. "Ain't", for
# example, can stand for several different auxiliaries.
_NEGATIVE_AUX = {
    "isn't": "is", "aren't": "are", "wasn't": "was", "weren't": "were",
    "don't": "do", "doesn't": "does", "didn't": "did",
    "haven't": "have", "hasn't": "has", "hadn't": "had",
    "can't": "can", "cannot": "can", "couldn't": "could", "mightn't": "might",
    "mustn't": "must", "shan't": "shall", "shouldn't": "should",
    "won't": "will", "wouldn't": "would",
}
# "'s" after a noun may be a possessive, and "'d" can be "had" or "would", so
# those stay short: "Sam's not ready" matches only "Sam's ready".
_SHORT_AUX = [(re.compile(pattern), full) for pattern, full in (
    (r"(?<=\w)'re\b", " are"), (r"(?<=\w)'ve\b", " have"), (r"(?<=\w)'ll\b", " will"), (r"(?<=\bi)'m\b", " am"),
    (r"(?<=\w)'s(?= (?:not )?been\b)", " has"),
    (r"\b(it|he|she|that|there|here|what|who|where)'s(?= \w)", r"\1 is"),
)]
# Require a following word as _AUX_NOT_RE does. A quoted word like
# “can't” alone would otherwise add a stray "not" and suppress the clause.
_NEGATIVE_AUX_RE = re.compile(r"\b(?:" + "|".join(_NEGATIVE_AUX) + r")(?= \w)")
_ANY_NEGATIVE_AUX_RE = re.compile(_NEGATIVE_AUX_RE.pattern, re.IGNORECASE)
_AUX_NOT_RE = re.compile(
    r"(\b(?:am|is|are|was|were|be|been|being|do|does|did|have|has|had|can|could|"
    r"may|might|must|shall|should|will|would)|(?<=\w)'[sd]) not (?!(?:only|just|merely|even)\b)(?=\w)",
    re.I,
)


# A task box, bracket or quote mark may come first: "- [ ] Do not restart it".
_LEADING_DO_NOT_RE = re.compile(r"^(?:\[[ x]\] |[(\"'])*(?:(?:i|we|you|they) )?do not ")
_CONDITION_RE = re.compile(r"\b(?:if|unless)\b")
_OBLIGATION_RE = re.compile(r"\b(must|should)(n't)?\b")
_DIRECTION_RE = re.compile(r"\b(before|after)\b", re.IGNORECASE)
# "May" and "Will" inside a clause are usually a month and a name, so a capital
# counts only at the start, as in "May cause drowsiness".
_CERTAINTY_RE = re.compile(r"\b(may|might|could|will|MAY|MIGHT|COULD|WILL)\b")
_CERTAINTY_START_RE = re.compile(r"(May|Might|Could|Will)\b")


def _claim_text(clause: str) -> str:
    text = clause
    if not text.isascii():  # plain ASCII has nothing to strip or normalise
        visible = "".join(c for c in text if unicodedata.category(c) != "Cf")
        text = unicodedata.normalize("NFC", _norm_quotes(visible))
    if "*" in text or "_" in text:
        # The limit on words keeps this fast when many marks never close.
        text = re.sub(r"(?<!\w)(\*{1,3}|_{1,3})(\w+(?:'\w+)?(?: \w+(?:'\w+)?){0,40})\1(?!\w)",
                      r"\2", text)
    return text


def _claim_parts(line: str):
    """Keep weekday, calendar date and year together in every claim index."""
    start = 0
    for sep in re.finditer(r"[;,|]| (?:and|but|while) ", line, re.IGNORECASE):
        if sep[0] == ",":
            # Keep grouped numbers and decimal commas intact.
            i = sep.start()
            if i and line[i - 1].isdigit() and line[i + 1:i + 2].isdigit():
                continue
            # Ignore emphasis for the boundary check but retain the source spans.
            left = line[max(start, sep.start() - 64):sep.start()].strip("*_ ")
            right = line[sep.end():sep.end() + 64].strip("*_ ")
            left = re.sub(r"[*_]", "", left)
            right = re.sub(r"[*_]", "", right)
            if re.search(r"\b" + _DAYS + r"$", left, re.IGNORECASE) and _DATE_RE_ANY_CASE.match(right):
                continue
            if re.match(r"\d{4}\b", right) and re.search(
                    r"\b(?:" + _MONTHS + r" +\d{1,2}" + _ORD + r"|\d{1,2}" + _ORD + r" +" + _MONTHS + r")$",
                    left, re.IGNORECASE):
                continue
        yield line[start:sep.start()]
        start = sep.end()
    yield line[start:]


def _index_deadline(clause: str, text: str, deadlines: dict) -> None:
    # Markdown can also enclose a punctuated date or a whole date phrase.
    text = re.sub(r"(?<!\w)(\*{1,3}|_{1,3})([^\W_](?:[^\W_]|[ ,/-])*)\1(?!\w)", r"\2", text)
    direction = _DIRECTION_RE.search(text)
    if not direction or _DIRECTION_RE.search(text, direction.end()):
        return
    suffix = text[direction.end():]
    date = _DATE_RE_ANY_CASE.match(text, direction.end() + 1)
    if not suffix.startswith(" ") or not date:
        return
    if date[7] and not date[8] and not _bare_month_is_date(text, date.start(), date.end()):
        return
    frame = (text[:direction.start()].casefold(), suffix.casefold())
    _put(deadlines, frame, (clause, direction[1].lower()))


def _index_certainty(clause: str, text: str, certainty: dict) -> None:
    def expand(m: re.Match) -> str:
        # Ignoring case also matches letters such as "ſ" that are not in the table.
        aux = _NEGATIVE_AUX.get(m.group().lower())
        return aux + " not" if aux else m.group()

    text = _ANY_NEGATIVE_AUX_RE.sub(expand, text)
    text = re.sub(r"(?<=\w)'ll\b", " will", text, flags=re.IGNORECASE)
    modal = _CERTAINTY_RE.search(text)
    capital = not modal
    modal = modal or _CERTAINTY_START_RE.match(text)
    if not modal or _CERTAINTY_RE.search(text, modal.end()):
        return
    prefix, suffix = text[:modal.start()].casefold(), text[modal.end():].casefold()
    negative = bool(re.match(r" not (?!(?:only|just|merely|even)\b)", suffix))
    if negative:
        suffix = suffix[4:]
    # A digit follows a month, as in "MAY 2026".
    if not re.match(r" [^\W\d]", suffix):
        return
    frame = (prefix, suffix)
    _put(certainty, frame, (clause, modal[1].lower() != "will", negative, capital))


def _plain_statements(frame: tuple, negative: bool) -> list:
    """The plain forms of a "may" clause: "it may fail" gives "it fails" and "it fail"."""
    prefix, suffix = frame
    verb = re.match(r" (\w+(?:-\w+)*)", suffix)
    word, rest = verb[1], suffix[verb.end():]

    def short(*endings: str) -> list:
        """The subject with a contracted verb, as in "it's"."""
        return [prefix[:-1] + end for end in endings] if re.search(r"\w $", prefix) else []

    if word == "be":
        forms = [prefix + form for form in ("am", "is", "are")] + short("'m", "'s", "'re")
        return [form + (" not" if negative else "") + rest for form in forms]
    if word == "have" and re.match(r" \w", rest):
        # "May have caused" can become "caused" or "has caused".
        extra = " not" if negative else ""
        out = [prefix + form + extra + rest for form in ("has", "have")]
        out += [form + extra + rest for form in short("'s", "'ve")]
        if rest.startswith(" been"):
            out += [prefix + form + extra + rest[5:] for form in ("was", "were")]
        elif not negative and re.match(r" \w+ed\b", rest):
            out.append(prefix + rest[1:])
        if not negative:
            return out
    else:
        out = []
    if negative:
        return out + [prefix + form + " not " + word + rest for form in ("do", "does")]
    if word.endswith(("s", "x", "z", "ch", "sh", "o")):
        third = word + "es"
    elif re.search(r"[^aeiou]y$", word):
        third = word[:-1] + "ies"
    else:
        third = word + "s"
    return [prefix + form + rest for form in (word, third)]


def _plain_certainty(possible: dict, source: dict, other: dict, target: dict) -> list:
    """Pair unique "may" clauses with the plain statement that replaces them."""
    pairs = []
    for frame, entry in possible.items():
        if not entry or not entry[1] or frame in other:
            continue
        forms = _plain_statements(frame, entry[2])
        if entry[3]:
            # "May revenue fell" to "Revenue fell" drops a month.
            forms = [form for form in forms if form != frame[1][1:]]
        # A plain statement of either polarity competes with the pair.
        opposite = _plain_statements(frame, not entry[2])
        if any(form in source for form in forms + opposite) or any(form in target for form in opposite):
            continue
        found = [form for form in forms if form in target]
        if len(found) == 1 and target[found[0]]:
            pairs.append((entry[0], target[found[0]]))
    return pairs


def _claim_indexes(prose: str) -> dict:
    """Index clauses by each kind of claim that an edit can change."""
    found: dict = collections.defaultdict(dict)
    # Skip clauses with masked subjects, but allow prose beside comments.
    prose = re.sub(r"(?m)^[ \t]*(?:>[ \t]*)+", "", prose)
    for sentence in _split(prose):
        line = " ".join(sentence.split())
        sentence_end = line.rstrip(".!?")
        question = line.rstrip(" *_)]\"'”’!.").endswith("?")
        for part in _claim_parts(line):
            if "\ufffc" in part or "~~" in part:
                continue
            clause = part.strip().rstrip(".!?")
            if not clause:
                continue
            normalized = _claim_text(clause)
            key = normalized.casefold()
            # A comma can split an emphasised sentence before its closing marker.
            condition_key = key
            if key.startswith("_"):
                plain = key.lstrip("_")
                marker = key[:len(key) - len(plain)]
                if len(marker) <= 3 and (plain.endswith(marker) or sentence_end.endswith(marker)):
                    condition_key = plain.removesuffix(marker)
            condition = _CONDITION_RE.search(condition_key)
            if condition and not _CONDITION_RE.search(condition_key, condition.end()):
                suffix = condition_key[condition.end():]
                if suffix.startswith(" ") and re.search(r"\w", suffix):
                    prefix = condition_key[:condition.start()]
                    frame = (prefix, suffix)
                    _put(found["condition"], frame, (clause, condition[0]))
                    # Keep if/unless matches separate so "only if" cannot pair with "unless".
                    if condition[0] == "if" and not re.search(r"\bnot only $", prefix):
                        only = bool(re.search(r"(?<![\w-])only $", prefix))
                        frame = (prefix.removesuffix("only ") if only else prefix, suffix)
                        _put(found["prerequisite"], frame, (clause, only))
            if "before" in key or "after" in key:
                _index_deadline(clause, normalized, found["deadline"])
            # A quoted question can sit inside a statement: "Will it ship?" she asked.
            if not question and "?" not in clause:
                _index_certainty(clause, normalized, found["certainty"])
            key = _NEGATIVE_AUX_RE.sub(lambda m: _NEGATIVE_AUX[m.group()] + " not", key)
            if not question and "?" not in clause:
                _put(found["statement"], key, clause)
            # Group both polarities together to reject competing matches,
            # but require equal polarity when comparing the two clauses.
            modal = _OBLIGATION_RE.search(key)
            if modal and not _OBLIGATION_RE.search(key, modal.end()):
                suffix = key[modal.end():]
                negative = bool(modal[2]) or suffix.startswith(" not ")
                if not modal[2] and negative:
                    suffix = suffix[4:]
                if suffix.startswith(" ") and suffix != " not" and re.search(r"\w", suffix):
                    _put(found["obligation"], (key[:modal.start()], suffix), (clause, modal[1], negative))
            if "'" in key:
                for pattern, full in _SHORT_AUX:
                    key = pattern.sub(full, key)
            leading = _LEADING_DO_NOT_RE.match(key)
            count = 0
            if "not" in key:  # a quick test: most clauses have none
                key, count = _AUX_NOT_RE.subn(r"\1 ", key)
                if count > 1 or re.search(r"\bnot\b", key):
                    continue
            # Count competing negatives before the exact index collapses duplicates.
            if leading:
                plain = key.replace("do ", "", 1)
                _put(found["plain_form"], plain, key)
            _put(found["negation"], key, (clause, bool(count)))
    return found


def _plain_matches(forms: dict, negative: dict, positive: dict) -> dict:
    """Pair unique plain affirmatives only when neither clause has an exact match."""
    matches = {}
    for plain, key in forms.items():
        if not key or not negative.get(key) or key in positive or plain in negative:
            continue
        candidate = positive.get(plain)
        if candidate and not candidate[1]:
            matches[plain] = key
    return matches


# Kinds of claim that differ in one word, in order: a clause that explains one
# change is not reported for a later kind. An entry is (clause, the word, and
# anything else that must match). A prerequisite is reported as a condition.
_WORD_CLAIMS = ("obligation", "deadline", "condition", "prerequisite")


def _claim_warnings(old: str, new: str) -> dict:
    a, b = _view(old).claims, _view(new).claims
    out: dict = {kind: [] for kind in ("negation", "obligation", "deadline", "condition", "certainty")}
    used_before, used_after = set(), set()

    def report(kind: str, pairs: list) -> None:
        pairs = [(x, y) for x, y in pairs if x not in used_before and y not in used_after]
        out[kind] += [{"before": x, "after": y} for x, y in pairs]
        used_before.update(x for x, _ in pairs)
        used_after.update(y for _, y in pairs)

    def changed(kind: str) -> list:
        both = ((x, b[kind].get(frame)) for frame, x in a[kind].items())
        return [(x[0], y[0]) for x, y in both if x and y and x[1] != y[1] and x[2:3] == y[2:3]]

    before, after = a["negation"], b["negation"]
    removed = _plain_matches(a["plain_form"], before, after)
    alternates = {key: plain for plain, key in removed.items()}
    alternates.update(_plain_matches(b["plain_form"], after, before))
    pairs = ((x, after.get(alternates.get(key, key))) for key, x in before.items())
    report("negation", [(x[0], y[0]) for x, y in pairs if x and y and x[1] != y[1]])
    for kind in _WORD_CLAIMS:
        report("condition" if kind == "prerequisite" else kind, changed(kind))
    report("certainty", changed("certainty")
           + _plain_certainty(a["certainty"], a["statement"], b["certainty"], b["statement"])
           + [(x, y) for y, x in _plain_certainty(b["certainty"], b["statement"], a["certainty"], a["statement"])])
    return out


# -- Assembly --


def compare(old: str, new: str, context: str = "") -> dict:
    """Compare a source with its rewrite.

    context is extra source material, such as the user's brief: facts in it
    are not counted as new, but it does not affect the voice measures.
    """
    return compare_with_scan(old, new, context)[0]


def _scan_and_profile(text: str) -> tuple[dict, dict]:
    prep = prepare(text)
    metrics, sents, body = _style(prep.prose)
    return _scan(prep, metrics), _profile(metrics, sents, body)


class _View:
    """What compare reads from one text. Each part is worked out once, and is
    shared, so do not change it."""

    def __init__(self, text: str):
        self.text = text

    @functools.cached_property
    def facts(self) -> Prepared:
        return _fact_prep(self.text)

    @functools.cached_property
    def anchors(self) -> dict:
        return _anchors(self.facts)

    @functools.cached_property
    def number_clauses(self) -> list:
        return _number_clauses(prepare(self.text, keep_quotes=True).prose)

    @functools.cached_property
    def marked(self) -> str:
        """Prose that marks where code and links were, so that a clause with
        one in it can be skipped."""
        return prepare(self.text, keep_quotes=True, mark_inline=True).prose

    @functools.cached_property
    def quantities(self) -> tuple:
        return _quantity_contexts(self.number_clauses)

    @functools.cached_property
    def counted(self) -> dict:
        return _counted_words(self.number_clauses)

    @functools.cached_property
    def subjects(self) -> dict:
        return _subjects(self.marked)

    @functools.cached_property
    def claims(self) -> dict:
        return _claim_indexes(self.marked)

    @functools.cached_property
    def scan_and_profile(self) -> tuple:
        return _scan_and_profile(self.text)


# The evals check many edits against the same few sources and briefs.
_view = functools.lru_cache(maxsize=8)(_View)


def compare_with_scan(old: str, new: str, context: str = "") -> tuple[dict, dict]:
    """Return the comparison and the rewrite scan for callers that need both."""
    s_old, p_old = _view(old).scan_and_profile
    s_new, p_new = _scan_and_profile(new)  # not shared: the caller gets this scan
    drift = []
    for key, direction in DRIFT_KEYS:
        a, b = p_old.get(key) or 0, p_new.get(key) or 0
        if a == 0 and b == 0:
            continue
        if key == "mean_word_length":
            flag = b - a >= 0.25
        else:
            floor = 0.5 if key.endswith(("_100w", "_100s")) else 1.0
            moved = abs(b - a) / max(abs(a), floor) > 1 / 3
            flag = moved and (direction == "any" or (direction == "down") == (b < a))
        drift.append({"metric": key, "before": a, "after": b, "flag": flag})

    a_old, a_new = _view(old).anchors, _view(new).anchors
    # The context is read on its own, so a code fence that old leaves open
    # does not swallow it. It is read after a blank line, so front matter at
    # its top ("price: $49") counts as facts, not as metadata to skip.
    a_ctx = _merge_anchors(a_old, _view("\n\n" + context).anchors) if context else a_old
    old_raw = _view(old).facts.raw + ("\n\n" + _view(context).facts.raw if context else "")
    missing = _diff_anchors(a_old, a_new, _view(new).facts.raw)
    added = _diff_anchors(a_new, a_ctx, old_raw)
    return {
        "words": {
            "before": p_old["words"],
            "after": p_new["words"],
            "ratio": round(p_new["words"] / p_old["words"], 2) if p_old["words"] else None,
        },
        "drift": drift,
        "quantity_warnings": _quantity_warnings(old, new) + _noun_warnings(old, new),
        **{kind + "_warnings": pairs for kind, pairs in _claim_warnings(old, new).items()},
        "subject_warnings": _subject_warnings(old, new),
        "missing": missing,
        "added": added,
        "artefacts": {"before": len(s_old["artefacts"]), "after": len(s_new["artefacts"])},
        "patterns": {"before": len(s_old["patterns"]), "after": len(s_new["patterns"])},
        "artefacts_after": s_new["artefacts"],
        "patterns_after": s_new["patterns"],
    }, s_new


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


class InputError(Exception):
    pass


def _read(path: str) -> str:
    """Read a file or standard input as UTF-8, with or without a BOM.

    Standard input is read as bytes, because its text encoding follows the
    locale, which is not UTF-8 on most Windows systems. Its line endings are
    then made "\n", as open() does for a file, so that line numbers agree.
    """
    try:
        if path == "-":
            text = sys.stdin.buffer.read().decode("utf-8-sig")
            return text.replace("\r\n", "\n").replace("\r", "\n")
        with open(path, encoding="utf-8-sig") as fh:
            return fh.read()
    except UnicodeDecodeError as e:
        raise InputError("%s: not UTF-8 text (%s)" % (path, e.reason)) from e
    except OSError as e:
        raise InputError("%s: %s" % (path, e.strerror or e)) from e


_REFERENCES = Path(__file__).resolve().parent.parent / "references"
_GUIDE_MODES = ("light", "rewrite", "strict", "draft", "review")
_GENRE_ALIASES = {
    "pr-reply": "chat", "issue-reply": "chat", "readme": "docs", "changelog": "release",
    "newsletter": "social", "blog": "essay", "memo": "report",
    "medical": "legal", "financial": "legal", "policy": "legal",
}


def _section(text: str, heading: str) -> str:
    """Include subheadings, stopping at the next heading of equal or higher rank."""
    level = len(heading.split()[0])
    start = re.search(r"^" + re.escape(heading) + r"(?: |$)", text, re.M)
    if not start:
        raise InputError("missing reference section: " + heading)
    rest = text[start.start():]
    return re.split(r"\n#{1,%d} " % level, rest, maxsplit=1)[0].strip()


def _guide(mode: str, genre: str) -> str:
    """Return the optional genre card and the reference sections for this mode."""
    if mode == "proofread":
        return ""
    if mode not in _GUIDE_MODES:
        raise InputError("choose a guide mode: " + ", ".join((*_GUIDE_MODES, "proofread")))
    sections = []
    if genre != "none":
        genres = _read(_REFERENCES / "genres.md")
        # The first word of each genre heading is its command-line key.
        cards = {first.lower(): title for title, first in re.findall(r"^## ((\w+).*)$", genres, re.M)}
        genre = _GENRE_ALIASES.get(genre, genre)
        if genre not in cards:
            raise InputError("choose a genre: " + ", ".join([*cards, "none", *_GENRE_ALIASES]))
        sections.append(_section(genres, "## " + cards[genre]))
    if mode == "draft":
        voice = _read(_REFERENCES / "voice.md")
        sections.extend(_section(voice, title) for title in
                        ("## Drafting from notes", "## Making it specific without inventing", "## Sentence craft"))
    else:
        patterns = _read(_REFERENCES / "patterns.md")
        if mode == "light":
            sections.extend(_section(patterns, title) for title in ("## A Artefacts", "### W6", "## Keep these"))
        elif mode == "review":
            sections.append(patterns.strip())
        else:
            # Start after the review instructions and include every pattern family.
            start = re.search(r"^## A Artefacts$", patterns, re.M)
            if not start:
                raise InputError("missing reference section: ## A Artefacts")
            sections.append(patterns[start.start():].strip())
    return "\n\n".join(sections)


def _printable(line: str) -> str:
    """Escape controls, direction overrides and hidden tags in terminal output."""
    def visible_tags(match):
        if _is_subdivision_flag(line, match.start(), match.end()):
            return match[0]
        return ascii(match[0])[1:-1]

    line = re.sub(r"[\U000e0000-\U000e007f]+", visible_tags, line)
    return "".join(ascii(c)[1:-1] if unicodedata.category(c) == "Cc" or c in BIDI_CONTROLS else c
                   for c in line)


def _fmt_metrics(m: dict, keys: list) -> list:
    out = []
    for k in keys:
        if k in m and m[k] is not None:
            out.append("  %-28s %s" % (k.replace("_", " "), m[k]))
    return out


def render_scan(res: dict, path: str) -> str:
    out = []
    a, p = res["artefacts"], res["patterns"]
    out.append("%s: %d artefact(s), %d pattern hit(s), %d cluster(s)" % (path, len(a), len(p), len(res["clusters"])))
    if a:
        out.append("")
        out.append("Artefacts (act on these; one is enough evidence):")
        for f in a:
            out.append("  %d:%d  %s %s  %s" % (f["line"], f["col"], f["id"], f["name"], json.dumps(f["text"], ensure_ascii=True)))
    if p:
        out.append("")
        out.append("Pattern hits (places to look, not verdicts):")
        for f in p:
            out.append("  %d:%d  %s %s  %s" % (f["line"], f["col"], f["id"], f["name"], json.dumps(f["text"], ensure_ascii=False)))
    if res["clusters"]:
        out.append("")
        out.append("Clusters (%d+ different patterns in one paragraph):" % CLUSTER_MIN_IDS)
        for c in res["clusters"]:
            extra = (" (" + ", ".join(c["tier1_words"]) + ")") if c["tier1_words"] else ""
            out.append("  paragraph at line %d: %s%s" % (c["line"], " ".join(c["ids"]), extra))
    out.append("")
    out.append("Metrics:")
    out.extend(
        _fmt_metrics(
            res["metrics"],
            ["words", "sentences", "sentence_mean", "sentence_cv", "paragraph_cv", "em_dashes_per_1000", "varied_punctuation", "tricolons", "tier1_per_1000", "tier2_per_1000", "emoji"],
        )
    )
    if res["notes"]:
        out.append("")
        out.extend("Note: " + n for n in res["notes"])
    return "\n".join(map(_printable, out))


def render_profile(m: dict, path: str) -> str:
    out = [path + ":"]
    out.extend(_fmt_metrics(m, [k for k in m if k not in ("openers", "repeated_openers")]))
    out.append("  %-28s %s" % ("openers", ", ".join("%s %s" % kv for kv in m["openers"].items())))
    return "\n".join(map(_printable, out))


def render_compare(res: dict) -> str:
    out = []
    w = res["words"]
    out.append("Words: %s -> %s (ratio %s)" % (w["before"], w["after"], w["ratio"]))
    out.append("Artefacts: %d -> %d   Pattern hits: %d -> %d" % (res["artefacts"]["before"], res["artefacts"]["after"], res["patterns"]["before"], res["patterns"]["after"]))
    out.append("")
    if res["missing"]:
        out.append("Missing from the rewrite (check each was meant to go):")
        for kind, items in res["missing"].items():
            out.append("  %s: %s" % (kind, "; ".join(items)))
    else:
        out.append("Missing from the rewrite: nothing")
    if res["added"]:
        out.append("New in the rewrite (each needs a source, or it is an invention):")
        for kind, items in res["added"].items():
            out.append("  %s: %s" % (kind, "; ".join(items)))
    else:
        out.append("New in the rewrite: nothing")
    out.append("")
    if res["quantity_warnings"]:
        out.append("Check these quantities against the source:")
        out.extend("  " + warning for warning in res["quantity_warnings"])
        out.append("")
    for key, changes in res.items():
        if not key.endswith("_warnings") or key == "quantity_warnings" or not changes:
            continue
        out.append("Check these %s changes against the source:" % key[: -len("_warnings")])
        for change in changes:
            out.append("  %s -> %s" % (change["before"], change["after"]))
        out.append("")
    out.append("Voice drift (FLAG = a move towards model house style, or a big move either way; each flag needs a reason from the brief):")
    for d in res["drift"]:
        out.append("  %-26s %6s -> %-6s %s" % (d["metric"].replace("_", " "), d["before"], d["after"], "FLAG" if d["flag"] else ""))
    if res["artefacts_after"] or res["patterns_after"]:
        out.append("")
        out.append("Still in the rewrite:")
        for f in res["artefacts_after"] + res["patterns_after"]:
            out.append("  %d:%d  %s %s  %s" % (f["line"], f["col"], f["id"], f["name"], json.dumps(f["text"], ensure_ascii=False)))
    return "\n".join(map(_printable, out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bluepencil", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="find artefacts and pattern hits")
    s.add_argument("file")
    s.add_argument("--json", action="store_true", help="print JSON instead of text")
    s.add_argument("--quotes", action="store_true", help="also scan block quotes")
    s.add_argument("--plain", action="store_true", help="the destination does not render markdown")
    s.add_argument("--guide", nargs=2, metavar=("MODE", "GENRE"), type=str.lower,
                   help="include the mode rules and genre card, e.g. --guide light email (none skips the card)")
    s.add_argument("--fail-on", choices=["artefacts", "patterns", "none"], default="none",
                   help="exit 1 if the scan finds any; patterns includes artefacts")
    p = sub.add_parser("profile", help="voice profile of one text")
    p.add_argument("file")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    c = sub.add_parser("compare", help="compare a source and its rewrite")
    c.add_argument("old")
    c.add_argument("new")
    c.add_argument("--context", metavar="FILE", help="other source material, such as the brief or notes: its facts are not new")
    c.add_argument("--json", action="store_true", help="print JSON instead of text")
    c.add_argument("--fail-on", choices=["missing", "added", "none"], default="none",
                   help="exit 1 if the rewrite dropped or added a fact")
    args = ap.parse_args(argv)
    if args.cmd == "compare" and [args.old, args.new, args.context].count("-") > 1:
        ap.error("only one of OLD, NEW and --context can be - (standard input)")

    if hasattr(sys.stdout, "reconfigure"):
        # A file name that is not valid text must not stop the report.
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    # Exit codes: 0 done, 1 --fail-on found something, 2 bad usage or input.
    try:
        return _run(args)
    except InputError as e:
        print("bluepencil: %s" % e, file=sys.stderr)
        return 2


def _emit(text: str) -> None:
    """Print the report. If the reader has closed the pipe, as "| head" does,
    stop writing without a traceback; the exit code stays the same."""
    try:
        print(text)
        sys.stdout.flush()
    except OSError as e:
        # Windows reports a closed pipe as EINVAL, not as a broken pipe.
        # Elsewhere EINVAL is a real error, so it is raised.
        if not (isinstance(e, BrokenPipeError) or (os.name == "nt" and e.errno == errno.EINVAL)):
            raise
        # Send what is left in the buffer to nowhere, so that the flush at
        # exit does not fail again.
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        os.close(devnull)


def _run(args) -> int:
    if args.cmd == "scan":
        guide = _guide(*args.guide) if args.guide else None
        res = scan(_read(args.file), keep_quotes=args.quotes, plain=args.plain)
        if guide:
            res["guide"] = guide
        if args.json:
            _emit(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            _emit(render_scan(res, args.file) + ("\n\n" + guide if guide else ""))
        if args.fail_on == "artefacts" and res["artefacts"]:
            return 1
        if args.fail_on == "patterns" and (res["artefacts"] or res["patterns"]):
            return 1
        return 0
    if args.cmd == "profile":
        res = profile(_read(args.file))
        _emit(json.dumps(res, indent=2, ensure_ascii=False) if args.json else render_profile(res, args.file))
        return 0
    context = _read(args.context) if args.context else ""
    res = compare(_read(args.old), _read(args.new), context=context)
    _emit(json.dumps(res, indent=2, ensure_ascii=True) if args.json else render_compare(res))
    if args.fail_on == "missing" and res["missing"]:
        return 1
    if args.fail_on == "added" and res["added"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
