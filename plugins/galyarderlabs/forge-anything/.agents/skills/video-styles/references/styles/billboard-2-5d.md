# 2.5D billboards (`billboard-2-5d`)

Family: 3d-and-cinematic · Status: showcase

Flat 2D sprites standing in a real 3D world; the camera moves and layers slide at different speeds.

- **Best for:** Animated 2D characters in a world with depth. Cheap but rich.
- **Avoid:** Camera moves that look behind the sprites.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js or React Three Fiber; HyperFrames

## Concept

A stage set outdoors. Everything is a painted board on a stick, and the sun proves it.

## Palette

| Colour | Use |
|---|---|
| `#8fd3ea` | sky |
| `#f9dcb8` | horizon |
| `#3f9b6b` | pines |
| `#f7b733` | flowers, flame |
| `#f2684a` | rocket and signs |
| `#fbd3a6` | clouds at dusk |
| `#22335e` | night |

- **Type:** Trebuchet MS bold, 52 px. Place names are painted on wooden signs.
- **Light:** Sun behind the boards: long shadows fall toward the viewer on the lawn grid.
- **Material:** Alpha-cut painted planes with a slightly darker edge; lawn with a chalk grid for scale.
- **Camera:** Trucks right by 3 to 6 units per beat, never rotates, so the layers separate.
- **Transition:** Slide, 0.4 s.
- **Sound:** Lo-fi bed at 100 bpm, wooden pops for boards.

## The look (every scene, not only the first)

- Four or more depth layers.
- Sprites use alpha textures.
- A grid or ground plane for scale.

## How it moves

Sprites are planes facing the camera. Slide the camera 3 to 6 units sideways: the near layers move more than the far ones.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | Flowers in front, sign ORBIT?, two spectators, rocket, pines, clouds: six depths | Boards sway a little, a spectator lifts an arm | Truck right 3 units |
| tanks | Closer, the rocket board has a window with two tanks | Levels rise, the sign reads 90% | Truck and push |
| liftoff | Same meadow | Cloud boards pop up on sticks, the sign flips to UP!, the rocket board lifts | Tilts up |
| turn | Sky with balloons, birds and clouds | Round boards mark the path | Truck right 6 units |
| staging | Dusk above the clouds, large moon | Two boards drift apart at different depths | Truck right |
| orbit | Star boards, Earth as a disc with a dotted ring | The rocket passes in front of and behind the disc | Truck right 2 units |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Never rotate the camera more than about 15 degrees or the planes reveal themselves.
- Keep sprite resolution at 2x.

## Sources

- Finn notes W05, 2.5D character clips research

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
