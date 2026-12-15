# Single line art (`single-line-art`)

Family: paper-and-print · Status: showcase

The whole picture is one hairline that never lifts; the dot at its end is the pen.

- **Best for:** Minimal, elegant, abstract concepts and transitions.
- **Avoid:** Busy information.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; SVG path with stroke-dashoffset

## Concept

One breath, one line. The pen never lifts for 24 seconds, so ground, rocket, smoke, flight and planet are the same thread.

## Palette

| Colour | Use |
|---|---|
| `#0b0b0c` | page |
| `#f4f1ea` | line |
| `#ffcf7a` | pen glow and key words |

- **Type:** Segoe UI Light with wide tracking, 42 px. Numbers 60 px in the pen colour.
- **Light:** The only light is the gold glow at the tip of the pen.
- **Material:** 2.4 px line with round joins. No fills, no second line weight.
- **Camera:** Locked; the scenes slide left so the exit point meets the entry point.
- **Transition:** The frame pushes left by one page, 0.5 s, and the line continues across the seam.
- **Sound:** Soft lo-fi bed at 70 bpm, one chime when a shape closes.

## The look (every scene, not only the first)

- Black, one off-white line at 2 to 3 px.
- One continuous path.
- Caption in a light weight, wide tracking.

## How it moves

The line draws at constant speed along one path. When it finishes a shape it keeps going into the next one. A glowing dot rides the head.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Line runs in along the ground, climbs a zigzag tower at the left, comes back down and starts the rocket | The pen draws the hull clockwise and leaves along the ground | Locked |
| tanks | Same line, rocket larger with two boxes inside the body | The line dives into the hull, draws both tanks and their liquid levels without lifting | Locked, 90% fades in at the right |
| liftoff | Rocket over a chain of loops | The loops of smoke are drawn left and right of the engine while the body lifts 60 px, small arrows mark both directions | Locked |
| turn | Ground at the left edge, long curve to the upper right | The curve itself becomes the rocket at its end | Locked |
| staging | A slope entering left, rocket in two parts | Between the parts the line frays into a zigzag, then pulls straight and leaves to the upper right | Locked |
| orbit | Line enters as the orbit, spirals in to draw the Earth and its continents | The capsule sits on the ring and moves with it | Locked, holds complete |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- If the path has to jump, you lose the style. Plan the route.
- Do not fill any shape.

## Sources

- mg-styles-15 line art

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
