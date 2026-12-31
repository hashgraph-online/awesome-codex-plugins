"""The words a request is searched for, and the same words in the names that code uses."""

from __future__ import annotations

import functools
import re

from ..changes import leftover_comments as _leftover_comments

NAME = re.compile(r"[^\W\d_][\w$]*")
LETTERS = re.compile(r"[^\W\d_]+")
SAID = re.compile(rf"{NAME.pattern}(?:-{NAME.pattern})*")  # In a sentence, `rate-limit` is one name.
VOWEL = re.compile(r"[aeiouy]")
SHORT = re.compile(r"(?:[^aeiouy]|(?<=[gq])u(?=[aeiouy]))*[aeiouy][^aeiouwxy]")  # Such as `not`, which an e makes another word.
# These only look as if they had an ending.
KEPT = frozenset("alias atlas aws bias bonus bus canvas cms dns embed focus gas gps ios lens news nfs pos setting sms sns sqs status tls virus".split())
FREED = frozenset("agreed decreed disagreed freed guaranteed refereed".split())  # Whose `ed` ends no `need` or `speed`.


@functools.lru_cache(maxsize=None)
def stem(word: str) -> str:
    """A word in small letters without the endings that tell how many or when, after the first steps of Porter's rules for English: `category` and
    `categories` come to the same, as do `note` and `noted` or `run` and `running`, and `not` stays apart from `note`."""
    if len(word) > 4 and word.endswith(("ies", "ied")) or word.endswith("es") and word[:-2] in KEPT:
        return word[:-2]
    word = word[:-1] if word in FREED else word
    if word not in KEPT and len(word) > 2 and word[-1] == "s" != word[-2]:
        word = word[:-1]
    if word in KEPT:
        return word
    left = word.removesuffix("ing" if word.endswith("ing") else "ed")
    if left != word and not word.endswith("eed") and VOWEL.search(left) and (len(left) > 2 or SHORT.fullmatch(left)):
        if SHORT.fullmatch(left):
            return left + "e"
        word = left[:-1] if len(left) > 3 and left[-1] == left[-2] and left[-1] in "bdgmnprt" else left
    if len(word) > 3 and word[-1] == "e" and not SHORT.fullmatch(word[:-1]):
        word = word[:-1]
    if word.endswith("ll") and len(re.findall(r"[aeiouy]+", word)) > 1:
        return word[:-1]
    return word[:-1] + "i" if len(word) > 2 and word[-1] == "y" and word[-2] not in "aeiou" else word


def spellings(stem: str) -> tuple[str, ...]:
    """What every word of a stem begins with, one or the other."""
    return (stem, *([f"{stem[:-1]}ing"] if stem[-1] == "e" else [f"{stem[:-1]}y"] if stem[-1] == "i" else []))


def _listed(words: str) -> frozenset[str]:
    return frozenset(map(stem, words.split()))


# Words that hold a sentence together, and those that say what is done to the code: nobody would search for them.
JOINING = _listed("""
    a about after again all also always an and any are as at avoid back be because been before being better between both but by can cannot
    could did different do does doing done during each even every few first for from further get given had has have here how if in instead
    into is it its itself just last let like many may more most much must my need never next no nor not now of off on once one only or other
    our out over own per please properly really same should since so some still such than that the their them then there these they this
    those through thus to together too under until up upon us use used uses using very via want was we were what when where which while who
    why will with within without would yes yet you your
    """)
DOING = _listed("""
    add allow bring bug bump change chore ci clean cleanup correct create doc docs documentation drop enable ensure extra feat feature fix
    handle hotfix implement improve improvement introduce issue keep make merge minor misc missing move new old perf prevent pr provide ref
    refactor release remove rename replace restore revert rework rewrite set show simplify small start stop style support switch test tests
    tweak typo unnecessary unused update upgrade version wip work wrong
    """)
COMMON = JOINING | DOING
# `fix(portal):` and `[portal]` name the place, which somebody who asks for a change does not know.
FRONT = re.compile(r"\s*(?:\[[^\]]{1,40}\]\s*)*(?:[A-Za-z]+(?:\([^)]*\))?!?:\s+)?(?:\[[^\]]{1,40}\]\s*)*")
# So do links, and the names of files with what follows them.
PLACES = re.compile(r"https?://\S+|(?<![\w.@/-])[.@/-]*\w[\w.@-]*(?:/+[\w.@-]+)*\.(?:[cm]?[jt]sx?|pyi?|go|rs|java|kts?|rb|php|cs|swift|vue|svelte|s?css|md|json|ya?ml|toml)\b")


@functools.lru_cache(maxsize=None)
def stems(name: str) -> tuple[str, ...]:
    """The words in a name without their endings, so `users` meets `getUser`, then each two neighbours as one word: a search for
    `openapi` finds `OpenApi`, and one for `oauth` finds `OAuth`."""
    if name.isascii():
        words = [word.lower() for word in _leftover_comments.WORD.findall(name)]
    else:  # The same in other scripts, whose endings nobody knows here.
        words = LETTERS.findall("".join(f" {one}" if one.isupper() and before.islower() else one for before, one in zip(f" {name}", name)).lower())
    whole = [*(word for word in words if len(word) > 1), *map("".join, zip(words, words[1:]))]
    return tuple(stem(word) if word.isascii() else word for word in whole)


def asked(text: str) -> tuple[str, ...]:
    """What a search for these words would look for, each once: neither a place they name nor a word that says nothing about it."""
    said = PLACES.sub(" ", FRONT.sub("", text, count=1))
    return tuple(dict.fromkeys(word for name in SAID.findall(said) for word in stems(name) if word not in COMMON))
