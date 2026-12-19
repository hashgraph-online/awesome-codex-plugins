# Math lecture (`math-manim`)

Family: data-and-charts · Status: showcase

Equation, curve and construction lines drawn like a short proof.

- **Best for:** Physics, finance maths, short proofs, anything with a formula behind it.
- **Avoid:** Audiences who skim past formulas, unless the formula is the hook.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** Manim; HyperFrames + KaTeX

## Concept

A lecture that derives the story. Each quantity keeps one colour for the whole video.

## Palette

| Colour | Use |
|---|---|
| `#101114` | board |
| `#f2f2ee` | ink |
| `#f5c542` | mass |
| `#58c4dd` | velocity |
| `#83c167` | thrust |
| `#fc6255` | gas and gravity |

- **Type:** Cambria italic for variables, 52 to 84 px, subscripts at 45%.
- **Light:** No light source. Thin coloured strokes on near black, the way a lecture animation looks.
- **Material:** Thin outlines, 3 to 6 px, drawn on by length.
- **Camera:** Fixed view of the board with a slow 2 % push per beat.
- **Transition:** Crossfade, 0.4 s.
- **Sound:** Quiet lo-fi at 78 bpm, soft boom at ignition.

## The look (every scene, not only the first)

- Near-black background, serif for maths, one colour per concept.
- Dashed construction lines, small point labels.
- Never more than one equation on screen.

## How it moves

Write the axes, Create the curve, then highlight terms of the equation in colour as the narration says them.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Axes x and h, rocket outline at the origin | Outline draws itself, dashed line h = ?, then v = ? | Slow 2 % push |
| tanks | Rocket left, fraction right | Fuel mass over total mass, value counts to 0.90 and gets a box | Slow 2 % push |
| liftoff | Vertical axis through the rocket | Two equal vectors grow in opposite directions, the equation writes itself on top | Slow 2 % push |
| turn | Arc in the first quadrant | Velocity splits into two components that trade length as theta grows | Slow 2 % push |
| staging | Rocket on its side above a mass-time graph | The graph steps down at the red dot, a = F / m gets one arrow up and one down | Slow 2 % push |
| orbit | Earth as a thin circle inside a dashed orbit | Tangent v and inward g turn with the stage, v lands on 7.8 km/s | Slow 2 % push, hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Colour-code once and keep it for the whole video.
- Big text only. A phone is not a whiteboard.

## Sources

- Manim
- iart-ai/motion-skills (MIT)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
