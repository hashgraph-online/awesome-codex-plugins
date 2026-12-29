# PS1 low-poly (`ps1-lowpoly`)

Family: game-and-retro · Status: shipped

Cheap geometry, careful paint: 10-sided hulls with tiny hand-painted textures, vertex light, affine warp, fog, 15-bit dither.

- **Best for:** Nostalgic, game-world explainers; characters acting out a topic.
- **Avoid:** Clean corporate content.
- **Stack:** Three.js with one small custom shader (kit/story-3d.js); Canvas 2D for painting the textures; FFmpeg
- **Also works with:** Blender (bake the vertex light, render at 320 x 568, scale up with hard pixels); Godot 4 with a nearest-filter low-resolution viewport

## Concept

A lost 1997 disc game about rocket science. Every surface is cheap geometry wearing careful paint, and the explainer uses the game's own menu chips and gauge screens.

## Palette

| Colour | Use |
|---|---|
| `#27509c` | sky top |
| `#f6d9a8` | horizon haze, also the fog |
| `#e9e4d8` | painted hull |
| `#d8402f` | nose, fins, gantry |
| `#f2b632` | hazard stripes, rails, key words |
| `#58b8ea` | liquid oxygen |
| `#f08a2c` | fuel and flame |

- **Type:** 5 x 7 bitmap font with lower case, white with a dark outline, one coloured key word per line. Labels sit in blue chips with a white border.
- **Light:** One warm sun from the front right, a blue ambient term and a cool rim, all calculated per vertex. No shadow maps: shadows and dirt are painted into the textures.
- **Material:** 32 to 128 px textures painted in code: three or four flat tones per colour in blotches, panel seams, rust stains, frost on the oxygen tank, stencilled OX and FUEL. Nearest neighbour, mostly affine mapping, vertices snapped to a coarse grid, 15-bit colour with ordered dither.
- **Camera:** 35 to 40 degree lens, slow dollies, eye height of a person on the pad. Frame rate of the picture is 15.
- **Transition:** Screen pixelates into blocks and resolves in the next place, 0.5 s.
- **Sound:** Chip arpeggio at 112 bpm, coin on the 90% mark, triangle-wave counter blips, low boom at ignition.

## The look (every scene, not only the first)

- Spend the effort on paint, not on polygons: every surface gets a 32 to 128 px texture with 3 or 4 flat tones, seams, stains and one readable stencil.
- Light per vertex and multiply it into the texture. Never use shadow maps or smooth specular.
- Let texture coordinates interpolate without perspective (about 75% affine here) and snap vertices to a coarse grid, on subdivided floors so the warp stays charming.
- Give the set real things to look at: gantry with rails and arms, hazard mount, fence, palms, crates, cones, a fuel truck. Fog hides the edge of the world.
- Render at 360 x 640, limit colour to 5 bits per channel with ordered dither, scale up exactly 2x with hard pixels.
- Sky and clouds are painted backdrops with visible brush shapes, in saturated colours.

## How it moves

The picture runs at 15 fps. Cameras dolly slowly, smoke is a pile of faceted puffs that grow and spread, chips wipe open like a game menu.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Low three-quarter view from the concrete apron. Rocket slightly right of centre, red truss gantry filling the left edge, fuel truck and cones on the right, fence, dunes and palms behind | Crane hook hangs still, clouds slide, the hose droops between truck and mount | Slow dolly in from 31 to 29 units, window of the rocket stays on the upper third |
| tanks | Blue grid void. Lower stage fills the height, front panel swung away, inner wall with rivets visible | Two blotchy liquids climb, dotted leader lines open the OXYGEN and FUEL chips, a green gauge screen counts to 90% | Push from 27 to 17 units, then hold |
| liftoff | Same apron, lens wider (40 degrees), camera almost on the ground | Faceted smoke rolls toward the lens, white speed wedges flash for half a second, green arrow marks the rocket, orange arrow marks the gas | Tilts up with the rocket, ground drops out of frame |
| turn | Flat side view over a band of painted peach clouds | Rocket leans over along a trail of square yellow dots while the sky goes from blue to near black and chunky stars appear | Locked camera, the clouds do the moving |
| staging | Deep navy space with square stars, rocket on a diagonal | Lower stage tumbles down and left with a red EMPTY chip, the second engine lights with speed wedges, green STAGE 2 GO chip | Slow pull back from 30 to 34 units |
| orbit | Painted 18-sided Earth, dashed yellow orbit, big speed chip on top | Upper stage crosses in front of South America while the planet turns, counter lands on 7.8 | Locked, last second holds |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Ugliness is not authenticity. Untextured grey boxes with noise on top read as a bug, not as an era.
- Full affine warp on big polygons tears the ground apart. Subdivide the floor and keep a little perspective correction.
- three.js Lambert material lights per pixel, which instantly looks modern. Use a vertex-lit shader.
- A colour-managed pipeline washes the paint out. Load the textures as raw data and write the result straight to the screen.

## Sources

- its-applied-ai: PS1 Game
- Author low-poly production kit

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
