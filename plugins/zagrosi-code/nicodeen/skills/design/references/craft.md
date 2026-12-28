# Craft

Read this before building, and again before calling it finished. The numbers were measured in December 2026 on the product pages designers cite and
on this year's start-ups. The [look](looks.md) you chose may overrule any of them; habit may not.

## Type

- **One quiet, exact family.** A modern grotesque or a calm text serif in its regular weight carries almost every page people admire; add a mono for
  times, figures and code. Character comes from the size, the spacing and the picture. Chunky black display faces, novelty faces and faces chosen to be
  different look cheap.
- **Display:** 56 to 84 px on a laptop, 36 to 44 on a phone. Weight 400 to 500. Leading 1.0 to 1.06. Tracking −.03 to −.045 em for a grotesque, −.02
  for a serif.
- **Section headings:** 40 to 60 px, in two sentences of two tones: the claim in ink, its turn in grey.
- **Text:** 17 px, leading 1.5; a lead of 18 to 20. Labels 13.5 to 15. Nothing under 12.
- **One ladder:** 12, 13.5, 15, 17, 20, 25, then the headings. Two sizes a pixel apart are a mistake.
- Lines of 45 to 60 characters. `text-wrap: balance` on headings, `pretty` on paragraphs. No line with one word on it.
- Big letters carry their own margin: pull a headline about .05 em to the left, so that its stem stands exactly over the text below.

## Colour

- **Two grounds from the picture:** its darkest and its palest tone, each with a little of its hue (OKLCH chroma .005 to .02), never plain black and
  rarely plain white. A page that turns from one to the other should have a reason in the story.
- **One accent,** taken from something in the picture, kept for what matters: the live line, the alert, a hover. Buttons are ink on pale and pale on dark.
- **Text in three steps** of the same hue: 100%, about 70% and about 55%, all of them readable.
- Saturated full-page grounds, rainbow gradients, glowing edges and five accents look cheap.

## Space

- 96 to 184 px above and below a section on a laptop, 64 to 96 on a phone. Sides of 20 px on a phone, 48 on a laptop, content up to 1320.
- Twelve columns, few alignments, kept exactly: the headline, the text, the product and the footer share one left edge.
- Air around the big thing, tight groups inside it. If a section feels weak, take something out before adding anything.

## The parts

- **Navigation:** 64 to 72 px high, the name in lowercase or small, three or four links at 15 px, one button. Clear over the picture, frosted once the
  page moves. It changes tone with what lies under it, and leaves when the close brings the button itself.
- **Buttons:** 48 px high in the page, 38 in the bar, 15 px at weight 500, fully round or a radius of 8. One main button a screen; the second is words
  and a small arrow that moves.
- **Proof** under the first screen: real customer logos in one grey, or one sourced figure. Nothing, if there is nothing true to show.
- **Steps:** a heading of one or two words and two lines of text each, in three columns, over one picture.
- **Facts:** a two-column table with hairlines beats a row of giant numbers.
- **Picture cards:** three tall photographs from the shoot, a radius of 20, a name and one line at the foot.
- **Questions:** plain rows, one open. **Close:** the biggest type on the page, one button, the first picture again.
- **Footer:** short and quiet, or the name as wide as the screen doing something the subject does.

## Finish

- Photographs melt into the ground at their edges, or have a crisp radius and `outline: 1px solid rgb(0 0 0 / .08); outline-offset: -1px`.
- Large dark gradients show bands: lay 3% film grain over them. Shadows are two or three faint, wide layers from one light.
- White words on a photograph stand on a gradient from the photograph's own dark tone, so faint that nobody sees it.
- An inner radius is the outer radius minus the padding. A play triangle sits by its weight, not its box.
- `tabular-nums` wherever figures change or line up, curly quotes, real minus signs, a fixed space in “10 km”.
- Ship the font files with the site; linking to a font service is slower and tells it who visits. A face's licence says whether you may.
- Selection, focus ring, favicon, share image, empty and error states and the 404 belong to the design too.
- Name things in the words of the trade, down to the times in the mock-up: 02:24, not 12:00.

## Worn habits

They mark a page as generated, so `design check` names them: a small tracked label or a pill over every heading, one italic or serif word in a headline, letters
filled with a gradient, icons in tinted tiles, cards with one coloured edge, emoji as icons. Their cousins: 01 / 02 / 03, three equal cards, everything
fading up.

## Before you show it

Put your first screen beside three start-up sites you admire, at the same size. If yours is louder, darker for no reason, more crowded or less sure of
itself, fix that first. Then ask of each section: would the page miss it?

```css
:root { --out: cubic-bezier(.22, 1, .36, 1); --gutter: clamp(20px, 3.4vw, 48px); --h1: clamp(38px, 5.3vw, 84px); --h2: clamp(34px, 4vw, 60px) }
h1, h2 { font-weight: 400; letter-spacing: -.045em; margin-left: -.05em; text-wrap: balance } h1 { font: 400 var(--h1)/1.02 var(--sans) }
.wrap { width: min(1320px, 100% - 2 * var(--gutter)); margin-inline: auto }
.night + .sheet { margin-top: -100vh; position: relative; border-radius: 36px 36px 0 0 }  /* slides over a scene drawn with { after: 1 } */
```
