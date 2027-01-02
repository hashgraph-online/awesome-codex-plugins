---
name: remove-background
description: 'Takes a photo and returns what stands out in it as a PNG with a transparent background, or on white
  or a color you name. Use when: A product, a person or an animal has to stand alone, for a shop listing, an ad,
  a slide or a video. The thing stands among other things, such as a bag beside a vase, and has to stand alone.
  The same photo is needed on white or on a brand color. Asked for as "Cut out this product.", "Recorta este producto.".
  Not for: a new scene behind the subject; a video without its background.'
---

# Remove background

Takes a photo and returns what stands out in it as a PNG with a transparent background, or on white or a color you name.

Not for:
- A new scene behind the subject: use an image editor, because it draws a background and this only takes one away.
- A video without its background: use a video tool, because this takes one still picture.

## Which way
- **A shell:** use the command. It works on this computer, costs nothing, needs no key, no account and no yes, and sends no file away. The first use fetches an open cut-out model and the program that runs it, about 140 MB, once. Tell the person so before the first run, and make the same call again while it answers that it is at work. After that it works without a network.
- **The paid way, `--where service`:** only when the person wants it. The paid way keeps the one thing that you name, also when other things stand beside it. It needs a key in `OPENCLIPS_API_KEY`, shows its price first and waits for a yes.
- **No shell:** there is no hosted call for this tool. Tell the person so, and give them the command to run themselves. The free way runs a model on the person's own computer. The paid way uses two models, and only the command can lay their two pictures over each other and keep the one thing that was named.

**Tell the person this with the file:** Where an opening shows partly the thing itself and partly the room, a strip of the room can stay. Look at each opening when the ground is a color. Clear glass keeps what was seen through it. A part that is hidden behind something else stays missing. When several things of the same kind stand close together, look whether the right one was kept.

## The command
```bash
openclips remove-background --input photo.jpg
```

## The paid way
To make it good:

1. Take the free way first and look at the result. The rest of this list is for the paid way, which needs a name.
2. Open the photo and name what you see, not what the person calls it at home. "The black leather handbag with its handle" works better than "my bag".
3. Name every part that has to stay, such as a lid, a strap, a paper tag or a stand. What is not named can go.
4. For several things that belong together, name them all, such as "the two drinking glasses".
5. Use --shadow none for something that hangs or lies flat, such as a shirt.

```bash
openclips remove-background --input photo.jpg --where service --subject "the black handbag with its handle"
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips remove-background --input photo.jpg --where service --subject "the black handbag with its handle" --approve <estimate> --said "<the person's own words>"
```

One yes covers every step, up to the sum that was shown: the picture that shows which thing is meant, the cut-out.

When this computer cannot run the free way, the first command shows this price by itself and waits. It never pays without a yes. It needs 8 GB of memory, and macOS 14 or newer on Apple silicon, Windows on an x64 processor, or Linux with glibc 2.28 or newer, with Python 3.12 to 3.14.

When `openclips` is not found, or does not know `remove-background` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `jpg`, `png`, `webp`, `heic` (needed) | The photo. What should stay is whole in it. |
| `--subject` | text | The one thing that stays, named as you see it in the photo, with all that belongs to it, such as "the black handbag with its handle". The paid way needs it, and takes everything away that is not named. The free way keeps whatever stands out, and only reminds you of the name. |
| `--where` | `auto`, `computer`, `service` (`auto` when left out) | Where the cut-out is made. Auto makes it on this computer, for nothing. Service is the paid way, which keeps the one thing in `--subject`, shows its price first and waits for a yes. On a computer that cannot make one, auto shows that price and waits. |
| `--ground` | `transparent`, `white`, `RRGGBB` (`transparent` when left out) | What stands behind the subject. A color is six hex digits, such as E9C46A. Another ground costs nothing more. |
| `--shadow` | `soft`, `none` (`soft` when left out) | A soft shadow under the subject, drawn only on white or a color, and only when everything that touches the ground lies on one line. The answer says whether it was drawn. Use none for something that hangs or lies flat. |
| `--output` | a path | Where the file goes. Without it, beside the photo. |

You get: A PNG of what stands out in the photo, or of the one thing that was named on the paid way. It has the photo's own pixel size, and the subject keeps the photo's own pixels. No model draws any of it. It is called photo-no-background.png, photo-on-white.png or photo-on-e9c46a.png, with -no-shadow at the end when that was asked for, unless `--output` names it.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it is still at work, so make the same call again, or it shows the price of the paid way and waits for a yes.

## Look before you hand it over
- Open the finished file on white and on a strong color before you hand it over. Compare it with the photo, first at every place that a warning names.
- Take the free way first, also when the person names the thing. Look at the result. Only when more than that thing is left on it, say so and offer the paid way with its name.
- The free way needs about 4 GB of free memory for a moment, and a photo of 48 megapixels about 5 GB. On a small computer, close other programs or make the photo smaller first.
- Look at the photo before you name the subject for the paid way. Name its color, its material and its parts. "The product" is too little when several things stand in the photo.
- The free way does not know names. It keeps everything that stands out, so a bowl beside the jug stays too. The paid way keeps the one thing that you name.
- On the paid way two models now and then do not agree on what the subject is. Then no finished file is made, you get the plain cut-out with everything that stood out in the photo, and the work is paid for all the same.
- One photo for each run. On the paid way two things that belong together can be named as one, such as "the pair of slippers".
- A thin part in the same tone as the background, such as a wire or a strap, can be lost. On the paid way the answer names the place when a larger part seems to be missing, or was taken away as not named.
- Where a dark thing stands on a dark floor and the photo shows no line between them, the edge there is a guess.
- Fur, wool and hair keep most of their tufts and lose the fine ends, such as whiskers, single hairs, the tuft of an ear and the soft tip of a tail. No warning names these. At web size it looks clean, and in a large print it does not.
- Through the holes of a colander or a basket its own back wall often shows. That wall stays, and a hole with the room behind it is opened. Where both have the same color, as with a white rack before a white wall or a white inside behind green holes, it can go wrong. On the paid way the answer says how many openings to compare.
- The finest gaps, such as those of a mesh, a cane seat or the two blades of a bicycle fork, can keep what was seen through them.
- A thing that lies flat gets a shadow at its lower edge on white or a color, as if it stood there. Ask for it without a shadow.

## When something stops
- **More is left on the free cut-out than the person wants:** Say what is left too, and offer the paid way with the name of the one thing. `also` has the command. It shows a price and waits for a yes.
- **The model could not be fetched:** Connect the computer to the internet once and make the same call again. It goes on where it stopped.
- **The answer shows a price although nobody named `--where`:** This computer cannot run the model, and the answer says why. Nothing was paid. Tell the person, and go on only with their yes to the price.
- **The paid way says that nobody can tell which part is the subject:** Both requests are paid. Open the plain cut-out in `files`. If only the right thing is on it, use it and say that it is the plain one. If not, name the subject in other words, show the new price and wait for a new yes.
- **The paid way finds no key:** Leave `--where service` out, because the free way needs none. Only when the person wants the paid one, ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and let the person decide.
- **The picture is transparent already, or is a video:** Do what `fix` says.
- **The file named in --output is there already:** Name another file. The command never replaces a file that it did not make.
- **The exit code is 3 and the state is running:** The work still runs, on the paid way often for two or three minutes. Make the same call again. Nothing is paid twice.
- **A step of the paid way made no file, such as when the service was busy:** The answer says what was paid. Make the call without its yes to see a price for the rest, and wait for a new yes. What is made is not paid again.
