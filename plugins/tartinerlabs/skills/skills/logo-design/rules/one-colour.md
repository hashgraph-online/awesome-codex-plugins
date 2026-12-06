---
title: One Colour
impact: HIGH
tags: monochrome, black-and-white, reversed, colour, gradient, tinted, themed
---

**Rule**: Design the mark in solid black first, and add colour only once the shape works. Every logo needs a version in one flat colour and a version reversed on a dark background.

**Evidence**: Paul Rand ("Logos, Flags, and Escutcheons", AIGA, 1991) requires that a logo reproduce in one colour. David Airey (*Logo Design Love*, and "What makes a good logo?") puts it as black and white first, shape before colour. Platforms now enforce the same thing: tinted and clear app icons on Apple platforms, themed icons on Android, and monochrome manifest icons all discard the artwork's colours and keep only its shape.

### When Building

- **Draw in black on white until the idea is settled.** Colour makes a weak shape look finished and hides the problem until the mark is printed, embossed, or tinted.
- **Check it reversed.** White on black looks heavier than black on white. A reversed version sometimes needs slightly thinner strokes or wider gaps to look the same.
- **Keep the meaning out of the colour.** Two shapes told apart only by hue merge into one in a single colour. Separate them with a gap, an overlap cut away, or an outline.
- **Use colour for one job.** One brand colour plus ink is enough for most marks. Take it from the product's palette when one exists (the `visual-design` skill's accent, when it is installed) rather than choosing a second, unrelated colour.
- **Treat a gradient as a finish, not as structure.** The flat version comes first and must stand alone; the gradient is a variant for surfaces that can show it.
- **Check contrast on the backgrounds it will sit on.** Logos are exempt from text contrast minimums, but a mark nobody can see has still failed. Supply a version for light and for dark backgrounds.
- **Name colours by role in the SVG** where the host can restyle it: `currentColor` for the single-colour version, so it follows the surrounding text colour (`rules/svg-craft.md`).

### When Auditing

- No single-colour version, or one made by converting the colour logo to greyscale
- A mark that loses a shape, or its whole idea, when filled with one colour
- Gradients, shadows, or transparency that the mark needs in order to be read
- A dark logo placed on a dark background, or a light one on a light background, with no reversed variant
- Thin reversed strokes that fill in on dark backgrounds
- Tinted, themed, or monochrome app icons that the system generated because none was supplied, and that are unreadable

### Incorrect

```svg
<!-- Two overlapping circles, told apart only by colour -->
<circle cx="12" cy="16" r="9" fill="#6d5efc"/>
<circle cx="20" cy="16" r="9" fill="#22c1c3"/>
```

### Correct

```svg
<!-- Even-odd fill turns the overlap into a hole, so both circles survive in one colour -->
<path fill="currentColor" fill-rule="evenodd"
      d="M3 16a9 9 0 1 0 18 0a9 9 0 1 0-18 0ZM11 16a9 9 0 1 0 18 0a9 9 0 1 0-18 0Z"/>
```

### Why This Matters

A logo is used in places its designer never sees: a fax header, an engraved award, a tinted home screen, a partner's dark slide. One colour is the lowest common denominator, and a mark that passes it works everywhere else.

### Alternatives

A mascot or illustrative mark may need two or three flat colours to be itself; give it a simplified one-colour version for the surfaces that demand one. A brand whose identity is a multi-colour arrangement keeps it, with the one-colour version as the documented fallback.
