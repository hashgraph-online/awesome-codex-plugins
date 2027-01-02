# Cut paper (`cut-paper`)

Family: paper-and-print · Status: showcase

Every shape is a sheet of paper with a hard drop shadow, torn edges and visible grain.

- **Best for:** Warm, human explainers. Fast and cheap to build.
- **Avoid:** Crisp technical diagrams.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas or SVG with a drop-shadow filter

## Concept

A children's paper theatre. Every idea is a thing scissors can do: stack strips, pull a sheet away, stitch a path, snip a rocket in two.

## Palette

| Colour | Use |
|---|---|
| `#f3dfbf` | sand sky |
| `#e9a36b` | near dunes |
| `#7c3b3f` | ground sheet |
| `#3e8e8c` | workshop teal |
| `#d8432f` | nose, fins, key words |
| `#f2b33d` | sun and fuel |
| `#6fb7c9` | oxygen |
| `#23304d` | night |

- **Type:** Georgia bold 47 px on a cream strip with a hard shadow. Numbers are cut in the same serif, up to 100 px.
- **Light:** One lamp from the top left. Each layer drops a shadow 5 to 12 px down and right; higher layers have softer, longer shadows.
- **Material:** Matte card with visible fibre grain. Edges are polygons with 2 to 4 px of irregularity, never perfect circles.
- **Camera:** Straight down on the table, no perspective. Depth comes only from shadows.
- **Transition:** The page tears from left to right and the next sheet is already lying under it, 0.6 s.
- **Sound:** Lo-fi bed at 88 bpm, paper snaps as pieces land, whoosh under the tear.

## The look (every scene, not only the first)

- Layered paper: each layer has its own shadow offset (about 5 px, 8 px).
- Torn or scissor-cut edges, never perfect circles.
- Muted palette, one saturated accent.
- Subtle fibre grain across the whole frame.

## How it moves

Pieces slide in from off-screen on a straight path, overshoot slightly, and settle. Hold every shape for at least 6 frames; no smooth morphing.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Sand sky, yellow paper sun top right, three dune layers, rocket standing slightly left of centre | Dunes slide up one after another, then the rocket is pushed up from below and settles | Locked |
| tanks | Teal table, rocket enlarged with its front sheet pulled off, a column of ten strips on the right | Nine strips drop on the pile in fuel yellow and oxygen blue, the tenth stays white, 90% is cut above them | Locked |
| liftoff | The dune set again with a red arrow left and a teal arrow right | White cloud sheets push out from under the engine, the red arrow points down first, the teal one answers | Locked, rocket climbs 70 px |
| turn | Four torn mountain layers fading from blue to sand, stars pinned at the top | A white stitched line follows the rocket from the cloud deck while it leans to 76 degrees | Locked |
| staging | Navy sheet with punched dots, rocket on a diagonal | A red label reads snip!, the lower half falls away turning, a paper flame opens on the upper half | Locked |
| orbit | Two ragged navy discs, blue Earth with green continents glued on, speed on top | The small upper stage slides along a dashed stitch around the Earth | Locked, last second holds |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- If shadows are soft and symmetric it reads as flat design, not paper.
- Do not tween rotations smoothly. Paper is posed.

## Sources

- papercut-explainer (MIT)
- vox-director (MIT)
- its-applied-ai.com/r/styles #2 "Paper-Cut" (lemo-opuscar, https://github.com/lemomo-ai/lemo-opuscar)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
