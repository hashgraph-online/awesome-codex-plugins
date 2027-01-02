# Glossy space (`glossy-space`)

Family: 3d-and-cinematic · Status: showcase

Chrome and pearl planets, a glass ring and a glossy toy-like subject on a deep gradient.

- **Best for:** Space, futures, premium tech.
- **Avoid:** Realistic astronomy.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js (MeshPhysicalMaterial + env map); Blender

## Concept

A toy shop window in zero gravity. Everything looks like it would taste of something.

## Palette

| Colour | Use |
|---|---|
| `#5a2fd0` | sky |
| `#ff6fae` | pink planet, nose |
| `#7a5cff` | violet |
| `#38d6f5` | oxygen gumballs |
| `#ffc93c` | fuel gumballs |
| `#fff3f8` | pearl hull |
| `#7be87b` | land |

- **Type:** Segoe UI Black with a soft coloured outline, 50 px captions.
- **Light:** Pink and cyan environment map with two round softboxes, so every ball shows two window highlights.
- **Material:** Physical material with clearcoat 1, roughness 0.12, pearl sheen on the hull; ring and bubbles are thin glass.
- **Camera:** 36 degree lens, everything drifts by 0.2 units, slow pushes.
- **Transition:** Iris, 0.5 s.
- **Sound:** Pulse bed at 104 bpm, sparkles and bubble pops.

## The look (every scene, not only the first)

- Clearcoat on everything.
- A coloured environment map for the reflections.
- Tiny star points.

## How it moves

Everything floats; the camera drifts. Highlights slide across the glass.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Pink planet curve, lollipop trees, ringed planet behind | Balls bob, the rocket gleams | Slow push |
| tanks | The hull window is open | Gumballs pour in, blue and white above, gold and pink below, up to 90% | Push to 18 units |
| liftoff | Pad seen from the planet surface | Bubbles swell out of the engine and drift off | Rises with the rocket |
| turn | Violet space, pink planet sinks | A string of pearls marks the path | Follows |
| staging | Planets at the edges | The stage tumbles like a toy, highlights run over it | Slow pull back |
| orbit | Glossy Earth, wide glass ring | The upper stage slides along the ring | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Transmission is expensive, so keep the ring thin.

## Sources

- its-applied-ai: glossy space

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
