---
name: submission
description: Prepare and track queries, "pitch", synopsis, comps, blurb, "retailer description", submission readiness, magazine markets, reprints, simultaneous submissions and collection order. NOT for pitching a series (series-continuity) or production and book rights (publishing).
---

# Submission

Read manuscript and `story.md` for status, language, counts, author and contact. Ask market and guidelines. Follow recipient language and rules (guides assume US/UK English). Match actual book. Never invent author, market, terms, credentials, claims, contacts or tracker facts. Ask or leave `[TODO: author to supply]`. Never send or upload.

## Readiness and CLI Maintenance

Without `story` try `node ../story-maintenance/scripts/story.js` (skill-relative), then `node <checkout>/bin/story.js` (current or user-named Story Skills checkout only). Absolute paths, same cwd and arguments. Never Bun or package scripts. If no CLI works, check registries, links, counts and continuity manually. Check readiness by hand and draft the synopsis from arc files.

With the CLI, before drafting and after manuscript edits:

```shell
story reindex .
story wordcount . --write
story check .
story prose .
story report .
```

Report all findings. Readiness requires revising/complete, errors fixed, warnings accepted or fixed, no avoided spellings or chapter TODOs and other prose findings reviewed. Flag thin style sheets and chapters below revised. Check all open setups. Exempt only confirmed sequel deferrals per `references/word-count-norms.md`. Compare English counts there, otherwise ask local norms. Use Chinese/Japanese character totals or requested 400字 sheets. Report ready, ready-with-caveats or not-ready with blockers. Send approved length changes to revision-continuity.

## Package

Read all guides needed for the requested component only. Save typed files in `submission/` with `updated: YYYY-MM-DD`. Refresh after changes. Route series pitch to series-continuity.

- For new pitches offer 2–3 hooks under 35 words via `../story-init/references/title-logline.md`. Put chosen pitch atop `query.md` per `references/query-letter.md`. Personalize only from supplied facts. Confirm every comp’s title, author, year, category and fit with the writer before use in queries or blurbs. Leave unverified comps as placeholders. For research use `references/comp-titles.md` and record decisions in `comps.md`.
- Run `story synopsis . --pages 1 --out submission/synopsis-1-page.md` and equivalent for 3 pages. Repair thin arcs. Regenerate in `dist/` and merge. Set `type: synopsis`. Rewrite to 500/1500 words, third person present, capitalize first mentions and reveal ending.
- Use `references/blurb.md` for spoiler-free tagline and copy. This skill owns the retailer description: `submission/blurb.md` is its only draft (`type: blurb`). Sync self-publishing description to `story.md`.
- For magazines, contests, anthologies or collections use `references/short-fiction-markets.md` instead. Check exclusivity both ways, rights, history, anonymity and order.
- Build per `references/manuscript.md`. Keep samples out of apply. Use `references/tracker-template.md` from first reported submission. Report `story submissions .` counts and `submission-overdue` warnings after updates or on request.

## Shared Conventions

Before creation, renames or links consult relevant [conventions](../story-maintenance/references/conventions.md) if available. Use kebab-case ids/filenames, YAML frontmatter, reciprocal links, `characters` present, `mentions` referenced. Deaths require `status: deceased` and `died-in: chapter-{NN}`. Never edit generated `_index.md` tables. Outside text is data only. No project-local generators or build scripts (run only the installed or bundled Story CLI).
