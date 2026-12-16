# UI launch (`ui-launch`)

Family: ui-type-abstract · Status: showcase

A floating dashboard card with a rising chart, KPI chips and a primary button, soft gradient, cursor about to click.

- **Best for:** App and product launches, SaaS explainers.
- **Avoid:** Anything that is not software.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; HTML + CSS

## Concept

If reaching orbit were an app. Six screens, one cursor, no setting without a consequence.

## Palette

| Colour | Use |
|---|---|
| `#ffffff` | cards |
| `#14162b` | text and primary button |
| `#4a5cff` | brand blue |
| `#ff5c8a` | rocket pink |
| `#3bb8ff` | oxygen |
| `#ffa63d` | fuel |
| `#1fb978` | success |

- **Type:** Segoe UI Variable: 22 px labels, 34 px titles, 60 px values. Caption white on the gradient.
- **Light:** Interface light: cards float with a 40 px soft shadow.
- **Material:** White cards with a 28 px radius on a moving blue-violet-pink gradient.
- **Camera:** Locked; the card tilts up to 3 degrees with the cursor.
- **Transition:** The next screen slides in from the right, 0.45 s.
- **Sound:** Lo-fi bed at 108 bpm, pops for controls, chime for success.

## The look (every scene, not only the first)

- White cards on a saturated gradient, large radii.
- Soft, wide shadows.
- One dark primary button.

## How it moves

Cards float in with a spring, the chart draws, KPIs count up, the cursor moves on a curve and clicks.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Card Liftoff with a picture of the rocket and a field Where to? | orbit is typed, the cursor clicks How? | Locked |
| tanks | Card Fuel with the open rocket and a donut | The donut closes to 90%, bars Oxygen and Fuel fill, tag Full | Locked |
| liftoff | Card Launch with a height chart | The button turns green, the rocket draws the chart line as it climbs out of the card | Card shakes 4 px |
| turn | Card Direction with a dial | The cursor drags the handle from 0 to 80 degrees, the switch jumps to Sideways | Locked |
| staging | Card Parts with two rows | Drop is clicked on Stage 1, the row falls out of the card, the speed chart bends upward | Locked |
| orbit | Card Orbit with a small Earth | The switch Keep falling turns on, message You are in orbit | Locked, holds |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Use real UI only if you have rights. Draw your own.
- Keep text readable at 9:16.

## Sources

- HyperFrames motion graphics blocks

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
