# Isometric 2.5D (`isometric-2-5d`)

Family: flat-and-sticker · Status: showcase

A tiny world on a floating slab, 30-degree projection, no vanishing point.

- **Best for:** Systems, cities, server rooms, "how a place works".
- **Avoid:** Anything with a camera move through space.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; SVG or Canvas with an iso projection helper

## Concept

A desk toy: one floating slab whose top surface is replaced for every chapter.

## Palette

| Colour | Use |
|---|---|
| `#f3f1fa` | light faces |
| `#b9bddb` | side faces |
| `#f0524f` | rocket red |
| `#4f8ef0` | oxygen and sea |
| `#ffb03a` | fuel |
| `#8fd6a4` | meadow |
| `#4a4c78` | slab |

- **Type:** Segoe UI Black, 48 px captions in an indigo pill, 64 px numbers at the upper right.
- **Light:** Fixed key from the upper left: top face 100%, left face 86%, right face 68% of the colour.
- **Material:** Flat planes, three tones per object, cylinders shaded in vertical bands.
- **Camera:** Fixed isometric view. Objects rise and loop, the view never moves.
- **Transition:** The next slab rises from below and pushes the old one up, 0.5 s.
- **Sound:** Lo-fi bed at 104 bpm, pops for pieces that rise.

## The look (every scene, not only the first)

- True 30-degree projection.
- Three tones per object (top, left, right).
- Soft ground shadow ellipse.

## How it moves

Objects rise from the slab one by one. Tiny parts (cars, people) loop. The camera does not move; the world breathes.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Meadow slab, rocket on a plate, red truck, four trees | Trees and truck pop up from the middle outward, truck drives a short loop | Fixed |
| tanks | Warehouse floor, open rocket, ten cubes in a row | Nine cubes turn blue or orange and are lifted into the tanks, one stays grey, 90% | Fixed |
| liftoff | Meadow with smoke spheres in two tones | Spheres roll outward over the slab edge, red arrow down, blue arrow up | Fixed |
| turn | Half coast, half sea; the shadow of the rocket lies on the water | The rocket leans and its shadow runs to the right, a red arrow lies on the ground | Fixed |
| staging | Sea slab, small boat | The lower stage drops into the water with a ring of foam, the upper one leaves the frame top | Fixed |
| orbit | Small slab with the Earth above it and one gold ring | The capsule follows the ring, in front and behind | Fixed |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Do not mix perspective and isometric.
- Keep one light direction.

## Sources

- mg-styles-15 isometric (not the lemo-opuscar version)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
