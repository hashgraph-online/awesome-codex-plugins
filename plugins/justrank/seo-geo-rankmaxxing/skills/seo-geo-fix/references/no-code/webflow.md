# Webflow

Menu names checked December 2026. Every change needs **Publish**; some settings need a paid plan.

1. **Title, description, Open Graph**: Pages panel -> page settings -> SEO settings and Open Graph.
   For collection pages, build them from CMS fields.
2. **Keep a page out**: page settings -> SEO settings -> "Sitemap indexing" off removes it from the
   sitemap only. noindex needs `<meta name="robots" content="noindex">` in the page's head code
   (ask first).
3. **Sitemap**: Site settings -> SEO -> auto-generate the sitemap on; set the global canonical URL.
4. **robots.txt** (ask first): Site settings -> SEO -> Indexing.
5. **Redirects** (ask first): Site settings -> Publishing -> 301 redirects.
6. **llms.txt**: Site settings -> SEO -> LLMs.txt -> upload (UTF-8, under 100 KB). Served on the
   custom domain only.
7. **JSON-LD**: site-wide in Site settings -> Custom code -> Head code; for one page in page settings
   -> Custom code -> "Inside head tag".
8. **Images**: Assets panel -> set alt text; the compress option converts to WebP or AVIF.

Check the published domain, not the preview.
