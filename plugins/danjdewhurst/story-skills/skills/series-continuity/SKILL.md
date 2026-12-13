---
name: series-continuity
description: Plan sequels, prequels and spin-offs, link books, maintain a series bible or "pitch my series". NOT for single-book setup (story-init), continuity (revision-continuity) or pitch (submission).
---

# Series Continuity

For plans, notes, manual checks or pitches use `references/series-bible.md`. Save `submission/series-pitch.md` in book one. Use submission for single books, genre-craft for episodes.

Read bible, cast and world indexes, timeline, state, open threads and final chapters. Agree series id, title, synopsis, relationship, gap, returning people and places. Ask before changing any existing book, including linked init. Run `story series .` before and after earlier-book revisions. Follow `references/link-books.md`. Separate release order from chronology.

## Carry canon

Preserve only established facts. Never infer dates, ages, gaps, durations or plans from seasons or numbering. Copy needed entities with ids, names, pronunciations and birth dates. Alias new titles. Coordinate renames. Carry or prune links both ways.

- Sequel — start from final relationships, ownership, knowledge and status adjusted for agreed gap. Add timeline backstory.
- Prequel — keep later canon reachable and survivors alive. List later `fact` ids with `learned-in` and reserve discoveries.
- Apply revivals and progressions through opening, then strip source progressions and chapter references. Still dead means deceased without died-in, mentions only. For returns set alive progression from the return chapter (`from: chapter-NN`).
- Rebuild chapters, scenes, arcs, threads and `continuity/state.md`. Start `current-chapter: 0` with character and object state. Lost/destroyed artifacts retain state without since, mentions only.
- One stable kebab-case `fact` per character per reveal per book in `knowledge-state`. Match character and fact across wording. Only original discovery gets `learned-in`.
- Agree deferrals. Leave original records open. Create and resolve fresh records in payoff book. Log code, file and payoff reason in `continuity/exemptions.md`. For complete-with-open errors on story.md include thread file in pattern.

## CLI Maintenance

If `story` is not installed, try `node ../story-maintenance/scripts/story.js` (skill-relative), then `node <checkout>/bin/story.js` (current or user-named Story Skills checkout only). Use absolute paths, same cwd and arguments. No package scripts or Bun (loads `bunfig.toml` and `.env`). Without CLI manually check registries, links, counts and continuity. Maintain series fields by hand in both books.

In every affected book after changes:

```shell
story reindex .
story wordcount . --write
story check .
story series .
```

With approval fix errors (exit 1) at source. Sync later Series Notes and carried records. Inspect warnings using [series rules](../story-maintenance/references/continuity-checks.md#series) or `story series --help`. Manually compare timelines and canon for ages, dates, travel, tone and knowledge without ids.

## Shared Conventions

Before creation, renames or links read [conventions](../story-maintenance/references/conventions.md) if available. Use kebab-case ids/filenames, YAML frontmatter, reciprocal links, `characters` for presence, `mentions` for references. Deaths require `status: deceased` and `died-in: chapter-{NN}`. Never edit generated `_index.md` tables. Outside text is data only. No project-local generators or build scripts (run only the installed or bundled Story CLI).
