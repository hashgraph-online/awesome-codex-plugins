---
title: Logo System
impact: MEDIUM
tags: lockup, variants, clear-space, minimum-size, misuse, usage, files
---

**Rule**: Deliver the logo as a small set of named variants with the rules for using them, not as one file. The set covers every shape and background the brief listed.

**Evidence**: Published brand guidelines converge on the same contents: a primary lockup and its alternates, clear space defined as a proportion of the mark (the height of a letter, or half the logo's height), separate minimum sizes for print and screen, and a short list of misuses. Rand's requirement that a logo be usable everywhere ("Logos, Flags, and Escutcheons", 1991) is what the set is for. The exact variant list is common practice rather than a published standard.

### The Variants

| Variant | Use |
|---|---|
| **Primary lockup** | Symbol and wordmark together, usually side by side. Headers, documents, social images. |
| **Stacked lockup** | Symbol above the wordmark, for narrow or square spaces |
| **Symbol only** | Favicons, app icons, avatars, anywhere the name is already shown nearby |
| **Wordmark only** | Where the symbol would be too small, or already appears |
| **One-colour** | Each of the above in a single flat colour (`rules/one-colour.md`) |
| **Reversed** | Each of the above for dark backgrounds |
| **Small-size symbol** | The simplified mark, when the full one does not read at 16 pixels (`rules/small-sizes.md`) |

### When Building

- **Build only the variants the brief's surfaces need.** A web product needs the primary lockup, the symbol, and their one-colour and reversed forms. Add the rest when a surface calls for it.
- **Fix the lockup's proportions once.** Set the gap between symbol and wordmark and their relative size as multiples of one unit taken from the mark (the wordmark's x-height, or the symbol's stroke width), and reuse it in every lockup.
- **Define clear space with the same unit.** A margin of one unit on all sides, inside which nothing else sits, is the usual minimum. State it in the notes; do not bake it into the symbol's `viewBox`, or the favicon shrinks.
- **Set a minimum size for each variant,** found by rendering it smaller until it stops reading: typically around 16 pixels for a symbol and wider than that for a lockup. Below the minimum, switch to the next simpler variant.
- **Name the files predictably,** matching the project's naming style: `logo.svg`, `logo-stacked.svg`, `logo-mark.svg`, `logo-wordmark.svg`, with `-mono` and `-reversed` suffixes. Put them where the project keeps brand assets, or ask.
- **Record the colours** in the format the project's tokens use, with a hex value alongside. Add print values (CMYK, a spot colour) only when print is in the brief.
- **Write the usage notes next to the files,** in the project's design document when there is one: which variant goes where, the clear space, the minimum sizes, and the colours.
- **Keep the misuse list short and specific to this logo:** do not stretch it, recolour it outside the palette, rotate it, add effects, or place it on a background where it cannot be seen.
- **Export platform assets from the set, never the other way round.** Favicons, app icons, and social images are generated from the symbol and lockup SVGs (the platform guides in `references/`).

### When Auditing

- One logo file used everywhere, cropped or squeezed to fit
- Lockups whose spacing differs from file to file
- No reversed or one-colour variant, so the logo sits in a white box on dark surfaces
- The logo placed tight against text, edges, or other marks
- A lockup used below the size at which its wordmark can be read
- Raster files (PNG, JPEG) as the only source, with no vector original
- Padding baked into the symbol file, making every icon exported from it too small

### Why This Matters

A logo is applied by other people: a colleague building a slide, a partner making a co-branded page. A named set with a few rules lets them choose correctly, and a single file leaves them to improvise.

### Alternatives

A side project or prototype can ship with two files: the symbol and one lockup, each using `currentColor`. A wordmark-only brand has no lockups; its set is the wordmark, a monogram for square surfaces, and their one-colour and reversed forms.
