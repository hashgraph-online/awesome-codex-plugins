# Web and SaaS

The web has no system design to fall back on, so the token layer is the design system. Put every colour, font, radius, spacing, and shadow decision in one place, and have components use only those tokens.

## Tokens

- **CSS custom properties** on `:root`, named by role (`--surface`, `--surface-raised`, `--ink`, `--muted`, `--accent`, `--accent-hover`, `--accent-subtle`, `--divider`, `--category-1…n`, `--success`, `--warning`, `--danger`)
- **`oklch()`** for the palette. Equal lightness steps look even, and tinting a neutral is a small chroma value at the accent's hue (`oklch(97% 0.008 <accent hue>)`).
- **`color-mix(in oklch, var(--category-2) 14%, var(--surface))`** for tinted chips and icon tiles, with no extra tokens
- **Tailwind v4**: declare the tokens in `@theme` (`--color-ink`, `--font-display`, `--radius-lg`) so utilities like `bg-ink` and `font-display` come from them. **Tailwind v3**: `theme.extend` in `tailwind.config`.
- **Component libraries** (shadcn/ui, HeroUI, MUI, Chakra): set their theme variables to the tokens instead of overriding components one by one. shadcn/ui reads `--background`, `--foreground`, `--primary`, and the others from CSS.

## Dark Mode

- Redefine the same role tokens under `@media (prefers-color-scheme: dark)`, and under a `[data-theme="dark"]` attribute if the app has a toggle. Components never branch on the theme.
- Build elevation from lightness steps (for example 14% → 18% → 22% oklch lightness), not shadows. Keep the steps about twice the light-mode gap between surfaces.
- Point `--accent` and `--accent-hover` at lighter steps of the accent ramp than in light mode
- Set `color-scheme: light dark` so form controls and scrollbars follow

## Type

- **Self-host fonts or use the framework's loader** (`next/font`, Fontsource). Use `font-display: swap` and preload only the display weight used above the fold.
- **Variable fonts** keep weights and widths in one file. Use `font-variation-settings` or `font-stretch` for width axes.
- **System font stack** (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`) is a valid choice for Restrained products
- `font-variant-numeric: tabular-nums` for prices, tables, and timers
- `text-wrap: balance` on headlines, `text-wrap: pretty` on short paragraphs
- Fluid display sizes with `clamp()`, body in `rem` so browser zoom works
- Body line length `max-width: 65ch` or similar
- Heading level (`h1`–`h6`) follows document structure; size and weight follow visual hierarchy. Style headings with classes or tokens, not by picking a tag for its default size.
- `font: inherit` on `button`, `input`, `select`, and `textarea`, which otherwise keep the browser's own font and size

## Surfaces and Depth

- `backdrop-filter: blur()` only on sticky headers, floating bars, and overlays above scrolling content. Give it a translucent background fallback where it is unsupported.
- One `--shadow` token (two at most), built from low-opacity, tinted shadows rather than `rgb(0 0 0 / .25)`
- Elevation comes from the surface tokens first: `--surface-raised` for interactive and selected elements, a step nearer the canvas for secondary blocks, in every direction
- **Product showcase only**: a two-part `--shadow` (`inset 0 1px 0 oklch(100% 0 0 / .4), 0 2px 6px oklch(20% 0.02 <accent hue> / .12)`), a stronger `--shadow-lg` on hover, and a `--shadow-inset` for sunk tracks and wells (`inset 0 2px 3px oklch(20% 0.02 <accent hue> / .12), inset 0 -1px 0 oklch(100% 0 0 / .5)`). In dark mode keep only a faint top highlight and let the lightness steps carry the rest.
- Radii from `--radius-sm/md/lg/full`. For nested corners, set the inner radius to `max(var(--radius-sm), calc(var(--radius-lg) - var(--pad)))`, so a pad larger than the radius falls back to the small step instead of square corners.
- `corner-shape: squircle` gives smoother, app-icon-style corners where supported; browsers without it keep the plain `border-radius`.
- `text-box: trim-both cap alphabetic` on a card's first and last text trims the line-height space above and below the letters, so equal padding looks equal on all four sides. Unsupported browsers just keep the extra space.

## Layout

- Spacing tokens on a 4px base. Use `gap` on flex and grid containers rather than child margins.
- Content width caps (`max-width`) on marketing pages, with generous section spacing (64–128px on desktop)
- Side-by-side cards whose parts must line up (price, button, features) use `grid-template-rows: subgrid` on each card, spanning the parent grid's rows. `margin-top: auto` on the button only helps when the button is the last item.
- Card grids set `row-gap` larger than `column-gap`, for example `gap: var(--space-8) var(--space-4)`.
- A whole-card link with its own buttons (bookmark, menu): stretch the title link over the card with a `::after` overlay, and position the buttons above it with `position: relative; z-index: 1`. Never put a `<button>` inside an `<a>`.
- `position: sticky` keeps a booking or checkout panel beside long content in view as the page scrolls.
- Check at phone width first: 16px side gutters, no horizontal scroll

## Icons and Imagery

- One icon library (Lucide, Phosphor, Heroicons) at one stroke width
- Product imagery as real rendered components or high-resolution screenshots, with `srcset` or the framework's image component
- Store marketing visuals as the product, not as stock photography

## Marketing Pages

Landing and pricing pages are showcase screens. They use the full direction: oversized headline, the signature visual, and one primary CTA style repeated down the page. The app behind the login uses the same tokens at a lower volume.
