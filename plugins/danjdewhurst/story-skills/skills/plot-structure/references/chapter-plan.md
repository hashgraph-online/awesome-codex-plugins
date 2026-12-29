# Chapter beats, timeline and reordering

## Recording Beats on Chapters

- Use `story add chapter '{Title}' --number {N} --pov {id} --arc {arc-id}` with optional `--beat '{Beat}'` or set `beat` on existing chapter. Use model or author label up to 60 characters. Quote numeric, colon or # values. Put details in Outline. Mark only the first chapter of a beat and omit between beats.
- Use `story add scene '{Title}' --chapter chapter-{NN} --scene {M} --pov {id} --location {id}`. Plan scene outcome (yes, no, yes-but, no-and) and chapter hook (cliffhanger, question, revelation, reversal, decision, emotional, resolution) with scene-craft. Sync `arcs-advanced`. Follow chapter-writing for approved prose.

## Timeline

Maintain chronological `plot/timeline.md` rows (When | Event | Arc | Chapter). Use relative time or backstory age, concise event, arc display name or dash, `Ch {N}` once written or dash for backstory/unwritten. Update display names manually after arc rename. Compare against `story timeline .`. Correct plan to match actual scene dates/times without duplicating each scene. Inspect `story diagram timeline` and `story diagram arcs`. Save diagrams only under dist/.

## Reordering

Both `story impact` and `story move --dry-run` copy the project to a temporary folder and can copy linked books and translation sources. If the author forbids copies of any affected book, inspect the files in place and stop before previews or moves.

Show proposed order and findings added or cleared in scratch previews such as `story impact move scene chapter-{NN}-scene-{MM} --chapter chapter-{NN} --path .` or `story impact die {character-id} chapter-{NN} --path .`.

Before any move, obtain approval and create a fresh Git tag or Story snapshot per `../../revision-continuity/references/draft-versions.md`. Stop without the guide or a successful backup. Preview each move with `--dry-run` against the current files, show affected files and get separate move approval before applying it.

- Move a scene to another chapter with `story move scene chapter-{NN}-scene-{MM} --chapter chapter-{NN} --path .` (next free number; add `--scene {M}` to place it), or reorder within its chapter with `--scene {M}` alone
- Renumber a chapter with `story move chapter chapter-{NN} --number {N} --path .`. A taken number is refused, so to open a gap move the later chapters up one, highest first, then `story add chapter '{Title}' --number {N}`
- Check automatic id and link rewrites. Update Ch cells, prose and outline references manually. Follow revision-continuity for splits and merges.

After project edits run `story reindex .`, `story wordcount . --write` and `story check .`.
