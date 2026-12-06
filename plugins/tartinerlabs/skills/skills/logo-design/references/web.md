# Web: Favicons, Install Icons, and Social Images

A website needs the logo in a handful of small files. Export them from the symbol-only variant (`rules/logo-system.md`), not from the full lockup: a wordmark is unreadable in a browser tab.

## The File Set

| File | Size | What uses it |
|---|---|---|
| `favicon.ico` | 32×32 | Older browsers, and anything that requests `/favicon.ico` directly (feed readers, crawlers) |
| `icon.svg` | vector, square `viewBox` | Current browsers; scales to every tab and bookmark size |
| `apple-touch-icon.png` | 180×180 | iOS and iPadOS home screen |
| `icon-192.png` | 192×192 | Android home screen, from the manifest |
| `icon-512.png` | 512×512 | Install prompts and splash screens, from the manifest |
| `icon-mask.png` | 512×512 | Android adaptive shapes, from the manifest |

```html
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
```

```json
{
  "icons": [
    { "src": "/icon-192.png", "type": "image/png", "sizes": "192x192" },
    { "src": "/icon-512.png", "type": "image/png", "sizes": "512x512" },
    { "src": "/icon-mask.png", "type": "image/png", "sizes": "512x512", "purpose": "maskable" }
  ]
}
```

- **`sizes="32x32"` on the ICO link** stops Chromium from choosing the ICO over the SVG. Some frameworks still emit `sizes="any"`; keep what the framework generates unless the wrong icon shows.
- **Keep `favicon.ico` at the site root** even with the link tags in place, because some clients never read the HTML.
- **A site that cannot be installed** (no manifest) needs only the first three files.
- **Chromium requires both the 192 and the 512** before it offers to install a web app.

## The SVG Icon

- **Self-contained.** An SVG used as an image cannot run scripts or load external files, so fonts, images, and stylesheets must be inline. Convert any lettering to paths (`rules/svg-craft.md`).
- **Square `viewBox`,** with the mark filling most of it. A favicon has no clear space to protect: at 16 pixels, padding only makes the mark smaller.
- **Dark tabs.** A `<style>` block with `@media (prefers-color-scheme: dark)` inside the SVG swaps the colours in Chromium and Firefox. Safari supports SVG favicons from version 26 but ignores that media query, so the default colours must read on both a light and a dark tab bar. A mark on its own filled tile (a rounded square in the brand colour) passes everywhere without the media query.
- **Older Safari** (before 26) falls back to the ICO. `mask-icon` for pinned tabs is obsolete; leave it out.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
  <style>
    path { fill: #1a1a1a; }
    @media (prefers-color-scheme: dark) { path { fill: #f5f5f5; } }
  </style>
  <path d="…"/>
</svg>
```

## Small Sizes

- **Look at the icon at 16×16 and 32×32** before calling it done (`rules/small-sizes.md`). Export the 32, scale it to 16, and compare with the tabs around it.
- **Draw a simpler version when the downscale blurs:** fewer shapes, thicker strokes, edges on whole pixels of the 16 or 32 grid. Put it in the ICO, or use it as the SVG icon when the full mark never reads small.
- **Add a 16×16 layer to the ICO** only when that hand-tuned version exists.

## Touch and Install Icons

- **`apple-touch-icon.png`:** opaque, 180×180, with the mark at about 140×140 (20 pixels of padding) on a background colour. iOS rounds the corners itself, and a transparent icon gets a background the brand did not choose.
- **`icon-192.png` and `icon-512.png`** may be transparent and fill the canvas.
- **`icon-mask.png`:** the background fills the whole square, and the mark stays inside a centred circle whose radius is 40% of the width (about 409 pixels across on a 512 canvas). Launchers crop everything outside that circle into their own shape.
- **Separate files for separate purposes.** One image marked `"purpose": "any maskable"` is either cropped too tightly as a mask or padded too much as a plain icon.
- **`"purpose": "monochrome"`** is in the manifest specification but support varies; add it only when a target platform uses it.

## Social Images

- **Open Graph:** 1200×630 (1.91:1), PNG or JPEG, under 8 MB. Link previews crop differently per app, so keep the logo and any text well inside the edges.
- **Use the lockup, not the favicon.** A link preview is the one small web surface with room for the wordmark.
- **Raster only.** Most crawlers do not render SVG for previews.
- Other networks' card sizes change often; check the network's current documentation rather than assuming a number.

## Where the Files Go

Detect the framework and follow its convention instead of hand-writing tags it already generates.

- **Next.js App Router:** `app/favicon.ico`, `app/icon.svg` (or `.png`), `app/apple-icon.png`, `app/opengraph-image.png` with `opengraph-image.alt.txt`, and `app/manifest.ts` or `manifest.webmanifest`. The link tags are generated.
- **Other frameworks and plain HTML:** the files go in the public or static root, with the tags above in the document head or the framework's head API.
- **Read the framework's own documentation** for the current file names before writing them; these conventions change between major versions.
