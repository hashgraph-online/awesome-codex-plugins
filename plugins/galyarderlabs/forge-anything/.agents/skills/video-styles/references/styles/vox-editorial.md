# Vox editorial collage (`vox-editorial`)

Family: paper-and-print · Status: showcase

Separate hand-cut paper pieces on a bold flat colour, assembled piece by piece: headline strips slap in, props fly in, the camera whips between beats.

- **Best for:** Narrated explainers, "how does X work" videos and short ads, one collage per beat.
- **Avoid:** Real people or brand logos in the pieces, dense charts, long on-screen text.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** An image model for asset sheets (ChatGPT images, Nano Banana or any model that bakes text well); Python (Pillow, numpy, scipy) to cut the sheet apart; Canvas 2D or HyperFrames for the motion; ffmpeg

## Concept

An editor's table in fast forward. The argument is built in front of you, piece by piece, and the key piece always arrives last.

## Palette

| Colour | Use |
|---|---|
| `#2f6bd6` | question blue |
| `#f2762e` | fuel orange |
| `#f6c332` | ignition yellow |
| `#159a8c` | flight teal |
| `#d93a32` | staging red |
| `#24346b` | orbit night |
| `#fdf5e3` | torn edge cream |
| `#16233f` | navy ink |

- **Type:** Arial Black strips of 2 to 4 words, navy on cream or white on red. Caption on a torn cream strip, key word boxed in red.
- **Light:** No scene light. Each piece throws a soft shadow of 10 px, longer while it is in the air.
- **Material:** Printed paper with halftone shading on the right of each object and a torn cream edge of 8 to 12 px. Background is flat colour with a faint dot field.
- **Camera:** Zooms 3% per beat, jolts 8 px on every landing, whips sideways between beats.
- **Transition:** Whip pan with horizontal blur, 0.42 s.
- **Sound:** Pulse bed at 112 bpm. The sound list comes from the piece list, so every landing has its own slap.

## The look (every scene, not only the first)

- The pieces are the unit, not the poster. Ask the image model for an asset sheet: 10 separate cut-outs, each with a torn cream border, on a flat pure green background with wide gaps and no shadows. Then key the green and cut each piece apart.
- Make every headline its own strip piece (cream strip, then a coloured strip for the key word) so it can slap in on its own. Keep each headline to 2 to 4 words.
- Use the same style block on every sheet: hand-cut paper collage, editorial explainer look, torn and scissor-cut edges, halftone dots, newspaper clippings, flat printed look, not 3D, no shadows. Draw the shadows in code.
- Each beat gets one bold flat background colour (blue, orange, yellow, teal, red) with a faint halftone field; pieces carry cream, navy and black accents.
- Per piece: a position, a size, a rotation, an entrance (slap, fly, drop, pop, sail) and a time. Order by importance: headline first, hero next, small scraps last. About 8 to 11 pieces per 5 second beat.
- Wire a story prop that connects two pieces in code (a black cable that grows from the cloud to the plug, a cable laid behind the ship), and fire a starburst and a camera shake at the moment it connects.
- Generate the sound cues from the same piece list, so every entrance and impact has its own sound.

## How it moves

Every beat is a set of separate cut-outs with their own keyframes: headline strips slap in (scale 1.7 to 1 with a small rotation), props fly in with a slight overshoot, a hero piece drops with a bounce and shakes the camera, things sail across, small scraps pop in. Settled pieces keep a tiny sway, a 1 percent breath and 12 fps jitter. The camera slowly zooms, shakes on every impact, and whips sideways with a horizontal blur between beats. Confetti drifts all the time. Captions are torn cream strips with one highlighted word.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Blue field, ground strip, rocket drops into the middle | Strips HOW DOES IT and REACH ORBIT? slap in, pointing hand flies from the left, sun, moon and clouds pop | Slow zoom, jolt when the rocket lands |
| tanks | Orange field, open rocket left, fuel truck right | The hose grows from the truck to the tank, a starburst fires on contact, 90% slaps in, tanks fill | Zoom toward the hose |
| liftoff | Yellow field, smoke pieces along the ground | DOWN lands left, smoke bursts, the rocket leaves and UP lands right | 8 px shake, then follows the rocket |
| turn | Teal field, dotted path from the lower left | NOT UP, then SIDEWAYS, then a red arrow flies in the direction of travel | Drift to the right |
| staging | Red field, rocket on a diagonal | DROP IT slaps, the lower half falls out of frame, LIGHTER sticks to the gap | Jolt at separation |
| orbit | Night field, big Earth in the centre | 7.8 and KM/S slap in, the capsule circles on a dashed ring, a stopwatch and FALLING AROUND land | Slow zoom, holds |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Animating a whole generated poster is the wrong format. It reads as a moving picture, not a collage.
- Pieces that touch on the sheet are cut out as one file. Ask for wide gaps, and split a merged piece by hand if it happens.
- Check the keyed edges on a dark background for a green fringe, and remove it before building.
- Overlap strips by a little (about 20 px), not a lot, or the headline under it is hidden.
- Many image tools only let a browser session download a few files. Check that every sheet really landed, and reopen the browser pane if they stop.
- Real people and brand logos are where image models refuse. Use objects.

## Sources

- Alisa0808/vox-director: prompt guide and theme presets (link only, nothing copied)
- Vox-style paper-collage explainers (look reference)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
