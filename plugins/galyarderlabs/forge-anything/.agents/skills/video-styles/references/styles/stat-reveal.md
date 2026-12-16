# Stat reveal (`stat-reveal`)

Family: data-and-charts · Status: showcase

One giant number with a unit, backed by a crowd of icons that makes the scale physical.

- **Best for:** A single shocking figure.
- **Avoid:** Two or more competing numbers.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames (HTML + GSAP)

## Concept

A billboard that does arithmetic with rockets. A hundred tiny copies obey the number above them.

## Palette

| Colour | Use |
|---|---|
| `#f4d03f` | field |
| `#1a1a1a` | number and crowd |
| `#e8402a` | fuel, flame, emphasis |
| `#1f6feb` | oxygen and sea |
| `#fffaf0` | the hero and land |

- **Type:** Impact number, 260 to 340 px, plain sentence in Segoe UI bold below it.
- **Light:** Flat poster colour, no light and no shadow.
- **Material:** Flat silkscreen colour. Crowd is solid black, only the hero has an outline and colour.
- **Camera:** Fixed view with a slow 2 % push per beat.
- **Transition:** Posters rise, 0.3 s.
- **Sound:** Epic drums at 110 bpm, boom when the number lands.

## The look (every scene, not only the first)

- Number is at least 30% of the frame width.
- A plain-words comparison under the number.
- Icons are simple and all the same shape.

## How it moves

The number counts up with an ease-out and lands on a tiny overshoot. Icons fill rows left to right; the highlighted ones pop.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | 200 km across the full width, hero on a line | Tiny rockets hop left and right of it | Slow 2 % push |
| tanks | 90% over five rows of twenty | Rockets colour in one by one, red fuel and blue oxygen, ten stay black | Slow 2 % push |
| liftoff | UP over three rows of ten | Each rocket lights at its own moment and leaves, red arrows push down along the bottom | Slow 2 % push |
| turn | Degrees counter to 62 | The crowd leans over in a wave from left to right | Slow 2 % push |
| staging | 2 becomes 1 | Every lower stage drops at once and tumbles, the upper halves climb | Slow 2 % push |
| orbit | 7.8 over a blue globe | Twenty-four stages chase each other around the Earth, the hero leads | Slow 2 % push, hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- The comparison must be checked and sourced.
- Do not let the counting animation run longer than the sentence that introduces it.

## Sources

- Finn notes: Crowd Statistic
- its-applied-ai: Stat Reveal

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
