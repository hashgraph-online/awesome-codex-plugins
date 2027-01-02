# Next.js recipes (App Router)

Use the file conventions below. Set `NEXT_PUBLIC_SITE_URL` to the production origin. Pages Router projects apply the same values through `next/head`, `pages/_document` and API routes.

## Metadata, canonical and social cards

Fixes `seo.title`, `seo.title-unique`, `seo.description`, `seo.canonical`, `seo.canonical-target`, `social.og`, `social.image`, `social.card`, `i18n.lang`, `perf.viewport`.

```tsx
// app/layout.tsx
import type { Metadata } from "next";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000"),
  title: { default: "Site name", template: "%s | Site name" },
};
```

```ts
// lib/page-metadata.ts
import type { Metadata } from "next";

export function pageMetadata(path: string, title: string, description: string): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { title, description, url: path, images: ["/og.png"] },
    twitter: { card: "summary_large_image" },
  };
}
```

Call `pageMetadata` from each `page.tsx`. Set the canonical in the page. A canonical in the root layout is inherited by every route and points them all at one URL. `openGraph` is replaced as a whole by child routes, so the helper always returns the complete object. Set the page language on `<html lang>` in the layout. Next.js adds the viewport tag itself.

## robots.txt and sitemap

Fixes `seo.robots-txt`, `seo.robots-open`, `seo.sitemap`, `seo.sitemap-urls`, `geo.ai-search-access`.

```ts
// app/robots.ts
import type { MetadataRoute } from "next";
const site = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: "*", allow: "/", disallow: "/api/" }, sitemap: `${site}/sitemap.xml` };
}
```

```ts
// app/sitemap.ts
import type { MetadataRoute } from "next";
const site = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
export default function sitemap(): MetadataRoute.Sitemap {
  return ["/", "/about"].map((path) => ({ url: new URL(path, site).href }));
}
```

Build the list from the same data source as the routes. Add `lastModified` only from a real content date.

## Entity markup

Fixes `geo.entity`, `geo.jsonld-valid`.

```tsx
const org = { "@context": "https://schema.org", "@type": "Organization", name: "Site name", url: "https://example.com/" };
<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(org).replace(/</g, "\\u003c") }} />
```

## Rendering and 404s

Fixes `render.raw-content`, `render.not-found`.

- Keep page content in Server Components. Push `"use client"` down to the interactive leaf.
- A page wrapped in `dynamic(..., { ssr: false })` ships an empty shell. Limit that to browser-only widgets.
- Call `notFound()` before anything streams. Once a `loading.tsx` or Suspense fallback has been sent, the status stays 200.
- Remove catch-all routes that render a page for every path.

## Headers

Fixes `sec.hsts`, `sec.csp`, `sec.framing`, `sec.nosniff`, `sec.referrer`.

```js
// next.config.mjs
const headers = [
  { key: "Strict-Transport-Security", value: "max-age=86400" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "X-Frame-Options", value: "SAMEORIGIN" },
  { key: "Content-Security-Policy-Report-Only", value: "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:" },
];
export default { async headers() { return [{ source: "/:path*", headers }]; } };
```

Merge into the existing config. Check for real embeds before setting the framing rule. Move the CSP to the enforcing header after the reports are clean.

## Images and scripts

Fixes `perf.img-dimensions`, `a11y.img-alt`, `perf.blocking-scripts`, `mkt.duplicate-tags`.

Use `next/image` with `width`, `height` and `alt`. Load third-party tags once with `next/script` in the root layout.
