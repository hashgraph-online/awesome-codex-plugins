# 16-bit pixel art (`pixel-16bit`)

Family: game-and-retro · Status: showcase

Drawn small, snapped to a 16-colour palette with ordered dither, scaled up hard.

- **Best for:** Retro games, indie stories, anything cute.
- **Avoid:** Fine detail or small text.
- **Stack:** Canvas 2D (kit/story-kit.js); bitmap type (kit/pixel-font.js); FFmpeg
- **Also works with:** HyperFrames; Canvas + palette quantiser (pixelfx style)

## Concept

A lost 1992 launch game. Each sentence is one stage, the HUD reports the physics, and the last screen says STAGE CLEAR.

## Palette

| Colour | Use |
|---|---|
| `#1a1c2c` | darkest |
| `#5d275d` | dusk |
| `#b13e53` | red |
| `#ef7d57` | orange |
| `#ffcd75` | yellow |
| `#a7f070` | HUD green |
| `#41a6f6` | oxygen |
| `#73eff7` | spark cyan |
| `#f4f4f4` | hull |
| `#94b0c2` | grey |

- **Type:** 5 x 7 bitmap font at 1 native pixel. Captions in boxes with a light border, key words yellow.
- **Light:** Painted: warm rim from the low sun on the left of the hull, cool shadow on the right. Highlights are single pixels.
- **Material:** Sweetie-16 palette with 4 x 4 ordered dither. 1 game pixel = 5 page pixels. Nothing is ever placed between pixels.
- **Camera:** Side scroller. Layers move at 0.1, 0.25, 0.5, 0.8 and 1 times the speed of the ground.
- **Transition:** The screen dissolves in 16 px blocks, 0.4 s.
- **Sound:** Chip arpeggio at 132 bpm, coin on key values, blips for HUD changes, one boom at ignition.

## The look (every scene, not only the first)

- One shared palette (Sweetie-16 here).
- Native 144 × 256, scale by an integer.
- Text is rendered in the low-res buffer too.
- The HUD lives in the same low-res buffer and uses a pixel font (the vendored pixelfx font is upper-case only).
- A cutaway or diagram reads best on a dark, dithered ground with 3 to 4 bright accent colours.
- Sound belongs to the look: chip blips on every UI change, a pulse-wave bed, one boom on the biggest moment.

## How it moves

Animate at 8 to 12 fps for sprites while the camera or particles run at 30 fps. Move in whole pixels only.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Dusk launch site: mountains, sea, red gantry, rocket with a steaming vent | PRESS START blinks, lights run up the gantry | Slow scroll to the right |
| tanks | Dark service screen, rocket left with open tanks, two gauges wired to it on the right | Waves rise in OXYGEN and FUEL, the bar in the HUD runs to 90% | Locked |
| liftoff | Launch site again | Four-frame smoke sprites roll out, sparks, ALT starts counting | Ground scrolls down, 2 px shake |
| turn | High sky with two cloud banks | Rocket turns in 8 steps, speed lines, SPD rises in the HUD | Clouds scroll left at three speeds |
| staging | Violet nebula in dither | STAGE 1 flips from EMPTY to DROPPED, the sprite tumbles, -WEIGHT pops up | Locked |
| orbit | Dithered Earth with a light side, ring of dots | The capsule circles, STAGE CLEAR! blinks | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Never scale by a non-integer.
- Do not blur. Nearest-neighbour only.
- pixelfx packs colours as ABGR integers and its alpha is dithered, not blended. Check both before debugging "wrong" colours.
- Flat is the failure mode. Add motion on every layer (parallax, shake, particles, hit-stop), not just on the subject.

## Sources

- pixelfx (MIT)
- mg-styles-15 pixel
- its-applied-ai.com/r/styles #15 "Pixel Art" (pixelfx, https://github.com/patch-gg/pixelfx)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
