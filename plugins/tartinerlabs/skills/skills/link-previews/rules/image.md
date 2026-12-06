---
title: Image
impact: HIGH
tags: og-image, 1200x630, aspect-ratio, file-size, safe-area, alt-text, crop, thumbnail
---

**Rule**: Use one raster image of 1200×630 pixels, kept small in file size, with its dimensions and alt text declared, and with everything important well inside the edges.

**Evidence**: Meta's sharing documentation recommends at least 1200×630 at close to 1.91:1, allows up to 8 MB, and recommends `og:image:width` and `og:image:height` so the image can be shown on the first share. LinkedIn's help pages ask for at least 1200×627 at 1.91:1 and up to 5 MB, and show images under 401 pixels wide as a thumbnail. X's card documentation (last published copy) asked for 2:1, under 5 MB, in JPG, PNG, WEBP, or GIF, with no SVG. WhatsApp's documentation asks for an image under 600 KB and at least 300 pixels wide; Signal's client rejects images over 1 MB. Apple (TN3156) asks for at least 900 pixels wide and advises against text in images. The Open Graph protocol says a page with `og:image` should set `og:image:alt`.

### When Building

- **1200×630 is the one size that satisfies the documented requirements.** Apps that want 2:1 or a square crop from it, which is what the safe area is for.
- **Keep the subject in the middle.** Leave a margin of about 60 pixels on every side, and assume the left and right edges may be cropped when an app shows a square.
- **Aim for under 600 KB,** the strictest documented limit. JPEG suits photographs; PNG suits flat colour and text.
- **PNG or JPEG.** SVG is not rendered by preview crawlers, and newer formats are not accepted everywhere.
- **Declare `og:image:width`, `og:image:height`, and `og:image:type`** so an app can lay the card out before it has the file.
- **Write `og:image:alt`** describing what the image shows, not repeating the title.
- **Design for a thumbnail.** The card is often shown at a few hundred pixels wide: few words, large type, strong contrast. If the image repeats the title, keep it to the title.
- **Do not rely on text in the image for meaning.** It is not read by screen readers or translated, and some apps show the image very small. The title and description tags carry the words.
- **Check it on light and dark backgrounds,** since apps place the card on both.
- **Generate per-page images from one template** when there are many pages, so they stay consistent and never go stale.
- **Change the file name or add a version parameter when the image changes.** Apps cache images by URL.

### When Auditing

- An image smaller than 1200×630, or far from 1.91:1
- A file over 600 KB, and especially over 1 MB
- A logo or text touching the edges, or cut off in a square crop
- Small or low-contrast text that is unreadable at thumbnail size
- An SVG, or a format the main apps do not accept
- Missing width, height, or alt text
- A favicon or a tiny logo used as the preview image, shown as a small thumbnail
- The same generic image on pages that have something specific to show

### Why This Matters

The image takes up most of the card and is what makes a link look trustworthy and worth opening. It is also where previews most often fail quietly: too heavy for one app, cropped badly by another.

### Alternatives

A site with strong photography can use a photograph with no text at all. A page whose content is itself an image (a product, a chart, an artwork) uses that image, cropped to 1.91:1. When the audience is on one network, follow that network's current documentation over these general figures.
