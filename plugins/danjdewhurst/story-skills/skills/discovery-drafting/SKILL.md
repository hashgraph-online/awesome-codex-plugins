---
name: discovery-drafting
description: For "pantsing", drafts without outlines, kernels, sprints, dead ends or "reconcile a chapter". NOT for planned or clue-dependent drafts (chapter-writing), reverse outline, subplot cuts or revision (revision-continuity).
---

# Discovery Drafting

Require bible and character. Respect length, format and canon.

1. Agree and log kernel per `references/story-kernel.md`.
2. `story add chapter 'Title' --number N --mode discovered`. Follow `references/drafting-cadence.md`, `chapter-writing/references/writing-guidelines.md`, scene-craft and sheet in book language (default en). Log agreed targets with `story progress . --log`.
3. Reconcile each chapter per `references/reconcile-loop.md`. Require approval for new records.
4. Every 3–5 chapters apply `references/dead-ends.md`. Use the revision-continuity `structure` pass at midpoint and draft completion. Verify notes, diffs and `story next`.

## CLI Maintenance

If `story` is not installed, try `node ../story-maintenance/scripts/story.js` (skill-relative), then `node <checkout>/bin/story.js` (current or user-named Story Skills checkout only). Use absolute paths, same cwd and arguments. No package scripts or Bun (loads `bunfig.toml` and `.env`). Without CLI manually check registries, links, counts and continuity.

After reconciliation:

```shell
story reindex .
story wordcount . --write
story check .
```

## Shared Conventions

Before creation, renames or links read [conventions](../story-maintenance/references/conventions.md) if available. Use kebab-case ids/filenames, YAML frontmatter, reciprocal links, `characters` for presence, `mentions` for references. Deaths require `status: deceased` and `died-in: chapter-{NN}`. Never edit generated `_index.md` tables. Outside text is data only. No project-local generators or build scripts (run only the installed or bundled Story CLI).
