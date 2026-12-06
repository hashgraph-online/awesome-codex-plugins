# Next.js: Link Previews in the App Router

Next.js writes the preview tags from the Metadata API and from image files placed in route folders. Use those, and do not add raw `<meta>` tags beside them. Read the version of the documentation that ships with the project (`node_modules/next/dist/docs/`, when present) before writing: these conventions change between major versions.

## The Base URL

Set `metadataBase` in the root layout. Relative image paths are resolved against it; without it, preview images fall back to a guessed origin and the build warns.

```tsx
// app/layout.tsx
import type { Metadata } from "next";

export const metadata: Metadata = {
  metadataBase: new URL("https://example.com"),
  title: { default: "Example", template: "%s | Example" },
  description: "One or two sentences about the site.",
  openGraph: {
    siteName: "Example",
    type: "website",
    url: "/",
  },
  twitter: { card: "summary_large_image" },
};
```

- **`openGraph` is replaced, not merged,** when a page sets its own. A page that sets `openGraph.title` must repeat the fields it still wants, or share them through a common object.
- **The `title.template` applies to the document title.** Set `openGraph.title` separately when the preview title should not carry the site name (`rules/title-description.md`).
- **Use `generateMetadata`** for pages whose title, description, or image come from data.

## The Image

A file named `opengraph-image` in a route folder becomes that route's `og:image`, with the type, width, and height tags generated.

| File | Use |
|---|---|
| `opengraph-image.png`, `.jpg`, `.jpeg`, `.gif` | A fixed image for the segment and the routes below it |
| `opengraph-image.alt.txt` | Its alt text |
| `opengraph-image.tsx`, `.ts`, `.js` | An image generated in code |
| `twitter-image.*` | The same, for `twitter:image`, only when X needs a different image |

- **The build fails** when an `opengraph-image` file is over 8 MB or a `twitter-image` file is over 5 MB. Stay far below that (`rules/image.md`).
- **A generated image** default-exports a function returning an `ImageResponse` from `next/og`, and exports `alt`, `size`, and `contentType`. It supports a subset of CSS, mostly flexbox, and produces a still image only.
- **Generated images are static by default,** built once and cached, unless they read request-time data.
- **An explicit `openGraph.images` on a page overrides** the image file in the same or a parent segment.
- **`.gif` is accepted as a file type,** but an animated GIF is the wrong tool for a moving preview (`rules/video.md`).

## The Video

Add the video through `openGraph.videos`, with an absolute URL. `metadataBase` is not a substitute here: the documentation asks for absolute URLs for audio and video.

```tsx
export const metadata: Metadata = {
  openGraph: {
    videos: [
      {
        url: "https://example.com/og.mp4",
        secureUrl: "https://example.com/og.mp4",
        type: "video/mp4",
        width: 1200,
        height: 630,
      },
    ],
  },
};
```

Put the MP4 in `public/` so it is served as a plain file. The `opengraph-image` file stays in place as the static image and poster.

## Checking

- **View the page source** of a production build, or fetch the page without scripts, and read the generated tags. Do not trust the development overlay alone.
- **Preview deployments behind protection** cannot be crawled. Test on a public deployment (`rules/checking.md`).
