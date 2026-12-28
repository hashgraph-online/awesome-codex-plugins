# Output, manifest and final report

Phase 7 of the run, plus the publishing keys Phase 5 adds. Read it before the first file is moved into its date folder.

## The folder

The date folder is the campaign's calendar, so a user opening the folder sees the schedule as folders rather than as a manifest they have to read. The filename keeps its full contract regardless, because the publisher parses the name and never the path. A `one time` campaign still gets its single date folder.

When every file is in place, open the campaign folder on the user's machine and say that it was opened: `explorer` on Windows, `open` on macOS, `xdg-open` on Linux, verified to exist before it is called, skipped in a headless or scheduled run, and a failure is a one-line note rather than an error that stops the run.

## The frontmatter contract

The frontmatter contract is `content-repurpose`'s content keys (`platforms`, `title`, `voice`, `creativity`, `model`, `links`, `hashtags`) plus its `attachments`, exactly as that skill wrote them, and the four publishing keys this skill adds on top: `scheduled`, `timezone`, `targets` where a listed platform needs one, and `status`. Nothing else is added, and nothing that skill wrote is rewritten.

One file per post in the chosen format, named per Phase 4.

- `.md` (default) — YAML frontmatter + body. Frontmatter is the machine-readable contract `content-publish` reads; the filename is its fallback:

```yaml
---
platforms: [daily-dev, facebook-wall, instagram, linkedin]
scheduled: 2026-09-01 10:00
timezone: Europe/Kyiv
title: "Post title as published"
voice: first-person
creativity: 1
model: "<the model identifier the runtime reports>"
targets:                                             # one entry per listed platform that needs one
  facebook-wall: "https://www.facebook.com/example-handle"
attachments:                                         # relative to the campaign folder, must exist;
  - file: media/launch-demo.png                      # a plain path string is also accepted
    alt: "Terminal showing the account switch command"
links: ["https://example.com"]
hashtags: []
status: draft
---
```

- `.txt` / `.html` — the same metadata as a plain header block (`Key: value` lines / a `<pre>` metadata block), then the body. No CSS in the HTML — semantic tags only.
- `.csv` — header row + one data row per file (columns: date, time, timezone, form, platforms, title, targets, body, attachments, links, hashtags, status). Kept per-post so the naming scheme holds for every format.
- `.pdf` — generated from the `.md` via an installed converter (`pandoc --version` exits 0; otherwise say so and deliver `.md` with instructions). The `.md` sources are kept alongside — PDF is for humans; a publisher reads the `.md`.

## The manifest

Plus the manifest `content-campaign/<slug>/campaign.md`: interview answers, which of the three Phase 2 quality probes had to be re-asked and what the second answer added, the interest-gate result per slot (which of the four questions the unit passed, and any unit shipped on a single weak pass), the voice profile used (path and its confidence stamp, or "none"), per-platform limits table with checked-on dates and whether each value was freshly verified or reused from `platform-cache.md`, per-platform best-time windows with sources (or a fallback mark), per-platform overrides, the Profile-prerequisites section (per platform, the exact URL the profile bio must carry for bio-CTA posts), the full schedule table (slot, platform, title, angle, file), which media assets were cut from a supplied video, the outlier study (per platform: posts read, outliers found, the bar applied, the cards and which unit used each, or "declined"), and the Unverified-claims list.

## What the final report cites

The final report cites evidence, not intentions: N posts across M platforms and D days, which Phase 2 quality probes were re-asked and what changed as a result, how many units cleared the interest gate and on which of the four questions, every filename and its frontmatter parse-verified over the whole folder, with the number of posts checked and the findings quoted (a report claiming verified filenames without the count is the claim this check exists to replace), all lengths counted against limits checked on <date> (naming which were reused from the cache and how old those entries are), every posting time traced to a researched best-time window (or marked as a fallback default), every audit pass run with its findings listed and the gate row each post landed on, manifest path, voice-profile status (none by choice, or the profile path with its confidence stamp and the platforms whose sample was too thin), how many stills and shorts were cut from supplied video, and — explicitly — any post or platform that could not be completed and why. Two coverage claims belong in the report and cannot be left implied: every platform the product already has an account on, per the map's Links and CTAs, is either selected or was explicitly declined by the user; and every bio-CTA's promise is satisfiable by the single bio URL recorded in Profile prerequisites. Anything unverifiable (a platform whose limits could not be confirmed, a claim the user asked to keep despite no source) is stated, never implied as fine.
