# Ink zine (riso) (`ink-zine`)

Family: paper-and-print · Status: showcase

Three inks printed one after another on cream paper, slightly off register.

- **Best for:** Indie, editorial, culture and opinion pieces.
- **Avoid:** Anything that needs precise colour.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas halftone, multiply blend

## Concept

A six-page fan zine run off at night on a three-colour copier. The story advances one printed page per beat, and the misprint is part of the charm.

## Palette

| Colour | Use |
|---|---|
| `#ffd400` | ink one |
| `#ff3f8e` | ink two |
| `#1f5fd8` | ink three |
| `#f5efdf` | uncoated paper |

- **Type:** Impact page titles in blue, 78 px, top left. Courier bold for captions and the page footer.
- **Light:** None. Tone is made by dot size only: yellow at 15 degrees, pink at 45, blue at 75.
- **Material:** Multiply blending, so blue over yellow prints dark green and pink over yellow prints orange. Dots are 6 to 9 px, each ink is shifted 3 to 5 px and jitters 1 px at 8 fps.
- **Camera:** Locked page with a 40 px margin and registration crosses in the corners.
- **Transition:** Hard page change. The new page prints yellow first, pink after 0.15 s, blue after 0.3 s.
- **Sound:** Lo-fi bed at 98 bpm, one mechanical snap per ink pass.

## The look (every scene, not only the first)

- Exactly three inks (yellow, pink, blue here) with multiply blending.
- Halftone dots at different angles per ink.
- Cream paper with grain.
- Monospace caption.

## How it moves

Each ink layer is offset by a few pixels and jitters 1 to 2 px at 8 fps. Layers "print" in one after another.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Title HOW?, truss tower left, rocket over a huge yellow sun disc, pink question mark right | The three inks arrive one after another and the rocket becomes complete | Locked |
| tanks | Title FULL TANKS, open rocket left, 90% in pink, ten dotted squares in two rows | Squares print in pairs, the tank halftone grows denser as it fills | Locked |
| liftoff | Title KA-BOOM, yellow rays from the nozzle, smoke rings in all three inks | DOWN stamps left in pink, UP stamps right in blue and climbs with the rocket | Locked with a 3 px misprint shake |
| turn | Title LEAN IN, curved horizon of three overlapping dot fields | Rocket arcs over on a dotted pink path, a pink arrow lengthens to the right | Locked |
| staging | Title DROP IT on a full blue dot field | The lower half slides away in blue, the upper half keeps all three inks and its flame | Locked |
| orbit | Title IN ORBIT with the speed beside it, yellow Earth knocked out of the blue field | The rocket travels on a dotted pink ring, the speed counts to 7.8 | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Registration error is the style. Keep it, but under 8 px.
- Light text on halftone needs a solid backing.

## Sources

- cth9191/animate (MIT)
- rough (MIT)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
