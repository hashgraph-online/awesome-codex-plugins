# Modelling a house from plans

Build coarse to fine and never polish past a failed check: shell, openings, levels and stair, roof, materials, furniture.

## Coordinates

Plan origin at the footprint's bottom-left outer corner, X along the long side, Y into the plan, Z up, metres. Floor `f` sits at its level from the sections. Put each floor's objects in a collection (`GF`, `FF`, `ROOF`, `SITE`): collections reach the viewer as toggles, so the user can lift the roof or hide a floor.

Keep the floor's top surface 5 mm below the walls' bottom (slab top at −0.005 on the ground floor). Coplanar faces flicker in renders, and in a plan cut the floor then hides the interior walls.

## Walls with openings

Build each wall as a box along its line, then cut openings with an exact boolean and apply it. These helpers are preloaded in every operation; call them, never define them again:

| Helper | What it does |
|---|---|
| `material(name, rgb, rough=0.8)` | Gets or makes a material: Principled base colour and roughness, and `diffuse_color`, which Workbench previews show |
| `collection(name)` | Gets or makes a collection (`GF`, `FF`, `ROOF`, `SITE`) linked to the scene |
| `box(name, x0, y0, x1, y1, z0, z1, mat, coll)` | An axis-aligned box between two corners, with the material, in the collection (an object or its name) |
| `cut(wall, x0, y0, x1, y1, z0, z1)` | An opening through `wall`: an exact boolean, applied. A zero x or y span becomes 0.6 m, so a cut along the wall's line goes through it |
| `place(name, eye, look_at, lens=22)` | Adds or moves a camera at `eye`, looking at `look_at` |

```python
plaster = material("plaster", (0.90, 0.88, 0.83), 0.9)
north = box("ENV_wall_north", 0, 9.8, 12, 10, 0, 2.8, plaster, "GF")
cut(north, 2.0, 9.8, 3.2, 10, 0.9, 2.1)   # a 1.2 m window, sill 0.9 m, head 2.1 m
```

Opening heights come from the elevations: a window's sill (u.k.) and head; doors from the floor to about 2.10–2.25 m; sliding doors full height to the head. Add a thin dark frame (`OPEN_`) inside each opening and a glass pane (low roughness, alpha) set back 5 cm.

## Slabs, levels, stair, voids

- A slab per floor, 0.25 m thick, under the floor level, cut where the plan shows a void or the stairwell.
- The stair: risers = level difference / riser height from the plan (usually 16–18 cm); treads as boxes along the run; a stringer and a simple rail (balustrade bars of 2 cm every 12 cm, or a solid glass plane).
- A double-height space: no slab above it on the upper floor, a railing along the gallery edge.

## The roof

- Pitch in % is rise over run: 35% over a 5.2 m half-span rises 1.82 m. Check the ridge level against the sections: eaves level + rise should match the printed ridge.
- A gable roof: two sloped planes (or a mesh from four vertices each) with 0.15–0.25 m thickness (`Solidify`), overhanging the walls by the plan's eave depth (often 0.4–0.6 m), the gable walls closed up to the roof line.
- Roof tiles: a terracotta material is enough for previews; exposed rafter tails as small boxes along the eaves if the renders show them.

## Materials from the renders

Base colour and roughness only, named for reuse:

| Element | Typical value |
|---|---|
| Plaster walls | warm off-white (0.90, 0.88, 0.83), rough 0.9 |
| Terracotta tiles | (0.62, 0.33, 0.22), rough 0.7 |
| Window frames | dark grey (0.12, 0.12, 0.13), rough 0.4 |
| Wooden shutters, pergola | warm brown (0.42, 0.28, 0.17), rough 0.7 |
| Limestone floor | (0.80, 0.76, 0.68), rough 0.6 |
| Natural stone site walls | (0.66, 0.60, 0.50), rough 0.95 |
| Glass | (0.8, 0.9, 1.0), roughness 0.05, alpha 0.2 |

Match the renders' colours by eye from the image; never copy a render into a texture.

## Furniture and site

Simple blocks at true sizes give scale and help video models recognise rooms: sofa 2.2 × 0.9 × 0.8 m, dining table 2.0 × 0.9 × 0.76 m with chairs, bed 1.6 × 2.0 × 0.5 m, kitchen run 0.6 m deep and 0.9 m high, island 1.0 m deep. Site: ground plane, lot walls at their height, a few tree blocks or cones, parking pad.

## Each commit

One floor's shell with its openings, or the roof, per commit, with a one-line `summary`. End the same operation's code with the check: `result = views(["plan", "iso_ne", "<an eye-level camera>"])`, the top-down check from `reading-plans.md` plus one eye-level preview, so the edit and its check are one call.
