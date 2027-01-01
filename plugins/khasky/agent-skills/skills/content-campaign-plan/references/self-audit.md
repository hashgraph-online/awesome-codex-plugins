# The self-audit

Phase 6 of the run, before delivery, always. Read it before reading the first returned post for defects. The rules the posts are read against are in `references/brief-and-post-rules.md`.

Two stages, never merged: list every finding across the whole batch first, then fix. Editing while reading collapses the audit onto whichever defect is most salient and goes blind to the rest, and a rewrite performed without the full list leaves the surviving tells *more* visible rather than fewer — paraphrase does not remove structure. So: run the passes below in detection mode, each finding quoting the span it is about, then fix post by post, deepest layer first.

One pass at a time. A single read against the whole rule list finds one dimension and misses the others; the passes are cheap and the combined read is what fails.

## The passes

1. Structure pass — runs first, because it is the layer a later rewording cannot repair.
   - *Outline test*: list the opening line of every post in the batch, per platform, and read them as a list. A clean progression that summarizes the campaign means the batch was generated to a template.
   - *Question sequence*: what question does each post answer? A batch that walks *what is it → why it matters → how to use it → what's next* is a machine shape; so is a long post whose sections do the same internally.
   - *Position tells*: uniform paragraph and post lengths across the batch, the key line always closing the post, lists of exactly three everywhere, the same connective at every turn, the CTA always in the same position.
   - *Stance*: a comparison with no verdict, a recommendation with no condition that would change it, a post with no opinion the reader could disagree with.
   - *Shape variety*: openers and closers repeated across the batch even when the text differs.
2. Slop pass — vocabulary and syntax, against the Phase 5 rule list; if `humanize-en` is installed, use its catalogs and its structure pass. Habits listed in the voice profile's *Personal tics* section are not findings — that section exists to stop this pass from deleting the author's actual voice.
3. Length pass — count characters per post (a script or `wc -m`, not eyeballing) against the Phase 3 limit for its platform, including hashtags and links. Over-limit → rewrite shorter, never plan on "the platform will truncate".
4. Claim pass — spot-check every number and factual claim against the knowledge map, including words visible inside a supplied picture; anything not in the map is removed or moved to the Unverified list and surfaced. The same pass reads every post, caption and alt text for private material from the sources (secrets, internal hosts and IPs, account IDs, env values, user- or machine-revealing paths, client, colleague and internal-project names); each hit is replaced with a placeholder or removed, and a post that cannot be told without it goes back with the finding. When Phase 3 read outliers, the copy check in `references/outlier-patterns.md` runs here too.
5. Uniqueness pass — the hard one: no two posts on the SAME platform share the same text, exact or near-verbatim (normalize whitespace, links and hashtags, then compare; a trivially reworded copy counts as a duplicate). A collision is rewritten before delivery, never shipped. Cross-platform copies of one unit are the design, not a finding. Softer bar on top: no two units on one platform share an opening line or an angle+claim pair.
6. Link pass — every post carries the primary link or its platform CTA equivalent; each link actually resolves (request it, don't assume); placement and CTA wording vary across the batch — no stamped closing line; UTM parameters correct where requested, with the user-chosen `utm_campaign` identical on every post; every bio-CTA post ("link in bio") carries its URL in frontmatter `links` and appears in the manifest's Profile prerequisites, and what each bio-CTA promises is satisfiable by the single bio URL recorded there — a CTA naming a page the bio will not hold is a finding, not a nuance. Every platform that needs a `target` has one.
7. Media pass — every `attachments` entry exists on disk, its format matches the platform's verified specs, every media-required post has one, alt text present where the platform supports it; converted assets re-verified (dimensions match the original, quality ≥ 95, transparency handled or flagged), stills cut from a video re-verified — the file opens, its dimensions are what the cut produced, and it shows the moment the post names — and every attachment is a file the user supplied or one cut from their video, never one this run made up.
8. Filename pass — the Phase 4 round-trip parse, re-run on the final set.

## The gate

The gate — how much to change is decided by the count, not by feel. Per post, from passes 1 and 2:

| Findings | Action |
| --- | --- |
| Any structural finding from pass 1, or 3+ findings total | Rewrite the post from its angle. Patching a structural defect with word choice is what produces text that reads scrubbed rather than written |
| 1–2 vocabulary or syntax findings | Fix in place |
| None | Ship it |

A rewritten post re-enters at pass 1 — its replacement is new text and has not been audited.

## Making the fixes

Fix operations skew replace and delete over insert. The only fix that may lengthen a post is real specificity taken from the knowledge map; a cliché replaced by a blander paraphrase, or a cut line replaced by generic description, makes the post worse in the exact way that reads machine-made.

Over-correction advisory. Report, do not "fix": a post with no contraction anywhere, deliberately jagged sentence lengths, a rarity in every line, zero plain sentences. Scrubbing every tell produces its own recognizable signature. Some looseness is part of human writing — leave a post its ordinary sentence.
