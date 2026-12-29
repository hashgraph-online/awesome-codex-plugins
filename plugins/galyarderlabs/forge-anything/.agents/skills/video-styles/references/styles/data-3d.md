# Data in 3D (`data-3d`)

Family: data-and-charts · Status: showcase

Extruded bars or stacks in perspective with a slow camera drift.

- **Best for:** Comparing a handful of magnitudes when you want a premium, tactile feel.
- **Avoid:** Precise reading of small differences. Perspective distorts comparison.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js (in HyperFrames); Blender

## Concept

A museum model of the numbers. Bars are objects with weight and shadow, and the rocket interacts with them.

## Palette

| Colour | Use |
|---|---|
| `#e9e4f5` | floor |
| `#ff7a59` | height |
| `#5b6cff` | speed |
| `#22c3a6` | weight after staging |
| `#2b2250` | ink and weight before staging |
| `#5fc6ff` | oxygen |
| `#ffa23f` | fuel |

- **Type:** Bahnschrift bold, value labels stand on top of their bar and face the camera.
- **Light:** One warm sun from the upper left with a soft shadow, strong lavender sky fill.
- **Material:** Matte painted wood, roughness 0.75, no textures.
- **Camera:** 34 degree lens, 30 units away, drifts about 6 degrees per beat.
- **Transition:** Pages rise, 0.4 s.
- **Sound:** Pulse at 100 bpm, pops as bars land, coin at 90%.

## The look (every scene, not only the first)

- Low camera angle, small field of view.
- Value labels sit on top of each bar, facing the camera.
- One light, one soft shadow plane.
- Flat bar colours, no textures.

## How it moves

Bars grow from zero with a staggered ease-out. The camera drifts about 6 degrees across the shot, never more.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Empty chart floor, rocket on the first slot, a translucent blue plate marks 200 km | Plate fades in with its label | Drifts left to right |
| tanks | Rocket left with open tanks, tower of slabs right | Nine blue and orange slabs drop and stack with the tank level, one pale slab lands last as the remaining 10% | Drifts |
| liftoff | Rocket centre on a single slot | The bar grows out of the floor and lifts the rocket, height counts in km | Drifts, small shake |
| turn | Two rows of bars, orange height in front, blue speed behind | Bars grow in a wave while the rocket leans over their tops | Drifts |
| staging | Weight bars step down left to right | A dark block breaks off at the fourth bar and tumbles to the floor while the stages part above | Drifts the other way |
| orbit | White and blue globe with 48 bars around its waist | Bars grow outward with speed, the upper stage circles outside them | Locked, hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Keep labels as 2D overlays so they stay crisp.
- Do not rotate the camera past 10 degrees or the bars stop being comparable.

## Sources

- its-applied-ai style list (data 3D entries)
- Three.js
- its-applied-ai.com/r/styles #3 "3D Data Chart" (Three.js, https://github.com/mrdoob/three.js)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
