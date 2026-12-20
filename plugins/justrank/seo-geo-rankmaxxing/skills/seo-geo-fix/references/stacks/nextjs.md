# Next.js

Check the router first: `app/` (App Router) or `pages/`. Read the installed version's docs for
anything not listed here.

## App Router

- **Meta**: `export const metadata` or `generateMetadata()` in `layout`/`page`: `title`,
  `description`, `openGraph`, `metadataBase`, `alternates.canonical`, `alternates.languages`
  (hreflang, include `x-default`). Set canonical per page, not once in the root layout, or every
  page points at the home page.
- **Sitemap**: `app/sitemap.ts` returning `MetadataRoute.Sitemap`.
- **robots.txt**: `app/robots.ts` returning `MetadataRoute.Robots` (with a yes).
- **JSON-LD**, in the server component:

```tsx
<script
  type="application/ld+json"
  dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, '\\u003c') }}
/>
```

- **Redirects** (with a yes): `redirects()` in `next.config` with `source`, `destination`,
  `permanent: true`.
- **Headers**: `headers()` in `next.config`. `poweredByHeader: false` removes `X-Powered-By`.
- **llms.txt and Markdown**: a file in `public/`, or a route handler returning
  `text/plain` / `text/markdown`.
- **Server rendering**: content that must be indexed belongs in server components or
  `generateStaticParams` pages, not in a client fetch after load.
- **Images**: `next/image` with `width`/`height` or `fill` plus `sizes`; `priority` on the LCP image.

## Pages Router

`next/head` for meta and JSON-LD, `getStaticProps`/`getServerSideProps` for content,
`pages/sitemap.xml.ts` writing XML to the response, `public/robots.txt`.

Verify with a production build (`build`, then `start`) and `curl`, not the dev server.
