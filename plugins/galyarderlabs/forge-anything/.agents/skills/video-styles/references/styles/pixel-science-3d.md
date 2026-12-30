# Pixel science 3D (`pixel-science-3d`)

Family: pixel-dot-ascii · Status: inferred

A small 3D render snapped to a 16-colour palette, with one pixel gauge per step and a typed subtitle.

- **Best for:** Science and machines (engines, rockets, circuits) with a gamer feel.
- **Avoid:** Fine detail.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js small render target + palette quantiser; HUD drawn in the low-res buffer

## Concept

A lab film from a 16-colour workstation. One model, one instrument, one fact per step.

## Palette

| Colour | Use |
|---|---|
| `#1a1c3a` | paper dark |
| `#2b3166` | grid |
| `#f2f5e6` | hull |
| `#d0453c` | red |
| `#f08a3a` | fuel |
| `#4f8fd6` | oxygen |
| `#ffd35a` | values |
| `#9fd46a` | land |

- **Type:** Bitmap font at 4 px per dot for text and 8 to 12 px for values; step header in a frame.
- **Light:** One hard sun with a hard shadow, so dithering has a clear edge to describe.
- **Material:** 16 fixed colours with an ordered dither; model with 20 sides and no textures.
- **Camera:** Turntable at 45 degrees per second, 34 degree lens; a push only for the tanks.
- **Transition:** Blinds in 8 px steps, 0.35 s.
- **Sound:** Chip bed at 100 bpm, quiet ticks for the typed subtitle, coin for values.

## The look (every scene, not only the first)

- Render at 180 x 320 and scale by exactly 4, so every pixel is square.
- Palette quantise with an ordered dither, using one hard light.
- HUD and text sit on the same pixel grid.
- One instrument per step, and it shows a value the picture also shows.

## How it moves

The model turns slowly; gauges tick; particles are single pixels; the subtitle types.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | STEP 1/6 THE QUESTION, model on a round plate | The turntable runs, a dotted line leads to ORBIT? | Turntable |
| tanks | STEP 2/6 WHAT IS INSIDE, front removed | Two bar gauges and both tanks climb together, 90% OF WEIGHT | Push from 33 to 25 units |
| liftoff | STEP 3/6 PUSH | Square particles fall, GAS with an arrow down, ROCKET with an arrow up | Rises |
| turn | STEP 4/6 TIP OVER, dotted path | A needle instrument TILT follows the model, value in degrees | Follows |
| staging | STEP 5/6 LET GO | EMPTY sticks to the falling stage, the SPEED needle moves | Pulls back |
| orbit | STEP 6/6 KEEP FALLING, Earth with a yellow ring | The upper stage circles, 7.8 KM/S | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- The method is inferred from reference reels. Test it on your own scene.
- Integer scale only.

## Sources

- Reference reels from the author (inferred method)
- pixelfx

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
