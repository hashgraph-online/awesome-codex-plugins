# Claymation (`claymation`)

Family: game-and-retro · Status: showcase

Lumpy matte plasticine, fingerprint bumps, warm soft light, slightly crooked shapes.

- **Best for:** Warm, funny, handmade stories.
- **Avoid:** Precision and tech detail.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js (MeshStandardMaterial + bump map); Blender

## Concept

A puppet film made on a kitchen table. You should want to press a finger into it.

## Palette

| Colour | Use |
|---|---|
| `#f3e7d3` | cream clay |
| `#d9452f` | red clay |
| `#f5c33b` | yellow |
| `#4fa6dc` | blue |
| `#f08a35` | orange |
| `#86b75a` | hills |
| `#4b4a55` | charcoal bands |

- **Type:** Cooper Black. Words are pressed into clay tiles; captions cream with a brown outline, 54 px.
- **Light:** One warm lamp from the upper left with a soft edge, a cool bounce from the right, real shadows on the painted backdrop.
- **Material:** Roughness 1, no shine. Bump map with finger ridges and dents; every object is 2 to 4 degrees off axis and its surface is re-seeded every fourth picture.
- **Camera:** Locked on a table tripod with tiny jumps between pictures, as if the table had been bumped.
- **Transition:** Hard cut. Every scene is a new tabletop, as in a real clay film.
- **Sound:** Lo-fi bed at 96 bpm, soft thuds and a boing when the pilot reacts.

## The look (every scene, not only the first)

- Roughness 1, metalness 0.
- A noisy bump map, never a clean normal.
- Soft warm key and a cool fill.
- Shapes slightly off-axis.

## How it moves

Animate at 8 to 12 fps (stop-motion), with a 1 to 2 px jitter on every object per step.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Pad of clay, stack-of-blocks tower, cotton clouds on strings | The pilot looks out of the window, the tile orbit? is placed | Locked |
| tanks | Closer, the front of the hull lifted off | Blue and orange lumps grow in the tanks, three tiles are pressed on | Push in two steps |
| liftoff | Pad with clouds of clay | New lumps of smoke are added in each picture, the pilot's mouth becomes an O | Rocket lifted by its rig wire |
| turn | Backdrop with painted shadow, a row of clay balls | The rocket leans on a wire, sideways! hangs from two strings | Locked |
| staging | Violet backdrop, moon lump | A strand of clay between the stages stretches and snaps, tile bye! | Locked |
| orbit | Clay Earth with green patches pressed on | It turns one notch per picture, the rocket goes round it on a wire | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Smooth 30 fps motion kills the stop-motion feel.
- Keep every shape rounded.

## Sources

- its-applied-ai: Claymation
- its-applied-ai.com/r/styles #45 "Claymation" (rocket launch)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
