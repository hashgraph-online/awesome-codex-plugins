# FLUX 3.1 Image: what people made in launch week, and how to make it on varg

Collected on X from the 2026-12-03 launch to 2026-12-06: 85 posts about FLUX 3.1 Image with any
traction, about 420k views and 1.8k bookmarks. Black Forest Labs' own launch post holds 40% of the
views; no creator post passed 7.6k views yet, and only 10 of the 85 posts include a prompt. Each
recipe below links the post that showed the idea, quotes its prompt word for word when the author
posted one, and shows our own FLUX 3.1 run of it on varg (2026-12-06, all images on s3.varg.ai,
made by varg). Prices are what varg charged.

Images: `https://s3.varg.ai/files/194b94d0-58ff-4e8b-91de-4f1959d04013/<file>`.

The same recipes as a public list with images, a JSON file and a website: [vargHQ/awesome-flux-3-1-prompts](https://github.com/vargHQ/awesome-flux-3-1-prompts/blob/main/README.md) ([varghq.github.io/awesome-flux-3-1-prompts](https://varghq.github.io/awesome-flux-3-1-prompts/)).

## 1. Edit one thing, keep every other pixel

BFL's thread showed a street turned to night and a single chair recoloured
([@bfl_ai](https://x.com/bfl_ai/status/2128552192361763083),
[@bfl_ai](https://x.com/bfl_ai/status/2128552185902612500)). DesignArena gave FLUX 3.1 and Nano Banana
2.1 the same five detail edits on one café still life; FLUX kept the shadows and the menu lettering
stable ([@Intelligence_ai](https://x.com/Intelligence_ai/status/2128585372200587501), 4.2k views).

BFL's prompt, verbatim: `Make it night, with the street lamp and the windows lit.`

Our run: a street (`file_798e5e1f1e1e.jpg`) → that prompt → `file_d462796a9175.jpg`, 3 credits. The
lamp and every window lit; the shutters, bicycle and lemon tree stayed where they were.

A local edit leaves the rest of the picture bit for bit: see SKILL.md section 3 for the numbers
(18% of pixels changed against 98-99% on Nano Banana 2.1 and GPT Image 2.6). Our three-step chain
on one room: `file_dcb72680c28f.jpg` → green sofa `file_2bbae6d25407.jpg` → sleeping cat
`file_3e0c8be8c7a4.jpg` → evening `file_8e9d2ba95269.jpg`, 3 credits a step.

Prompt shape that works:

```text
Change only the <object>: <the one change, colours as names + #hex>.
Keep the <everything else, listed>, the light and the camera exactly the same.
```

BFL's blog example for a colour: `Change the color of the building in the background to #0f0787.`
(quoted by [@Viho_Huangg](https://x.com/Viho_Huangg/status/2128734442441388116)). BFL's painted masks
are not on varg; the instruction alone kept the rest in every run we made.

## 2. Same prompt, several models, side by side

The creator format people saved most in launch week: 79 bookmarks over 6 posts, more than any other use case outside BFL's own thread.
[@TomLikesRobots](https://x.com/TomLikesRobots/status/2128902661189558390) (6.4k views, 51
bookmarks) ran about 30 scenes on FLUX 3.1, Midjourney 8.2, Seedream 5.5, Nano Banana 2.1 and GPT
Image 2.6 Sunburst and found FLUX "most similar aesthetically to GPT Image models".
[@ai_artworkgen](https://x.com/ai_artworkgen/status/2129336972258705622) posted a first-roll
prompt-adherence test that FLUX lost to Seedream 5.5 (bench in the wrong place, over-saturated).

On varg one key runs all of them, so the same prompt on three models is three calls. Our runs,
2026-12-06: the poster in SKILL.md section 1 (FLUX 3 credits in 6.8 s, Nano Banana 2.1 5 in 19.3 s,
GPT Image 2.6 6 in 8.6 s, all four spelled right), the sofa edit and a three-reference scene.
Comparison sheets: `file_cdbc7b1dd905.jpg` (poster), `file_202714afeeea.jpg` (edit, with the
changed pixels in orange), `file_81f218b62863.jpg` (references).

## 3. Websites, posters and comic covers with every word right

[@AdamHoltererer](https://x.com/AdamHoltererer/status/2128555369081581573) (2.4k views) got a full
landing page with nav, hero, product cards and prices from one line:

```text
Beautiful website design for a coconut milk company.
```

Our run of the same line (`file_dc35b34d348b.jpg`, 16:9, 3 credits) came back with the same brand
name his did, "KOKO & CO.", clean nav, three product cards with prices. He also found small UI text
"messed up" in the bottom left of another layout
([post](https://x.com/AdamHoltererer/status/2128554940532511065)): zoom in before you ship one.

[@abhinavflac](https://x.com/abhinavflac/status/2128565213578584390) made vintage comic covers with
"every word spelled right". Our version (`file_2445cbc825e2.jpg`, 3:4, 3 credits), no real
publisher marks:

```text
Aged 1950s horror comic book cover, worn paper, halftone print. Masthead at the top: "MIDNIGHT FEATURE". Issue box top left: "No. 13" and "10¢". A lone night-shift projectionist looks up in terror as a shadowy creature crawls out of the cinema screen behind him. Tagline in a yellow banner at the bottom: "THE FILM THAT WATCHED BACK!". Every word spelled exactly as written, no other text.
```

Quote every word you want printed; ask for "no other text". [@prompt48](https://x.com/prompt48/status/2128985937392947455)
found menu text perfect but object counts "a coin flip": say the number and check it.

## 4. Ten pets, one holiday card (and other multi-reference scenes)

[@xeveryframe](https://x.com/xeveryframe/status/2128934783908819189) put ten separate pet photos into
one holiday card (a platform post). BFL's own example restyled an attic bedroom with a second image
as the palette ([@bfl_ai](https://x.com/bfl_ai/status/2128552187861385409)).

Our run with five pets (each a separate photo, 2 credits each in Fast) → one card, 3 credits,
`file_d606b2c17df3.jpg`. Every animal kept its coat and markings and the script line came out right:

```text
A cozy holiday card photo: the ginger cat from image 1, the brindle French bulldog puppy from image 2, the lop-eared rabbit from image 3, the golden retriever from image 4 and the green budgie from image 5 sit together on a rug in front of a decorated Christmas tree and a fireplace, each wearing a tiny red knitted scarf. Keep each animal's face, coat and markings exactly as in its photo. At the top, elegant gold script reads "Happy Holidays from all of us".
```

Palette restyle: the room `file_dcb72680c28f.jpg` + a swatch card `file_5099069e3cba.jpg` →
`file_91a01e53127b.jpg`. The layout, window, trees and furniture shapes stayed:

```text
Restyle the living room in image 1 with the colours and materials of image 2: hot magenta lacquered walls, a cobalt blue velvet sofa, mustard bouclé cushions, a terracotta tile floor and a brushed brass floor lamp. Keep the room's layout, the window and the snowy trees, the furniture shapes and the camera exactly the same.
```

Add someone who missed the photo: [@morphedai](https://x.com/morphedai/status/2129128596019253680)
posted the prompt pattern (their example shows real people, so we ran it on made-up ones). Our run:
a group on a boat `file_581b4aad4799.jpg` + an office selfie `file_9288f9bce282.jpg` →
`file_eb15e32e56ea.jpg`. He sits at the right end with his face, hair and lanyard; the group moved
left a little to make room (24% of the pixels changed):

```text
Add the man from the second image to the right end of the group in the first image, sitting on the boat with his arm around his friend, laughing. Keep his face, ginger hair, freckles, green sweater and the lanyard exactly as in the selfie. Match the sunlight, colour and camera of the first image. Keep the other four people, the boat and the harbour unchanged.
```

Only with people who agreed to it: a real person's face goes into a composite with their consent.

## 5. Turn your own photo into an object

[@thomasthecosmic](https://x.com/thomasthecosmic/status/2128553280339169753) turned 236 minutes of
his own telescope exposure into a knitted blanket ("this image edit was ready in 3s!"), then ran his
camera roll through FLUX ([post](https://x.com/thomasthecosmic/status/2128861653391626636)). Our
run: a nebula `file_92f6a30b50c2.jpg` → `file_ef23e1bd8967.jpg`, 3 credits:

```text
Turn this astrophoto into a chunky hand-knitted wool blanket that carries the same nebula pattern and colours in its stitches, draped over a grey sofa in a cozy living room, soft daylight
```

## 6. Layouts box by box

[@Scenario_gg](https://x.com/Scenario_gg/status/2128900080694395063): "FLUX 3.1 put five objects
into the five boxes we drew." The varg call and our run are in SKILL.md section 5 (BFL's MONOLITH
poster, every element inside its box, `file_7b1d4c27e3a4.jpg`).

## 7. Stress tests: where it still slips

- [@AdamHoltererer](https://x.com/AdamHoltererer/status/2128554360959619172) (7.5k views, the most
  seen creator post): `Two guys playing basketball with a watermelon, while a centaur hard as a
  handstand in the background.` (verbatim; "does a" was meant). His verdict: "the centaur is wrong, and it's weird that there's a
  second watermelon in the hoop, but not a bad model at all". Under 5 s, $0.03.
- [@rapp_dore_](https://x.com/rapp_dore_/status/2128582914040316119), a long charcoal-drawing prompt:
  "over stylizing and good enough prompt following".
- [@studio_yebisu](https://x.com/studio_yebisu/status/2128562827367735420): strong at photoreal,
  weak at anime; "3 seconds is an overstatement".
- Speed in practice: [@DanBochman](https://x.com/DanBochman/status/2128929653230571624) measured a
  median of 9.4 s (Fast) and 8.6 s (Quality) at 1K and about 19-21 s at 2K over 12 requests each;
  [@Frknsrdrgl](https://x.com/Frknsrdrgl/status/2129201471149236293) saw 7-10 s against 25-40 s for
  Nano Banana 2.1. On varg we measured 5.6-7.7 s at 1K, request to library.

## What did not show up yet

No creator outside BFL showed virtual try-on or a product catalog, the two jobs BFL's cost post
names ([@bfl_ai](https://x.com/bfl_ai/status/2128552183369220242)). The top replies to the launch
were about open weights and content limits, not about pictures.
