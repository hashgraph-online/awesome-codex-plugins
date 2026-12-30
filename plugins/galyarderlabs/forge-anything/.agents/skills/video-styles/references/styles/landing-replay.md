# Event replay (`landing-replay`)

Family: 3d-and-cinematic · Status: showcase

A low-detail 3D reconstruction: the path as a dotted line, ghost positions at fixed intervals, a replay HUD.

- **Best for:** Incident reconstructions, sports plays, "how it unfolded".
- **Avoid:** Content that must look photographic.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js; HyperFrames for the HUD

## Concept

Post-flight review. The distance between ghosts is the argument: wider gaps mean faster.

## Palette

| Colour | Use |
|---|---|
| `#0e1a24` | space |
| `#35e0ff` | path and ghosts |
| `#ffa53c` | fuel and dropped stage |
| `#ff4a4a` | target ring |
| `#dfe7ee` | solid craft |
| `#5b7085` | grid |

- **Type:** Consolas 22 to 30 px for the HUD, Segoe UI bold for captions.
- **Light:** Neutral key on the solid craft only. Wireframes are unlit.
- **Material:** Plain matte low-poly body, 1.5 px wireframes, grid floor of 2 units.
- **Camera:** Free analyst camera: jumps to the best angle for each question, then moves slowly. A 2 % push runs under every beat.
- **Transition:** Cut, the scrub bar jumps to the next mark.
- **Sound:** Pulse bed at 104 bpm, a tick per ghost.

## The look (every scene, not only the first)

- Wireframe ghosts, solid hero.
- Cyan path, red target ring.
- Monospace HUD.

## How it moves

The playhead moves along the path; ghosts appear at each interval; the HUD values tick.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Grid, wire tower, solid rocket, red ring far above | The ring is marked target: orbit ?, the scrub bar starts at PAD | Slow orbit |
| tanks | Closer | Hull turns transparent, tanks fill, panel FUEL+OXYGEN 90% | Push |
| liftoff | Further back | Note 1 ghost = 0.4 s; ghosts pile up at first, then spread; GAS down, ROCKET up | Rises |
| turn | Side view | A fan shows the tilt angle, ghosts follow the bend | Follows |
| staging | Two craft | Amber ghosts fall with the empty tank, cyan ghosts get wider: wider gaps = faster | Pulls back |
| orbit | Wire Earth, red ring | The craft locks on the ring, TARGET REACHED | Slow orbit |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Mark reconstructions as reconstructions. Do not imply real footage.

## Sources

- its-applied-ai: replay / reconstruction entries

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
