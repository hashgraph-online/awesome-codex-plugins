# Map route (`map-route`)

Family: data-and-charts · Status: showcase

A glowing route draws across a dark map; pins pop on arrival and an ETA chip updates.

- **Best for:** Journeys, supply chains, flights, launches, anything with a path.
- **Avoid:** Real borders where accuracy matters, unless you use a real map source.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames map block, MapLibre, or hand-drawn SVG

## Concept

Turn-by-turn navigation to orbit. The app never breaks character: refuel, depart, heading east, drop-off, arrived.

## Palette

| Colour | Use |
|---|---|
| `#0b1220` | sea |
| `#18233a` | land |
| `#2c3d60` | coast |
| `#39ffb6` | route |
| `#ffb547` | exhaust and drop-off |
| `#ffffff` | cards |

- **Type:** Segoe UI, 34 px status bar, white label chips.
- **Light:** Route glows with a 26 px blur, everything else is flat.
- **Material:** Vector map with graticule, white cards with 20 to 28 px radius.
- **Camera:** Map zoom is the camera: 34 px per degree at the pad, 8 over the Atlantic, whole globe at the end. A 2 % push runs under every beat.
- **Transition:** Crossfade on a matching map, 0.3 s.
- **Sound:** Lo-fi at 96 bpm, blip per key word, swish per map move.

## The look (every scene, not only the first)

- Dark base, low-contrast land, one neon route colour.
- Max 4 labels, white cards.
- Round route line caps and a soft outer glow.

## How it moves

The route path draws at constant speed. The camera follows the head with 20% lag. Each pin pops when the head passes it.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Dark coast around the pad | Zoom in from region to pad, a white pin card with the rocket pops open | Zoom 13 to 34 |
| tanks | Same place, dimmed, refuel card on top | Tank picture and two bars fill, number counts to 90% | Very slow zoom |
| liftoff | Pad in the lower middle | Rocket climbs above its map point, dotted line shows height, smoke spreads on the map | Zoom 34 to 22 |
| turn | Open ocean | Green route grows east, rocket turns from up to along the route | Follows the head |
| staging | Mid Atlantic, Africa ahead | Lower stage falls off the route and gets its own orange drop-off pin | Zoom out slightly |
| orbit | Whole globe | Map curls into a ball, the route becomes an orbit passing behind the planet | Zoom out, then hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Respect map licences. Use an open tile source or draw an abstract map.
- The preview map is abstract on purpose.

## Sources

- Finn Blender/HyperFrames notes: Map Route Trace

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
