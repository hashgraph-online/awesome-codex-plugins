# Drupal 10 and 11

Menu names checked December 2026. Most items need contributed modules: ask before installing.

1. **Titles, descriptions, canonical, Open Graph, noindex**: module Metatag ->
   Configuration -> Search and metadata -> Metatag: defaults per content type (noindex: ask first).
2. **Structured data**: module Schema.org Metatag, same screen, fill with tokens.
3. **Sitemap**: module Simple XML Sitemap -> Configuration -> Search and metadata -> choose content
   types -> regenerate (runs with cron).
4. **Redirects** (ask first): module Redirect -> Configuration -> Search and metadata -> URL
   redirects -> Add redirect.
5. **Clean aliases**: module Pathauto (ask first: URLs may change).
6. **robots.txt** (ask first): the file in the web root is overwritten by updates; use a RobotsTxt
   module, or [Drupal's Composer scaffold](https://www.drupal.org/docs/develop/using-composer/using-drupals-composer-scaffold).
7. **llms.txt**: file in the web root, or a module if the site uses one.
8. **Images**: Configuration -> Media -> Image styles -> add a "Convert" effect to WebP or AVIF.
9. **Alt text**: keep "Alt field required" on for image fields.

Check the page source after Configuration -> Development -> Performance -> Clear all caches.
