# Kinetic type on black (`kinetic-black`)

Family: data-and-charts · Status: showcase

Black canvas, huge type that lands word by word with the voice, one word in the accent colour.

- **Best for:** Talking-head-free explainers and hooks. The cheapest style that still feels edited.
- **Avoid:** Anything that needs a picture to make sense.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; word timestamps from your TTS or Whisper

## Concept

The word does what it means. ROCKET is a rocket, DOWN slams down, DROP loses its letters, EARTH gets an orbit made of the word falling.

## Palette

| Colour | Use |
|---|---|
| `#000000` | page |
| `#ffffff` | letters |
| `#ff4b2b` | everything that burns, drops or matters |
| `#6b6b70` | secondary |

- **Type:** Impact only, 46 to 330 px, letters stretched 1.35x wide in the stack so the column reads as a hull.
- **Light:** No light at all. White and orange type on pure black; contrast does the work of light.
- **Material:** Pure type and three triangles for nose and fins.
- **Camera:** Fixed view with a slow 2 % push per beat. Scale and position of the words create the depth.
- **Transition:** Hard cuts on the beat.
- **Sound:** Epic drums at 96 bpm, thud on every key word, boom on cuts.

## The look (every scene, not only the first)

- Pure black, two greys, one accent.
- Heavy condensed or grotesque face, 90 to 200 px.
- Maximum two lines of emphasis on screen at once.
- Keep text inside the safe area (top 14% and bottom 20% stay clear).

## How it moves

Each word enters at its timestamp (scale 0.9 → 1, opacity 0 → 1 in 4 to 6 frames). Earlier lines fade to 30%. A thin progress line runs along the bottom.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Letter stack centre, black everywhere | Stack stands, a 360 px question mark slams in at the word orbit | Slow 2 % push |
| tanks | Stack left, 330 px number right | The lower letters fill with orange and grey from the bottom while the number counts to 90 | Slow 2 % push |
| liftoff | DOWN in 250 px across the frame | DOWN falls from above and squashes, the letters G A S pour from the stack, UP rises on both sides | Shake for half a second |
| turn | Stack on an arc from lower left to upper right | The whole word leans over 69 degrees, SIDEWAYS slides in with three ghost copies | Slow 2 % push |
| staging | Stack centre, DROP tilted at the left | K E T fall and tumble out of frame, GO flickers where the second engine is, LIGHTER lands lower right | Slow 2 % push |
| orbit | EARTH in the middle of a thin ring | The word falling repeats around the ring behind a small red triangle, the number lands on 7.8 | Slow 2 % push, hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- If words and voice drift, regenerate timestamps. Do not nudge by hand.
- Do not animate every word differently. Pick one entrance and keep it.

## Sources

- video-talkcraft (link only, license unclear)
- black-canvas kinetic type research notes

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
