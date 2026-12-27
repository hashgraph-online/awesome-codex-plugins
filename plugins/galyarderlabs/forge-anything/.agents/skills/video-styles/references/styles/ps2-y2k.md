# PS2 / Y2K chrome (`ps2-y2k`)

Family: game-and-retro · Status: showcase

Liquid chrome, acid green, silver sparkles, a fake OS window and a bitmap title.

- **Best for:** Early-web nostalgia, tech and gadget topics.
- **Avoid:** Anything serious or minimal.
- **Stack:** Canvas 2D (kit/story-kit.js); bitmap type (kit/pixel-font.js); FFmpeg
- **Also works with:** HyperFrames; Canvas gradients, or Three.js with an environment map

## Concept

A launch operated from a year 2000 desktop. Every step is a dialog box, and the rocket obeys.

## Palette

| Colour | Use |
|---|---|
| `#b8ff1f` | acid green |
| `#ff3fa4` | hot pink |
| `#2a6bff` | royal blue |
| `#f9fdff` | chrome light |
| `#0c1420` | chrome black band |
| `#9fc3e8` | chrome sky |

- **Type:** Bitmap captions in dark boxes; window text in Verdana with a gradient title bar.
- **Light:** A studio sky reflected in chrome: light sky, hard black horizon band, pale floor. The band slides while the rocket moves.
- **Material:** Liquid chrome as a six-stop gradient with a black band. Smoke is a chrome metaball puddle. White line grid floor, orbit rings as thin glass bands.
- **Camera:** Locked; the floor grid scrolls.
- **Transition:** Cut, windows open without animation.
- **Sound:** Pulse bed at 138 bpm, interface clicks, sparkle on glints.

## The look (every scene, not only the first)

- Chrome = a 6-stop linear gradient with a black band.
- Acid green and hot pink accents.
- Grid floor in white lines on pale blue.

## How it moves

Chrome gradients scroll slowly over the object. Sparkles twinkle in a loop. Windows pop in with a hard cut.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Pale blue sky, chrome rocket on the grid | WELCOME asks Destination? and orbit is typed | Grid scrolls slowly |
| tanks | Lilac sky, open rocket with pink and blue tanks | LOADING... runs to 90%, PROPERTIES lists oxygen, fuel and all the rest | Locked |
| liftoff | Pink sky | GAS.EXE shows down, ROCKET.EXE shows up, a chrome wave spreads over the floor | Locked, shake 5 px |
| turn | Mint sky | The slider in ROTATE is dragged from up to sideways and the rocket turns with it, leaving chrome echoes | Locked |
| staging | Blue sky | CONFIRM asks Delete stage_1?, after the click it reads DELETED, you are lighter now | Locked |
| orbit | Night blue grid, chrome Earth with green continents | ORBIT.SCR shows the speed, the capsule rides a green ring | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Do not smooth the OS window pixels.
- Keep sparkles small and few.

## Sources

- its-applied-ai: PS2
- its-applied-ai.com/r/styles #36 "PS2 Style" (paper plane world)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
