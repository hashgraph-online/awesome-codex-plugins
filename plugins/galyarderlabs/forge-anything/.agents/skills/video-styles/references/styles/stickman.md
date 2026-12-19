# Stickman (`stickman`)

Family: flat-and-sticker · Status: showcase

2.5D stickman: a real perspective ground and painted backdrops that parallax, ink-drawn stick people standing in it as billboards, a camera that moves.

- **Best for:** Fast faceless storytelling and humour.
- **Avoid:** Anything that needs realistic emotion.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js (planes + canvas textures); Canvas 2D for the ink line and faces; HyperFrames for captions

## Concept

Two friends watch a launch. One asks, the other explains, and both end up standing on the planet they were talking about.

## Palette

| Colour | Use |
|---|---|
| `#63bdf2` | sky |
| `#8fce6b` | grass |
| `#ecd3a0` | path |
| `#e5483a` | rocket and key arrows |
| `#ffc83a` | helmet |
| `#10163c` | space |

- **Type:** Segoe Print, 45 px captions with a dark outline. Bubbles are hand-drawn ovals with a tail.
- **Light:** Flat daylight. Each figure has an oval shadow on the ground so it stands in the scene.
- **Material:** Black ink line of 9 px on paper-white heads; sets are painted flats with a thin dark edge.
- **Camera:** Perspective camera at eye height: dolly in during talk, tilt up at lift-off, whip pan between beats.
- **Transition:** Whip pan, 0.4 s.
- **Sound:** Lo-fi bed at 108 bpm, boings on reactions.

## The look (every scene, not only the first)

- People are drawn on a canvas (thick round-capped limbs, one big head, a face made of 3 to 5 strokes) and placed in a 3D scene as upright billboards, so the camera can move past them.
- The ground is a real plane in perspective with a path; sky, clouds, mountains and hills sit at different depths and shift at different speeds.
- Speech bubbles are hand-drawn ovals with a tail pointing at the speaker, drawn last on top.
- Black ink on a bright, simple world. The characters stay simple; the set carries the detail.

## How it moves

The camera dollies slowly during dialogue and whip-pans on the big beat. People are redrawn with a wobbling ink line at 8 to 12 fps while the camera and the rest of the world run at the full frame rate. Reaction beats are exaggerated: eyes widen, brows jump, mouth opens.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Path leading to the rocket, hills and mountains in four depths, two people at the sides | The left one points and asks to orbit?, the helmet one turns around | Slow dolly toward the rocket |
| tanks | Closer, open rocket on a red circle, people small at its feet | They watch the tanks fill, 90% is written in the sky | Push in from 24 to 16 units |
| liftoff | Back behind the people | gas down! - both throw their arms up, round clouds roll at them, hats shake | Camera recoils, then tilts up |
| turn | Same field, rocket high up | The helmet one points along the sky: sideways! | Pan follows the rocket |
| staging | Space, the rocket is large on a diagonal | A small astronaut waves at the falling tank: bye, tank! | Slow orbit of 10 degrees |
| orbit | Small Earth with both people standing on top | They turn their heads after the capsule that passes over them | Slow pull back |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Side-on flat stickman is the 2D version. If the brief says 2.5D do not flatten the world.
- Keep camera tilt under about 12 degrees or billboards start to look like cardboard.
- Check bubble overlap and the tail draw order in stills before rendering.

## Sources

- directing-stickman-videos (external skill, link only)
- its-applied-ai.com/r/styles #42 "Stickman" (rocket launch)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
