# Product spin (`product-spin`)

Family: 3d-and-cinematic · Status: showcase

Glossy metal hero on a seamless dark backdrop, big soft key light and a faint floor reflection.

- **Best for:** Product reveals, ads, launches.
- **Avoid:** Matte, shapeless objects.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Blender or Three.js (environment map)

## Concept

The launch as a watch commercial. The object stays calm, the light moves.

## Palette

| Colour | Use |
|---|---|
| `#050608` | studio black |
| `#d9dee6` | brushed steel |
| `#16181d` | black lacquer |
| `#e2aa62` | brass and key words |
| `#4fb0ff` | oxygen and flame |
| `#ffa23f` | fuel |

- **Type:** Segoe UI Light, 48 px captions, 90 px numbers, one thin brass rule.
- **Light:** Two strip softboxes and a cool rim, all seen as reflections. Nothing lights the background except a faint blue glow.
- **Material:** Anisotropic steel at roughness 0.25, lacquer with clearcoat, brass rings. Floor mirrors at 20% and fades after one rocket width.
- **Camera:** Orbit of 40 to 70 degrees per beat on a 28 degree lens, speed constant.
- **Transition:** Dip to black, 0.5 s.
- **Sound:** Epic bed at 76 bpm, a low shimmer when a highlight crosses, muted engine.

## The look (every scene, not only the first)

- Bright rim light in a cool colour.
- Floor reflection at 20% opacity.
- Minimal type in a thin weight.

## How it moves

Turntable rotation 360 degrees over the clip or an orbit camera. Highlights slide across the surface.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Full object on a mirror floor | A highlight walks from the fin to the nose | Orbit 50 degrees |
| tanks | Waist of the rocket, sleeve open | Blue and amber volumes light up inside, 90% - fuel and oxygen | Push and orbit 20 degrees |
| liftoff | Full object, fins at the lower third | A blue-white flame ignites, rings of light run over the floor | Rises slowly |
| turn | Object lies on a diagonal, word sideways | Strip light runs along the whole body once | Orbit along the axis |
| staging | Two parts, word lighter | The joint opens like a watch case, second flame | Slow pull back |
| orbit | Black globe with steel continents, hairline ring | The upper part crosses the highlight | Orbit 15 degrees |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- A bad environment map makes metal look grey. Add real highlight shapes.

## Sources

- Finn notes G06
- its-applied-ai product entries
- its-applied-ai.com/r/styles #12 "CGI Product" (Three.js, https://github.com/mrdoob/three.js)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
