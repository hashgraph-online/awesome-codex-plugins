# Dot-matrix art (`dot-matrix-art`)

Family: pixel-dot-ascii · Status: inferred

A painting drawn into a grid of round LED dots on black, brightness mapped to dot size.

- **Best for:** Art-forward explainers, LED-board nostalgia.
- **Avoid:** Small text.
- **Stack:** Canvas 2D (kit/story-kit.js); bitmap type (kit/pixel-font.js); FFmpeg
- **Also works with:** Canvas or Python image library; one draw function per frame

## Concept

A painter was given a stadium screen. The sky feels everything the rocket does.

## Palette

| Colour | Use |
|---|---|
| `#0c1f5c` | night blue |
| `#2f6fd0` | stroke blue |
| `#f2c14e` | star yellow |
| `#8a2f6f` | plum |
| `#c8402f` | fire red |
| `#3fa8d8` | day |
| `#ff9ad0` | pink |
| `#fff6dc` | hull |

- **Type:** Bitmap letters on the dot grid, at least 6 dots tall, on a dark plate.
- **Light:** Dot size is brightness: 1 px for shadow, 3.3 px for full light.
- **Material:** 120 x 213 round lamps at a 6 px pitch on black. The sky is noise stretched along the flow and twisted by two or three whirls.
- **Camera:** Locked wall.
- **Transition:** Blocks of lamps switch over, 0.4 s.
- **Sound:** Lo-fi bed at 92 bpm, chimes, swishes for the wind.

## The look (every scene, not only the first)

- Black background.
- Dot size encodes brightness, colour encodes hue.
- 120 × 213 dots for 9:16.

## How it moves

The picture is a function of time. Redraw the whole grid each frame at 30 fps.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Blue night with a glowing moon and whirls, green field in short strokes | The sky flows round the rocket | Locked |
| tanks | Plum sky, large open rocket | Tanks fill, 90%, OXYGEN and FUEL in their colours | Locked |
| liftoff | Red sky | At ignition two whirls form left and right of the flame and pull the strokes down | Locked |
| turn | Cyan sky | The whirl travels with the rocket and strokes of white and gold stay behind it | Locked |
| staging | Violet sky | A burst of strokes at the joint, EMPTY sinks, LIGHTER rises | Locked |
| orbit | Dark blue, one whirl that fills the frame | The Earth sits in its eye, the capsule draws a ring of strokes | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Pick a dot pitch that survives phone compression (6 px or more).
- The method is inferred.

## Sources

- Reference reel from the author (inferred method)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
