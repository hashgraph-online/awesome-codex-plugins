---
title: X Card
impact: MEDIUM
tags: twitter-card, summary-large-image, twitter-image, x, discord, fallback
---

**Rule**: Add `twitter:card` with the value `summary_large_image`, and let the Open Graph tags supply the rest unless X needs something different.

**Evidence**: X's Cards documentation described four card types (`summary`, `summary_large_image`, `app`, `player`) and a fallback from `twitter:title`, `twitter:description`, `twitter:image`, and `twitter:image:alt` to their Open Graph equivalents. It gave no fallback for `twitter:card`: without it, a page with Open Graph tags "may" get a small summary card. Discord's link preview documentation also reads `twitter:card`, using `summary_large_image` to choose its large-image layout.

**Status of the source**: as of December 2026 X no longer publishes its Cards documentation; the pages redirect to the documentation home page. The figures here come from the last published copies (2025 to early 2026). Treat them as last documented, and test on X before relying on them.

```html
<meta name="twitter:card" content="summary_large_image">
```

### When Building

- **Set `twitter:card` on every page,** in the root layout. It is the one tag with no Open Graph fallback.
- **Skip `twitter:title`, `twitter:description`, and `twitter:image`** when they would repeat the Open Graph values. Add them only to show X something different.
- **Use `summary_large_image`** for pages with a 1200×630 image. Use `summary` when the only image is square, such as a logo or a profile picture.
- **Expect a 2:1 crop,** slightly shorter than the Open Graph shape, which the image's safe area already allows for.
- **Add `twitter:site`** with the account's handle when the site has one.
- **Do not expect animation.** X used only the first frame of an animated GIF, and played video only through a `player` card that embeds an HTTPS page, which is a separate, heavier setup.
- **Let the framework write the tag** when it has a field for it, rather than adding a raw meta tag beside it.

### When Auditing

- Open Graph tags present but no `twitter:card`, so the image shows as a small thumbnail
- `twitter:` tags that duplicate the Open Graph values exactly, kept in two places and drifting apart
- A stale `twitter:image` left behind after the Open Graph image changed
- `twitter:card` set to `summary_large_image` with a square or very small image
- `property=` used for `twitter:` tags where the framework lets you choose; X accepted both, but `name=` is the documented form

### Why This Matters

One missing tag is the usual reason a link shows a small square thumbnail instead of a full-width image, on X and on Discord.

### Alternatives

A site with no audience on X can omit the tag, at the cost of Discord's large layout. A site that wants different copy or a different crop on X sets the full `twitter:` set and accepts keeping two sets in step.
