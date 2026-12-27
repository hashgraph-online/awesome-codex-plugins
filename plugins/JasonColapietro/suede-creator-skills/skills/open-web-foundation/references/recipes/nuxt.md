# Nuxt recipes

## Head and social tags

Fixes `seo.title`, `seo.title-unique`, `seo.description`, `seo.canonical`, `seo.canonical-target`, `social.og`, `social.card`, `i18n.lang`.

Set the language in `nuxt.config.ts` with `app: { head: { htmlAttrs: { lang: "en" } } }` and the origin with `runtimeConfig: { public: { siteUrl: "" } }` (filled by `NUXT_PUBLIC_SITE_URL`).

```ts
// composables/usePageMeta.ts
export function usePageMeta(title: string, description: string) {
  const url = new URL(useRoute().path, useRuntimeConfig().public.siteUrl).href;
  const ogImage = new URL("/og.png", url).href;
  useSeoMeta({ title, description, ogTitle: title, ogDescription: description, ogUrl: url, ogImage, twitterCard: "summary_large_image" });
  useHead({ link: [{ rel: "canonical", href: url }] });
}
```

## Rendering and errors

Fixes `render.raw-content`, `render.not-found`.

Keep `ssr: true`. Use `routeRules` to set `ssr: false` on private app routes only. Throw `createError({ statusCode: 404, fatal: true })` when a record is missing so the server sends the status.

## Sitemap, robots and headers

Fixes `seo.sitemap`, `seo.robots-txt`, `sec.nosniff`, `sec.referrer`, `sec.framing`, `sec.csp`.

Add the `@nuxtjs/sitemap` and `@nuxtjs/robots` modules, or serve both from `server/routes/`. Set response headers in `routeRules: { "/**": { headers: { ... } } }` using the values in [hosting.md](hosting.md).

## Images

Fixes `perf.img-dimensions`, `a11y.img-alt`. Use `@nuxt/image` with explicit `width`, `height` and `alt`.
