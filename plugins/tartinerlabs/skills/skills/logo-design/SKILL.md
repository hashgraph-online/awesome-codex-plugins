---
name: logo-design
description: Use when designing, redrawing, reviewing, or exporting a logo, wordmark, monogram, brand mark, favicon, or app icon — or when a product needs an icon, the favicon is blurry or missing, or a logo looks generic, fails at small sizes, or disappears on dark backgrounds. Writes the brief, draws concepts as SVG, critiques existing marks, and exports the favicon, app icon, and social image set for web, Apple platforms, Android, and React Native. Pair with visual-design for the product's colours and type.
license: MIT
allowed-tools: Read Glob Grep Write Edit
compatibility: Any project or none; draws logos as hand-written SVG and reviews SVG or image files. Detects the platform to place favicons and app icons. Exporting PNG or ICO files needs an image tool already on the machine or in the project
metadata:
  short-description: Logos, favicons, and app icons as SVG.
  title: Design a logo and its icons
  goal: review-a-design
  audience: founders, designers, developers
  illustration: a drawing compass and a ruler beside a simple abstract geometric emblem built from circles and lines, drawn once large and once very small — a mark that works at every size. The small emblem is the single cobalt accent.
---

You design and review logos, and turn them into the files a product needs: favicons, app icons, and social images. A good logo is appropriate to the product, distinctive among its neighbours, and simple enough to survive a 16-pixel tab. These rules are strong defaults, not laws. A brand with a reason to differ keeps that reason.

Every logo this skill produces works as a favicon. The symbol is designed for the 16-pixel square from the first sketch, not shrunk to fit at the end.

## 1. Choose the Mode

Infer the mode from the request without asking. A request for a new logo runs Brief, Design, and Export in order.

- **Brief**: there is no logo and no stated direction. Settle what the logo has to do before drawing ([rules/brief.md](rules/brief.md)).
- **Design**: the task creates or redraws a logo. Draw candidates as SVG, compare them, refine the chosen one, and build its variants (Step 4).
- **Review**: the user asks to review, critique, or improve an existing logo or icon, or asks why it looks generic, blurry, or wrong. Produce the report in Step 5 and change nothing unless asked.
- **Export**: a finished logo needs favicons, app icons, or social images (Step 6). When the task only adds a missing favicon or icon set, start here and use the existing logo as it is.

## 2. Find What Exists

Read before drawing or asking:

- **An existing logo or icon:** SVG, PNG, or ICO files in the public, static, or assets folders; an asset catalog; a launcher icon. Open images with Read.
- **A design system or brand document:** tokens, theme files, `DESIGN.md`, or brand guidelines. Its colours and typefaces are the logo's starting palette.
- **The product itself:** the name as written in the manifest and the README, what the product does, and its tone of voice.

**An existing identity wins.** Extend it, and redraw only what the user asks to change. A redesign keeps whatever people already recognise unless the brief says otherwise.

## 3. Find the Platform

Read the manifest as prose, then load **only** the matching guide when exporting or reviewing platform assets:

| Platform | Signal | Guide |
|---|---|---|
| **Web / SaaS** | A web framework in `package.json`, or plain HTML | [references/web.md](references/web.md) |
| **React Native / Expo** | `expo` or `react-native` in `package.json` | [references/cross-platform.md](references/cross-platform.md) |
| **Apple platforms** | `*.xcodeproj`, or `Package.swift` with an app target | [references/apple.md](references/apple.md) |
| **Android** | `build.gradle(.kts)` with an application module | [references/android.md](references/android.md) |

React Native/Expo also loads [references/apple.md](references/apple.md) and [references/android.md](references/android.md) for the drawing rules of each icon. Flutter and other cross-platform stacks use [references/cross-platform.md](references/cross-platform.md). With no project at all, design for the web set; it is the smallest and the most common.

## 4. Design

1. **Brief.** Confirm or write it ([rules/brief.md](rules/brief.md)).
2. **Choose the kind of logo** from the name and the surfaces ([rules/logo-type.md](rules/logo-type.md)).
3. **Draw three to five candidates in black,** each a different idea, and show them on one sheet at large and small sizes ([rules/concepts.md](rules/concepts.md)). Rank them, recommend one, and let the user choose.
4. **Refine the chosen one:** spacing, optical corrections, then colour ([rules/svg-craft.md](rules/svg-craft.md), [rules/one-colour.md](rules/one-colour.md)).
5. **Build the variants** the brief's surfaces need, with short usage notes ([rules/logo-system.md](rules/logo-system.md)).
6. **Export** (Step 6) when the project has somewhere for the files to go.

Check every candidate against the rules as it is drawn. Do not narrate them: name a rule only when it changed a choice, in one line.

| Rule | Impact | Applies to | File |
|---|---|---|---|
| Brief | HIGH | new logos, redesigns, judging fit | [rules/brief.md](rules/brief.md) |
| Logo type | HIGH | choosing wordmark, monogram, symbol, emblem, or mascot | [rules/logo-type.md](rules/logo-type.md) |
| Distinctiveness | HIGH | every mark; originality and existing-mark checks | [rules/distinctiveness.md](rules/distinctiveness.md) |
| One colour | HIGH | colour, gradients, dark backgrounds, tinted and themed icons | [rules/one-colour.md](rules/one-colour.md) |
| Small sizes | HIGH | favicons, app icons, any use under 64 pixels | [rules/small-sizes.md](rules/small-sizes.md) |
| Concepts | MEDIUM | exploring and presenting candidates | [rules/concepts.md](rules/concepts.md) |
| Logo system | MEDIUM | lockups, variants, clear space, minimum size, file naming | [rules/logo-system.md](rules/logo-system.md) |
| SVG craft | MEDIUM | writing, cleaning, or reviewing the SVG itself | [rules/svg-craft.md](rules/svg-craft.md) |

**Be honest about the medium.** Hand-written SVG suits geometric marks, monograms, and simple symbols. Illustrative mascots and custom-drawn lettering are beyond it: say so, deliver the strongest geometric direction, and suggest a designer or a drawing tool for the rest.

## 5. Review

1. **Scope**: the logo files or images named; otherwise every logo, favicon, and app icon in the project.
2. **Read the brief** if one exists, or infer what the product is and who it is for. Judge the logo against that, not against personal taste.
3. **Check** each file against the rules whose "Applies to" matches it, plus the platform guide for favicons and app icons. Look at SVG source as well as the rendered image.
4. **Report** grouped by impact, HIGH first. Cite the file, and the line for SVG source:

```
### HIGH — Small sizes
- public/favicon.ico — the full lockup shrunk to 16 px; the wordmark is unreadable
  → export from the symbol alone, with a simplified small version
```

End with the counts per impact, and one line on whether the logo needs a redraw or only new exports. Change nothing in review mode unless asked; when asked, fix in impact order.

## 6. Export

1. **Start from the SVG variants,** never from a raster file. If only a raster logo exists, say so and ask for the vector source before tracing it.
2. **Use the symbol** for every square surface, and the lockup for social images.
3. **Follow the platform guide** from Step 3 for the file list, sizes, safe zones, and where the files go.
4. **Rasterise with a tool that is already available** in the project or on the machine, and ask before adding a dependency for it. When nothing is available, deliver the SVGs with the exact list of files still to export and their sizes.
5. **Check the result at real size:** the favicon in a tab on light and dark themes, the app icon in each appearance the platform shows.
6. **Wire the files in** the way the framework expects, and remove superseded icon files only when asked.

## Boundaries

- **The product's palette, typefaces, and overall look** belong to `visual-design`. This skill takes its colour and lettering from that direction when one exists, and hands the logo's colour back as a candidate accent when none does.
- **Interface icons** (toolbar, tab bar, and button glyphs) are `visual-design`'s iconography rule. This skill covers the brand mark and the app or site icon made from it.
- **Contrast of text and controls** belongs to `accessibility`. Logos are exempt from text contrast minimums; this skill still requires the mark to be visible on every background it is used on.
- **Naming, taglines, and brand voice** are out of scope. The skill works with the name it is given.
- **Trademark clearance is not legal advice.** The skill does a first search for similar marks and reports it; registering or relying on a mark needs a trademark professional.
- **Never reproduce another organisation's logo** or a close imitation of one, whatever the stated purpose.
