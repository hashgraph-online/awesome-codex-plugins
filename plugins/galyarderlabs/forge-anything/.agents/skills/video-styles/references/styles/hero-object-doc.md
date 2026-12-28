# Hero object (documentary) (`hero-object-doc`)

Family: 3d-and-cinematic · Status: showcase

One calm object on a pale seamless background with hairline callouts and small-caps labels.

- **Best for:** Product or object explainers, museum-style.
- **Avoid:** Fast edits.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Blender or Three.js; HyperFrames for callouts

## Concept

An exhibit. Nothing flies here: brass, acrylic and wire show flight the way a curator would.

## Palette

| Colour | Use |
|---|---|
| `#f3efe7` | seamless paper |
| `#f7f4ee` | porcelain |
| `#b5382a` | the only red |
| `#b98a3e` | brass |
| `#2f2c29` | dark band and text |
| `#d79a3c` | amber acrylic |

- **Type:** Georgia for numbers and captions, small caps in a sans with 3 px tracking for names, italic for the explanation.
- **Light:** One large soft key from the upper left, long soft shadow to the right, white bounce from the floor.
- **Material:** Porcelain with clearcoat at roughness 0.35, polished brass, frosted glass tank window, amber acrylic flame.
- **Camera:** 50 mm look: 30 degree lens, object turns 10 to 15 degrees per beat. A 2 % push runs under every beat.
- **Transition:** Cross-fade, 0.45 s.
- **Sound:** Lo-fi bed at 72 bpm, one chime per callout.

## The look (every scene, not only the first)

- Off-white seamless floor.
- Soft shadow from one key light.
- 1.3 px callout lines, 3 px letter spacing.

## How it moves

The object turns slowly (10 to 15 degrees). Callout lines extend from the dot to the label, one per beat.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Model on a white plinth with a brass edge | Callouts TOP STAGE - this part arrives, TANK - nearly all of it | Turns 12 degrees |
| tanks | Closer, the hull front is clear glass | Two frosted volumes fill, OXYGEN - so it can burn, FUEL - what burns, 90% in serif | Push in |
| liftoff | Model raised on three brass rods | The acrylic flame slides out of the nozzle, GAS - pushed down, ROCKET - pushed up | Rises with the model |
| turn | Two brass wires, one bent: the path | The model glides along the bent wire, FIRST - straight up, THEN - sideways | Pans right |
| staging | Two rods, two parts | The parts are moved apart by hand speed, EMPTY - left behind | Slow 2 % push |
| orbit | White globe with brass continents and a brass ring | The small upper part travels on the ring, FALLING - and missing | Turns 10 degrees |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Keep callouts away from the frame edge.
- Do not over-label.

## Sources

- Finn notes G08

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
