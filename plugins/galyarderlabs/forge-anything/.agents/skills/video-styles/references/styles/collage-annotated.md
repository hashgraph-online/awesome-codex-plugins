# Annotated collage (`collage-annotated`)

Family: paper-and-print · Status: showcase

Vintage paper cut-outs, each moving part boxed like an object detector with its animation parameter.

- **Best for:** Showing how an animation or system is built. Meta, nerdy, shareable.
- **Avoid:** Non-technical audiences.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; cut paper pieces as 2D rig, labels read from the animation values

## Concept

A nineteenth-century star atlas watched by a computer-vision system. Two centuries look at the same rocket and both are right.

## Palette

| Colour | Use |
|---|---|
| `#efdcb4` | chart paper |
| `#33261c` | engraving ink |
| `#b8432c` | hull red |
| `#3f6f6c` | tank teal |
| `#c98f35` | ochre |
| `#ef2b2d` | detector boxes only |

- **Type:** Georgia italic captions on card. Chips in Consolas bold 17 px, written like code: rocket.rotate 75.7.
- **Light:** Soft top-left light, shadows of 5 px under each cut-out.
- **Material:** Parallel engraving lines across every cut-out, denser on the right side for shade. The chart shows compass arcs and small eight-point stars.
- **Camera:** Locked. The page is the frame; only the paper pieces and the labels move.
- **Transition:** Page turn, 0.5 s.
- **Sound:** Lo-fi bed at 92 bpm, a digital blip each time a box locks, against paper snaps.

## The look (every scene, not only the first)

- Warm vintage palette.
- Red detector boxes with corner handles and black label chips.
- Serif caption, one phrase at a time.

## How it moves

Pieces wobble or rotate; boxes follow them and the label reads the live value (for example fin[0].rotate 4.5°).

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Rocket before layered hills, engraved sun with a face | Boxes lock on the rocket and the sun, their values tremble with the motion | Locked |
| tanks | Open rocket, 90% in red serif | oxygen.fill and fuel.fill climb from 0.00 to 1.00 exactly as the liquid does | Locked |
| liftoff | Engraved clouds roll out of the ground line | rocket.y falls while gas.y rises: the two chips show the opposite signs | Locked |
| turn | Star field, two small clouds | rocket.rotate runs to 76 degrees, a red arrow grows with speed.x | Locked |
| staging | Two halves with a box each | stage[0].rotate and stage[1].scale separate into two detections | Locked |
| orbit | Engraved Earth with a dotted ring | orbit.angle counts round, earth.lon drifts, speed above | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- The labels must match the real values, or the joke dies.
- Do not box more than 5 things.

## Sources

- Author reference: annotated collage video (inferred method)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
