# Synthwave + VHS (`synthwave-vhs`)

Family: game-and-retro · Status: showcase

Striped sun, neon grid floor, silhouettes, scanlines, colour fringing and tape noise.

- **Best for:** Music, hype, 80s topics.
- **Avoid:** Detailed information.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas + per-channel offset post-process

## Concept

The launch as the opening titles of a 1986 TV series recorded off air.

## Palette

| Colour | Use |
|---|---|
| `#0d0430` | sky top |
| `#7a2bd6` | violet |
| `#ff2fa8` | grid and left rim |
| `#2ff3ff` | right rim and accent |
| `#ffe14d` | sun top |
| `#ff8a3c` | sun bottom |

- **Type:** Heavy italic chrome titles with a horizon line in the letters. Captions in capitals, 44 px, glow in pink.
- **Light:** The sun is behind everything, so the hull is nearly black with a pink rim on the left and a cyan rim on the right.
- **Material:** Neon lines with a 12 px glow, then the tape: 4 px colour split, scanlines, noise strip at the bottom, tracking band every 4 s.
- **Camera:** Grid scrolls toward the viewer at constant speed, the camera stays.
- **Transition:** Tape glitch, 0.3 s.
- **Sound:** Synth bed at 100 bpm with an arpeggio, tape hiss, sparkle on titles.

## The look (every scene, not only the first)

- Purple to pink sky, yellow to magenta sun with horizontal cuts.
- Magenta grid with glow.
- Cyan accent text.
- 4 px RGB offset and scanlines.

## How it moves

The grid scrolls toward the camera at a constant speed. Add a tracking band that crosses every 4 s.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Striped sun dead centre, rocket in front of it, wire mountains | Grid runs, ORBIT? title flies in | Locked |
| tanks | Dark grid room, rocket open, tanks in cyan and pink | An 18-bar meter climbs to 90% from cyan through orange to pink | Locked |
| liftoff | Sun and grid again | Rings of light run across the floor from the engine, rim light flickers | Shake, tracking error |
| turn | Sun low at the right | A cyan line follows the rocket, SIDEWAYS slides through the frame | Grid turns with the rocket |
| staging | Starfield | DROP IT title, the lower silhouette loses its rim light and falls | Locked |
| orbit | Wireframe globe, small sun behind it | Yellow ring fills behind the capsule, 7.8 KM/S in chrome | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Colour fringing hurts small text; apply it before the text layer.
- Keep contrast high.

## Sources

- mg-styles-15 synthwave
- its-applied-ai.com/r/styles #4 "Synthwave" (Three.js, https://github.com/mrdoob/three.js)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
