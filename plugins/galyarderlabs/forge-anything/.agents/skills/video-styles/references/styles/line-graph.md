# Line graph (`line-graph`)

Family: data-and-charts · Status: shipped

One line draws itself across a chart, event dots get callouts, the headline number counts with the line head.

- **Best for:** Prices, rates, growth, anything with a history and a few turning points.
- **Avoid:** More than ~4 series, or data you have not verified.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames (HTML + GSAP); SVG or Canvas path

## Concept

A newsroom chart that narrates a launch. Axes never leave; only the question they answer changes: height, share of weight, speed.

## Palette

| Colour | Use |
|---|---|
| `#0d1526` | page |
| `#22304d` | grid |
| `#e8eefb` | ink |
| `#ffb02e` | height and fuel |
| `#4fc3f7` | sideways speed and oxygen |
| `#ff5d5d` | the staging event |

- **Type:** Bahnschrift. 96 px tabular headline number top right, 22 to 30 px axis labels, white callout cards with two lines at most.
- **Light:** None. Depth comes only from a soft gradient under the line.
- **Material:** Flat vector on navy. The rocket has one darker side stripe so it reads at 40 px wide.
- **Camera:** One fixed view of the chart with a slow 2 % push per beat. The data moves, the frame hardly does.
- **Transition:** Charts slide left like pages of one report, 0.36 s.
- **Sound:** Lo-fi bed at 92 bpm, a tick when a key word lands, a soft swish per page.

## The look (every scene, not only the first)

- One line, one accent colour. Grid at 12% opacity or less.
- Callouts are white cards, two lines max, with a pointer to the dot.
- Use tabular figures for the counting number so it does not jitter.
- Label only the axis start and end.

## How it moves

Animate the path (stroke-dashoffset 1 → 0) over about two thirds of the clip. Each event dot pops (scale 0 → 1.2 → 1) the frame the line head reaches it; its callout slides in 6 frames later. The big number follows the head.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Empty height chart, 0 to 200 km. Rocket stands on the zero line, a dashed orange line at the top is labelled orbit | The dashed line draws itself, a grey arrow climbs toward it and a question mark lands beside it | Slow 2 % push |
| tanks | Same axes, now share of weight in percent | An area curve swells to 90% with the open rocket riding its head, card: everything else 10% | Slow 2 % push, number counts top right |
| liftoff | Height axis zoomed to the first 20 km | Line leaves zero, rocket sits above its head, white arrow up and orange arrow down have equal length | Slow 2 % push, small shake on ignition |
| turn | Two lines share the chart: orange height, blue sideways speed | Height bends, speed starts to climb, the rocket leans on the line head and a blue arrow grows sideways | Slow 2 % push |
| staging | Weight left, 100% to 0 | The line falls steadily, then drops straight down at the red staging dot; a large rocket above separates at that frame | Slow 2 % push |
| orbit | Both lines complete over 9 minutes | Blue line catches orange at the top right, small Earth with orbit fades in on the left, headline lands on 7.8 km/s | Slow 2 % push, hold |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Never show a number you have not verified. Keep the source and check date in the video notes.
- Drive dots from narration word timestamps, not guessed seconds.
- The numbers in this preview are sample data.

## Sources

- Author video: USD/IDR line chart, 1996–2026
- HyperFrames chart blocks

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
