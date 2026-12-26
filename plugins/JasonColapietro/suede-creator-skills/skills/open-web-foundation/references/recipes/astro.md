# Astro recipes

## Shared head

Fixes `seo.title`, `seo.description`, `seo.canonical`, `seo.canonical-target`, `social.og`, `social.image`, `social.card`, `geo.entity`, `i18n.lang`, `perf.viewport`, `a11y.main`, `a11y.skip-link`.

Set `site` in `astro.config.mjs`. It feeds canonicals, the sitemap and the feed.

```astro
---
// src/layouts/Base.astro
const { title, description, image = "/og.png" } = Astro.props;
const canonical = new URL(Astro.url.pathname, Astro.site).href;
const org = { "@context": "https://schema.org", "@type": "Organization", name: "Site name", url: Astro.site?.href };
---
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{title}</title>
    <meta name="description" content={description} />
    <link rel="canonical" href={canonical} />
    <meta property="og:title" content={title} />
    <meta property="og:description" content={description} />
    <meta property="og:url" content={canonical} />
    <meta property="og:image" content={new URL(image, Astro.site).href} />
    <meta name="twitter:card" content="summary_large_image" />
    <script type="application/ld+json" set:html={JSON.stringify(org).replace(/</g, "\\u003c")} />
  </head>
  <body>
    <a class="skip-link" href="#main">Skip to content</a>
    <slot name="header" />
    <main id="main"><slot /></main>
  </body>
</html>
```

Match `trailingSlash` and `build.format` to the host so canonicals equal the served URL.

## Sitemap, robots and 404

Fixes `seo.sitemap`, `seo.sitemap-urls`, `seo.robots-txt`, `render.not-found`.

Run `npx astro add sitemap`. It writes `/sitemap-index.xml` when `site` is set. Generate robots.txt from the same value:

```ts
// src/pages/robots.txt.ts
import type { APIRoute } from "astro";
export const GET: APIRoute = ({ site }) =>
  new Response(`User-agent: *\nAllow: /\nSitemap: ${new URL("sitemap-index.xml", site).href}\n`);
```

Add `src/pages/404.astro`. Static hosts serve it with a 404 status.

## Feed

Fixes `pub.feed`, `pub.author`, `pub.date`.

Use `@astrojs/rss` in `src/pages/rss.xml.js` with the post collection, and link it from the shared head with `rel="alternate" type="application/rss+xml"`. Keep author and date in the collection schema so a post cannot be published without them.

## Images and headers

Fixes `perf.img-dimensions`, `a11y.img-alt`, `sec.csp`, `sec.nosniff`, `sec.referrer`.

Use `<Image />` from `astro:assets`. It sets dimensions and requires `alt`. Static builds take response headers from the host. See [hosting.md](hosting.md).
