# Paper relief map (`paper-relief-map`)

Family: paper-and-print · Status: showcase

Contours as stacked sheets of paper with real shadows, a dotted route, a pop-up label.

- **Best for:** Places, terrain, spread of something over land.
- **Avoid:** Anything not geographic.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas layered shadows, or Blender with displaced planes

## Concept

A museum relief map. The higher the rocket, the further its shadow slides from it, so the viewer reads height without one number.

## Palette

| Colour | Use |
|---|---|
| `#a9cdd3` | sea |
| `#dfe3c3` | beach |
| `#a9bf86` | lowland |
| `#c9b184` | hills |
| `#cf4632` | route and pins |
| `#e7a64a` | fuel |
| `#2c3a3f` | deep space |

- **Type:** Georgia bold captions on cream card, 47 px. Map labels on folded tags with a pin point.
- **Light:** Single light from the top left at about 35 degrees. Shadow offset is proportional to height: 12 px for a land band, up to 120 px for the rocket.
- **Material:** Stacked card with fibre, one colour per height band, lighter toward the top; sea has faint printed wave lines.
- **Camera:** Exactly vertical. In beat 2 the map is cut and shown from the side as a section. A 2 % push runs under every beat.
- **Transition:** Cross-fade of 0.4 s while the land slides out underneath.
- **Sound:** Lo-fi bed at 86 bpm, paper pops as bands stack.

## The look (every scene, not only the first)

- One colour per elevation band, getting lighter towards the top.
- Shadow blur 16 px, offset 12 px.
- Sea has faint wave lines.

## How it moves

Layers rise one by one with a small overshoot. A dotted route draws across the top.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Island in five card bands left of centre, rocket lying on the pad ring, tag launch pad | Bands rise one by one, the rocket is placed last | Slow 2 % push from above |
| tanks | The same card cut open: strips of soil below, rocket standing, pile of ten strips at the right | Nine coloured strips land on one white strip, 90% above them | Side section, slow 2 % push |
| liftoff | Island from above, round paper clouds around the pad | Clouds unroll outward, the shadow of the rocket starts to leave it, tags rocket up and gas down | Slow 2 % push |
| turn | The island leaves to the left, open sea | Rocket points right on a dotted red route, its shadow is now a hand width away | Map scrolls left under the rocket |
| staging | Open sea | The empty stage turns and its shadow closes in on it while the shadow of the upper stage stays far | Slow 2 % push |
| orbit | Dark card, Earth as stacked blue rings with raised continents | The capsule follows red pins that form a full ring | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Shadows must fall the same direction on every layer.
- Do not use real borders unless you have a source.

## Sources

- its-applied-ai: Paper Relief Map, Paper Pop-Up

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
