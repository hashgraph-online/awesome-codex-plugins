# Voxel game shorts (`game-story-shorts`)

Family: game-and-retro · Status: showcase

Voxel world of cubes with per-block colour noise and chunky outlined HUD text.

- **Best for:** Story shorts set in blocky game worlds.
- **Avoid:** Brand-sensitive content. Do not use real game assets.
- **Stack:** three.js (kit/vendor, through kit/story-3d.js); Canvas 2D for captions and overlays (kit/story-kit.js); FFmpeg
- **Also works with:** Three.js; Blender (cubes, no textures from games)

## Concept

Somebody plays a block game and beats it by reaching orbit. Every lesson is a game mechanic.

## Palette

| Colour | Use |
|---|---|
| `#5f9df0` | sky |
| `#6fb03f` | grass |
| `#8c6239` | earth |
| `#ece9e0` | quartz white |
| `#d13a2f` | red blocks |
| `#3c4048` | dark blocks |
| `#ffe14a` | key words |

- **Type:** Bitmap font with a hard shadow, 4 px pixels. Toasts in a dark box with an icon.
- **Light:** One sun from the upper left, hemisphere fill, darker underside of blocks. No bloom.
- **Material:** 16 x 16 textures with pixel noise and nearest-neighbour sampling, rendered at 360 x 640 and doubled.
- **Camera:** First person at eye height with hand bob, third person for the flight.
- **Transition:** Hard cut, like jumping between two saved clips of a game.
- **Sound:** Chip bed at 118 bpm, block clicks, coin for toasts, hurt sound when hearts drop.

## The look (every scene, not only the first)

- Cubes with ±7% colour noise.
- Hemisphere + one directional light.
- Thick outlined caption.
- Textures are 16 x 16, painted in code with per-pixel noise, drawn nearest-neighbour. Build your own cube mobs and blocks.
- Open in first person (hands, hotbar, hearts) and cut to third person to show the whole scene.
- HUD numbers (counts, hearts) change on the beat of the sound, and a doubling count (1, 2, 4, 8, ...) is an easy, readable gag.

## How it moves

Camera orbits slowly; blocks build or break in waves. Captions are big and outlined.

## Example storyboard (method, not subject)

| Beat | Shot | Action | Camera |
|---|---|---|---|
| pad | First person: meadow, red tower, nearly finished rocket | The hand places the last white blocks, crosshair follows | Hand bob, small turn |
| tanks | The player steps close, the front wall breaks block by block | Water-blue and lava-orange fill the shafts, the XP number runs to 90 | Step forward |
| liftoff | Further back | White particle blocks burst, three hearts are lost, the rocket leaves | Looks up, shake |
| turn | Third person in the air, landscape far below | A chain of white blocks marks the path, SIDEWAYS | Flies alongside |
| staging | Night | The empty stage shatters into small cubes, toast STAGE DROPPED / SPEED + | Locked |
| orbit | Block Earth | The capsule circles, toast GOAL REACHED! / ORBIT, speed at the left | Locked |

Take the method, not the subject: one idea per scene, one thing
that changes on screen while the line is read.

## Pitfalls

- Never use assets or skins from a commercial game.
- Keep poly count low.
- The reference repo (claude-shorts-skills) is a look reference only. No game textures, skins or code are copied here.

## Sources

- Finn Blender workflows W04, W06 to W08 (concepts only)

---

Adapted from satyaxbt/reel-skills (MIT License, https://github.com/satyaxbt/reel-skills).
See `../../LICENSE-reel-skills`.
