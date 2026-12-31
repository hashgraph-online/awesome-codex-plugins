# Variety-show captions (`variety-captions`)

Family: flat-and-sticker · Status: showcase

Huge rounded text with layered outlines, stickers, bursts and a sound-effect word.

- **Best for:** Reactions, comedy, anything where the caption IS the content.
- **Avoid:** Serious or premium topics.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas or CSS text-stroke layers

## Concept

A Japanese variety show editor cuts a space documentary. The subtitle is the loudest thing on screen and it is always on the side of the rocket.

## Palette

| Colour | Use |
|---|---|
| `#ff7ac0` | question pink |
| `#ffd97a` | full yellow |
| `#ffab8f` | ignition coral |
| `#9fd2ff` | sky blue |
| `#e2d6ff` | lilac |
| `#3a2358` | inner outline |

- **Type:** Arial Rounded / Arial Black. Fill, 10 px dark outline, 20 px white outline, soft shadow. The key word gets a two-tone gradient.
- **Light:** None. Pastel field with a moving polka dot.
- **Material:** Sticker look: white border on rocket, Earth and words.
- **Camera:** Locked; words wiggle by 2 degrees.
- **Transition:** Hard cut with a four-frame burst.
- **Sound:** Pulse bed at 128 bpm, boing or pop on every phrase.

## The look (every scene, not only the first)

- Outline in two layers (dark inner, white outer).
- Gradient fill on the main word.
- Pastel dotted background.

## How it moves

Captions pop in with an overshoot, wiggle 2 degrees, and are replaced on the next phrase. Bursts flash for 4 frames.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Pink dots, rocket with a small worried face | ORBIT?? bounces in, question marks pop on both sides | Locked |
| tanks | Yellow dots, open rocket | 90% swells with the tanks, FULL!! lands when they are full | Locked |
| liftoff | Coral burst rays | WHOOOSH!! stretches across the top, round clouds jump out | Shake 6 px |
| turn | Blue dots | The rocket leans and so does the word LEEEAN~, hearts mark the path, a triple arrow points right | Dots scroll left |
| staging | Lilac dots | POP! at the joint, the lower stage drifts with a small so light~ next to the other | Locked |
| orbit | Mint dots, Earth with blushing cheeks | The capsule circles in a ring of hearts, YAY! bounces | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Do not stack more than two caption groups at once.
- Stay out of the platform UI zones.

## Sources

- mg-styles-15 variety captions

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
