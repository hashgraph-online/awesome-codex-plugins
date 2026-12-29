# ASCII art (`ascii-art`)

Family: pixel-dot-ascii · Status: inferred

The frame converted to characters by brightness, one glyph per cell, light on black.

- **Best for:** Developer, hacker and retro-computing topics.
- **Avoid:** Fast motion or fine detail.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Canvas text, or video2ascii / glyphcast style tools

## Concept

A film played in a terminal window. The shell asks, the picture answers.

## Palette

| Colour | Use |
|---|---|
| `#05070b` | terminal |
| `#dfe8f4` | hull light |
| `#ff5a3c` | red |
| `#2fb4ff` | oxygen |
| `#ffa02e` | fuel and flame |
| `#7be07a` | prompt and land |
| `#ffd25e` | key words |

- **Type:** Consolas bold everywhere: 14.5 px for the picture, 30 px for the log, 42 px for captions.
- **Light:** The source scene has one strong key from the left and a weak blue rim, because only contrast survives as characters.
- **Material:** 90 x 91 cells of 8 x 14 px; brightness selects the glyph, colour stays per cell. 30% of the previous frame is mixed in so glyphs do not boil.
- **Camera:** The 3D camera of the source: dolly, push to the tanks, tilt with the rocket.
- **Transition:** Cut, the log types the next command.
- **Sound:** Chip bed at 96 bpm, very quiet, with key clicks while typing.

## The look (every scene, not only the first)

- A 70-character brightness ramp.
- Monospace bold, 13 px.
- Colour tint by brightness.

## How it moves

Convert each frame at 90 × 91 cells. Add a small temporal smoothing so glyphs do not boil.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Rocket and tower in characters | > find orbit is typed, answer ? how | Slow dolly |
| tanks | Open hull, tanks fill with o and @ | > weigh rocket, 90% is built from the same characters | Push |
| liftoff | Smoke as dense light glyphs over dark ground | > ignite, gas down, rocket up | Tilts up |
| turn | Black sky | > turn, the log prints the angle while the rocket leans | Follows |
| staging | Black sky with stray dots | > drop tank1, the lower part leaves, dropped. lighter | Slow pull back |
| orbit | Earth with green # continents and blue * sea | > speed, the log counts to 7.8 km/s | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Bright subject on a dark background. Otherwise the whole frame is characters.
- The method is inferred.

## Sources

- glyphcast, video2ascii (link only)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
