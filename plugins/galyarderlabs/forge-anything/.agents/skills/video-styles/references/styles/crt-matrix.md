# CRT matrix green (`crt-matrix`)

Family: game-and-retro · Status: showcase

Digital rain behind, the subject built of bright characters, phosphor glow, scanlines.

- **Best for:** Hacking, code, systems, "behind the screen".
- **Avoid:** Friendly consumer topics.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas text grid

## Concept

The terminal has been raining for years. Tonight the rain forms a picture.

## Palette

| Colour | Use |
|---|---|
| `#010703` | glass |
| `#08521c` | far rain |
| `#109a36` | rain |
| `#2fe362` | picture |
| `#a8ffbf` | bright edge |
| `#eafff0` | key words |

- **Type:** Consolas 14 px cells with half-width katakana and digits. Caption in the same face, 44 px, in a thin frame.
- **Light:** Phosphor: bright cells bloom by 10 px, the upper part of the screen is slightly darker, one roll bar passes every 3 s.
- **Material:** Curved glass with rounded corners, scanlines at 4 px, 1 px of horizontal jitter.
- **Camera:** Locked, the monitor is the world.
- **Transition:** Signal loss for 0.26 s.
- **Sound:** Synth bed at 90 bpm, key clicks when characters lock.

## The look (every scene, not only the first)

- Only green on near-black.
- Monospace, 14 to 16 px.
- Scanlines plus a curved vignette.

## How it moves

Columns fall at different speeds; the subject characters flicker on a 3-frame loop.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Rocket and a question mark out of characters on one ground line | Rain slows where the rocket is and locks from the top down | Locked |
| tanks | Larger rocket, 90%, ten blocks | Blocks and tanks light up together | Locked |
| liftoff | Cloud masks left and right | Two arrows form, characters fall faster inside the flame | Roll bar jump at ignition |
| turn | Curved horizon of dense digits | The silhouette leans over a dotted path, three chevrons run right | Locked |
| staging | Empty rain | The mask splits; characters of the lower part decay to dark green | Locked |
| orbit | Earth with continents as dark gaps, dotted ring | The capsule travels round, the number locks digit by digit | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Use bold and glow, or it disappears on phone.
- Keep the rain dimmer than the subject.

## Sources

- its-applied-ai: terminal / matrix

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
