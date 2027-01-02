# Receiver and blog inside the user's own site

Build this when the site is the user's own code. The wire contract is in
[rest-receiver-v1.md](rest-receiver-v1.md); this file says what to build around it.

Look at the project first: framework and version, database, existing blog, auth middleware,
deploy target. Reuse the existing post model and layout. Add only what is missing.

## What must exist

| Part | Requirement |
|---|---|
| Receiver route | `POST`, signature checked on the raw bytes, `connection.test` handled first, `supports` returned, JSON answers |
| Article list (optional, recommended) | signed `GET`, `articles` + `next_page`, newest first, published posts only |
| Post list | `/blog` with title, excerpt, date, cover, pagination |
| Post page | the URL returned as `url`; one `h1`, sanitized `html`, date, author, category, related posts |
| Categories | `/blog/category/<slug>`, built from `article.categories` |
| Sitemap | every published post with `lastmod`; referenced in `robots.txt` |
| RSS | `/feed.xml`, linked with `<link rel="alternate" type="application/rss+xml">` |
| Article JSON-LD | `headline`, `description`, `image`, `datePublished`, `dateModified`, `author`, `publisher`, `mainEntityOfPage` |
| Head tags | title, meta description (from `excerpt`), canonical, Open Graph (`og:type=article`, title, description, url, image) |

Post pages are rendered on the server (or prerendered): crawlers and AI bots must see the text
without running JavaScript.

## Storage

- Posts in the project's database with a unique `external_id` (`remote_id` or `article.id`). It is
  a text column (string, 64), never a numeric one: `article.id` is a UUID, and a number column turns it into 0.
  Serverless hosts have no lasting disk, so do not store posts or nonces in files there.
- Delivery `id` in a table with a unique key; a repeat returns the stored answer.
- Spent nonces in a shared store (cache or table with expiry), 600 seconds. Process memory is not
  enough with more than one instance.
- The secret in an environment variable (`JUSTRANK_SECRET`), at least 32 random bytes:
  `openssl rand -hex 32`. Never in the repo.

## Delivery logic (same in every stack)

```ts
// store: your database. Returns { status, body } for the route to send as JSON.
export async function handleDelivery(envelope, store) {
  const { event, article } = envelope
  if (event === 'connection.test') {
    return { status: 200, body: { ok: true, supports: ['article.publish', 'article.update', 'article.delete'] } }
  }
  if (event === 'article.delete') {
    const removed = await store.deletePost(String(envelope.remote_id ?? envelope.target.id))
    return removed ? { status: 200, body: { deleted: true } } : { status: 404, body: {} }
  }
  if ((event !== 'article.publish' && event !== 'article.update') || !article) {
    return { status: 422, body: { error: 'unsupported event or missing article' } }
  }
  const earlier = await store.findDelivery(envelope.id)
  if (earlier) return { status: 200, body: earlier }

  const key = String(envelope.remote_id ?? article.id)
  const post = await store.upsertPost(key, article) // sanitize article.html before saving or rendering
  const body = { id: key, url: post.publicUrl }     // final absolute URL of the post page
  await store.saveDelivery(envelope.id, body)
  return { status: 200, body }
}
```

The route around it: read raw bytes, verify with `signatureOk` from the specification, claim the
nonce, parse JSON, call `handleDelivery`. Any failed check: `401` with no explanation.

## Things that break the first test

- A login wall, CSRF check, bot protection or WAF rule in front of the route.
- A trailing slash or `www` redirect: enter the final address in the panel.
- An HTML answer (catch-all route, SPA fallback): the test fails even with status 200.
- Parsing the body and re-encoding it before hashing.
- A secret missing in the production environment (works locally, 401 live).

## Next.js (App Router)

```ts
// app/api/justrank/articles/route.ts
import { revalidatePath } from 'next/cache'

export async function POST(request: Request) {
  const raw = Buffer.from(await request.arrayBuffer()) // before any parsing
  const header = (name: string) => request.headers.get(name)
  const path = new URL(request.url).pathname
  if (!signatureOk(raw, header, 'POST', path, process.env.JUSTRANK_SECRET!)) return new Response(null, { status: 401 })
  if (!(await store.claimNonce(header('x-nonce')!, 600))) return new Response(null, { status: 401 })

  const { status, body } = await handleDelivery(JSON.parse(raw.toString('utf8')), store)
  revalidatePath('/blog', 'layout')
  revalidatePath('/sitemap.xml')
  revalidatePath('/feed.xml')
  return Response.json(body, { status })
}
```

- Article list: `app/api/justrank/posts/route.ts` with `GET`, body `Buffer.alloc(0)` for the check.
- Pages: `app/blog/page.tsx`, `app/blog/[slug]/page.tsx`, `app/blog/category/[category]/page.tsx`.
  In recent versions `params` is a Promise: `const { slug } = await params`.
- Head tags: `generateMetadata` with `title`, `description`, `alternates.canonical`, `openGraph`.
- JSON-LD: a `<script type="application/ld+json">` in the page; escape `<` as `<`.
- Sitemap: `app/sitemap.ts`. RSS: a route handler in `app/feed.xml/route.ts` returning XML.

## Astro

Needs on-demand rendering for the receiver: install the adapter for the host, then:

```ts
// src/pages/api/justrank/articles.ts
import type { APIRoute } from 'astro'
export const prerender = false

export const POST: APIRoute = async ({ request }) => {
  const raw = Buffer.from(await request.arrayBuffer())
  // same verification and handleDelivery as above
  return Response.json(body, { status })
}
```

- Make `src/pages/blog/[slug].astro`, the list and category pages `prerender = false` too, so a
  post is live the moment `url` is returned. On a fully static setup the receiver has to commit the
  post and trigger a rebuild, and the URL is live only after it.
- `@astrojs/sitemap` cannot list dynamic routes rendered on demand: add an endpoint such as
  `src/pages/sitemap-blog.xml.ts` (`prerender = false`) and reference it in `robots.txt`.
- RSS: `@astrojs/rss` in `src/pages/feed.xml.ts`, also on demand.
- Set `site` in `astro.config` so canonical and feed URLs are absolute.

## Laravel

- `php artisan install:api` if there is no `routes/api.php`. Routes there are stateless (no CSRF)
  and get the `/api` prefix, so the address is `https://<domain>/api/justrank/articles`.
- In the controller:

```php
$raw = $request->getContent();                                  // raw bytes
$path = parse_url($request->getRequestUri(), PHP_URL_PATH);     // as signed
abort_unless(signature_ok($raw, $request->server->all(), 'POST', $path, config('services.justrank.secret')), 401);
abort_unless(Cache::add('justrank:'.$request->header('X-Nonce'), true, 600), 401);
```

- Posts: migration with a unique `external_id` (`string`, 64, never an integer column),
  `updateOrCreate` on it; a `deliveries` table.
- Blog pages: `web.php` routes with Blade views. Sitemap and RSS: routes returning an XML view with
  `Content-Type: application/xml`.
- After changing env values on the server, rebuild the config cache.

## Nuxt

Check the Nuxt version; server helpers differ. Nuxt 3 and 4:

```ts
// server/api/justrank/articles.post.ts
export default defineEventHandler(async (event) => {
  const raw = (await readRawBody(event, false)) ?? Buffer.alloc(0)  // false: bytes, not a string
  const header = (name: string) => getRequestHeader(event, name) ?? null
  const path = getRequestURL(event).pathname
  // same verification as above
  const { status, body } = await handleDelivery(JSON.parse(raw.toString()), store)
  setResponseStatus(event, status)
  return body
})
```

With the newer `nuxt/server` imports use `Buffer.from(await event.req.arrayBuffer())`,
`event.req.headers.get(name)` and `event.url.pathname`.

- Pages: `pages/blog/index.vue`, `pages/blog/[slug].vue` (or under `app/` in Nuxt 4), head tags with
  `useSeoMeta`, JSON-LD and canonical with `useHead`. Keep server rendering on.
- Sitemap and RSS: `server/routes/sitemap.xml.ts` and `server/routes/feed.xml.ts` (no `/api` prefix).

## Verify before connecting

1. Run locally, then `scripts/send_test.py --url http://localhost:<port>/api/justrank/articles --secret <secret> --articles-url http://localhost:<port>/api/justrank/posts`.
2. Deploy, then run it again against the public `https` address. It publishes one clearly labelled
   test post and deletes it.
3. Open a published post: status 200, text in the HTML source, canonical equal to `url`, listed in
   the sitemap and feed.
