# Joomla 4 and 5

Menu names checked December 2026.

1. **Site description and robots**: System -> Global Configuration -> Site -> Metadata (ask first
   before touching Robots).
2. **Article meta**: Content -> Articles -> article -> Publishing tab -> Meta Description, Robots.
3. **Page title and description of menu pages**: Menus -> item -> Page Display and Metadata tabs.
4. **Clean URLs**: Global Configuration -> Site -> SEO settings (ask first: URLs may change).
5. **Redirects** (ask first): enable System -> Plugins -> "System - Redirect", then System ->
   Redirects (under Manage) -> new: expired URL, new URL, code 301.
6. **JSON-LD**: Joomla 5 outputs basic schema on articles (Schema tab). Other blocks: a module of type
   Custom with a text filter that allows scripts, or an extension; a template override is safer.
7. **Sitemap**: not built in; a sitemap extension (ask before installing).
8. **robots.txt**, **llms.txt**: files in the web root, by hosting file manager.
9. **Alt text**: the image dialog in the article editor, "Image Description".

Check the page source after System -> Clear Cache.
