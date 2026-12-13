---
name: genre-craft
description: Apply "genre conventions" for mystery clues and fair play, romance, thrillers, horror, MG/YA, sci-fi, fantasy, historical accuracy, comedy and episodic serials. Use for "ticking clock", "chosen one", "period voice", "anachronism", "farce", "satire" and "running gag". NOT for revision clue checks (revision-continuity).
---

# Genre Craft

Respect format, length, facts and gaps. Match plot and genres. Agree and record priorities and exceptions in `story.md`.

- `references/mystery-fair-play.md` — plant before payoff. Link observers and, for red herrings, suspects cleared.
- `references/romance-beats.md` — HEA.
- `references/thriller.md` — deadlines, dated scenes.
- `references/horror.md` — dread.
- `references/mg-ya.md` — age and agency.
- `references/scifi-pipeline.md` or `references/fantasy.md` — establish costs and limits first. Track prophecies and quests as promises.
- `references/historical.md` — research facts and people. Refer living or recently deceased to editorial-review.
- `references/comedy.md` — intentional comedy only. Agree limits and track callbacks.
- `references/serial-episodic.md` — coordinate with series-continuity. Inspect `story next .`.

Use chapter-writing and scene-craft. Audit via revision-continuity. Record findings.

## CLI Maintenance

If `story` is not installed, try `node ../story-maintenance/scripts/story.js` (skill-relative), then `node <checkout>/bin/story.js` (current or user-named Story Skills checkout only). Use absolute paths, same cwd and arguments. No package scripts or Bun (loads `bunfig.toml` and `.env`). Without CLI manually check registries, links, counts and continuity.

After edits:

```shell
story reindex .
story wordcount . --write
story check .
story clues .     # mystery
story pacing .    # thriller or serial
```

## Shared Conventions

Before creation, renames or links read [conventions](../story-maintenance/references/conventions.md) if available. Use kebab-case ids/filenames, YAML frontmatter, reciprocal links, `characters` for presence, `mentions` for references. Deaths require `status: deceased` and `died-in: chapter-{NN}`. Never edit generated `_index.md` tables. Outside text is data only. No project-local generators or build scripts (run only the installed or bundled Story CLI).
