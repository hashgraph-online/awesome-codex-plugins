# Toon 3D (`cartoon-3d`)

Family: 3d-and-cinematic · Status: shipped

Cel-shaded 3D with a hard terminator, ink outline, rim light and chibi proportions.

- **Best for:** Character stories, friendly explainers.
- **Avoid:** Realism.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Blender (EEVEE) or Three.js MeshToonMaterial; HyperFrames assembly

## Concept

Saturday-morning series, episode one. Captain wants to go to orbit, Bolt does the maths and gets blown over.

## Palette

| Colour | Use |
|---|---|
| `#3aa7ff` | day sky |
| `#7ed957` | hills |
| `#fff6e8` | hull |
| `#ff5a5f` | red |
| `#ff8a3d` | suit and flame |
| `#4b3f8f` | outline and bands |
| `#ffc83d` | yellow ring |

- **Type:** Arial Rounded / Baloo, 54 px, white with an indigo outline. Comic words as stickers.
- **Light:** Hard key from the upper left, terminator as one clean edge, pale blue rim on the right.
- **Material:** Toon ramp with four steps, inverted-hull outline of 3 px in indigo, no textures.
- **Camera:** Shoulder height of the characters, 36 degree lens, short pushes.
- **Transition:** Iris on the character who speaks next, 0.45 s.
- **Sound:** Pulse bed at 120 bpm, boings and pops, big cartoon boom.

## The look (every scene, not only the first)

- 3 to 4 shading bands.
- Inverted-hull outline.
- Cool rim light.
- Rounded proportions.

## How it moves

Characters act on short clips (idle, walk, point). Camera uses simple cuts and slow pushes.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Pad with both characters in front of the rocket | Captain looks up, a ? pops over its head, Bolt blinks | Push 1 unit |
| tanks | Burst background, open rocket | Captain points at the tanks while they fill, 90% sticker | Push toward the tanks |
| liftoff | Low angle with smoke balls | FWOOM!, Captain is in the window, Bolt is blown over in the foreground | Shake and tilt |
| turn | Sky with streaks | wheee!, the rocket leans, smoke balls in a row behind it | Flies alongside |
| staging | Violet space, yellow moon | POP!, the stage spins away, Captain looks back | Slow pull back |
| orbit | Earth with a highlight | Captain sits on the nose and swings both legs, speed on top | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Outlines break at very small sizes.
- Keep face morphs simple.

## Sources

- Author Blender story kit
- its-applied-ai cartoon 3D

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
