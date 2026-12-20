# Roblox-style 3D (`roblox-blocky`)

Family: game-and-retro · Status: showcase

Soft rounded blocky avatars with dot faces on smooth plastic parts, neon trim, one strong light and bloom.

- **Best for:** Story shorts and "this happened in game" skits told with captions.
- **Avoid:** Realistic subjects, long dialogue.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js (rounded boxes); canvas bloom pass; HyperFrames for word captions

## Concept

Two block friends launch a rocket and end up riding it. Comedy first, physics in the props.

## Palette

| Colour | Use |
|---|---|
| `#5d6bff` | sky and buildings |
| `#ff6fb0` | neon pink |
| `#27d8ff` | neon cyan |
| `#ff3347` | rocket red |
| `#ff9a1f` | orange shirt and fuel |
| `#f3f4f8` | plastic |
| `#ffd21f` | captions |

- **Type:** One word at a time, Arial Black 92 px in yellow or white with a thick black outline.
- **Light:** Strong warm key, blue-violet fill, neon strips as rim lights. Bright areas bloom with a screen blend at about 45%.
- **Material:** Smooth plastic with rounded edges and a soft highlight. Faces are stickers: two dots and one mouth shape.
- **Camera:** One fixed angle per beat with a 1 unit push, 38 degree lens at avatar height.
- **Transition:** Cut on the beat.
- **Sound:** Pulse bed at 126 bpm, boings, pops, one boom.

## The look (every scene, not only the first)

- Torso, head, arms and legs are rounded boxes with a small bevel. Faces are two dots and a line or a shock mouth, drawn on the head.
- Plastic is smooth and slightly shiny. One warm key light, cool fill, and neon strips (red, cyan, magenta) for accents.
- Fake bloom: a blurred, brightened copy of the frame composited with screen blend at 40 to 55%.
- Captions are big, yellow, outlined in black, one word at a time.
- Build your own avatars and set. Do not use Roblox logos, avatars or assets.

## How it moves

Hard cuts between 3 to 5 fixed shots, each with a slow push or a drift. Avatars move in stiff, readable poses: a knock is three beats, a shock is brows up and arms out. Captions appear word by word.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Both avatars from behind at the pad, tower left, pink and blue blocks behind | They look up, one scratches its head: ORBIT? | Slow push |
| tanks | The orange one leans on the open rocket | It cheers as the tanks fill, neon sign 90% | Push toward the tanks |
| liftoff | Wide low angle | Smoke knocks one over, the other stares into the lens with huge eyes | Shake, then tilt up |
| turn | Both sit on the flying rocket | Arms up, hair flattened, sign SIDEWAYS | Camera flies alongside |
| staging | Space | The purple one is still on the dropped stage and waves: BYE! | Slow pull back |
| orbit | Glossy Earth, cyan ring | The orange one sits on the upper stage and looks down, speed sign above | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Bloom and exposure blow out fast. Lower the exposure before you raise the bloom.
- Nothing may hide the thing the story is about (a door behind a hill, a screen behind a frame). Check each shot in a still.
- There is no voice here; timing the captions to a fixed script is what keeps it readable.

## Sources

- A Roblox story reel supplied by the author (look reference only, not included here)
- laSenu/roblox-in-this-town (link only: it drives Roblox Studio, which this style does not need)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
