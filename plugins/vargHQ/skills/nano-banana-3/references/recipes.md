# Nano Banana 3 recipes: our images, with prompts and measurements

All made on varg production on 2026-12-10, prompts word for word.

## 1. Change one thing, keep the rest

Start image, then two edits, each made at 2K, $0.07 each: [the room](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_2c8f529235d3.png) →
[yellow sofa](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_5674e953084d.png) →
[a cat on it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_9f961c741d95.png)

```text
Change only the sofa: make it deep banana-yellow velvet. Keep the room, the cushions, the window, the birch trees, the table, the vase, the chair, the rug, the light and the camera exactly the same.
```

```text
Add a ginger cat curled up asleep on the left seat cushion of the sofa. Change nothing else: keep the sofa, the cushions, the room, the window, the trees, the table, the vase, the chair, the rug, the light and the camera exactly the same.
```

We compared the files pixel by pixel in brightness. A pixel counts as changed when it moved by more than 16 levels out of 255:

| Edit | Changed in the whole picture | Where |
|---|---|---|
| Yellow sofa | 1.81% | the sofa area; the wall, window, trees and floor 0.0% |
| Cat | 0.57% | the left half of the sofa; everything else 0.0% |

What makes it work: "change only" first, then a list of what is visible in the picture. Name the things you would notice if they moved.

Check your own edit (both files at the same size):

```bash
ffmpeg -v error -y -i before.png -i after.png -filter_complex "[0]format=gray[a];[1]format=gray[b];[a][b]blend=all_mode=difference,lut=y='if(gt(val,16),255,0)'" -frames:v 1 changed.png
```

White areas in `changed.png` are what moved.

## 2. Words on a real object

2K, $0.07. [See it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_07955414f04d.png)

```text
A kraft-paper coffee bag standing on a wooden cafe counter next to a steaming ceramic cup. The hand-lettered label reads "BANANA BREAD ROAST" with smaller lines "Single origin - Huila, Colombia" and "250 g". Soft window light, shallow depth of field, 50mm photograph.
```

All three lines are spelled as written, the small ones too. Each has its own quotes and a size ("smaller lines").

## 3. A poster in a brand color

2K, $0.07. [See it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_8ccda37d7a81.png)

```text
A Swiss-style typographic poster pasted on a raw concrete wall. Solid #FF5315 orange background. Huge bold black (#070708) grotesque letters reading "PRECISE." across the top, and a small line underneath reading "every color, every letter". Hard afternoon sunlight casts a diagonal shadow across the wall. Photograph, 35mm.
```

Both lines are right. We asked for #FF5315 and measured about #EC531A in the sun and #DD4A17 in the shade of the paper's folds: a HEX value is a hint in a photographed scene. For an exact brand color, ask for flat artwork or correct it in the edit.

### The line nobody asked for

2K, $0.07. [See it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_67fb10d4138b.png)

```text
A glossy fashion magazine lying on a rumpled linen bed in soft morning light, photographed from above at a slight angle. The masthead reads "SLOW MORNINGS" in a tall elegant serif. A cover line reads "The Issue of Rest". The cover photo shows a woman in an oversized cream sweater holding a cup of coffee by a window.
```

Both quoted lines are right. Under them the model added an issue number and a tagline of its own, spelled well enough to miss. End the prompt with "No other text."

## 4. A cutout, and what happens to glass

2K on the Google route, $0.06. [See it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_7e42234169f4.png)

```text
A faceted glass perfume bottle filled with amber liquid and a brushed gold cap, the glass semi-transparent in the alpha channel, isolated, studio product photograph
```

The edge is clean and 73% of the picture is truly empty. But the glass is solid: only 0.2% of the pixels are partly transparent, although the prompt asked for it. On a new background it looks like a
product shot, not like glass you can see through. To put it in a scene, send the cutout as image 1 and let the model relight it.

A color variant from the same file, $0.05: [green](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_c5f7083db5b4.png)

```text
Change only the liquid inside the bottle to a deep emerald green. Keep the bottle, the glass facets, the gold cap and the transparency exactly the same.
```

## 5. 8K

$0.41, 10880×6120, a 40 MB JPEG. [See it](https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/file_04aba8f239fd.jpg)

```text
An aerial photograph of vast terraced rice fields at sunrise, mist pooling in the valleys, golden light on the water of the terraces, a single farmer in a conical straw hat walking along a terrace edge in the lower right, extreme fine detail
```

Worth it for print or for cropping in. For a screen, 2K is six times cheaper.
