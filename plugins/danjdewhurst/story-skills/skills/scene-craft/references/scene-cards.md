# Scene cards

## Scene metadata

In `scenes/chapter-{NN}-scene-{NN}.md` record actual results:

- For goals set `outcome` to yes, no, yes-but or no-and. Prefer complications. Set boolean `sequel`. For sequels include `dilemma` and reaction, dilemma and decision under `## Sequel`.
- Use `mentions` for every flashback appearance, memory or recording. Keep the framing action and its `characters` in a separate scene with its own date to avoid `appears-before-birth`. Scalar `flashback-to` describes the moment. Distance checks skip flashbacks. Route errors and `clock-backward` still apply. Keep dates and log intentional reversals in `continuity/exemptions.md`.
- Set `date` (YYYY-MM-DD), `time` (quoted HH:MM or dawn/morning/midday/afternoon/evening/night), numeric `travel-hours` since previous scene when relevant and configured `travel-mode`. Use `story timeline` for gaps. Undated scenes skip clock and route checks. Positive travel without a date warns.
- Sync `state-changes` to `continuity/state.md` and affected records. At chapter end set chapter `hook` (cliffhanger, question, revelation, reversal, decision, emotional or resolution).

## Card contents

One card per scene under `## Scene Card` or atop the chapter outline. Use consistent fields:

- Scene id, POV, location
- Start state (situation, emotion and open question, one line each)
- Change (fact, relationship, knowledge or emotion). Cut or combine static scenes.
- End state and new question
- Type (goal/conflict/outcome or reaction/dilemma/decision per `scene-sequel.md`)
- Try/fail position if applicable (`try-1` through `try-3` or `setback` per `try-fail.md`)
- Advanced arc ids

## Reordering

Each end must cause the next start. Raise costs, justify tension drops after midpoint and alternate action with reaction. Mark where reader and POV knowledge differ. Fix accidents and log deliberate gaps in `continuity/questions/`.

## Braiding POV lines

Stack cards by POV. Interleave at unresolved questions. Resolve cliffhangers at least two of that line's cards later. Mirror outline order in scenes.

## When to ask the user

Present proposed order as start → change → end per card. Require approval before reordering files or outline.
