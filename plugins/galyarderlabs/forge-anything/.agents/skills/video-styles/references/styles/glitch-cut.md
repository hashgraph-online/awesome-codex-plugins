# Glitch cut (`glitch-cut`)

Family: ui-type-abstract · Status: showcase

RGB channel split, horizontal slice displacement and block corruption on a hard cut.

- **Best for:** Transitions and shock moments, used briefly.
- **Avoid:** Anything sustained longer than about 12 frames.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas post-process

## Concept

Broadcast interruption. The message is so loud that the signal breaks each time it changes.

## Palette

| Colour | Use |
|---|---|
| `#0b0b0c` | black |
| `#f4f2ec` | white |
| `#e4ff1a` | acid yellow |
| `#ff2a2a` | red |

- **Type:** Arial Black stretched to the frame width, up to 1.8 times as tall as wide.
- **Light:** None, flat fields.
- **Material:** Hard vector shapes without texture; corruption uses copies of the frame itself.
- **Camera:** A slow 2 % push inside each beat. Every bigger change of scale happens on a cut.
- **Transition:** Nine frames: red and blue shift 10 px, 7 to 16 slices shift by up to 90 px, 24 px blocks are copied, up to four colour bars.
- **Sound:** Pulse bed at 128 bpm, noise burst and square blip on every cut.

## The look (every scene, not only the first)

- 10 px channel offset.
- Slices under 90 px offset.
- A few coloured bars.

## How it moves

Run for 6 to 12 frames at a cut, with random slices re-seeded per frame.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Yellow field, black silhouette; cut to a gigantic nose with a ? in the window | ORBIT fills the width | Two fixed sizes |
| tanks | White field, black tanks filling; cut to a red field that covers 90% of the frame | 90%, FUEL + OXYGEN below, ROCKET in the black rest | Two fixed sizes |
| liftoff | Engine from very close, three wedges of flame; cut to yellow with the small rocket | DOWN inside the flame, then UP at the left | Tear at ignition |
| turn | White field with a red arc; cut to a red field | The silhouette turns, then SIDEWAYS over speed bars | Two fixed sizes |
| staging | Yellow; tear; field split diagonally; cut to black | EMPTY on the dead half, LIGHTER under the climbing half | Tear at separation |
| orbit | Red field with a huge black Earth; cut to a yellow ring diagram | The counter runs, then 7.8 KM/S stands still | Two fixed sizes |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- A glitch on every frame is noise. Keep the picture clean between cuts, then the tear has weight.
- Unseeded random slices make each render different. Seed them with the frame number.
- Full-screen flashing at high contrast can trigger seizures. Keep bursts under 0.3 s and away from a steady rhythm.

## Sources

- its-applied-ai: glitch

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
