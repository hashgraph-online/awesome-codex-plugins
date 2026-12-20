# Nuxt

- **Meta**: `useSeoMeta({ title, description, ogTitle, ogDescription, ogImage })` in each page.
  Canonical and hreflang with `useHead({ link: [...] })`; absolute URLs from a configured site URL.
- **JSON-LD**:

```ts
useHead({ script: [{ type: 'application/ld+json',
  innerHTML: JSON.stringify(data).replace(/</g, '\\u003c') }] })
```

- **Redirects and headers** (redirects with a yes): `routeRules` in `nuxt.config`, for example
  `'/old': { redirect: { to: '/new', statusCode: 301 } }` or `'/**': { headers: { ... } }`. Check the
  key names against the installed version.
- **Sitemap and robots.txt**: an existing module's settings, or `server/routes/sitemap.xml.ts` and
  `public/robots.txt`.
- **llms.txt and Markdown**: `public/llms.txt` or a server route setting `Content-Type`.
- **Rendering**: `ssr: false` or `<ClientOnly>` around main content hides it from crawlers that do
  not run JavaScript. Fetch data with `useFetch`/`useAsyncData`, which run on the server.

Verify with a production build and `curl`.
