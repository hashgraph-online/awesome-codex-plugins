# Framer

Menu names checked December 2026. Some settings need a paid plan. Every change needs **Publish**.

1. **Site title and description**: Site Settings -> General. Per page: page settings -> SEO. CMS
   pages: build both from collection fields.
2. **Keep a page out** (ask first): page settings -> hide from search engines.
3. **Redirects** (ask first): Site Settings -> Redirects (in some versions under Hosting) -> old
   path, new path. The first match wins, so order matters.
4. **JSON-LD**: Site Settings -> General -> Custom Code -> end of `<head>`; for one page, the page
   settings' custom code.
5. **llms.txt**: Site Settings -> Hosting -> Files -> upload a file named `llms.txt` (plan limits
   apply).
6. **robots.txt and sitemap**: generated automatically; robots.txt cannot be edited directly.
7. **Images**: select the image -> alt text. Formats are handled by the platform.
8. **Headings**: set the text style's tag (one H1 per page, then H2) and the tags of header, nav,
   main and footer frames in the accessibility settings.

Check the published site, not the canvas.
