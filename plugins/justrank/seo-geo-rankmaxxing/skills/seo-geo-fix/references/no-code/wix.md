# Wix

Menu names checked December 2026. Custom code needs a published site with its own domain, and may
need a paid plan.

1. **Home and page SEO**: editor -> Pages -> the page's ... -> SEO basics: title, description,
   whether it shows in search (noindex: ask first).
2. **Patterns and structured data per page type**: dashboard -> SEO & GEO (under Settings or
   marketing) -> SEO Settings -> choose the page type -> structured data -> add custom markup and
   paste the JSON only, without the script tag.
3. **One-off head code**: dashboard -> Settings -> Custom Code -> + Add Custom Code -> paste -> choose
   pages -> Place Code in: Head -> Apply.
4. **robots.txt** (ask first): SEO & GEO -> Tools and settings -> robots.txt editor.
5. **Redirects** (ask first): SEO & GEO -> URL Redirect Manager -> old path, new page.
6. **llms.txt**: search the dashboard for "llms.txt". If there is no such setting, skip it (P3).
7. **Alt text**: select the image -> settings -> alt text.
8. **Sitemap**: automatic at `/sitemap.xml`; submit it in the search engines' webmaster tools.

Publish, then check the page source, `/robots.txt` and `/sitemap.xml`.
