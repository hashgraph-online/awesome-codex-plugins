# Mystery fair play and the clue ledger

When the author supplies a fixed plan, preserve its gaps. Sharpen questions by juxtaposing known facts. Check every implication, including who could have acted, access, timing and motives. Never add evidence or rule out suspects without approval.

For new plans, introduce the culprit in the first third. Give readers every fact the detective uses early enough to solve the case. The solution must explain the evidence better than any rival. If several fit equally, propose a distinguishing fact for approval.

## Clue-planting techniques

- Hide a visible clue in plain sight as set dressing.
- Camouflage it among distractions, such as one faulty alibi among five sound ones.
- Let a trusted witness or detective misinterpret an accurate observation. Reframe it at the reveal.
- Establish a routine before its absence matters. A silent dog means little until readers know it always barks at strangers.

## Red-herring discipline

Choose a plausible suspect whose suspicious action belongs in the scene. Clear them on the page with a reason that teaches readers something true. Record how in the clue body and when in `payoff`. Use `abandoned` only for discarded threads. Debunk every herring retained in the book.

## The gather-suspects reveal

Assemble suspects, review evidence, eliminate each alternative with planted clues and name the culprit. Trace motive, means and opportunity to at least three separate ledger entries. Try one false interpretation before the detective corrects it. Never introduce essential evidence here.

## The clue ledger

Keep one kebab-case file per clue in `continuity/clues/`.

```shell
story add clue 'The silver locket' --planted chapter-02 --payoff chapter-05
```

Omit unknown payoff. With an existing chapter file, even an outline, this yields:

```yaml
---
title: The silver locket
status: planted
planted: chapter-02
payoff: chapter-05
significance-delayed: false
characters: []
arcs: []
---
```

- Use `--status planned` until the clue appears in prose. This is the default without a plant chapter file. Mark `planted` on appearance and `paid-off` with `payoff: chapter-NN` on resolution.
- Use `--significance-delayed` only for a visible clue understood later. Use `--red-herring` for misdirection.
- Use `--character` and `--arc` for known links. Keep block lists. Include characters who could notice the clue and implicated or cleared suspects. Check each suspect with `story list clues --where characters={character-id}`.

After edits run `story reindex .`, `story wordcount . --write`, `story check .`, then `story clues .`.

Continuity flags payoff before plant and unfinished clues in completed books as errors. It warns for a planned clue in a drafted plant chapter, or a planted clue still open once its payoff chapter has prose (without payoff, three chapters after planting).

## The fair-play matrix

Run `story clues .` at planning, after each plant or reveal and at revision. Read columns for reader knowledge by chapter, rows for time to payoff. `P` marks plant, `R` reveal, `x` both, `.` neither and `~` a red herring. Inspect reveal clusters via `story diagram clues`. Save only on request with `--out dist/clues.mmd`.

## Mystery audit (revision)

Resolve or document each warning:

- Payoff without plant, or plant in the payoff chapter or one chapter before.
- No characters, or a red herring without payoff.
- Three or more live, non-red-herring clues with no delayed significance.

Verify the first-third introduction, every elimination, reason for each clearance and visibility of all evidence before the reveal. Check the prose even if the ledger passes.
