# Kinetic quote (`kinetic-quote`)

Family: ui-type-abstract · Status: showcase

A short quote set huge, one word in colour, a lower third with name and role.

- **Best for:** A strong sentence, an opening line, a real quotation with a source.
- **Avoid:** Long text.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; word timestamps

## Concept

Words as actors. 90% fills up, DOWN falls, SIDEWAYS tips over, DROP IT drops, and the last sentence runs round the Earth.

## Palette

| Colour | Use |
|---|---|
| `#12304a` | navy |
| `#b8321f` | brick red |
| `#f6ecd6` | cream |
| `#ffc629` | key word |

- **Type:** Impact, every line fitted to its own width, 90 to 260 px.
- **Light:** Flat colour, no light source. The yellow key word is the brightest thing on screen.
- **Material:** Flat colour, type only, plus one 60 px rocket as punctuation.
- **Camera:** Fixed view with a slow 2 % push per beat.
- **Transition:** Whip, 0.28 s.
- **Sound:** Pulse bed at 112 bpm, a snap per line, a heavy thud for DOWN.

## The look (every scene, not only the first)

- Condensed heavy face, 96 px+.
- One accent colour on one word.
- Name card in cream with a dark accent bar.

## How it moves

Words land at their timestamp; the key word flashes to the accent colour; the lower third slides in.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Navy: HOW DOES / A ROCKET / REACH / ORBIT? | Lines land with the voice, ORBIT? in yellow, small rocket beside REACH | Slow 2 % push |
| tanks | Navy: ABOUT / 90% / OF ITS WEIGHT IS / FUEL AND OXYGEN. | The number fills with yellow from its base and stops at nine tenths of its height | Slow 2 % push |
| liftoff | Red: GAS BLASTS / DOWN, / SO THE ROCKET / GOES UP. | DOWN falls from the top and squashes, the rocket leaves beside it | 8 px shake |
| turn | Navy: THEN IT / TIPS OVER, / TO RACE / SIDEWAYS. | TIPS OVER tilts, SIDEWAYS races in from the left | Slow 2 % push |
| staging | Red: TANK EMPTY? / DROP IT. / LIGHTER IS FASTER. | DROP IT falls out of the frame, the italic line shoots in | Slow 2 % push |
| orbit | Dark navy with the Earth | AT 7.8 KM/S stands on top, the rest of the sentence runs round the planet | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Do not invent quotations or people. Set your own script, or quote a real source and name it.
- Two effects on one line cancel each other. Only the key word acts.
- Check the reading order with the sound off: size pulls the eye before position does.

## Sources

- Finn notes G06

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
