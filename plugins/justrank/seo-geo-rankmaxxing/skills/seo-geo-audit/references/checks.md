# Core checks

Mode specific checks: `ecommerce.md`, `local.md`, `international.md`. Also `ai-crawlers.md`,
`agent-readiness.md`, `images.md`, `content-quality.md`.

## Indexing

- Important pages answer 200. Missing URLs answer 404 or 410, not 200 (soft 404).
- One redirect hop (301 or 308) from http, www and old addresses to the one canonical host.
- `robots.txt` does not block pages or assets that should be found. A 5xx robots.txt blocks everything.
- Sitemap exists, is listed in robots.txt, parses, and holds only 200, indexable, canonical URLs.
  `lastmod` is accurate where present.
- Canonical is present, absolute, self referencing on original pages, and does not point to a
  redirect, a 404 or another language.
- No accidental `noindex` in robots meta, googlebot meta or `X-Robots-Tag`.
- Duplicates: repeated titles, descriptions or bodies across URLs; parameter, trailing slash and
  case variants that answer 200 without a canonical.

## Server rendering

- Main text, headings and links are in the HTML the server sends. Many AI crawlers run no JavaScript.
- `js_only: true`, or `text_len` far below what a browser shows, fails this category.

## Structured data (JSON-LD)

- Every block parses and has no errors from `structured_data.py`.
- Home: `Organization` or `LocalBusiness` with name, url, logo and `sameAs` to real profiles; `WebSite`.
- Inner pages: `BreadcrumbList`. Articles: `Article` or `BlogPosting` with headline, author,
  `datePublished`, `dateModified`, image. Products: `Product` with `Offer`.
- `FAQPage` only for questions and answers visible on the page. Most sites get no rich result for it.
- Markup says nothing the visible page does not say. No invented ratings or reviews.

## On-page

- Unique title per page (about 30-60 characters) and meta description (about 70-160).
  Lengths are guides for truncation, not rules.
- One clear `h1`, heading levels that follow the outline.
- `html lang` matches the content.
- Important pages are linked from the navigation or from related pages. A sitemap URL that no
  audited page links to is an orphan candidate (say that only a sample was crawled).
- Link text says where it goes. Open Graph title, description and image on shareable pages.
- Viewport meta present.

## Performance

Field data at the 75th percentile, mobile first:

| Metric | Good | Poor |
|---|---|---|
| LCP | up to 2500 ms | over 4000 ms |
| INP | up to 200 ms | over 500 ms |
| CLS | up to 0.1 | over 0.25 |

`field_data: false` means a lab run: say so, it has no INP. `field_scope: origin` covers the whole
site, not this page.

## Security

- HTTPS everywhere, valid certificate, http redirects to https.
- No mixed content.
- Headers: `strict-transport-security`, `x-content-type-options: nosniff`, `content-security-policy`,
  `referrer-policy`, framing protection (`frame-ancestors` or `x-frame-options`).
- No version numbers advertised in `server` or `x-powered-by` (minor).

## Entity

- One consistent company name, address and phone across the home page, footer, contact page,
  structured data and public profiles. The brand is written the same way everywhere (no mix of
  "Studio Nova", "Nova Studio" and "studionova").
- The home page has an `Organization` (or `LocalBusiness`) block with `name`, `url` and `logo`
  (an image that loads), and `sameAs` listing the business's own real profiles: LinkedIn,
  YouTube, social accounts, review profiles and directory listings. A missing or empty `sameAs` is
  partial; links to profiles of another business are a fail.
- When other companies share the name (search the name and look at the first results), the block
  has a `disambiguatingDescription`: one sentence on what this business does and where, which a
  namesake could not claim.
- The home page title starts with the brand name, or puts it first after a short main phrase
  ("Studio Nova - barber in Kraków"), not only at the very end of a long title.
- The `description` in the structured data agrees with what the home and about pages say: the same
  offer, place and type of business, no claims the page does not make.
- A contact page with a real way to reach a person; an about page saying who runs the business.
- Articles name an author (a person, or the organisation where that is honest) and, for advice that
  can affect money or health, say why the author can be trusted.
