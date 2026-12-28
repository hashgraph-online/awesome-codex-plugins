# Aurora & glass (`aurora-glass`)

Family: ui-type-abstract · Status: showcase

Huge blurred colour fields with frosted cards that blur what is behind them.

- **Best for:** Premium, calm tech and AI content.
- **Avoid:** Busy information.
- **Stack:** Canvas 2D (kit/story-kit.js); FFmpeg
- **Also works with:** HyperFrames; CSS backdrop-filter, or Canvas blur

## Concept

A calm wallpaper that explains a launch. Nothing hurries, glass shows what matters.

## Palette

| Colour | Use |
|---|---|
| `#1b1446` | night |
| `#ff8fb1` | rose |
| `#7a5cff` | violet |
| `#37c8ff` | cyan |
| `#ffb35c` | amber |
| `#36f0b4` | green for orbit |
| `#ffffff` | glass edge |

- **Type:** Segoe UI Variable Light, one word per scene up to 92 px; captions 46 px without highlight colour.
- **Light:** Four colour fields move behind the glass, 1 cycle in 20 s. Glass takes their colour and adds a bright upper edge.
- **Material:** Frosted glass: 14% white, 26 px blur of the background, 1.6 px hairline. Rocket in pearl grey.
- **Camera:** Locked, objects drift by 10 to 20 px.
- **Transition:** Cross-fade of colour fields, 0.9 s.
- **Sound:** Lo-fi bed at 70 bpm, soft chimes, the boom is kept low.

## The look (every scene, not only the first)

- Cards: 14% white fill, blur 26 px, 1.6 px bright hairline.
- Three to four colour blobs.
- Large, short sentences.

## How it moves

Colour blobs drift slowly. Cards fade and rise 20 px. Never fast.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Rose and cyan fields, rocket behind a wide glass card | The word orbit? appears in the card | Drift |
| tanks | Amber and blue fields, two glass tubes | Cyan and amber liquids rise, small capsule rocket beside them shows the 10% | Drift |
| liftoff | Coral field | A glass bar on the floor bends, chips up and down part | Drift up |
| turn | Cyan field | A capsule forms round the rocket and leans until it lies, sideways | Drift right |
| staging | Violet and green fields | The capsule narrows in the middle and divides, the lower one loses its colour | Drift apart |
| orbit | Green and violet fields, glass Earth | The small capsule runs on a hairline ring, 7.8 above, km/s below | Drift |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Backdrop blur is expensive. Pre-blur if rendering is slow.
- Keep contrast above 4.5:1.

## Sources

- mg-styles-15 aurora

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
