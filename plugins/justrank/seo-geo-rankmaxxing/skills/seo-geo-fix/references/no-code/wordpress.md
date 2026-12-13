# WordPress, admin panel only

Menu names checked December 2026. SEO plugin screens differ: ask what the user sees.

1. **Indexing switch**: Settings -> Reading -> "Discourage search engines from indexing this site"
   must be unchecked (ask first).
2. **Which SEO plugin**: Plugins -> Installed Plugins. If there is one, its settings hold titles,
   descriptions, canonical, noindex, sitemap and schema. If there is none, propose installing one and
   let the user choose; most of the list needs it.
3. **Titles and descriptions**: open the page or post -> the SEO plugin's box under the editor ->
   title and meta description -> Update.
4. **noindex** (ask first): the same box, advanced section; for archives, the plugin's settings.
5. **Sitemap**: without a plugin it is `/wp-sitemap.xml`. Submit it in the search engines' webmaster
   tools.
6. **JSON-LD**: plugin settings for organisation or local business. A one-off block: edit the page ->
   add a "Custom HTML" block -> paste the `<script type="application/ld+json">` -> Update. Only
   administrators can save scripts.
7. **robots.txt** (ask first): the plugin's file editor, or a `robots.txt` file uploaded to the web
   root through the hosting file manager.
8. **llms.txt**: upload the file to the web root with the hosting file manager.
9. **Redirects** (ask first): the plugin's redirect screen, or a redirect plugin.
10. **Alt text**: Media -> Library -> click the image -> Alternative Text.

Check: open the page -> View source, and `/robots.txt`, `/llms.txt`. Clear the cache first.
