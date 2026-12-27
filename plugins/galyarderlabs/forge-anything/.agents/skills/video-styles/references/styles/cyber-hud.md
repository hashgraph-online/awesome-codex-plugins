# Cyber HUD (`cyber-hud`)

Family: ui-type-abstract · Status: showcase

Neon wireframe subject, target-lock brackets, radar sweep, one large readout, a faint grid.

- **Best for:** Security, AI, defence-flavoured tech topics.
- **Avoid:** Warm human stories.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas or SVG

## Concept

The system was told to find orbit. It scans, locks, tracks and reports, and it uses red only for what matters now.

## Palette

| Colour | Use |
|---|---|
| `#03080c` | background |
| `#34f0ff` | wireframe and frames |
| `#ff2f4b` | alarm red, once per beat |
| `#ffb13b` | fuel and flame |
| `#a9dbe2` | small text |

- **Type:** Cascadia Mono in capitals: 30 px tags, 66 px readout, 40 px captions on a dark strip.
- **Light:** Only the lines emit light; bloom of 12 px. Hidden lines are drawn at 20%.
- **Material:** Hull as 13 rings and 12 ribs from a true 3D projection, scanlines at 18%.
- **Camera:** The model turns at 40 degrees per second, the frame is fixed.
- **Transition:** Cut with a re-lock: brackets fly in and settle in 0.28 s.
- **Sound:** Synth bed at 112 bpm, blips for scans, a snap for each lock.

## The look (every scene, not only the first)

- Cyan on near-black with one alarm red, used once per beat.
- At most four instruments on screen: body, lock, readout, radar. Cut everything that only decorates.
- Monospace labels in uppercase, nothing under 26 px.
- Hidden lines at 20% so the body keeps its volume.
- Scanlines at 18%.

## How it moves

The scan line draws the body, brackets snap in and settle, the radar sweeps and dots fade behind it. The readout changes only when the picture does.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Empty grid, radar at the upper right | A scan line rises and draws the wireframe, brackets lock ROCKET, the radar finds ORBIT ? | Model turns |
| tanks | Larger body, lock on the lower half in red | Amber and cyan rings stack up in the tanks, readout 90% OF WEIGHT | Slow turn |
| liftoff | Body over a ground line | Amber sparks fall, GAS in red down, ROCKET in cyan up | Body rises |
| turn | Body in the centre of an artificial horizon | The horizon ladder rolls, a red needle runs along the arc, readout in degrees | Horizon turns with the body |
| staging | Body on a diagonal | The lower part turns red and is tagged EMPTY, the upper part LIGHTER | Two locks drift apart |
| orbit | Wire Earth with coast lines | Path drawn round it, at full speed it turns red and locks ORBIT | Earth turns |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- HUD clutter kills readability. Use at most 4 elements.

## Sources

- mg-styles-15 cyber

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
