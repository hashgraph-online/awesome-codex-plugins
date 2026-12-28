# SvelteKit recipes

## Head and social tags

Fixes `seo.title`, `seo.title-unique`, `seo.description`, `seo.canonical`, `seo.canonical-target`, `social.og`, `social.image`, `social.card`.

```svelte
<!-- src/lib/Seo.svelte -->
<script>
  import { page } from "$app/state";
  import { PUBLIC_SITE_URL } from "$env/static/public";
  let { title, description, image = "/og.png" } = $props();
  const url = $derived(new URL(page.url.pathname, PUBLIC_SITE_URL).href);
</script>

<svelte:head>
  <title>{title}</title>
  <meta name="description" content={description} />
  <link rel="canonical" href={url} />
  <meta property="og:title" content={title} />
  <meta property="og:description" content={description} />
  <meta property="og:url" content={url} />
  <meta property="og:image" content={new URL(image, PUBLIC_SITE_URL).href} />
  <meta name="twitter:card" content="summary_large_image" />
</svelte:head>
```

Use it once per `+page.svelte`. Svelte 4 projects read `$page` from `$app/stores`.

## Rendering, errors, robots and sitemap

Fixes `render.raw-content`, `render.not-found`, `seo.robots-txt`, `seo.sitemap`, `i18n.lang`.

- Export `prerender = true` for static pages. Set `ssr = false` on private app layouts only.
- With `adapter-static`, name the fallback `404.html` when the public site is fully prerendered.
- Throw `error(404)` from `load` when a record is missing.
- Add `src/routes/robots.txt/+server.js` and `src/routes/sitemap.xml/+server.js`, each returning a `Response` with the right content type.
- Set `lang` in `src/app.html`.

## Headers

Fixes `sec.csp`, `sec.nosniff`, `sec.referrer`, `sec.framing`.

Use `kit.csp` for the policy. Set the rest in the `handle` hook with `response.headers.set(...)`. Prerendered files take headers from the host. See [hosting.md](hosting.md).
