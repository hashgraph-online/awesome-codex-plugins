# Flat vector (`flat-vector`)

Family: flat-and-sticker · Status: showcase

Solid colour blocks, no outlines, geometric shapes only.

- **Best for:** The safe default for explainers, tech and product.
- **Avoid:** Emotional, tactile subjects.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; SVG

## Concept

A poster series. Remove the words and each frame still says its sentence through one big shape.

## Palette

| Colour | Use |
|---|---|
| `#1c2352` | navy |
| `#3b5bdb` | blue |
| `#8fb6ff` | sky |
| `#ffc9a3` | peach |
| `#ff5147` | red |
| `#fff6ec` | white |

- **Type:** Segoe UI Black, 50 px captions on navy pills, 128 px numbers.
- **Light:** None. Depth comes from overlap and from the order of values: light behind, dark in front.
- **Material:** Solid fills, no outlines, no gradients, no texture. The hull has one darker side band so it stays round.
- **Camera:** Fixed view with a slow 2 % push per beat.
- **Transition:** Iris from the focus point of the next scene, 0.5 s.
- **Sound:** Pulse bed at 110 bpm, one pop per shape that lands.

## The look (every scene, not only the first)

- 5 to 7 colours total.
- No gradients except the sky.
- Every shape reads as a silhouette.

## How it moves

Shapes scale and slide with eased springs; stagger by 3 to 5 frames. No outlines to animate, so keep silhouettes strong.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Peach sun disc behind the rocket, two blue triangles, navy ground | Sun scales up, triangles rise, rocket springs in from below | Slow 2 % push |
| tanks | Blue disc off to the left, open rocket, grid of ten tiles | Nine tiles flip to sky and peach as the tanks fill, one stays navy | Slow 2 % push |
| liftoff | White field with a peach sun, sky triangles sinking | A red and white wedge of flame reaches the bottom edge of the frame, round clouds part | World sinks, rocket stays centred |
| turn | Blue field, horizon as three concentric bands | A dotted white arc, then one navy arrow pointing right | Bands drift left |
| staging | Field split by a diagonal into red and navy | The split opens along the joint, the peach half falls, the other climbs into the red | Slow 2 % push |
| orbit | Navy, white continents on sky blue, thick blue ring | A peach arc grows along the ring behind the capsule and the number lands on 7.8 | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Without outlines, overlapping same-colour shapes disappear. Check contrast.
- Avoid detail.

## Sources

- mg-styles-15 flat vector
- its-applied-ai.com/r/styles #37 "Flat Vector" (paper plane world)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
