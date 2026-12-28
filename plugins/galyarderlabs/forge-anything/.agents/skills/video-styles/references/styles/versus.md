# Versus (`versus`)

Family: data-and-charts · Status: showcase

Two sides, two colours, one metric at a time.

- **Best for:** A against B comparisons with 3 metrics.
- **Avoid:** Comparing more than two things.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames (HTML + GSAP)

## Concept

A title fight. Every idea in the story is split into two corners of the ring.

## Palette

| Colour | Use |
|---|---|
| `#ff5a36` | left corner |
| `#d93f1d` | left shade |
| `#2451e6` | right corner |
| `#1a3bb4` | right shade |
| `#111111` | divider and caption plates |
| `#ffd23f` | key words |

- **Type:** Arial Black capitals, headings scaled to fit each half, caption on black plates per line.
- **Light:** Flat colour on both halves and no shadow, so the two sides stay equal.
- **Material:** Full-bleed flat colour fields cut by a 12 px black diagonal.
- **Camera:** Fixed view with a slow 2 % push per beat. Halves slam in from both sides in 0.35 s.
- **Transition:** Whip pan, 0.34 s.
- **Sound:** Epic drums at 118 bpm, a go hit when the winner is clear.

## The look (every scene, not only the first)

- Left and right are full-bleed colour fields.
- Subjects face each other.
- Three metrics maximum.

## How it moves

The split slides in. Metric bars fill alternately. The winner of each row flashes once.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | UP against ORBIT | Left a toy rocket hops and falls back, right the hero waits on its pad | Slow 2 % push after the slam |
| tanks | ROCKET against FUEL + OXYGEN | Left only an outline and a 10% meter, right two tanks fill and the meter reaches 90% | Slow 2 % push |
| liftoff | GAS equals ROCKET, badge shows an equals sign | Fat arrow down on the left through yellow puffs, fat arrow up on the right | Shake on ignition |
| turn | HEIGHT against SIDEWAYS | Left arrow creeps up, right arrow shoots right while the rocket leans over a dotted arc | Slow 2 % push |
| staging | EMPTY TANK against UPPER STAGE | Left stage goes dark and sinks, right stage lights and its meter fills | Slow 2 % push |
| orbit | TOO SLOW against 7.8 KM/S | Left path falls back to the ground again and again, right path closes into a circle | Slow 2 % push, hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Use fair, sourced numbers. A versus video is a claim.
- Do not declare one overall winner unless the data does.

## Sources

- Finn notes: Versus Comparison

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
