# Glow particles (`glow-particles`)

Family: ui-type-abstract · Status: showcase

Thousands of additive points that form the subject, with a spiral tail and bloom.

- **Best for:** Science, energy, galaxy and atom topics.
- **Avoid:** Anything that needs crisp edges.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js points or Canvas additive blending

## Concept

Nothing is ever added or removed. The same points are dust, rocket, fuel, exhaust and planet.

## Palette

| Colour | Use |
|---|---|
| `#04050f` | space |
| `#e8f6ff` | hull points |
| `#ff9a3d` | fuel, nose, fins |
| `#3ad0ff` | oxygen and land |
| `#4a5cff` | dust and sea |

- **Type:** Segoe UI Light for single words, bold 48 px captions.
- **Light:** Additive: where points overlap, it gets bright. A faint blue glow in the middle of the frame.
- **Material:** Soft dots of 2 to 8 px with a white core, each twinkling at its own rate.
- **Camera:** The body turns at 30 degrees per second, the frame is fixed.
- **Transition:** Cross-fade of 0.35 s; the points carry the move.
- **Sound:** Synth bed at 88 bpm, sparkles as points settle.

## The look (every scene, not only the first)

- Additive blending on near-black.
- 2 to 3 palette colours, colour means something (fuel, oxygen, structure).
- Keep every point alive through the whole film and move it to its next job instead of fading sets in and out.
- Blur pass for the bloom.
- Use a seed per point so the render is repeatable.

## How it moves

Particles drift into place from random positions over 40 frames, then shimmer.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | A slowly turning dust disc | Points fly home over 40 frames and the rocket stands there, orbit? | Body turns |
| tanks | Hull points thin out | Nine tenths of all points stream from both sides into two tanks, oxygen and fuel, 90% | Slow push |
| liftoff | Rocket over an invisible floor | Half of the points pour out of the engine and spread on the floor, down and up | Rocket rises |
| turn | Dark space | Exhaust points stay behind as a twisting ribbon, sideways | Locked |
| staging | Rocket on a diagonal | The lower half dissolves into blue dust and sinks, the upper one burns on | Locked |
| orbit | Points settle as continents and sea | One ninth becomes the ring, the capsule runs on it | Earth turns |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Seed the particles or each render will differ.
- Do not exceed ~15k particles for previews.

## Sources

- its-applied-ai: particles

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
