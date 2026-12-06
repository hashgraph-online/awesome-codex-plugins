---
title: Accent Choice
impact: MEDIUM
tags: accent, palette, comparison, dark-mode, brand, ranking
---

**Rule**: When the accent is undecided or the user wants a different one, show candidates rather than ask about colours. Draw four or five accents from the product's subject, show each doing every job the accent has on both light and dark, add a muted variant of each, and give a ranked recommendation with one reason per candidate.

**Evidence**: People judge colour poorly from names or swatches and well from context (Albers, *Interaction of Color*, 1963). Choosing from a small, ranked set also beats an open question: comparing a handful of visible options is quicker and more confident than generating one (Hick's law; Iyengar and Lepper 2000 on choice overload).

### When Building

- **Find the accent's jobs first.** List every place the design uses the accent, typically a fill with text on it (button, highlight), a large decorative shape, a thin mark (outline, rule, underline), and text or links. A candidate only passes if it does all of them.
- **Draw candidates from the subject, not from a library default.** Look at what the product is about: its name, domain, materials, the parent brand. Offer four or five that each mean something, and include the current accent as a reference when there is one. Add the most generic option (often a standard blue) only if it is genuinely strong, and say why it is generic.
- **Fix the comparison so only the hue changes.** Same layout, same copy, same elements in every row, with light and dark side by side. Put each candidate's text-on-accent colour (white or ink) in the row, chosen per theme.
- **Label every candidate with its values.** Give the accent and its text-on-accent colour for each theme in OKLCH, the format the muted variants and ramp steps are built from, with the nearest sRGB hex alongside for tools that need it. The same values appear in the ranking, so the pick can be applied without asking for them.
- **Add a muted variant of each.** Same hue and lightness with lower chroma. It shows how far the colour can be calmed toward a quieter parent brand before it stops carrying the design.
- **Check collisions before ranking.** Compare each candidate with the status colours (an accent near the error red reads as a warning), with category colours, and with the parent brand. A candidate that needs a second, darker shade to pass in light mode is weaker than one that works as is.
- **Rank, recommend, and keep the choice with the user.** Order the candidates with one line each on what it does well and its catch, mark your pick, and ask which to apply. Apply nothing until they choose.
- **Present the comparison as a page.** An HTML page, artboard, or the host's artifact viewer works before any code exists; on a built product, capture the real screens instead (`rules/real-screenshots.md`). Label a hand-drawn comparison as a sketch.
- **After the choice, record the reasoning,** not just the value: the jobs it does, what it must stay away from (for example, never on error states or the primary button), and both theme values in OKLCH with their hex.

### When Auditing

- An accent chosen from a single swatch, never shown doing its real jobs
- An accent that fails one of its jobs, such as an outline that disappears on the light theme
- An accent close in hue and lightness to the error colour while also used for actions
- A palette where the accent needs a separate darker shade in one theme to stay readable, without that being a deliberate step of its ramp

### Starter Candidates

A tested set to start from or compare against when the product's subject suggests nothing stronger. Each pair keeps the same hue across themes: the dark value is lighter so it does not glow, and the muted row lowers chroma at the same lightness. Text on the accent is white `oklch(0.99 0.005 240)` (#f9fcff) or ink `oklch(0.18 0.012 250)` (#0e1217). Hex is the nearest sRGB match; values marked * sit just outside sRGB.

| Candidate | Light | Dark | Text on it (light / dark) | Strength | Catch |
|---|---|---|---|---|---|
| Apricot | `oklch(0.72 0.17 50)` #f67f2f | `oklch(0.75 0.16 52)` #fb8d41 | ink / ink | Warm against cool neutrals | Too light for outlines and links on light |
| Apricot, muted | `oklch(0.72 0.13 50)` #e58b55 | `oklch(0.75 0.12 52)` #ea9764 | ink / ink | Softer | Same light-theme problem |
| Raspberry | `oklch(0.58 0.2 5)` #d3316a | `oklch(0.68 0.19 5)` #f35a88 | white / ink | Distinctive; does every job in both themes | Near error red: keep it off errors and the primary button |
| Raspberry, muted | `oklch(0.58 0.16 5)` #c4486d | `oklch(0.7 0.14 5)` #e57693 | white / ink | Calmer next to a quiet parent brand | Closer to a dull error red |
| Cobalt | `oklch(0.55 0.2 262)` #2867e4 | `oklch(0.7 0.16 262)` #669bff* | white / ink | Clear in every job; sits well beside cool or slate brands | The most common default, so least distinctive |
| Cobalt, muted | `oklch(0.55 0.15 262)` #3e6dc8 | `oklch(0.7 0.12 262)` #759ee9 | white / ink | Quieter | Drifts toward generic slate |
| Chartreuse | `oklch(0.88 0.2 125)` #baed3f | `oklch(0.88 0.2 125)` #baed3f | ink / ink | Boldest on dark | Outlines and links vanish on light |
| Chartreuse, muted | `oklch(0.88 0.15 125)` #c1e975 | `oklch(0.88 0.15 125)` #c1e975 | ink / ink | Softer | Still vanishes on light; loses its one strength |
| Violet | `oklch(0.56 0.21 295)` #814edf | `oklch(0.7 0.17 295)` #a785fc | white / ink | Creative, suits design audiences | The colour many AI products use |
| Violet, muted | `oklch(0.56 0.16 295)` #7d5cc7 | `oklch(0.7 0.13 295)` #a58de6 | white / ink | Calmer | Closer to a common purple-grey |

### Incorrect

```text
Which accent would you like: orange, blue or pink?
```

### Correct

```text
Comparison page: 5 accents × (fill, large mark, outline, link) × light/dark,
each with a muted variant, current accent as row 1.

1. Raspberry — light oklch(0.58 0.2 5) #d3316a, white text;
   dark oklch(0.68 0.19 5) #f35a88, ink text.
   Ties to the product's name; works for every job in both themes.
   Catch: keep it off error states.
2. Cobalt — light oklch(0.55 0.2 262) #2867e4, white text;
   dark oklch(0.7 0.16 262) #669bff, ink text.
   Closest to the parent brand; the most generic.
3. Apricot (current) — light oklch(0.72 0.17 50) #f67f2f, ink text.
   Too light for outlines on light backgrounds.
...
Which accent should replace the current one?
```

### Why This Matters

The accent is the most visible brand decision and the one most often settled by a vague "make it pop". A ranked, side-by-side comparison turns that into a quick, informed choice, and the failure cases (a disappearing outline, a warning-coloured button) show up before anything is built.

### Alternatives

When the brand already fixes the accent, skip the candidates and only check the jobs and collisions. When the user names a colour, show that colour and one or two neighbours rather than a full set. A product with no single accent, such as a character-led palette of meaningful tints, compares whole palettes instead of single colours.
