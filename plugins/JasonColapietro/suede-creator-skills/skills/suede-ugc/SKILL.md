---
name: suede-ugc
description: "Use when asked for \"a guide in the Suede UGC style\", \"turn this into swipe pages\", or a how-to, checklist, explainer or playbook as a set of tall pages people save and send. Writes one idea to a page, builds 1 to 8 pages at 1080 by 1350 from a bundled HTML and CSS template in the user's colors, renders them and looks at every picture. NOT FOR: single graphics, mockups or link previews (use suede-image), choosing the post format (use suede-viral-formats), a posting calendar (use suede-social), website or app screens (use suede-design), paid ad sets (use suede-ad-creative), or filming creator videos (use suede-video)."
metadata:
  display-name: "Suede UGC Skills"
---

# Suede UGC Skills

Guide pages for social feeds: the kind someone saves because they will need them later.
Each page answers one question and can be read on a phone without zooming. The template
carries the look, so the work goes into deciding what each page says.

## Compatibility

Writing the pages needs no tool. Finished pictures need something that can open an HTML
file and take a 1080 by 1350 picture of each page, such as a headless browser. Without
one, hand over the filled HTML and CSS and say that nobody has seen it rendered.

## Files

- [assets/guide.html](assets/guide.html): six page types, filled with a sample topic
- [assets/guide.css](assets/guide.css): colors, type and layout

Copy both into the user's folder and edit the copies.

## Steps

1. **Write the promise.** "After these pages you can ___." If the user gave a topic and
   no promise, choose one and say which. Ask only when there is no topic.
2. **List what the reader has to know,** in the order they need it. Each item is a page.
   Merge until there are eight or fewer. A page with two ideas becomes two, and a page
   that only repeats another goes.
3. **Choose a page type** for each, from the table below.
4. **Write the words** to the limits, in the user's voice, with real facts.
5. **Set the brand.** Name in the bar, set name in the footer and the page title, colors
   and fonts in the tokens. "Suede UGC" is the name of the style. If the user hasn't given
   a brand name, put the topic in the bar and ask.
6. **Render every page.** Open the HTML at a width of 1080, wait for the fonts, and take a
   picture of each `#page-1`, `#page-2` and so on. **Then look at each one** at full size,
   and again at 400 pixels wide, which is about what a phone shows. Fix what fails the
   check and render again.
7. **Hand over** the pictures in order with alternative text for each.

## Page types

| Type | Use it when the page says | Limits |
|---|---|---|
| Cover | What you can do after reading | Title up to 9 words, one line under it |
| Answer | The short answer, or one figure that matters | A figure up to 5 characters or 2 short words, a sentence, a box of up to 30 words |
| Steps | Do this, then this | 4 steps of up to 12 words, or 5 of up to 7, after the step's name |
| Two sides | It depends, and here is on what | 3 to 5 lines a side, up to 6 words each, the same number on both |
| Path | One thing leads to another | 3 to 5 stops, up to 12 words each |
| Ticks | Check these before you go | 4 or 5 ticks of up to 10 words, or 7 of up to 6, then one next step |

Headings on inside pages run up to 7 words.

The cover comes first. Put the answer second when there is one, so a reader who stops
there still got something. Order the rest the way the reader would do the job. Two pages
of the same type in a row are fine when the content asks for it. Leave a type out when
nothing fits it.

If a page runs over, cut words first, then split it. Never shrink the type.

## Look

- **Light or dark.** The default is dark and reads the `:root` block. For a light set, add
  the class `light` to every `.page` and edit the `.light` block instead. Use one for the
  whole guide.
- **Two brand colors are enough.** Background: a very dark or very pale tint of the main
  one. `--panel`: one step lighter than the background. `--accent`: whichever brand color
  reads as text on the background. `--c1` and `--c2`: the two brand colors. Set `--c3` and
  `--c4` to the same two unless you need more.
- **Contrast.** Text needs at least 4.5 to 1. Check `--ink`, `--soft` and `--accent` on
  both `--bg` and `--panel`, `--on-accent` on `--accent`, and each `--on-c` on its color.
  A pale brand color such as mustard fails as text on a light page, so use it for fills
  only, with dark text on top.
- **Color with a meaning.** `--accent` marks the one thing to notice on a page. If a color
  means something, such as orange for trouble, it means that on every page. Number steps
  with the class `plain` when the colors are already taken.
- **Fonts.** Fraunces for headings and Inter for text, or the user's own. Both are free to
  use. Save them as `fonts/Fraunces.woff2` and `fonts/Inter.woff2` beside the CSS, or point
  the two `@font-face` lines at other files. Installed copies work too. The last fallbacks
  are wider and can push text over.
- **Progress.** One dash in the bar for each page, lit up to the current one. On the
  cover, light as many squares as there are pages.
- **Photos.** `<img class="photo" alt="...">` takes the place of a box on any page. Crop it
  to the subject and keep words off it.

Design it for the user. Don't copy the layout, colors or wording of another creator's
pages, even when asked to match them. Ask what they like about those pages, such as
density, big numbers or a grid, and build that into this template.

## Words

- Name the thing the reader can see or do. "Press the tile" is better than "assess the
  condition".
- Each page has to make sense if it is the only one someone is sent.
- A measurement, price, date or study needs a source. Put it in the footer of that page.
  Common trade knowledge needs the user's word instead.
- Until the user confirms a fact, that page's footer says "Draft, to confirm", so a picture
  can't go out with an open question on it.
- A safety line goes in the middle of a page, in a box. Never leave it to the footer.
- Use the brand name exactly as the user writes it.
- No page says "swipe". The dashes in the bar already show there is more.

## Check every picture

- The page is 1080 by 1350, and nothing touches the bar at the top or the line above the
  footer. Extra text runs down into the footer. In a browser, a page is too full when
  `.main` has a `scrollHeight` above its `clientHeight`.
- Headings show in the chosen font, not the fallback.
- At 400 pixels wide, the smallest line in the middle of the page can be read.
- Dashes, page numbers and lit squares match the real number of pages.
- Both sides of a Two sides page have the same number of lines.
- One thing on the page stands out. If everything is colored, take color away.
- No sample words are left from the template, and no footer still says "Draft".

## Worked example

The bundled file is a finished set. The promise was "after these pages you can tell if
your shower needs grout or a repair". Six pages: a cover, the answer in two words, four
checks as steps, the two outcomes side by side, what happens if it is left as a path, and
what to do before calling someone as ticks.

Two choices to notice. Orange only ever means trouble, so the steps use plain numbers. And
the line about having a loose tile looked at sits in a box on the last page, because these
pages can't see the reader's wall.

## What to hand back

1. The pictures, named in order, such as `shower-check-1.png`.
2. `alt-text.txt`, one line for each picture: what the page says, in a sentence or two.
3. The edited HTML and CSS, so that it can be changed later.
4. Any fact or figure the user still has to confirm.

## Boundaries

- Use true facts only. Never make up a figure, quote, customer or result.
- Health, money, law and safety topics say when to see a professional.
- Use photos of people only with their permission, and label people made by AI.
- Use other people's logos and pictures only with the right to use them.
- Making the pages doesn't publish them. Posting needs the user's yes.

## Routing

- One graphic, banner or link preview: `suede-image`.
- Which format suits the idea: `suede-viral-formats`.
- When and where to post the set: `suede-social`.
- A screen in a product or a website: `suede-design`.
