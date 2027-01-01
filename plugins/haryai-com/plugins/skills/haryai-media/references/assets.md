# Project assets

Images a project ships with: what each needs, which kind of model to use, and how to cut and place it. Read the model list first (`haryai.mjs models --kind image`); the kinds below match "best for", not model names.

## Make one master, cut the rest

Generate one large image per asset and resize it locally into every size the project needs. Never pay to generate each size separately.

Resize with whatever is installed, checking in this order:

- macOS: `sips -z <height> <width> in.png --out out.png` (keeps quality; crop first if the aspect ratio changes: `sips -c <height> <width>`)
- ImageMagick: `magick in.png -resize 512x512^ -gravity center -extent 512x512 out.png`
- ffmpeg: `ffmpeg -i in.png -vf "scale=512:512:force_original_aspect_ratio=increase,crop=512:512" out.png`
- Node project with sharp in its dependencies: a few lines of sharp

If none is available, say so and save the master only.

## The assets

| Asset | Master | Kind of model | Notes |
|---|---|---|---|
| App icon / favicon | 1K, 1:1 | readable text (icons) | A simple mark on a plain background, centred with margin; no words unless the user wants letters in it. Ask for "flat, no shadows, no mockup". |
| Social share card (Open Graph) | 2K, 16:9, cut to 1200×630 | readable text | Put the page's title or headline in the prompt in quotes; keep text in the middle 80% so cropping keeps it. |
| Hero / header image | 2K, the layout's ratio (often 16:9 or 21:9) | photoreal, or readable text if it has words | Leave calm space where the page puts its headline. |
| Product image | 1K or 2K, 1:1 or 4:5 | editing an existing image; with the user's product photo as `--ref` | Follow `product.md`: describe what must not change, and check the result against the photo. |
| Illustration / empty state | 1K, the slot's ratio | readable text if it has words, else the cheapest | Match the site's colours: name them in hex in the prompt. |
| Poster / banner with copy | 2K, its ratio | readable text | Write every word in quotes, exactly as it must appear. |

## Where files go

| Project | Icon and favicon | Share card | Other images |
|---|---|---|---|
| Next.js App Router | `app/icon.png` (512), `app/apple-icon.png` (180), `app/favicon.ico` | `app/opengraph-image.png` (1200×630); `app/twitter-image.png` the same | `public/images/` |
| Next.js Pages Router, Vite, plain HTML | `public/favicon.ico`, `public/icon-192.png`, `public/icon-512.png`, `public/apple-touch-icon.png` (180) | `public/og.png`, then `<meta property="og:image" content="/og.png">` | `public/images/` |
| Astro | `public/favicon.svg` or `.png` | `public/og.png` | `src/assets/` |
| iOS (Xcode) | `Assets.xcassets/AppIcon.appiconset/` 1024×1024, no transparency | — | `Assets.xcassets/` |
| Android | `res/mipmap-*/ic_launcher.png` (48, 72, 96, 144, 192) | — | `res/drawable/` |
| Chrome extension | `icons/16.png`, `48.png`, `128.png`, listed in `manifest.json` | — | — |

Look at the project before placing anything: use the folders and names it already has, and update the HTML, `manifest.json` or metadata that refers to them.

## favicon.ico

Make 16, 32 and 48 px PNGs from the master, then `magick icon-16.png icon-32.png icon-48.png favicon.ico`. Without ImageMagick, a 32 px PNG linked as `<link rel="icon" href="/favicon.png">` works in every current browser.
