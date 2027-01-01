# Bauhaus beat (`bauhaus-beat`)

Family: flat-and-sticker · Status: showcase

Circle, triangle and square in primaries on a strict grid; the beat counter fills with the music.

- **Best for:** Music-led edits, design topics, rhythm.
- **Avoid:** Content that needs detail.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; beat times from your audio

## Concept

A stage design by a metronome. Circle, triangle and square play rocket, flame, tank, horizon and Earth.

## Palette

| Colour | Use |
|---|---|
| `#f1e6cf` | cream |
| `#d8291f` | red |
| `#f3b61f` | yellow |
| `#1f4fa3` | blue |
| `#16130f` | black |

- **Type:** Century Gothic, lower case only, captions in a ruled box. One number at 110 px.
- **Light:** Flat ink on paper, no light source.
- **Material:** Flat printed ink with a light paper grain.
- **Camera:** Fixed view with a slow 2 % push per beat. Everything snaps to the grid.
- **Transition:** Cut exactly on the downbeat.
- **Sound:** Pulse bed at 120 bpm is the clock. Eight squares at the bottom fill with the beat, thuds only on one.

## The look (every scene, not only the first)

- Red, yellow, blue, black on cream.
- Hard 60 px grid.
- Black rules and a small caption.

## How it moves

Shapes snap to grid positions on the beat and rotate in 15-degree steps. Nothing eases on the beat; it lands.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Yellow circle, rocket of triangle, square and circle, blue ground bar | A new piece lands on every beat until the rocket is complete | Slow 2 % push |
| tanks | Yellow field with a cream column for the open rocket, 2 x 5 squares | One square per half beat changes colour, nine in total | Slow 2 % push |
| liftoff | Blue circle behind the rocket, black ground bar | Circles roll out left and right, the rocket climbs one grid step per beat | Slow 2 % push |
| turn | Blue field, concentric yellow and red horizon | The rocket turns 15 degrees on each beat until it lies flat, a black arrow lands | Slow 2 % push |
| staging | Field cut on the diagonal, red over black | On the beat the halves jump apart by one grid step, then drift | Slow 2 % push |
| orbit | Cream, Earth as a blue circle with a triangle, a circle and a square as continents | The capsule steps round a black ring | Slow 2 % push |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Beat detection must come from the actual track.
- Do not add gradients.

## Sources

- mg-styles-15 bauhaus

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
