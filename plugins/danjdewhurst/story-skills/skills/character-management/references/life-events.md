# Changes, death and revival

## Changes over time

Preserve opening values. Record only established changes at the supplied level of detail. Use exact chapter ids, including leading zeros. Add ordered scalar changes from the first applicable chapter, even planned chapters without files:

```yaml
progressions:
  - from: chapter-10
    field: scar
    value: "Jaw to collarbone, taken holding a door"
  - from: chapter-14
    field: role
    value: antagonist
```

Use valid roles/statuses and kebab-case fields. Never change lists this way. For evolving relationships use a progression like `field: standing-with-kael`, `value: estranged`, never a top-level spoiler. Describe changes in story terms in the body.

Before drafting or revising use `story knowledge {id} --at chapter-NN` for effective state (date if both dated, else number). Reveal only reader-knowledge. Act on character-knowledge marked do not reveal without stating it.

## Death and revival

Preview each candidate with `story impact die {id} chapter-NN --path .` or cuts with `story impact remove character {id} --path .`. Show breakage first.

- For impact and first `died-in` require an existing chapter file (outline allowed). Keep alive until drafted, then deceased. When `current-chapter` reaches the death, remove only that character’s entry from `character-state` in `continuity/state.md`. Preserve all other entries.
- In later chapters and scenes move memory, letter and flashback-only appearances from cast and POV to mentions. For posthumous narrators retain POV plus mentions only. Check later appearances and knowledge. Date nonlinear chapters and assign `strand` for dual timelines.
- Set `revived-in` to permit cast from revival. Mark alive when drafted. Counter any deceased progression with alive there. For second death keep original death/revival fields and add deceased status progression from second death, changing current status only once drafted.
