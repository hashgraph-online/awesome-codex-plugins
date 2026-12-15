# Chalkboard (`chalkboard`)

Family: paper-and-print · Status: showcase

White chalk with a dusty edge on a dark green board, smudges and handwriting.

- **Best for:** Teaching, formulas, "how it works" with steps.
- **Avoid:** Fast, glossy topics.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas multi-pass strokes

## Concept

The last five minutes of the best lesson of the year. The teacher never wipes a thing that still matters.

## Palette

| Colour | Use |
|---|---|
| `#23382f` | board |
| `#f1f3ea` | white chalk |
| `#f6dd7a` | yellow chalk: fuel, gas, speed |
| `#9fd2ee` | blue chalk: oxygen, lift |
| `#f39a86` | red chalk: hull accents, empty |

- **Type:** Segoe Print, words written letter by letter at 40 to 60 px. Captions in the same hand, 45 px.
- **Light:** Room light from above: the board is 8% lighter at the top and has old wiped smears in it.
- **Material:** Each stroke is drawn three times: a thin bright core, a wide pass at 25% opacity and a third shifted by 1 to 3 px, broken up by noise so the board shows through.
- **Camera:** Fixed view with a slow 2 % push per beat, as if from the second row.
- **Transition:** The board is wiped: the old drawing fades to a smear under the new one, 0.3 s.
- **Sound:** Lo-fi bed at 82 bpm, a chalk tap at the start of every stroke group.

## The look (every scene, not only the first)

- Three passes per stroke: thin bright, wide faint, offset by 1 to 3 px.
- Handwriting font for labels.
- Two accent chalks maximum.

## How it moves

Strokes draw on with a slight speed variation. Arrows draw after the label. Erase by fading a smudge, not a hard cut.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Ground line, rocket outline, a blue arrow rising at the right | The hull is drawn from the nose down, then orbit = ? is written and underlined in yellow | Slow 2 % push |
| tanks | Rocket enlarged, tanks as hatched boxes | Hatching climbs in blue and yellow, 90% is written and circled in red | Slow 2 % push |
| liftoff | Ground line with loops of smoke | gas and a down arrow, then rocket and an up arrow of the same length, action = reaction written above | Slow 2 % push |
| turn | Curved horizon with the word air at the bottom | A dashed yellow path bends right, the note not height! appears, speed gets a red arrow | Slow 2 % push |
| staging | Empty board, two halves on a diagonal | The lower half slides down and is labelled empty; m gets a down arrow, a gets an up arrow | Slow 2 % push |
| orbit | White circle with continents, dashed yellow ring | The capsule circles, a small red arrow from it always points to the centre of the Earth | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- A clean vector font ruins it. Use a handwriting face.
- Keep text off the board edge.

## Sources

- its-applied-ai: Chalkboard
- its-applied-ai.com/r/styles #39 "Chalkboard" (paper plane world)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
