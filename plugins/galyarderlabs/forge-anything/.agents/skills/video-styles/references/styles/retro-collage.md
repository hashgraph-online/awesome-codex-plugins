# Retro collage (`retro-collage`)

Family: paper-and-print · Status: showcase

Torn newsprint, a halftone photo cut-out, tape, a stamped red circle and a wrong-sized headline.

- **Best for:** History, opinion, culture, anything vintage.
- **Avoid:** Clean corporate topics.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas halftone and torn-edge paths

## Concept

The launch as it would run through one day of a newspaper: news, engineering, extra edition, sports, lost and found, and the front page again.

## Palette

| Colour | Use |
|---|---|
| `#e9dfc8` | newsprint |
| `#1d1a17` | ink |
| `#c8321f` | strips and stamps |
| `#d9a441` | mustard disc |
| `#4d7f7c` | second strip colour |

- **Type:** Impact strips rotated 2 to 5 degrees, Georgia page header and caption. Stamps in a ring with worn edges.
- **Light:** Flat copy-stand light. Cut-outs drop a hard 6 px shadow.
- **Material:** Photos are 5 px halftone in black only, cut with a 10 px white border. Newsprint has columns of invented text too small to read and a brown cast that changes per page.
- **Camera:** Locked. Only the pieces move, at 8 pictures per second.
- **Transition:** Hard cut on the beat to the next page.
- **Sound:** Lo-fi bed at 112 bpm, thud for each strip, heavier thump for stamps.

## The look (every scene, not only the first)

- Newsprint texture, desaturated base.
- Photos are halftoned and cut out with a white border.
- Impact headline and a serif caption.
- Tape and stamp for accent.

## How it moves

Pieces slap onto the canvas one at a time with a 1-frame flash. Hold each state for 6 or more frames. The camera never moves.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Header THE DAILY ORBIT, rocket cut-out before a mustard disc | HOW? slaps on, a pointing hand slides in, an ORBIT? stamp lands | Locked, 1-frame flash per slap |
| tanks | Header ENGINEERING PAGE, rocket taped at the nose and opened | Tank photos darken as they fill, strips 90%, FUEL and + OXYGEN land, stamp HEAVY | Locked |
| liftoff | Header EXTRA! EXTRA!, row of smoke cut-outs along the bottom | GAS DOWN! slaps left, ROCKET UP! slaps right as the rocket climbs | Locked, 6 px shake |
| turn | Header SPORTS: RACING, tinted green | Ghost prints of the rocket show the bend, SIDEWAYS! slaps across, the hand points right | Locked |
| staging | Header LOST AND FOUND | DROP IT!, the two halves separate and LIGHTER = FASTER lands over the empty one | Locked |
| orbit | THE DAILY ORBIT again, halftone Earth in the middle | 7.8 KM/S strip, capsule on a red dashed ring, stamp ARRIVED | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Use public-domain or original images. Never real people without rights.
- Do not tween pieces smoothly.

## Sources

- mg-styles-15 collage

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
