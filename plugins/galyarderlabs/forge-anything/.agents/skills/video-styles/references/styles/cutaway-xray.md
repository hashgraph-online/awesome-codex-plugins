# Cutaway / X-ray (`cutaway-xray`)

Family: 3d-and-cinematic · Status: showcase

The hull is sliced open to show tanks and the engine, with glowing inner parts and labels.

- **Best for:** How something works inside. Machines, products, vehicles.
- **Avoid:** Anything with no interesting interior.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Blender 5 (EEVEE, about 1.2 s per 720 x 1280 frame); ffmpeg drawtext for the HUD; Three.js clipping planes

## Concept

One continuous look inside a working machine, from the tanks to the fire to the thing that pulls it all back.

## Palette

| Colour | Use |
|---|---|
| `#22262e` | gunmetal shell |
| `#39b8ff` | oxygen |
| `#ff9a2e` | fuel |
| `#ffe9a8` | combustion |
| `#c24a34` | fins |
| `#0b0e14` | background |
| `#dfeaf5` | HUD |

- **Type:** Segoe UI 48 px captions. HUD chips of 20 px with a coloured dot, current step bright, others at 35%.
- **Light:** Dark room, cool rim from behind left, a weak key; the liquids and the flame do most of the lighting.
- **Material:** Brushed dark metal at roughness 0.35, liquids emissive below 1.5 so colour stays, glowing particles in the pipes.
- **Camera:** 34 degree lens, starts wide, pushes to the tanks, ends wide. A 2 % push runs under every beat.
- **Transition:** Vertical wipe, 0.5 s.
- **Sound:** Epic bed at 84 bpm, deep thud at ignition, low engine under the flame.

## The look (every scene, not only the first)

- Outer shell dark and metallic.
- Inner parts in saturated, distinct colours.
- Labels are thin lines with dots.
- Build the cutaway by leaving the front wall out (a half tube) instead of a clipping plane, so there is no cut face to cap.
- Make the hot part glow with a vertical gradient (white-yellow at the spark, deep orange at the piston). Keep emission strength under about 6, or the tone mapper washes it to peach.
- Drive the picture and the HUD from one clock (here the crank angle), so the labels can never disagree with the image.

## How it moves

Start in slow motion so each stage is readable, then ramp up. Push in on the head, pull out to a three-quarter view, finish on a slow orbit. A HUD list highlights the current stage from the same crank angle the render uses, and an rpm counter with a bar climbs as the camera pulls out.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Full rocket at the dark tower, hull open, tanks empty | The inner lights switch on from the top | Slow push |
| tanks | Tanks fill the frame | Two liquids rise, thin lines lead to 90% of the weight, HUD marks OXYGEN then FUEL | Push to 17 units, then hold |
| liftoff | Pipes, pump and chamber at the lower third | Dots run down both pipes, the chamber lights up, HUD marks PUMP then NOZZLE, the floor glows orange | Small shake, then rises |
| turn | Open rocket on a diagonal, dotted path | Liquid levels sink while it flies, tilt value in the HUD | Follows, slow roll |
| staging | Dark space | The inner joint opens (joint: open), the empty tubes of the lower stage are visible | Slow pull back |
| orbit | Earth with a quarter cut out down to the core | A line from the capsule to the core is marked gravity | Slow orbit of 12 degrees |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Cap the cut face, or you see through the model.
- Do not label more than 4 parts.
- In a portrait frame Blender applies the lens to the long side: a 50 mm lens at 14 m shows about 5 units across. Pull back or change sensor fit.
- Put a dark translucent panel behind HUD text, it will cross bright metal.

## Sources

- Finn Blender MCP cutaway workflow

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
