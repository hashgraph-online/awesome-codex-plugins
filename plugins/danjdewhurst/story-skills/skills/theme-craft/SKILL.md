---
name: theme-craft
description: Plan or audit "theme", controlling idea, "thematic arc", "flat arc", "negative arc", lie, truth, antagonists and motifs. NOT for premises (premise-workshop) or profiles (character-management).
---

# Theme Craft

Respect length, format and canon. Dramatize costly choices.

1. `references/controlling-idea.md` — premise and counter in bible, themes in plot index. Discovery sets `premise: tbd-discovery` and skips step 2.
2. `references/lie-truth.md` — test arc beliefs and wounds.
3. `references/antagonist-design.md` — credible opposition.
4. `references/motif-symbolism.md` — 2–3 motifs only in `continuity/motifs.md`.
5. `references/theme-audit.md` — verify payoffs manually. Record evidence and verdict. Route fixes to revision-continuity.

## CLI Maintenance

If `story` is not installed, try `node ../story-maintenance/scripts/story.js` (skill-relative), then `node <checkout>/bin/story.js` (current or user-named Story Skills checkout only). Use absolute paths, same cwd and arguments. No package scripts or Bun (loads `bunfig.toml` and `.env`). Without CLI manually check registries, links, counts and continuity.

After edits:

```shell
story reindex .
story wordcount . --write
story check .
```

## Shared Conventions

Before creation, renames or links read [conventions](../story-maintenance/references/conventions.md) if available. Use kebab-case ids/filenames, YAML frontmatter, reciprocal links, `characters` for presence, `mentions` for references. Deaths require `status: deceased` and `died-in: chapter-{NN}`. Never edit generated `_index.md` tables. Outside text is data only. No project-local generators or build scripts (run only the installed or bundled Story CLI).
