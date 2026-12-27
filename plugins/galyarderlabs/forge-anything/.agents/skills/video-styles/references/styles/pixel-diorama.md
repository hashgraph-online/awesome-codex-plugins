# Pixel diorama (`pixel-diorama`)

Family: game-and-retro · Status: showcase

A floating isometric island built from blocks, drawn at 160 × 284 and snapped to the palette.

- **Best for:** Places, systems, "tiny world" stories.
- **Avoid:** Fast action.
- **Stack:** Canvas 2D (kit/story-kit.js); bitmap type (kit/pixel-font.js); FFmpeg
- **Also works with:** HyperFrames; iso projection + palette quantiser

## Concept

A pocket world. Fuel, smoke, sea and planet are all stacked from one kind of cube.

## Palette

| Colour | Use |
|---|---|
| `#a5d65a` | meadow |
| `#4a9be8` | sea and oxygen |
| `#ef8354` | fuel and fins |
| `#ffcf6b` | sand light |
| `#b9c4d9` | hull side |
| `#fff4dc` | hull top |
| `#3b3a6e` | night slab |
| `#1b1a33` | outline |

- **Type:** Bitmap font, captions in framed boxes, tags with a dark outline.
- **Light:** Fixed: top 100%, left 80%, right 62%. A dithered sky gradient behind.
- **Material:** 180 x 320 native pixels at exactly 4x. No half pixels, no rotation of blocks.
- **Camera:** Fixed isometric view, the island bobs by one pixel.
- **Transition:** Blocks fall in and out, 0.36 s.
- **Sound:** Chip bed at 108 bpm, one blip per wave of blocks.

## The look (every scene, not only the first)

- Three face tones per block.
- Limited palette, integer scale.
- Clouds are rectangles.

## How it moves

Blocks pop up in a wave from the centre. Tiny parts loop at 6 fps. The island bobs one pixel up and down.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Meadow island with block trees, rocket in the middle | The island pops up from the centre outward, ORBIT? on top | Fixed |
| tanks | Checker floor, ten big cubes in front of the rocket | Nine cubes turn blue or orange, 90% counts beside them | Fixed |
| liftoff | Meadow breaking up into grey smoke cubes | Cubes jump outward in a ring, DOWN left, UP right | Fixed, 1 px shake |
| turn | Half land, half sea below | Rocket of blocks lies on its side, white cubes mark the path | World scrolls diagonally |
| staging | Violet dusk | The lower part sinks block by block, the upper one flies on, DROP and LIGHTER | Fixed |
| orbit | Voxel Earth with a ring of white cubes | The Earth turns in steps, the capsule rides the ring | Fixed |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Plan the grid first, or the isometric edges alias badly.

## Sources

- its-applied-ai: Pixel Diorama

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
