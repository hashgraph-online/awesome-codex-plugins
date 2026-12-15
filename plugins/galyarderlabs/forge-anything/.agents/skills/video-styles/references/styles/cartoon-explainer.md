# Cartoon explainer (`cartoon-explainer`)

Family: flat-and-sticker · Status: showcase

Thick black outlines, a face on the subject, bouncy sky, speech bubble.

- **Best for:** Kids, finance for beginners, lighthearted topics.
- **Avoid:** Serious or premium subjects.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; SVG or Canvas

## Concept

The rocket tells its own story. The window is an eye, the hull below it has a mouth, and the dropped tank gets one sad last look.

## Palette

| Colour | Use |
|---|---|
| `#2fa4ff` | sky |
| `#6fcf5a` | hills |
| `#ff4d42` | nose, fins |
| `#ffd23f` | sun, stars, key words |
| `#1b1b24` | outline |
| `#4a3f9a` | high sky |

- **Type:** Comic Sans MS bold with a 9 px dark outline. Bubbles are white ovals with a tail at the speaker.
- **Light:** No light source, one darker band on the right side of every body.
- **Material:** Flat fills inside a 9 px outline that is the same weight on every object, near or far.
- **Camera:** Locked, squash and stretch does the work.
- **Transition:** Horizontal blinds in the next sky colour, 0.4 s.
- **Sound:** Pulse bed at 118 bpm, boings for bubbles, pop for faces.

## The look (every scene, not only the first)

- 9 px outline everywhere.
- Eyes are big, pupils track the action.
- Saturated sky gradient.

## How it moves

Squash and stretch on every entrance. Blink every 2 to 4 s. Bubbles pop in with a 4-frame scale overshoot.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Green hill, sun and one cloud, rocket in the middle | It blinks, looks up and asks Orbit? | Locked |
| tanks | Orange sky, red fuel pump with a hose to the hull | Cheeks fill with the tanks, So full!, red 90% | Locked |
| liftoff | Hill with round clouds bursting left and right | Eye wide open, mouth round, WAAAH!, body stretches 8% on lift-off | Shake 8 px |
| turn | Dusk gradient, stars, two clouds | Speed lines, rocket leans over, Wheee! | Clouds pass to the left |
| staging | Night blue | The lower part wears a sad face and says Bye!, the eye looks back at it | Locked |
| orbit | Earth with a face in the centre, dotted ring | The capsule circles, I made it! points at it, the Earth smiles after it | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- If outlines are different widths it looks broken.
- Keep faces simple.

## Sources

- its-applied-ai cartoon entries
- ClaudeAnimationBase
- its-applied-ai.com/r/styles #7 "Cartoon Explainer" (Claude Animation Base, https://github.com/JohnHeibel/ClaudeAnimationBase)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
