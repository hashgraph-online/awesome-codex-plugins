---
title: Core Tags
impact: HIGH
tags: open-graph, og-title, og-image, og-url, meta, head, server-rendered, absolute-url
---

**Rule**: Every page that can be shared sends the four required Open Graph properties, plus a description and a site name, in the HTML the server returns, with absolute `https` URLs.

**Evidence**: The Open Graph protocol ([ogp.me](https://ogp.me/)) requires `og:title`, `og:type`, `og:image`, and `og:url`. Apple (TN3156, "Create rich previews for Messages") and Discord's link preview documentation state that their crawlers run no JavaScript, and Signal's client parses only the fetched HTML. WhatsApp's link preview documentation requires an absolute `og:image` URL, non-empty `og:title`, `og:description`, and `og:url`, and the `<head>` within the first 300 KB of the HTML. Meta's crawler documentation requires the tags within the first 1 MB.

```html
<meta property="og:title" content="Page title">
<meta property="og:description" content="One or two sentences about this page.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://example.com/page">
<meta property="og:site_name" content="Example">
<meta property="og:image" content="https://example.com/og/page.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="What the image shows">
```

### When Building

- **Put the tags in server-rendered HTML.** Tags added by client-side script after load are invisible to most preview crawlers. With a client-rendered app, prerender or server-render at least the head.
- **Use `property=` for `og:` tags** and `name=` for `twitter:` tags.
- **Make every URL absolute and `https`:** the image, the video, and `og:url`. Set the site's base URL once and let the framework resolve paths against it.
- **Point `og:url` at the canonical address** of the page, without tracking parameters, so shares of the same page are counted together.
- **Keep structured properties directly after their root tag.** `og:image:width` belongs to the `og:image` above it; another `og:image` starts a new image.
- **Set `og:type`** to `website` for most pages and `article` for dated writing. A missing type is treated as `website`.
- **Keep the head early and small.** Large inline scripts or styles before the meta tags can push them past a crawler's read limit.
- **Give every page the defaults** from the root layout, and override only what a page needs.

### When Auditing

- No `og:image`, or one that is a relative path, `http`, or returns an error or a redirect chain
- Tags present in the source but absent from the HTML the server sends
- `og:url` pointing at the home page from every page, or carrying tracking parameters
- The same title, description, and image on every page of a site whose pages are shared individually
- Duplicate tags from a layout and a page both writing the same property
- Meta tags placed after large inline blocks in the head
- A robots rule or a login wall that blocks the page or the image from crawlers

### Why This Matters

A crawler that cannot find a tag falls back to guessing, or shows a bare URL. Most broken previews are not design problems: the tag is missing from the server's HTML, or the image URL cannot be fetched.

### Alternatives

A page that is never shared (an account screen, a checkout step) needs only the site-wide defaults. Pages behind sign-in cannot be previewed at all; give their public entry point a good preview instead.
