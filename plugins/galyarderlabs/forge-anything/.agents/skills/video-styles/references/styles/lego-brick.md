# Brick toy (`lego-brick`)

Family: game-and-retro · Status: showcase

Everything built from studded bricks and plates, glossy plastic, on a baseplate.

- **Best for:** Playful explainers, build-up stories.
- **Avoid:** Organic subjects.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js (instanced boxes + cylinders); Blender

## Concept

You could build this. Fuel is translucent round plates, staging is the click of two parts coming apart.

## Palette

| Colour | Use |
|---|---|
| `#f2f1ea` | white bricks |
| `#cf1f22` | red |
| `#1463b8` | sea and Earth |
| `#f6c518` | yellow |
| `#23242a` | black rings |
| `#2f9a44` | land and baseplate |
| `#2e9bff` | clear blue |
| `#ff7a1a` | clear orange |

- **Type:** Arial Black on printed tile shapes; captions white with a dark outline, 48 px.
- **Light:** Warm key from the upper left with a soft shadow, pale sky fill, a small highlight on every stud.
- **Material:** ABS plastic at roughness 0.28 with a thin gap between bricks. Studs on every top face. No brand name on the studs.
- **Camera:** 35 degree lens at toy height, small pushes. A 2 % push runs under every beat.
- **Transition:** Cut, then the new set snaps together.
- **Sound:** Pulse bed at 120 bpm, a click per layer that rises in pitch with height.

## The look (every scene, not only the first)

- Glossy plastic (roughness 0.28).
- Studs on every top.
- Primary colours.
- Baseplate grid.
- Every landing makes a short click plus a soft thud; building bottom-up makes the clicks rise in pitch with height.
- Studs are instanced cylinders. Several hundred bricks stay smooth that way.
- End with a three-beep countdown and a lift-off: the finished toy is the payoff.

## How it moves

Bricks fall in and snap one by one from the bottom up with a tiny bounce; the build-up is the animation.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Green baseplate, red lattice tower, small truck | The rocket assembles in 20 layers while a STEP counter runs | Slow 2 % push, then a 2 unit push |
| tanks | Yellow room, rocket close up | The front bricks fly off, clear blue and orange rounds stack up inside to nine tenths | Push from 27 to 18 units |
| liftoff | Baseplate again | Round bricks tumble out as smoke, tags DOWN and UP clip on | Tilts up |
| turn | Blue sea of studs, brick clouds | White single bricks mark the path behind the rocket | Follows to the right |
| staging | Night, loose studs as stars | CLICK! - the stages separate at the black plate, bricks rattle | Slow pull back |
| orbit | Earth built in layers with studs, ring of yellow bricks | The upper stage rides the ring | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Use instancing or previews become slow.
- Do not use real brand names or logos.
- A silent build-up feels dead. Put the snap sounds on the same frames as the landings.

## Sources

- its-applied-ai: Lego-style
- its-applied-ai.com/r/styles #40 "Lego Style" (paper plane world)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
