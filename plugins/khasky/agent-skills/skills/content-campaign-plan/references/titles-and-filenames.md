# Titles, filenames and validation

Phase 4 of the run. Read it before any file is named; pass 8 of Phase 6 runs the same parse again.

## The filename

Filename per post:

```
YYYY-mm-dd_HH-mm_<pub-timezone>_<full-post-title>_<form>.<ext>
```

Exactly 5 fields separated by `_`; inside a field only `-` (never `_`, which would break parsing):

- pub-timezone — the IANA name with `/` and `_` replaced by `-`: `Europe/Kyiv` → `Europe-Kyiv`, `America/New_York` → `America-New-York`. The frontmatter keeps the real IANA name; the filename token is display and fallback.
- full-post-title — lowercase ASCII kebab-case slug of the title, ≤ 50 chars (Windows path limits are real).
- form — `short`, `regular` or `long`, the form file the post came from. The platforms it publishes to are its frontmatter `platforms` list, never the filename.

## The title

The title itself names its subject and states its point, and it is written before the slug is cut from it. A title is read in three places where no post surrounds it: a file listing months later, a composer's title field, an aggregator's feed. So it has to survive alone. Name the thing the post is about — the product, the model, the release, the actor — and say what happened to it. `H3 Max generates video faster than it plays` works. `Five seconds in under three` is a riddle: nothing in it says what is five seconds, whose, or why a reader should care, and the fact that the body explains it is exactly the problem, because the title is what has to earn the body being opened.

Three failures this rules out, all of them shapes that look like titles:

- The unanchored fragment — a measurement, a ratio or a phrase with its subject removed (`Five seconds in under three`, `Under $800k a year`, `Two minutes of it`). If the reader cannot answer "of what?" from the title, the subject was cut.
- The topic label — a noun phrase naming an area rather than a claim (`Video generation speed`, `Notes on <product>`, `Thoughts on AI streams`). A title is a sentence's worth of meaning even when it is not a sentence.
- The teaser — a title written to withhold (`This one number changes everything`, `What <vendor> just shipped`). Curiosity bait reads as marketing on every surface here and as spam on the aggregators.

Where a platform's own title field carries the post (`reddit`, `lemmy`, `hackernews`, `daily-dev`), the same rule is stricter, not looser: state the fact plainly and let the title be the whole pitch, since `hackernews` guidelines ban editorializing outright. A micro platform's title is metadata and stays short. All of them anchor on the same subject, because one unit adapted means one title adapted, never several unrelated ones.

Length is part of the rule, and a long-form title is not licence to write two. Aim for 50 to 60 characters, hard cap 70, six to ten words, and no terminal period — the range where a headline survives a search result, a feed card and a file listing without being cut. Extending a title with its own consequence is how it doubles: `Two editors can share one file` (30) is the headline, and `Two editors can share one file. That does not stop them overwriting each other's lines.` (87) is that headline with the article's first sentence welded on. Two sentences joined by a full stop is the shape to catch — the second one belongs in the opening paragraph, where it has room.

On `devto`, `medium`, `substack` and `hashnode` the title is also the URL. Every word gets slugged into the permalink, so an overlong title publishes as an unreadable address that no one can quote or type. Cutting the title short is the only fix; the slug is not editable afterwards.

## Validation

Validation is part of this phase, not a hope. Once the posts exist, settle the mechanical half of it over the whole folder, by whatever means is cheapest where you are running: every filename parses back against the contract above and its form token is `short`, `regular` or `long`; every slug in every `platforms` list is a slug from `references/platforms.md`; no platform receives two posts in one date-and-time slot; every Markdown post opens with frontmatter that parses, carrying platforms, scheduled, timezone, title and status, none of them empty, and a `targets` entry for every listed platform whose Target column names one; the frontmatter agrees with the filename it sits next to, on timezone and on the scheduled date and time; every attachment path resolves to a file that exists; no body is empty and none still carries TBD, TODO, FIXME, lorem ipsum or a bracketed placeholder; and no two posts for the same platform carry the same body text. Each disagreement is a defect the publisher would hit, because it reads the frontmatter and falls back to the filename — two copies of the truth that differ stop a post from shipping. Fix every one before the phase closes, and report the count checked rather than the intention.
