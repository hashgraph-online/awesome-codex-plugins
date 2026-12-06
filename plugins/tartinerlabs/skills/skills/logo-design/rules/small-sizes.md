---
title: Small Sizes
impact: HIGH
tags: favicon, legibility, simplicity, 16px, pixel-grid, stroke, detail
---

**Rule**: Judge the mark at the smallest size it will be used, which for most products is a 16-pixel favicon. If it does not read there, simplify the mark or draw a dedicated small version.

**Evidence**: Paul Rand ("Logos, Flags, and Escutcheons", AIGA, 1991) requires that a logo survive reduction to very small sizes, and David Airey's *Logo Design Love* lists "think small" among its principles. Henderson and Cote ("Guidelines for Selecting or Modifying Logos", Journal of Marketing, 1998) found the most recognisable logos to be harmonious and only moderately elaborate. Favicon practice (Evil Martians, "How to Favicon") is to downscale and, when the result blurs, draw a simpler small version by hand. The pixel figures below are working guidance, not a published standard.

### When Building

- **Render at 16, 32, and 64 pixels beside the large version** from the first concept on, not at the end. Look at the raster, since an SVG zoomed in a browser hides the problem.
- **Count the parts.** A mark with more than three or four distinct shapes rarely survives 16 pixels. Detail that disappears at small sizes is usually detail the large version does not need either.
- **Keep strokes and gaps large relative to the mark.** On a 16-pixel icon one pixel is a sixteenth of the width, so a stroke or gap thinner than about that blurs or closes. Prefer filled shapes to outlines.
- **Fill the square.** Small marks need all the room they can get; leave clear space to the lockup (`rules/logo-system.md`).
- **Put edges on whole pixels at the target size.** A horizontal or vertical edge that falls between pixels renders as a grey blur. Design the small version on a 16- or 32-unit `viewBox` so coordinates are pixels.
- **Draw a small version when the full mark will not simplify:** drop the inner detail, thicken what remains, and keep the silhouette. It is the same mark with fewer parts, not a second logo.
- **Take one letter, not the word.** A wordmark does not fit a square. Use the symbol, a monogram, or the wordmark's most distinctive letter.
- **Check it where it lives:** in a browser tab on light and dark themes, in a row of other favicons, and on a home screen beside other icons.

### When Auditing

- A favicon that is a shrunken copy of the full lockup or wordmark
- Outlines or gaps that vanish or fill in at 16 and 32 pixels
- Fine inner detail, small text, or a tagline inside the mark at small sizes
- Soft, grey edges where shapes do not align with the pixel grid
- A mark with wide padding inside the icon square, so it renders smaller than its neighbours
- An icon that is invisible on a dark tab bar or a light one

### Why This Matters

The favicon and the app icon are the versions of the logo people see most often, and they are the smallest. A mark designed large and shrunk later is the usual reason a product's tab icon is a blur.

### Alternatives

A logo used only at large sizes (a venue sign, a book cover, a poster) can carry more detail. Record the minimum size it is good for, so nobody shrinks it later.
