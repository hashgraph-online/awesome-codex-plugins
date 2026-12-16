# Low-poly city (`low-poly-city`)

Family: game-and-retro · Status: showcase

Faceted towers in a few flat colours, thick fog, sunset, the subject above the skyline.

- **Best for:** Cities, travel, scale, transitions.
- **Avoid:** Fine detail.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js; Blender

## Concept

The city is the dashboard. Its windows count the fuel, its streets point at the sky.

## Palette

| Colour | Use |
|---|---|
| `#f39c86` | horizon and fog |
| `#9b5d7f` | mid towers |
| `#5b4477` | ground |
| `#3b2f5c` | dark faces |
| `#fff1dc` | hull |
| `#f2594b` | red |
| `#58c4d6` | oxygen windows |
| `#ffab3d` | fuel windows |

- **Type:** Trebuchet MS bold, 50 px captions, labels painted on the towers.
- **Light:** Low sun behind the skyline, violet sky fill, one warm bounce from the street. Flat normals, one tone per face.
- **Material:** Untextured facets in five building colours. Fog takes exactly the horizon colour.
- **Camera:** Eye level on the avenue, 40 degree lens; later above the cloud deck. A 2 % push runs under every beat.
- **Transition:** Hard cut on the beat; the colour of the sky carries over from scene to scene.
- **Sound:** Synth bed at 92 bpm, a chime per group of floors.

## The look (every scene, not only the first)

- Flat shading only.
- Fog colour equals the sky horizon colour.
- 5-colour palette for buildings.
- Warm key light, cool shadows.

## How it moves

Slow forward dolly through the towers; the hero element rises from behind them.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Avenue with a dashed centre line running to the rocket, sun behind a tower | Trees pass left and right | Slow dolly forward |
| tanks | Closer, two gauge towers right of the open rocket | Floors light up in cyan and orange until nine of ten are lit | Push in and slightly right |
| liftoff | Same street from lower down | Faceted smoke fills the avenue, every window of the city turns on | Tilts up |
| turn | High above the city, facets of cloud | Beads of vapour show the bend, the sun sinks at the horizon | Follows the rocket |
| staging | Above a violet cloud deck | The dropped stage turns slowly and falls toward the clouds | Slow pull back |
| orbit | Faceted Earth, city lights on its night side, thin orange ring | The upper stage crosses the bright edge | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Fog is what sells the depth, do not skip it.
- Randomise with a seed.

## Sources

- its-applied-ai: low-poly city

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
