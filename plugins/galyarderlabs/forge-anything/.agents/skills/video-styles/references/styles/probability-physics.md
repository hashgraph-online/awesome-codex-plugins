# Probability & physics sim (`probability-physics`)

Family: data-and-charts · Status: showcase

Thousands of simulated paths fan out and the pile becomes the distribution.

- **Best for:** Risk, randomness, "what are the odds" topics.
- **Avoid:** Anything that needs one exact number.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js + Rapier or matter.js; plain Canvas particles

## Concept

Nothing is drawn, everything is counted. The rocket is a cloud of points and the answer appears as the one run that does not fall back.

## Palette

| Colour | Use |
|---|---|
| `#07070d` | void |
| `#5a96ff` | ordinary runs |
| `#ffc04d` | the run that matters |
| `#4fc3ff` | oxygen |
| `#ff6b57` | nose and fins |
| `#6a7090` | notes |

- **Type:** Consolas, small notes top left, caption 43 px.
- **Light:** Additive blending: density is brightness.
- **Material:** 2 to 4 px square points and 2 px translucent lines.
- **Camera:** Fixed view with a slow 2 % push per beat.
- **Transition:** Crossfade, 0.36 s.
- **Sound:** Pulse at 108 bpm, sparkle at 90%.

## The look (every scene, not only the first)

- Dark background, translucent paths with additive blending.
- One highlighted path in a warm colour.
- End on the histogram, not on the chaos.

## How it moves

Fixed-step simulation, drawn with motion trails. Slow the clock when the pile starts to form.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Scattered points over a dotted floor | 2600 points fall into place as the rocket | Slow 2 % push |
| tanks | Point rocket left, 10 x 10 grid right | Dots drop into the grid until 90 are coloured, the tanks inside light with them | Slow 2 % push |
| liftoff | Rocket over a floor line | 2200 gas particles spray down and scatter off the ground, equal arrows up and down | Slow 2 % push |
| turn | One launch point at the lower left | 160 trajectories with different lean fan out, one yellow path carries the rocket | Slow 2 % push |
| staging | Point cloud on a diagonal, two meters below | The lower half loses its shape and drifts off, the acceleration meter climbs | Slow 2 % push |
| orbit | Earth with 260 shots from one mountain | Slow ones fall back and stack up in the histogram, one closes a circle and gets the last bar | Slow 2 % push, hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Seed the random generator and use a fixed timestep, or every render differs.
- Cap path count so previews stay fast.

## Sources

- its-applied-ai style list (Galton board / marble run entries)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
