# Miniature diorama (`miniature-room`)

Family: 3d-and-cinematic · Status: showcase

Tilt-shift blur on a tiny model world, saturated colour, warm light, tiny people.

- **Best for:** Systems and places that benefit from "toy world" charm.
- **Avoid:** Serious or realistic topics.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js or Blender; tilt-shift as a post blur

## Concept

Somebody built this at night at the desk. Physics class with household objects.

## Palette

| Colour | Use |
|---|---|
| `#b98f68` | desk wood |
| `#7cc04a` | felt grass |
| `#e2372f` | tower and fins |
| `#f7f2e6` | hull |
| `#37aef2` | oxygen |
| `#ffab1f` | fuel |
| `#2f8f9a` | mug |

- **Type:** Segoe UI Semibold, 50 px, white with a soft shadow. Values hang on real objects.
- **Light:** Desk lamp from the left, warm, with one clear shadow per object; window fill from the right.
- **Material:** Painted wood, felt, cotton wool, ceramic. Saturation raised by 35%, blur above and below a 25% focus band.
- **Camera:** 35 degrees from above, moves of less than 1 unit.
- **Transition:** Fade, 0.35 s.
- **Sound:** Lo-fi bed at 96 bpm, pops; splash and bonk for the mug.

## The look (every scene, not only the first)

- Blur above and below a narrow focus band.
- Saturation +35%.
- Single warm sun with long soft shadows.

## How it moves

High angle, tiny camera moves. Little people and cars loop on tiny paths.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Felt field, road with a truck, workers of 1 cm, ruler beside the rocket | Truck loops, workers shuffle | Slow tilt down |
| tanks | Closer, ruler next to the open rocket | The red slider climbs to 90 with the liquids | Push |
| liftoff | The pad on the desk, seen from 35 degrees above, gantry on the left | Cotton wool swells out of the engine | Rises 2 units |
| turn | The rocket hangs on fishing line above the desk | It is tilted by the line, the shadow shows the bend | Pans right |
| staging | The mug comes into view | The empty stage drops into the coffee, drops fly | Follows the fall, returns |
| orbit | Desk globe on a wooden foot | The upper stage runs on a wire ring round the globe | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- A tilt-shift needs a high camera angle or it looks like a mistake.

## Sources

- Finn notes G09

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
