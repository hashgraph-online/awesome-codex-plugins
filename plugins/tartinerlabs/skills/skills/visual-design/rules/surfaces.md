---
title: Surfaces
impact: MEDIUM
tags: cards, radius, shadow, elevation, blur, components
---

**Rule**: Define one radius scale, one shadow style, and a small set of surface roles. Use a card when content needs its own container, not around everything. Never put a card inside a card.

**Evidence**: Gestalt common region (Palmer 1992) shows that a boundary groups everything inside it. Every extra card adds a boundary and a group, so wrapping everything in cards adds visual noise without adding grouping. Apple's HIG and Material 3 define elevation and shape scales for the same reason.

### When Building

- **A radius scale** of three or four steps (for example 8, 12, 20, plus full pill). Radius is a brand choice, not a function of card size: sharper reads serious, rounder reads friendly.
- **Pick radius and padding together.** Start with padding at least as large as the radius, or content pokes into the corner curve.
- **Nested corners.** When the gap between the outer and inner shape is small, keep them concentric: inner radius = outer radius − gap. Once the gap is larger than the outer radius that formula goes to zero or below and gives square corners; the corners are then too far apart to compare, so use the scale's small step instead. `max(small step, outer − gap)` covers both cases.
- **Elevation follows importance.** Raise what is interactive or selected with a lighter surface step, and push secondary blocks back with a step closer to the canvas. This works in every direction and needs no shadow. Where the lightness step already separates two surfaces, drop the border between them.
- **One shadow style**, soft and low-contrast, in one or two strengths. In dark mode, show elevation with lighter surfaces instead of shadows.
- **Shadow recipes depend on the direction** (`SKILL.md` step 3). Product showcase can build its shadow in two parts, a faint light highlight on the top edge and a soft dark shadow below, as if lit from above, and step up to the stronger shadow on hover. It can also sink a track, well, or input with the reverse: dark inside the top edge, light inside the bottom. Restrained keeps to lightness steps with at most one faint shadow. Character-led and Editorial stay flat.
- **Fix the layout before adding a box.** A box makes anything look grouped, so if a group only holds together because of its border, the hierarchy and spacing inside it are the problem. Fix those first; the card then adds separation instead of hiding a flat list.
- **Cards by role.** A card is for a self-contained object the user can act on (an item, a plan, a tile), one that would still make sense moved to another page. Lists, settings, menus, and plain text sit on the background or in the platform's grouped list.
- **Cards or rows by task.** Use cards when people pick with their eyes: thumbnails, covers, photos. Use rows or a table when they compare numbers or read names: prices, flight times, song titles. One screen can use both for the same items, a grid for browsing and rows for search results.
- **Image-led cards can drop the box.** A photo or thumbnail already has an edge, so the text below it holds together through spacing alone. Removing the container gives the image full width and the text more room. If a box stays, run the image to the card's edge and pad only the text.
- **Make one card the obvious choice when there is one.** On a plan picker, give the recommended card the only filled button, an accent border, and a raised surface, so the decision is half made before anyone reads. In a grid of equal cards with no natural order (articles, features), make one card larger to give the eye a starting point.
- **Line up repeated cards.** When cards sit side by side, their prices, buttons, and feature lists should share rows even when one description runs longer.
- **No card inside a card.** For nested grouping, use spacing, a divider, or a tinted inset area.
- **A small component set**: one card style, one list row, one sheet, one chip. Variants come from content, not from new shapes.
- **Blur or material only over scrolling content**: tab bars, toolbars, and sheets floating above a list. Not on static cards. Keep text over blur legible in both modes.
- **Showcase screens may go bigger**: larger radii, stronger floating shadows, overlapping tiles. Daily screens use the same scale at its smaller end.

### When Auditing

- Every block wrapped in a card with the same radius and shadow
- Cards nested inside cards
- A box around a flat list of same-size labels, used to fake grouping
- Cards for content people compare by number or name, where rows would scan faster
- Prices or buttons that do not line up across side-by-side cards
- Padding smaller than the radius, or inner corners squared off by a negative radius
- More than four radius values, or inner corners larger than outer ones
- Several shadow styles on one screen, or harsh dark shadows
- Raised or shadowed elements that are neither interactive, selected, nor the most important block
- Edge highlights, inset wells, or gradients in a direction that is meant to be flat
- Blur on static elements, or text that becomes unreadable over blur
- Near-identical components that differ by a few points

### Incorrect

```css
.section { border-radius: 16px; box-shadow: 0 4px 12px rgb(0 0 0 / .25); }
.section .item { border-radius: 16px; box-shadow: 0 2px 8px rgb(0 0 0 / .3); }
```

### Correct

```css
.section { border-radius: var(--radius-lg); background: var(--surface-raised); }
.section .item + .item { border-top: 1px solid var(--divider); }
```

### Why This Matters

Boxes everywhere make a screen look like a template, because templates box everything. A few deliberate surfaces with a consistent shape scale look designed, and leave the background room to separate groups with space.

### Alternatives

Card-based products (wallets, boards, galleries) can make cards the main surface, but they still avoid nesting and use one card style. Platform system containers (grouped lists, Material cards) count as the platform's surface system: use them as they are.
