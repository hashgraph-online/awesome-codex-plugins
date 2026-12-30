# Terrain flyover (`terrain-flyover`)

Family: 3d-and-cinematic · Status: showcase

A big gradient sky with a sun disc, layered fog ridges in atmospheric perspective, a tiny focal subject.

- **Best for:** Scale, journey, landscape, big-picture openers.
- **Avoid:** Detail work.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** Blender, Three.js, or layered 2D ridges

## Concept

The longest possible view. A day passes in 24 seconds, and the horizon turns out to be round.

## Palette

| Colour | Use |
|---|---|
| `#c77a78` | dawn |
| `#ffd3a0` | sun haze |
| `#4f8fc0` | noon |
| `#b9dbe6` | far ridges at noon |
| `#ff9a6a` | dusk |
| `#27365e` | night ridge |
| `#e0533b` | rocket |

- **Type:** Segoe UI 42 px with wide tracking; tiny labels with a hairline.
- **Light:** One sun that crosses the sky. Far ridges take the sky colour, near ones stay dark.
- **Material:** Nine ridge layers with noise edges and a soft fog band at each foot, fine film grain.
- **Camera:** Glides right; far ridges move at 0.2, near ones at 1. The rocket stays on a thirds line.
- **Transition:** Slow cross-fade, 0.7 s, so it feels like one move.
- **Sound:** Lo-fi bed at 72 bpm, wind, a late soft boom.

## The look (every scene, not only the first)

- Each ridge is lighter and warmer in the distance.
- One focal point on a thirds line.
- Wide letter-spaced caption.

## How it moves

Parallax: far ridges move 0.2x, near ridges 1x. The sun does not move.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Dawn, rocket on a summit, sun low at the right | Label a rocket draws its line | Glide right |
| tanks | Morning, one high peak | Amber fog (fuel) and blue fog (oxygen) flood it up to a hairline at 90%; only the tip stays free | Glide, horizon rises |
| liftoff | Noon | White vapour spills down the slope, gas down, rocket up | Glide, no shake |
| turn | Dusk | The trail bends over the ridges, up at the bottom, sideways at the top | Glide faster |
| staging | Moonlit clouds | A spark, empty sinks and lighter moves on | Glide |
| orbit | Night, the ridges have closed to a ring of mountains round a blue Earth | The capsule passes above the mountains, the sun rises behind the limb | Pulls back until the planet is whole |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Banding in the sky: add grain.

## Sources

- Finn notes G02

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
