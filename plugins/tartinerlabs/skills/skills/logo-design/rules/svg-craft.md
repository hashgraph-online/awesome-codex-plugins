---
title: SVG Craft
impact: MEDIUM
tags: svg, viewbox, paths, currentcolor, optical, accessibility, optimisation
---

**Rule**: Write the logo as a small, self-contained SVG: a tight `viewBox`, a few filled paths, lettering converted to outlines, and colours that the host can restyle. The file should be readable by a person.

**Evidence**: An SVG used as an image cannot run scripts or load external fonts, images, or stylesheets (MDN, "SVG as an image"), so a logo that depends on an installed font renders in a fallback face. Apple's icon guidance asks for vector artwork with text outlined. The WAI-ARIA `img` role with an accessible name is how assistive technology treats an inline SVG as one image (MDN, "ARIA: img role"). SVGO 4 keeps `viewBox` and `<title>` by default because removing them broke scaling and accessibility.

### When Building

- **Set a `viewBox` and leave `width` and `height` to the host.** Use round numbers on a simple grid (24, 32, 64, or 100 units) so coordinates stay readable.
- **Fit the `viewBox` to the artwork.** No built-in padding; clear space is applied where the logo is placed (`rules/logo-system.md`). Icon symbols use a square `viewBox`.
- **Prefer a few filled paths to strokes.** Strokes scale unpredictably, and some tools ignore `stroke-linejoin` and `vector-effect`. Convert a stroked design to outlines once it is settled.
- **Use basic shapes while exploring** (`<rect>`, `<circle>`, simple `<path>` arcs), since they are easy to adjust by hand. Round coordinates to one or two decimals.
- **Convert lettering to paths for delivery.** A `<text>` element needs the font on the viewer's machine. Keep a note of the typeface and weight, and check its licence allows use in a logo.
- **When the typeface cannot be outlined in this environment** (no font file, no tool to convert it), say so. Deliver the wordmark as `<text>` clearly marked as a draft, name the font, and leave outlining as a remaining step. Do not hand-draw letters as paths and call it the typeface.
- **Use `currentColor` for the one-colour variant,** so the logo follows the surrounding text colour in light and dark themes. Fixed brand colours go in the colour variant as plain `fill` values.
- **Correct by eye after constructing by numbers:**
  - **Overshoot:** round and pointed shapes extend slightly past flat ones (around 1–3% of the height) to look the same size
  - **Optical centre:** shapes that are heavier on one side, such as a triangle or a play symbol, sit off the mathematical centre to look centred
  - **Even gaps:** space letters and parts by the area between them, not by equal distances
- **Use a construction grid when it helps keep proportions consistent.** It is a drawing aid, not proof of quality, and there is no need to add one afterwards for show.
- **Make the inline logo accessible:** `role="img"` with an `aria-label` of the brand name (or `aria-labelledby` pointing at a `<title>`). A logo next to the visible name is decorative there; hide it with `aria-hidden="true"`.
- **Leave out what an image context cannot use:** scripts, external references, embedded raster images, and editor metadata. Avoid filters and masks where a plain path does the job; simpler files render the same everywhere.
- **Optimise last, and keep the essentials.** An optimiser such as SVGO is fine on the delivered files. Keep the `viewBox`, the `<title>`, and any `id` that an `aria-labelledby`, `<use>`, or style rule refers to.

### When Auditing

- No `viewBox`, or fixed pixel `width` and `height` that stop the logo scaling
- Live `<text>` in a delivered logo, or a reference to an external font or image
- A base64 raster image wrapped in an SVG
- Hundreds of path points, editor namespaces, or hidden layers from an export or an automatic trace
- Hard-coded black fills in a logo that must also appear on dark backgrounds
- Empty space built into the `viewBox`
- An inline logo with no accessible name, or a decorative one announced twice beside the visible name
- Round shapes that look smaller than the square ones beside them, or a symbol that looks off-centre in its tile

### Incorrect

```svg
<svg width="200" height="60" xmlns="http://www.w3.org/2000/svg">
  <text x="0" y="40" font-family="Brand Sans" font-size="36" fill="#000">Acme</text>
</svg>
```

### Correct

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 28" role="img" aria-label="Acme">
  <path fill="currentColor" d="…"/>
</svg>
```

### Why This Matters

The SVG is the master that every other asset is exported from. A clean one scales, themes, and converts to icon layers without rework; a messy one passes its faults to every favicon and app icon made from it.

### Alternatives

Illustrative and mascot marks legitimately need more paths and several fills; keep them organised in named groups. A logo already delivered by a designer as a clean vector file is used as supplied, without redrawing.
