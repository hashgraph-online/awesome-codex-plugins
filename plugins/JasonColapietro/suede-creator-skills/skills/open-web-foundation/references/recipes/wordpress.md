# WordPress recipes

Work in a child theme or a small site plugin. Theme and core updates overwrite direct edits.

## Check the settings first

Fixes `seo.home-indexable`, `seo.robots-open`, `seo.sitemap`, `seo.robots-txt`.

- Settings, Reading: clear "Discourage search engines" on production.
- Core serves `/wp-sitemap.xml`. An SEO plugin replaces it with its own, so keep one.
- A physical `robots.txt` in the web root overrides the generated one.

## Metadata

Fixes `seo.title`, `seo.description`, `seo.canonical`, `social.og`, `social.card`, `geo.entity`, `geo.jsonld-valid`.

Use one SEO plugin and fill in its organization and social settings. Two plugins produce duplicate canonicals and descriptions. The theme needs `add_theme_support( 'title-tag' )`, plus `wp_head()` and `wp_footer()` in its templates.

## Publishing

Fixes `pub.feed`, `pub.author`, `pub.date`.

Core publishes `/feed/`. Restore its head link with `add_theme_support( 'automatic-feed-links' )`. Show the author and a `<time datetime>` in the single post template.

## Accessibility and speed

Fixes `i18n.lang`, `a11y.skip-link`, `a11y.main`, `perf.img-dimensions`, `perf.blocking-scripts`.

- Print `<html <?php language_attributes(); ?>>`.
- Output images with `wp_get_attachment_image()`, which adds dimensions, `srcset` and alt text.
- Enqueue scripts with `array( 'strategy' => 'defer', 'in_footer' => true )`.

## Security

Fixes `sec.nosniff`, `sec.referrer`, `sec.framing`, `sec.env-tracked`.

Keep `wp-config.php` out of git. Set headers at the server. See [hosting.md](hosting.md).
