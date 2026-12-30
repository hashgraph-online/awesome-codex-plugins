# Bar chart race (`bar-race`)

Family: data-and-charts · Status: showcase

Bars overtake each other step by step while the year ticks as a huge ghost number.

- **Best for:** Rankings over time: brands, countries, launches per agency.
- **Avoid:** Fewer than 3 entities or fewer than 6 time steps.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames (HTML + GSAP); plain JS interpolation (D3 optional)

## Concept

Fuel, oxygen, weight, height and speed race toward 100%. Who leads tells you which part of the flight you are in.

## Palette

| Colour | Use |
|---|---|
| `#f6f3ec` | paper |
| `#1c1b22` | ink and caption plate |
| `#ff8a2a` | fuel |
| `#38b6e8` | oxygen |
| `#7a5cff` | height |
| `#19b37b` | speed |
| `#e24a5a` | weight |

- **Type:** Arial Black for the mission clock (190 px at 13% opacity) and strip labels, Bahnschrift bold for bar labels and values.
- **Light:** None, flat print colour.
- **Material:** Bars are solid colour with a 12 px rounded end, each with one white pictogram.
- **Camera:** Fixed view with a slow 2 % push per beat. The strip on top works like a live feed.
- **Transition:** Hard cut. The race never stops, so a transition would break it.
- **Sound:** Pulse bass at 124 bpm, tick on key words, thud and white flash at staging.

## The look (every scene, not only the first)

- Maximum 6 bars on a phone.
- Colour by entity, never by rank.
- The value label rides the bar end.
- Year as a 25% opacity ghost number, bottom right.

## How it moves

Interpolate value and rank between keyframes with a cubic ease. Bars reorder with a vertical spring. The year steps forward on a fixed cadence of 0.5 to 0.8 s.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Strip: rocket on a green start line, START left, ORBIT right. Five bars below | Fuel, oxygen and weight spring to 100%, height and speed sit at 0% | Slow 2 % push |
| tanks | Strip: rocket lying on its side, tanks open. Two big bars replace the race | Striped orange and blue bar grows to 90%, a black bar labelled the rocket itself stays at 10% | Slow 2 % push |
| liftoff | Strip: pad with smoke, arrows down and up | Race clock starts at 0:00, fuel and oxygen begin to shrink | Slow 2 % push |
| turn | Strip: dashed arc across a darkening sky | Height and speed climb, weight drops to second place | Slow 2 % push, bars glide past each other |
| staging | Strip: night sky, stages apart | Weight bar collapses on the flash, fuel bar refills because the full second stage takes over | Slow 2 % push |
| orbit | Strip: curved Earth with dashed orbit | Height and speed finish at 100% together, the speed bar gets a black outline and a 7.8 km/s badge | Slow 2 % push, hold at 9:00 |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Do not re-sort every frame. Interpolate rank, do not sort per frame, or bars jitter.
- More than about 12 steps in 15 s is unreadable.

## Sources

- bar-chart-race pattern (D3 / Remotion / HyperFrames)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
