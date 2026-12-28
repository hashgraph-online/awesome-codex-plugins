# Pictures

One unforgettable picture makes a page remembered. Decide from the [story](story.md) what they must show, then take them as one shoot.

## Where they come from, in this order

1. **The user's own:** product photos, screens, footage, drawings. Ask before making any.
2. **The product itself,** built in HTML and SVG with believable data: for software this is the main picture. [How](product.md#a-product-on-a-page).
3. **Made for this page** with an image tool, as below.
4. **Free collections:** NASA, the Met, Wellcome, Openverse. Note each licence beside the file.
5. **Drawn by code** when the subject is data or line: a chart, a map, a route, a sound. Never fake a photograph, a person or food with code.

Generated pictures show places, things, moods and people from behind. They never show a real person, a real customer, a real event or a result the
product has not had.

## The shoot

One `look` line holds the shoot together. `pictures.json`:

```json
{
  "look": "Stills from one documentary film: full-frame cinema camera, natural light only, overcast North Sea in late autumn, muted slate blue, green-black and bone, soft contrast, fine grain, true textures. No lens flare, no HDR look, no video-game look.",
  "pictures": {
    "hero": {"shows": "Split-level photograph, the lens half under water. The waterline crosses at 60 percent of the height. Above it flat pale fog, empty in the left 60 percent. At the right edge the rusted bow of an anchored bulk carrier, its chain dropping straight into the water at 74 percent of the width."},
    "hero-tall": {"like": "hero", "shape": "tall", "shows": "Fog fills the top 45 percent, the bow at the right edge."},
    "impact": {"shows": "On the seabed, a hand above the sand. In front, sharp, a tarred cable as thick as a wrist. Four metres behind it a ship's anchor ploughs towards it through a cloud of silt. Upper left third dark and empty."},
    "impact-far": {"from": "impact", "shows": "The anchor is thirty metres away, a faint shape in the murk with a smudge of silt."},
    "cutaway": {"shows": "Studio photograph on a seamless pale grey ground, exactly #E9ECEB in every corner. The cable enters from the right, its layers cut back in steps: yarn, steel wire, plastic, copper, six glass fibres, one of them yellow."}
  }
}
```

Shapes are `wide` (1536 × 1024), `tall` and `square`. `from` edits another picture in the same frame, and what an image tool shifts is laid back or named; `like` follows its scene in a new
frame; `clear` makes a cut-out on transparency; `page` is one your own page draws, to be [photographed](drawing.md). Each takes up to a minute. Open `sheet.png`, then take single ones again
with `--only NAME`.

- **Say it like a photographer:** where the camera is, what is sharp, where the light comes from, what things are made of, what is wrong with them.
- **Leave the headline's place empty** and say which part of the frame that is: fog, wall, dark water, sky.
- **Screens are wider than the frame:** keep what matters in the middle 80 percent of its height, or set the picture to one side and let its wall or sky
  run on as the page's ground.
- **Fix positions in percent** when a later picture or a drawn line must meet them.
- **Shoot states, not variations.** The same frame before and after, near and far, whole and open, day and night: the scroll plays them.
- **Cut things loose.** `"from": "held", "clear": true, "shows": "Only the table is left."` gives the table on transparency, exactly in its place. Lay it over a
  frame without it, `"from": "held", "shows": "The table is gone."`, and it can fall, slide, open or be traced.
- **Many small things** go on one sheet: `"clear": true, "shows": "Twelve envelopes, apart, seen from exactly above."` `design prepare --split` cleans them and saves each by itself.
- **Close the circle:** one more state of the first picture for the end; and its portrait twin for phones.
- **Go on.** `around` paints what lies outside a finished picture, `within` takes a part of it again from close up, and `joins` makes two that stand side by side into one.
  Together they are [a world](world.md) to fly through or walk along.
- **Ask for a depth map** of a picture the camera should move through: `"from": "hero", "shows": "Replace the photograph with its depth map: smooth greys, the nearest
  surfaces white, the farthest black, crisp silhouettes, no texture or light."`

Reject what betrays the machine: lettering, melted joints, a sixth finger, wet electronics, plastic skin, teal and orange. The same goes for liquid in perfect little balls: a real drop is
a thin streak, a film or a stain. Never use one trick on two pages.

## Ready for the page

A picture is 1536 px wide, soft across a sharp laptop. Once the one or two that fill the screen are final, `--sharpen` takes each again in four close parts and
joins them to 3072 px as `hero-2x.png`, in four minutes. Then grade and compress:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design pictures pictures.json --sharpen hero --out shots
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design prepare shots/hero.png --tone "brightness(.8) contrast(1.06)" --out site/img
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty design prepare shots/cutaway.png --ground "#E9ECEB" --out site/img
```

`--tone` darkens a sky until white words read on it. `--ground` turns a plain backdrop into exactly the page's colour, so the thing stands on the page
itself. Take the page's colours from the ones it prints, and the one bright detail, a fibre or a buoy, as the accent. Fade a
photograph's edges into those colours with a mask, never into black.

Give each `<img>` its width, height, a description of what it shows and a `background` in its own main tone, so that words on it can be read before it arrives.
Preload the first, [marked](motion.md#a-scene), load the rest lazily, and keep each under 250 KB; `srcset` hands the large one to sharp screens only.
