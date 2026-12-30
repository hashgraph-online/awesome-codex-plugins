# Static HTML recipes

## Page head

Fixes `seo.title`, `seo.description`, `seo.canonical`, `social.og`, `social.image`, `social.card`, `geo.entity`, `i18n.lang`, `perf.viewport`, `a11y.main`, `a11y.skip-link`.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page subject | Site name</title>
  <meta name="description" content="One plain sentence about this page.">
  <link rel="canonical" href="https://example.com/page">
  <meta property="og:title" content="Page subject">
  <meta property="og:description" content="One plain sentence about this page.">
  <meta property="og:url" content="https://example.com/page">
  <meta property="og:image" content="https://example.com/og.png">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Site name","url":"https://example.com/"}</script>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <main id="main"><h1>Page subject</h1></main>
</body>
</html>
```

## Root files

Fixes `seo.robots-txt`, `seo.sitemap`, `render.not-found`.

Add `robots.txt`, `sitemap.xml` and `404.html` at the web root.

## Images and scripts

Fixes `perf.img-dimensions`, `a11y.img-alt`, `perf.blocking-scripts`.

Give each `<img>` its intrinsic `width`, `height` and an `alt`. Add `defer` to head scripts. Headers come from the host. See [hosting.md](hosting.md).
