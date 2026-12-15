# Glowing process + host (`process-3d-host`)

Family: 3d-and-cinematic · Status: showcase

A translucent sphere with a tiny model inside, a backlit stage; a host sits in a corner and captions highlight per word.

- **Best for:** How something is made: factories, materials, assembly.
- **Avoid:** Abstract topics.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js or Blender; reel-skills-host-corner and reel-skills-word-highlight-caption skills

## Concept

A science show with one prop. The glass ball is the laboratory, the host is the size of the viewer.

## Palette

| Colour | Use |
|---|---|
| `#05070f` | stage |
| `#3a57c8` | blue key |
| `#ff7a4d` | warm rim |
| `#eef2fb` | model |
| `#8fb4ff` | orbit |
| `#ffc06a` | labels |

- **Type:** Segoe UI. STEP n OF 6 in grey capitals, step title in white, caption 50 px with the spoken word lit.
- **Light:** Blue key from the left, warm rim from the right, black surroundings; the model has its own small light inside the ball.
- **Material:** Clear glass with thickness and a coloured edge, satin plinth, soft plastic host.
- **Camera:** The stage stays in one position with a 2 degree drift and a slow 2 % push, so steps can be compared.
- **Transition:** Fade of the ball content only, 0.3 s; stage and host stay.
- **Sound:** Pulse bed at 92 bpm, a chime per step.

## The look (every scene, not only the first)

- Dark stage, one blue key, one warm rim.
- Glass with transmission and thickness.
- Step label in light grey.

## How it moves

The inner object assembles in 3 steps; the glass glints; captions light up word by word.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Glass ball on a plinth, model rocket inside, host at the lower left | The host looks at the ball and raises an arm | Drift |
| tanks | Same stage | Rocket front opens, levels climb, 90% stands left of it | Drift |
| liftoff | Same stage | Smoke fills the bottom of the ball and stays inside the glass | Drift |
| turn | Same stage | The model leans over in the ball, smoke trails behind it | Drift |
| staging | Same stage | The empty stage drops to the floor of the ball, label empty | Drift |
| orbit | The ball now holds the Earth | The upper stage circles outside the glass, the host follows it with its head | Drift |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Transmission is heavy. Render at half size and upscale if needed.

## Sources

- Author reference: glass marble process video (inferred method)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
