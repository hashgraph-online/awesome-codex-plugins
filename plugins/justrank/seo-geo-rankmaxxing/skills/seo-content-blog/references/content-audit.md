# Judging existing content

Read the page as served (the HTML source, not only the rendered view). Every finding quotes the
sentence or value that proves it. Rate each area `good`, `weak` or `missing`.

## Usefulness

- Does the first screen answer the query? How much text comes before the answer?
- Could the reader act after reading (steps, prices, criteria, contact)?
- What is here that the other ranking pages do not have? "Nothing" is the main finding.
- Thin or near duplicate pages: same template with a swapped city or product name.

## Experience, expertise, authority, trust

- Author or business named, with a reason to believe them.
- Signs of first hand experience: own photos, numbers, examples.
- Sources linked for claims; dates visible and believable.
- Contact details, company data, returns or privacy pages reachable.
- Health, money, legal and safety topics need all of the above; say when an expert should review.

## Readability

- Sentences that carry one idea; terms explained at first use.
- Headings that let a reader find one answer by scanning.
- Walls of text, filler introductions, repeated conclusions.
- Text works on a phone: tables and images do not overflow.

## Ready to be quoted by AI answers

- Passages that answer one question completely without the surrounding text.
- Named subjects instead of "it" and "this" at the start of key sentences.
- Facts with units, dates and conditions.
- Text present without JavaScript; AI bots allowed in `robots.txt` (checked by `seo-geo-audit`).

## Stock AI phrasing

Flag phrases that fill space and say nothing, in any language. English examples: "in today's
fast-paced world", "delve into", "unlock the power of", "it is important to note that", "in
conclusion", "whether you are X or Y", "game changer", "seamless". Polish examples: "w
dzisiejszym dynamicznym świecie", "warto zauważyć, że", "podsumowując", "kluczowym aspektem
jest", "nie tylko X, ale także Y" used again and again. Also: every section ending with a summary
of itself, and lists of three adjectives.

Report the pattern with examples and suggest a concrete replacement. Do not claim a text was
written by a machine; these are signs of weak writing, not proof.

## Invisible and odd characters

They arrive with copy and paste and can break search, matching and layout. Look for zero width
space, joiners and word joiner (U+200B, U+200C, U+200D, U+2060), byte order mark inside text
(U+FEFF), soft hyphen (U+00AD), direction marks (U+200E, U+200F, U+202A to U+202E), tag characters
(U+E0000 to U+E007F) and narrow no-break space (U+202F).

```sh
python3 -c '
import sys, unicodedata
odd = {0x200B,0x200C,0x200D,0x2060,0xFEFF,0xAD,0x200E,0x200F,0x202F,*range(0x202A,0x202F),*range(0xE0000,0xE0080)}
for n, line in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
    for ch in line:
        if ord(ch) in odd:
            print(n, "U+%04X" % ord(ch), unicodedata.name(ch, "tag or unnamed"))
' page.html
```

Some are correct: joiners inside emoji and some scripts, soft hyphens added on purpose. Report
them; remove only what is clearly accidental.

## Result

For each page: verdict (keep, improve, merge into another page, remove), the 3 changes that matter
most, and who does them.
