# Liquid motion (`liquid-motion`)

Family: ui-type-abstract · Status: showcase

Iridescent blobs and a ribbon with glossy reflections and slow gradients.

- **Best for:** Abstract openers, transitions, brand moments.
- **Avoid:** Anything literal.
- **Stack:** Canvas 2D (kit/story-kit.js); one fragment shader that ray-marches a distance field (three.js as the WebGL host); FFmpeg
- **Also works with:** Blender metaballs with a glossy material; TouchDesigner or any tool that runs a fragment shader

## Concept

One liquid that keeps its volume in mind. Filling makes it fat, burning makes it thin, staging is a drop that lets go.

## Palette

| Colour | Use |
|---|---|
| `#090514` | background low |
| `#1a0b33` | background high |
| `#ff5aa0` | reflected pink |
| `#26bfff` | reflected cyan |
| `#ffa040` | reflected amber |

- **Type:** Segoe UI Variable Light for words, bold 48 px captions with a soft shadow.
- **Light:** An invented studio: pink left, cyan right, amber from below, one bent white strip. The surface shows nothing but this reflection.
- **Material:** Mirror with a thin-film colour shift that depends on the viewing angle, and a bright rim.
- **Camera:** Almost orthographic, fixed; the liquid moves.
- **Transition:** Fade, 0.5 s.
- **Sound:** Lo-fi bed at 84 bpm, wet pops and one boing for the pinch-off.

## The look (every scene, not only the first)

- High metalness, low roughness, iridescence.
- A colourful environment is the whole look: without it the shape is grey.
- Dark background.
- Blend all parts with a smooth minimum, so contact makes a neck and separation makes drops.
- Volume is meaning: the body swells as it fills.

## How it moves

Blobs inflate and merge; the ribbon twists. Everything is slow and eased.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Puddle and twelve drops | Drops circle inward, merge and grow upward into a rocket, orbit? | Fixed |
| tanks | Slim rocket | Nine drops fly in from both sides, the body swells with each one, 90% | Fixed |
| liftoff | Rocket over a puddle | Drops run down and spread into a wide pool, the body rises out of it | Fixed |
| turn | Blue field | The rocket pulls a twisted ribbon behind it round the bend, sideways | Fixed |
| staging | Violet field | A neck forms, thins and snaps, small drops fly, the lower part sinks | Fixed |
| orbit | Cyan field, large sphere with slow waves | A drop-shaped rocket circles with a tail of drops | Fixed |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- A plain environment map makes it grey.
- Keep the blob count low.

## Sources

- mg-styles-15 liquid

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
