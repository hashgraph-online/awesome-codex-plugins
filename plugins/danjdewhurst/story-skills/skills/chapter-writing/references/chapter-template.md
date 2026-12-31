# Chapter Template

## Record the finished chapter

1. Use `scene-template.md` for every `scenes/chapter-{NN}-scene-{NN}.md`. Record actual cast, POV, location, arcs, state changes, goal outcomes and chapter `hook`. Set dates (ISO or book calendar), times and travel hours as soon as known. Undated scenes lose clock and route checks.
2. Mark advanced arc points and set planned events' Chapter in `plot/timeline.md` to `Ch {N}`. Add chronological rows only for new events or revealed backstory. Scene dates drive `story timeline`.
3. Only now open `continuity/state.md`. Carry forward `current-chapter`, `character-state` (character, location, physical, emotional), `object-state` (artifact, owner, status, since) and `knowledge-state` (character, knows, learned-in) in **frontmatter**. Give series reveals stable `fact` ids per series-continuity. Flag character file changes for the user.
4. Update each setup once. For promises/clues set `status: planted` and `planted: chapter-{NN}` or `status: paid-off` and `payoff: chapter-{NN}`. For questions set `introduced: chapter-{NN}` or `status: answered` and `resolved: chapter-{NN}`. Create new records with `story add promise '{Title}' --planted chapter-{NN}`, likewise clue, or `story add question '{Title}' --introduced chapter-{NN}`. Only unrecorded hints use arc Foreshadowing rows (chapter and planted/paid-off).

Set the newly drafted chapter and its drafted scenes to `status: draft`. Keep later revision statuses and leave planned scenes at `outline`.

After project edits run `story reindex .`, `story wordcount . --write` and `story check .`.

Use this template when creating a new chapter file at `chapters/chapter-{NN}.md`.

```yaml
---
title: "{Chapter Title}"
number: {N}
pov: {character-kebab}
locations:
  - {location-kebab}
characters:
  - {character-kebab}
mentions:
  - {referenced-character-kebab}
arcs-advanced:
  - {arc-kebab}
status: {outline|draft|revised|final|complete}
date: {YYYY-MM-DD}
time: "{HH:MM}"
hook: {cliffhanger|question|revelation|reversal|decision|emotional|resolution}
word-count: {N}
---
```

Without scenes set chapter date/time for timeline and clock checks. Drafts need a hook. Three consecutive resolution endings warn. Use `mentions` for references, memories, recordings and flashbacks.

## Outline

*Beat-by-beat outline approved before writing:*

1. {Beat 1 - what happens, what it accomplishes}
2. {Beat 2}
3. {Beat 3}
...

**Arc beats advanced:** {Which plot points this chapter hits}
**Foreshadowing planted:** {Any setups placed}
**Foreshadowing paid off:** {Any earlier setups resolved}

---

## Chapter Text

{Full prose goes here}
