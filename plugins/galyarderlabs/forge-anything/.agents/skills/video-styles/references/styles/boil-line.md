# Boiling line (`boil-line`)

Family: paper-and-print · Status: showcase

Hand-drawn outlines that wobble every frame over flat colour that sits slightly off the ink.

- **Best for:** Playful, handmade explainers and kids content.
- **Avoid:** Any scene that needs a steady, calm read.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; Canvas path jitter at 8 to 12 fps

## Concept

Margin doodles of someone bored in physics class who ends up explaining orbit correctly.

## Palette

| Colour | Use |
|---|---|
| `#fbf7ec` | ruled paper |
| `#26242b` | ink |
| `#f0705a` | rocket red |
| `#8fc9e8` | oxygen and water |
| `#ffd567` | sun and fuel |
| `#a9cf8a` | grass |

- **Type:** Segoe Print, 45 px caption with a paper-coloured outline. Notes are written beside things and followed by an arrow.
- **Light:** None. A flat tint sits 6 to 8 px off the line, like a marker used in a hurry.
- **Material:** Ink line of 3 to 5 px, two passes per shape. The points are re-seeded 8 times per second, so everything breathes while the timing stays at 30 fps.
- **Camera:** Locked page.
- **Transition:** The notebook page flips over, 0.5 s.
- **Sound:** Lo-fi bed at 104 bpm, pencil ticks on notes, a boing when faces react.

## The look (every scene, not only the first)

- Line weight varies 3 to 5 px.
- Colour is offset from the line by about 8 px.
- Three line passes per shape at 65% opacity for the sketchy look.

## How it moves

Re-seed the jitter every 3 or 4 frames (8 to 10 fps look) while the rest of the animation runs at 30 fps.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Grass line, rocket in the middle, tiny stick person at the far left looking up, smiling sun | The note up there? is written and its arrow grows toward the sky | Locked |
| tanks | Rocket enlarged and open, 90% inside a scribbled oval | Two tanks fill, arrows from the words oxygen and fuel land on them | Locked |
| liftoff | Grass again, sun with an open mouth | Round scribbled clouds puff out, red down! and green up! arrows draw in opposite directions | Locked, whole page jumps 4 px at ignition |
| turn | Two clouds and small star marks | Rocket leans along a dashed red path, the note that way! gets a long arrow | Locked |
| staging | Empty page with a few stars | The lower part drifts off with a small bye!, the upper part lights its engine | Locked |
| orbit | Earth with a calm smile in the centre, speed written on top | Rocket goes round on a red dashed ring, the eyes of the Earth follow it | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Jitter every frame at 30 fps looks like a bug. Quantise it.
- Keep the jitter amplitude under 3 px for text.

## Sources

- mg-styles-15 #01 boil line

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
