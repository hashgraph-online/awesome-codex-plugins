# Reading architectural plans

Read the whole set before writing code. Write the numbers down in your reply or in `result`, then build from them.

## The sheets

| Sheet | What it gives | Hebrew title |
|---|---|---|
| Floor plan, one per floor | Walls, openings, rooms, stair, dimensions | תוכנית / קומת קרקע (ground), קומה ראשונה (first), קומת גגות (roof) |
| Roof plan | Ridge line, pitch, overhangs, skylights | תוכנית גג |
| Sections | Floor levels, ceiling heights, slab thickness, roof profile, voids | חתך א-א, חתך ב-ב |
| Elevations | Window and door heights, sills, balcony rails, roof eaves and ridge | חזית צפונית / דרומית / מזרחית / מערבית |
| Renders | Materials and colours only | הדמיות |
| Schedules | Window and door sizes by tag | רשימת אלומיניום ודלתות |

Sheet numbers on Israeli sets: A1, A2… plans and sections, B… renders and details, C… schedules. The cover lists them (רשימת גליונות).

## Scale and units

- The scale is in the title block (מפלס / קנ"מ: 1:50, 1:100). Dimensions on plans are in **centimetres** in Israel and most of Europe; levels are in **metres** (+2.80, +6.33). Absolute levels above sea level (52.50) appear too: subtract the ground floor's.
- Dimension chains run along the outside of the plan: overall length, then wall-to-wall segments. Add the segments and check they match the overall figure before trusting either.
- Never measure pixels on an image when a printed dimension exists. Use pixels only to place something no dimension gives, scaled from two printed dimensions.

## What the marks mean

- **Wall fill (poché):** dark or hatched = structural (concrete, block); thin outline = partition. Exterior walls are usually 25–30 cm, partitions 10–20 cm.
- **Doors:** a quarter-circle arc is a swinging door; its radius is the door width. Sliding doors are parallel lines in the wall.
- **Windows:** a thin rectangle across the wall, often with a tag. Israeli sets tag aluminium openings "אל" with a number: the number is the schedule line; nearby "u.k.=120" is the sill height in cm (unterkante), "H=105" a rail or opening height.
- **Levels:** a triangle with +0.00, +2.80 on plans and sections. The first floor's level minus the ground floor's is floor-to-floor height, not ceiling height (subtract the slab, about 0.25–0.30 m).
- **Section and grid markers:** circles or arrows with letters (א-א, B3) at the plan edges; a section shows the cut along that line.
- **Stairs:** parallel treads with an arrow towards "up" and a riser count; the plan also shows where the stair breaks.
- **Voids (double height):** a hatched or greyed area, or crossed lines, on the upper floor plan where there is no slab; the section confirms it.
- **Site:** "גבול מגרש" is the lot boundary, "קו בניין" the building line, "מצללה" a pergola, "גדר" a fence or wall with its height (H=110).
- Common rooms: סלון living, מטבח kitchen, פינת אוכל dining, חדר שינה bedroom, חדר רחצה / מקלחת bathroom, שירותים WC, ממ"ד safe room (thick concrete walls), כביסה laundry, מרפסת balcony, חניה parking.

## Before building, write down

1. Footprint: overall length and depth, and which way is front (the street, the entrance, the parking).
2. Per floor: each wall as a line with thickness; each opening with its wall, offset, width, sill and head heights; each room's name and size.
3. Levels: ground 0.00, each floor, eaves, ridge; ceiling heights; slab thickness.
4. The stair: position, width, riser count, direction.
5. Voids, balconies, pergolas, site walls.
6. What you could not read, and what you assumed instead.

## Check against the plan

After each floor, render a **plan cut** and compare it with the sheet. A plain top view shows wall tops only, which hides openings and interior partitions.

```python
result = views(["plan"], cut=1.4)   # an upper floor: its level + 1.4
```

Run it with `commit: false`. The reply attaches the image. Everything above the cut is left out, and whatever the cut slices gets a solid face: walls dark, `OPEN_` blue, `FURN_` tan, the rest light grey. `result["bounds"]` gives the model's extent in metres.

1. **Overlay it on the sheet.** The render is 50 px per metre, with the footprint's corner 1 m in from the image's left and bottom edges. If you can run code on your side (an analysis sandbox, a code interpreter, a shell), scale the plan sheet to 50 px/m with the same origin and multiply the two images. Every wall, opening and stair should sit on its drawn line. This is the check that catches most mistakes.
2. **Compare the numbers.** Return each room's bounding box and the footprint in `result`, and check them against the printed dimensions. Anything more than 5 cm off is a mistake to fix now, not later.
