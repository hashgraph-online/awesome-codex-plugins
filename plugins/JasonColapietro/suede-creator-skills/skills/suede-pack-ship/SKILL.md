---
name: suede-pack-ship
description: "Use when asked to \"ship a Suede skill\", add a skill to Suede Skills or refresh a first-party listing after a pack change. Check registration, rebuild cards and docs, pin the reviewed files, verify the current theme and flag version drift or a stale changelog. NOT FOR: shipping an app, general code review (suede-code) or a registry release."
metadata:
  display-name: "Suede Pack Ship Skills"
---

# Suede Pack Ship Skills

Take one Suede Skills change from source to a reviewed pull request. Make every
public description, count and directory report traceable to the same change.

## Compatibility

Work at the root of a trusted checkout of `JasonColapietro/suede-creator-skills`.
The commands below live in that repository. Use its locked dependencies, a
full Git history with an up-to-date `origin/main`, Node, Python with the test
requirements, and Chromium with Playwright for browser checks. Read the local
working agreement first. If the checkout predates the helper, use the steps
below to identify gaps and report which checks remain unverified.

## Boundaries

- Keep audit requests read-only. Separate unrelated work and preserve user edits.
- Never invent a review, score, citation, landing commit or release date. Keep
  earlier intake receipts intact. Preserve third-party listings and licenses.
- Use the repository's normal review process within the requested scope.
  A pack change does not authorize tags, registry publishing or announcements.

## 1. Establish the baseline

Run `git status --short` and `node scripts/pack-ship.mjs check`. Record pre-existing
issues. The command checks registration and compares files at the repository root
and under `skills/` with the current directory receipt and active updates. A new
root file can change the evidence even when every skill description is identical.

The check also compares all five README graphics and the pack map alt text
with fresh output from the catalog. It lists each stale or missing graphic
without writing files. A correct headline can hide missing squares, outdated
specialty counts or omitted skills. Run `node scripts/build-readme-art.mjs`
to refresh just the artwork and alt text. The prepare phase runs it too.
Review both hero sizes, the pack map, the routing diagram and the grade
illustration. Confirm each specialty’s tiles fit its panel.

The check starts all 12 MCP profiles offline, including the artist and consumer
aliases. Compare each profile's list and direct skill lookups with its bundle
or specialty. Check specialty and lane counts against the visible skills and
omit empty groups. Match the full Codex and Claude Code commands to the installer.
For a narrower Codex install, include exactly the folders in that profile.
Inspect the reported profile, tool and skill before editing the catalog or server.
Never execute an install command during this check.

Check both first-install steps on every skill page against the installer.
The Codex copy button must register the marketplace before adding the plugin.
The catalog version, date and three latest entries come from the homepage.
Run `npm run build:shiplog` when they differ and check the full history link.

Compare each directory sitemap date with the page’s declared `dateModified`.
The check reports the URL and both dates. Review the page, then run
`node scripts/generate-sitemap.mjs` if its declaration is correct. Dates
derived from Git retain their merge grace period.

Check the version report even when the inventory matches. It compares the
working tree with the last change to `VERSION` on the first-parent history of
`origin/main`. A warning lists skills added, updated or removed while plugin
versions stayed the same. Scripts and references count. Generated `CARD.md`
changes alone do not. Existing installs may report that they are current
while missing these changes. Report the affected skills and recommend a
version bump for the next release. Only publish to the requested registries
when authorized. A version bump alone does not prove publication.

The changelog warning starts at 30 commits. It considers both the prepared
base and the advertised total, including the expected merge. At 41 the limit
is exceeded. When warned, inspect the changes since the last entry, run
`npm run build:shiplog` and review the dates, commit counts and linked base.
Keep a prepared entry marked prepared until its landing commit exists.

## 2. Register and rebuild

For an addition, follow [the registration checklist](references/registration.md).
For an edit, check only the affected fields. Reproduce the reported failure
before fixing it. Include a positive control and a regression case.

Run `node scripts/pack-ship.mjs prepare`. Review the diff for the router,
catalog lines, generated cards, install metadata, related links, public names,
counts, book and PDF, benchmark pages, sitemaps and listings. The first count
pass may report a stale book. The strict pass after regeneration must explain
any remaining failures. Leave dated posts alone.

## 3. Refresh the directory when the inventory changes

Commit the intended source and generated pack files together. Check that
`git status --short` is empty. Use the actual assessment date and a verified
local bundle of the indexed README files. For example, with both variables set:

```sh
node scripts/pack-ship.mjs directory "$CITATIONS" "$ASSESSMENT_DATE"
```

This pins the clean source commit, generates a separate intake receipt and
rebuilds directory reports, benchmark links and sitemaps. Check the preserved
external record count and first-party scores. Commit those outputs separately.
If another root or skill file changes, review the new source and repeat the
intake. Preserve the reviewed commit in history when merging.

## 4. Verify the display and the change

Run `node scripts/pack-ship.mjs preview suede-pack-ship`, replacing the example
slug with the affected skills, separated by spaces. The helper builds the
production Skills site, serves it over loopback HTTP and checks the homepage,
catalog, installer and selected pages at 320, 390 and 1280 pixels. It checks
the catalog commands, each installer tab and the command boxes on skill
pages after fonts and layout settle. It clicks both copy buttons and checks
the copied commands in an isolated browser. Run `node scripts/pack-ship.mjs
preview --all` to cover every skill page as CI does. Inspect the PNGs for
clipped text, incorrect links and misplaced content. A local file URL
can silently drop the theme. Never use one as visual evidence.

Run `node scripts/pack-ship.mjs check`, `git diff --check origin/main...HEAD` and
`npm test`. Follow the requested review or merge scope. After a merge, verify
the published URL and that the source revision remains reachable on main.

## Example

A new skill appears on the homepage, but the directory lacks its listing.
The check also flags a changed README and skill card. Register the missing
slug, regenerate the pack, then pin the clean commit. Confirm a second check
reports matching inventories. Remove the theme in a disposable fixture and
confirm preview rejects it before accepting screenshots from the intact build.

## Output

Report the plugin version, changed skills, reviewed revision, directory coverage, changelog
distance, tested URLs and widths, test result and PR state. Link the evidence.
Distinguish a local preview from a verified deployment. Identify unresolved
issues and give the next concrete recovery step for each.
