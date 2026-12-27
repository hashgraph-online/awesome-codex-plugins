# Timeline rail (`timeline-rail`)

Family: data-and-charts · Status: showcase

A vertical rail where the current event glows and the others dim.

- **Best for:** Step-by-step sequences: countdowns, histories, checklists.
- **Avoid:** Events with no clear order.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames (HTML + GSAP)

## Concept

The launch as a railway line with six stations and a mission clock.

## Palette

| Colour | Use |
|---|---|
| `#14110f` | page |
| `#211c18` | cards |
| `#f3e9dc` | ink |
| `#ff9d3d` | current station |
| `#8c7f70` | past and future |
| `#7cc8ff` | oxygen and window |

- **Type:** Consolas for clock times, Georgia for names, numbers and caption.
- **Light:** A soft halo around the current dot, nothing else.
- **Material:** Matte dark paper, 2 px card borders.
- **Camera:** The rail scrolls up one stop per beat, 0.6 s ease. A 2 % push runs under every beat.
- **Transition:** No cut: the scroll is the transition.
- **Sound:** Lo-fi at 84 bpm, tick per key word, soft snap per stop.

## The look (every scene, not only the first)

- Left rail, right-aligned time stamps in a monospace face.
- Current step is bigger and brighter.
- Maximum 6 visible steps.

## How it moves

The rail scrolls up one step per beat. The current dot pulses once on arrival. Past steps dim to 40%.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Station T-0:10, card with rocket and tower | Vapour drifts off the hull, five stations wait below | Scrolls in |
| tanks | Station T-0:05, card cropped tight on the tanks | Levels rise, a 92 px number counts to 90% | Scrolls one stop |
| liftoff | Station T+0:00, card with pad | Smoke spreads along the card floor, orange arrow down, white arrow up | Scrolls one stop |
| turn | Station T+1:00, card with altitude rings | Rocket leans over along a dotted arc | Scrolls one stop |
| staging | Station T+3:47, rocket on a diagonal | Stages part, numerals 1 and 2 mark them | Scrolls one stop |
| orbit | Station T+9:00, sepia Earth with orbit | Counter lands on 7.8, the rail ends here | Holds |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Keep step text under 5 words.
- Do not scroll continuously. Step it.

## Sources

- Finn notes: timeline
- HyperFrames timeline block

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
