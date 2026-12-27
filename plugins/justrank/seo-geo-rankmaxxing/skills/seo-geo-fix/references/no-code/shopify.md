# Shopify, admin only

Menu names checked December 2026.

1. **Home title and description**: Online Store -> Preferences.
2. **Products, collections, pages, posts**: open the item -> "Search engine listing" -> Edit -> page
   title, description, URL handle. A changed handle changes the URL: keep the offered redirect on.
3. **Redirects** (ask first): Content -> Menus -> View URL redirects -> Create URL redirect.
4. **JSON-LD** and other head code: Online Store -> Themes -> on a duplicate of the theme ... ->
   Edit code -> `layout/theme.liquid` -> paste before `</head>` -> Save -> preview -> publish.
   A home-only block goes inside `{% if request.page_type == 'index' %}`.
5. **robots.txt** (ask first): Edit code -> Templates -> new `robots.txt.liquid`. Deleting it brings
   the default back.
6. **llms.txt**: served by default. Change it only through the `agents.md.liquid` template.
7. **Alt text**: open the product -> click the image -> Add alt text.
8. **Sitemap**: `/sitemap.xml` is automatic; submit it in the search engines' webmaster tools.

Check: view source on the live page, `/robots.txt`, `/llms.txt`.
