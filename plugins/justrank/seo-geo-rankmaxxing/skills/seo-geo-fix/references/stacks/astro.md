# Astro

- **`site`** in `astro.config` must be the public URL: canonical and sitemap depend on it.
- **Head**: one layout component takes `title` and `description` as props. Canonical:
  `<link rel="canonical" href={new URL(Astro.url.pathname, Astro.site)} />`.
- **Sitemap**: the `@astrojs/sitemap` integration (ask before adding a dependency).
- **robots.txt**, **llms.txt**: files in `public/`, or endpoints such as `src/pages/llms.txt.ts`.
- **JSON-LD**: `<script type="application/ld+json" set:html={JSON.stringify(data).replace(/</g, '\\u003c')} />`
- **hreflang**: print the tags from the page's language versions in the layout.
- **Redirects** (with a yes): `redirects` in the config. A static build without a server adapter
  writes a meta refresh page with no 301 status: use the host's redirect rules instead.
- **Markdown versions**: an endpoint per collection entry (`src/pages/blog/[slug].md.ts`) returning
  the source body.
- **Client islands**: `client:only` content is invisible without JavaScript; render it on the server.
- **Images**: `astro:assets` `<Image />` gives formats and dimensions.
- **Headers**: host configuration (static) or middleware (server).

Verify with a build and read the HTML in `dist/`.
