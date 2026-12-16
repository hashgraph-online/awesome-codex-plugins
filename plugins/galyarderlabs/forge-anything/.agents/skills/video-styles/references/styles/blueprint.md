# Blueprint (`blueprint`)

Family: paper-and-print · Status: showcase

Cyanotype blue, white drafting lines, dimension arrows, centre lines and a title block.

- **Best for:** Engineering, how-it-is-built, mechanisms.
- **Avoid:** Anything soft or emotional.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; SVG

## Concept

The whole story as the drawing set an engineer would hand over: general arrangement, section, force diagram, flight path, separation, orbit plan.

## Palette

| Colour | Use |
|---|---|
| `#17478f` | cyanotype blue |
| `#eaf4ff` | drafting line |
| `#ffd98a` | the one value that matters on each sheet |

- **Type:** Consolas in capitals, 20 to 26 px for dimensions, 72 px for the key value. Title block with sheet number and scale.
- **Light:** None. A faint uneven exposure of the paper, 4% lighter in the middle.
- **Material:** Lines of 1.5, 2.5 and 4 px. Grid at 20 and 100 px. Hatching at 45 degrees for oxygen, 135 for fuel. Centre lines are dash-dot.
- **Camera:** Fixed view with a slow 2 % push per beat, sheet frame 28 px inside the picture.
- **Transition:** The next sheet slides over from the right, 0.45 s.
- **Sound:** Lo-fi bed at 90 bpm, pen ticks as dimensions close, a snap for the stamped value.

## The look (every scene, not only the first)

- Two-level grid (20 px and 100 px).
- Monospace labels, uppercase.
- Dashed centre lines and a title block.

## How it moves

Lines draw on from the centre line outward. Dimensions appear last, with their arrows growing from the middle.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Sheet 1 GENERAL ARRANGEMENT: full elevation with ground line | Centre line first, then the outline, then dimensions in rocket radii, because no real size is claimed | Slow 2 % push |
| tanks | Sheet 2 SECTION A-A: open hull with two hatched tanks | Hatching climbs, leader lines name OXYGEN and FUEL, 90% of lift-off weight in yellow | Slow 2 % push |
| liftoff | Sheet 3 FORCE DIAGRAM | EXHAUST arrow down, THRUST arrow up, same length, note EQUAL AND OPPOSITE; plume in dashed line | Slow 2 % push |
| turn | Sheet 4 FLIGHT PATH: axes height and distance | A dotted curve bends, an angle arc opens and reads degrees from vertical | Slow 2 % push |
| staging | Sheet 5 STAGE SEPARATION on an inclined centre line | The gap dimension counts up in rocket radii, notes STAGE 1: EMPTY and STAGE 2 ENGINE | Slow 2 % push |
| orbit | Sheet 6 ORBIT PLAN: Earth with cross centre lines | Capsule on a dashed circle, yellow arrow toward the centre, V = 7.8 KM/S | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- The dimensions must be real or clearly sample. This is a technical-looking claim.
- Keep line weight consistent.

## Sources

- its-applied-ai: Blueprint

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
