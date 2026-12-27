---
name: stack
description: Homie's own published packages — the twenty-five `@homie-rocks/*` libraries that already do the geometry, scenery, movement, camera, physics, navigation, input, frame loop, particles, rendering, placement, screen UI, world-to-screen maths, sound, film, leaderboards and controller work a studio's game or app needs — what each one does, when to reach for it instead of writing your own, and how to read its real API before you use it. Use when starting or changing a game or app, when about to write movement, a stride, a camera, a frame loop, particles, terrain, scatter, a HUD, a nameplate, a leaderboard, touch controls or a controller page, or when a plan needs a piece Homie probably already ships.
compatibility: Any studio. The packages install from npm; the versions below are the ones published today.
---

# Use Homie's own packages

**The rule.** Homie's toolkit is open source and published to npm as `@homie-rocks/*`. If a package already
does the job, use the package — do not write a private copy in the studio. A private copy is what goes stale,
what makes two studios' work diverge, and what a later change to the engine cannot reach.

**The test, before you write a line of new machinery:** is this geometry, movement, a camera, a loop, input,
particles, a sky, placement, a plate, a HUD, a leaderboard, sound, or netplay? Then one of these already does
it, or does the hard part of it. Read that package first.

## Movement, space and the world

| package | version | what it is | reach for it when |
| --- | --- | --- | --- |
| `@homie-rocks/walk` | 0.1.2 | A walker with ground-contact hysteresis, coyote time, step height, footplant on contacts | Anything on foot. Never hand-roll a stride, a bob or a foot plant |
| `@homie-rocks/physics` | 0.1.3 | Deterministic 3D rigid bodies, character movement, complete snapshots | Things collide, stack, topple, or a replay must match |
| `@homie-rocks/nav` | 0.1.2 | Portable tiled navmeshes, seeded queries, fixed-step crowds, grid paths | Bots or crowds that path; anything that must not walk through walls |
| `@homie-rocks/heightfield` | 0.2.0 | A regular grid of heights: bilinear fetch, normals, slope, raycast | Terrain, ramps, a surface height under a body |
| `@homie-rocks/brush` | 0.1.0 | A box-and-ramp world with interiors and a sweep broadphase | Levels built from boxes and ramps that need real collision |
| `@homie-rocks/camera` | 0.2.1 | Closed-form springs, lens and field-of-view fitting, chase rigs, cinematics, shake, follow | Any camera that follows, springs, shakes or frames a cast |
| `@homie-rocks/input` | 0.1.0 | Gamepad, keyboard, touch sticks and pads, rebinding, combos | Every control scheme. Do not write your own dead zones |
| `@homie-rocks/loop` | 0.1.0 | A frame loop: clamped timestep, adaptive resolution ladder, fixed steps | Any render loop that needs a stable timestep |
| `@homie-rocks/device` | 0.1.0 | Device classification that survives iPadOS desktop mode, crash-proof field validation | Deciding phone / tablet / desktop, or whether touch is real |

## Geometry, scenery and light

| package | version | what it is | reach for it when |
| --- | --- | --- | --- |
| `@homie-rocks/geom` | 0.1.1 | Chamfered and beveled primitives, walls with cut openings, lofts, revolve, merge | Building or merging geometry by hand. `plainBox`/`mergeGeos` replace raw `BoxGeometry` + `mergeGeometries` |
| `@homie-rocks/props` | 0.1.1 | Procedural scenery: houses, boats, trackside furniture, landforms, rock, vegetation, truss, harbour | Scenery. It has no office furniture — check the export list before assuming |
| `@homie-rocks/scatter` | 0.1.0 | Placement policy: keep-out registers, polyline corridors, footprint tests | Placing many things without overlaps or on a path |
| `@homie-rocks/noise` | 0.1.0 | Seeded simplex, value and gradient noise, scalar fields | Any random-but-reproducible field or texture |
| `@homie-rocks/fx` | 0.2.0 | Pooled particles and shaders, trails, ribbons | Sparks, dust, smoke, trails — pooled, not one mesh per particle |
| `@homie-rocks/postfx` | 0.2.0 | A chain with grade, bloom, depth of field, temporal effects | Look passes over the whole frame |
| `@homie-rocks/render` | 0.2.0 | GPU capability probing, quality tiers, textures | Choosing quality, or knowing what the device can draw |
| `@homie-rocks/diagnostics` | 0.1.0 | Blank / flat / tear tests for a WebGL frame | Proving a frame actually has a picture in it |

## Screen and interface

| package | version | what it is | reach for it when |
| --- | --- | --- | --- |
| `@homie-rocks/ui` | 0.1.0 | Screen-space DOM primitives: cached writes, readable contrast, layout helpers | HUD, panels, buttons — before hand-writing DOM diffing |
| `@homie-rocks/ui-world` | 0.1.0 | The arithmetic between a 3D world and a 2D panel: principal-axis fit, oblique ribbon projection, screen projection, marker relaxation, paint order | Nameplates, labels over things, ribbons, markers, deciding which label is on top |
| `@homie-rocks/arcade` | 0.1.0 | Seats and phone controllers for games on a shared screen | A big screen with phones as controllers |
| `@homie-rocks/scores` | 0.1.0 | Leaderboards for a room: score direction and encoding, shared tables | A high-score table people in one room share |

## Sound and film

| package | version | what it is | reach for it when |
| --- | --- | --- | --- |
| `@homie-rocks/audio` | 0.2.0 | An output chain that cannot clip, seeded noise, synthesis | Any sound that plays in a game |
| `@homie-rocks/film` | 0.1.2 | Film production as data: a declarative shot timeline, seek and resume | Cutscenes, trailers, scripted camera shots |

## Plumbing

| package | version | what it is | reach for it when |
| --- | --- | --- | --- |
| `@homie-rocks/bus` | 0.1.0 | A small synchronous event bus | Wiring parts together without a private emitter |
| `@homie-rocks/studio` | 0.58.32 | The toolkit itself: the site, public rooms, parts, deploy, the netplay and animate entries | Anything the studio runs on |

## Before you use one

1. Read its `README.md` and its `.d.ts` in `node_modules/@homie-rocks/<name>/`. **The export list there is
   the truth** — not a memory of an older version, and not this page's one-line summary.
2. Confirm the version you have: `npm view @homie-rocks/<name> version`, and compare with the studio's pin.
3. Import from the package's own entry point, and keep one copy of it in the tree (a second copy under a
   workspace's own `node_modules` is a bug you will debug for an hour).

## When the package is close but not exact

Say so plainly, with the export list in hand, and keep the studio's own code small and named after what it
adds. Do not fork the package into the studio, and do not describe a look change as a de-duplication — those
are different decisions and the owner decides the look.
