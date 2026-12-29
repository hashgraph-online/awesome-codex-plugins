# Shape morph (`shape-morph`)

Family: flat-and-sticker · Status: showcase

One shape turns into the next; the trail shows the in-between states.

- **Best for:** Transformations: idea → product, stage 1 → stage 2.
- **Avoid:** Literal, detailed subjects.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; GSAP MorphSVG or manual path interpolation

## Concept

One shape, many answers. Each sentence is the next thing the same outline can become.

## Palette

| Colour | Use |
|---|---|
| `#2a1458` | to #6a2a8c question |
| `#12305e` | to #1f6f8f tanks |
| `#5a1638` | to #b2472f fire |
| `#1a2468` | to #7a3fa8 turn |
| `#3a1250` | to #c03a6a staging |
| `#ffffff` | the shape |

- **Type:** Segoe UI bold, 47 px captions, 96 px number inside the shape.
- **Light:** The shape glows: a 30 px halo in the accent colour and a vertical white-to-tint gradient.
- **Material:** Soft light on a deep radial gradient. Trails are 8 to 12 thin outlines of earlier states.
- **Camera:** Fixed view with a slow 2 % push per beat. Step dots at the bottom show the chapter.
- **Transition:** None for the shape. Only the background colour cross-fades in 0.24 s.
- **Sound:** Lo-fi bed at 96 bpm, a sparkle at the end of each morph.

## The look (every scene, not only the first)

- Soft gradient background, one glowing shape in focus.
- Resample every shape to the same number of points (160 here) and start them at the same corner, or the morph twists.
- One transformation per sentence. A longer chain is fine as long as each stop holds for at least one second.
- Step dots at the bottom show progress.

## How it moves

Morph over 18 to 24 frames with an ease-in-out. Colour shifts in the same time.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | A dot in a violet field | The dot stretches into a rocket from the bottom up, window and bands fade in | Slow 2 % push |
| tanks | Teal field | The rocket swells into a rounded tank, two liquids rise in it, 90% in the middle | Slow 2 % push |
| liftoff | Red-brown field | The tank narrows back to the rocket, flame and round glows appear, two thin arrows | Slow 2 % push |
| turn | Violet-blue field | The rocket rises, bends and flattens into a wide arrow; its earlier outlines stay as a ribbon | Slow 2 % push |
| staging | Magenta field | The arrow returns to a rocket that splits in two outlines, the lower one fades with a trail | Slow 2 % push |
| orbit | Blue field | The lower piece curls into a circle and becomes the Earth, the upper one orbits with a trail | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Paths need the same point count to morph cleanly.
- Do not morph text.

## Sources

- mg-styles-15 shape morph

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
