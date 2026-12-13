# PrestaShop 8 and 9

Menu names checked December 2026. Back up before changing URL settings.

1. **Friendly URLs, canonical redirect**: Shop Parameters -> Traffic & SEO -> SEO & URLs ->
   "Set up URLs" (ask first).
2. **Titles and descriptions**: the same screen lists system pages (home, contact...). Products:
   Catalog -> Products -> product -> SEO tab. Categories and CMS pages: their edit form, meta fields.
3. **robots.txt** (ask first): the "Robots file generation" section at the bottom of SEO & URLs.
   Generating replaces the file, so add your own lines after it, by hosting file manager.
4. **Sitemap**: needs a sitemap module (Modules -> Module Manager). Ask before installing; generate,
   then submit it in the search engines' webmaster tools.
5. **Redirects** (ask first): for a removed product, its SEO tab -> redirection when offline; other
   paths in the server configuration.
6. **JSON-LD**: themes often print product markup already; check first. Extra head code needs a
   custom HTML module or a theme change: the standard editor strips scripts.
7. **llms.txt**: upload to the web root by hosting file manager.
8. **Images**: Design -> Image Settings has WebP and AVIF options in recent versions; regenerate
   thumbnails after a change.

Check the page source after clearing Advanced Parameters -> Performance -> cache.
