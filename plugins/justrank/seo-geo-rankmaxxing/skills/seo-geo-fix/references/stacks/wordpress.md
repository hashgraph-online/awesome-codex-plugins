# WordPress

## Where to change

- Never edit core, a parent theme or a third-party plugin: updates overwrite it.
- Site-wide fixes: one must-use plugin, `wp-content/mu-plugins/rankmaxxing-fixes.php`. It loads
  without activation and deleting the file undoes everything.
- Template changes (headings, landmarks, image markup): a child theme.
- Content facts (alt text, excerpts, titles): the admin panel, not code.

## First: what already outputs SEO tags

Look at a page's HTML and the active plugins. If an SEO plugin prints meta description, canonical,
Open Graph, sitemap or JSON-LD, change its **settings** and leave those parts out of the code below.
Two sources of the same tag are worse than one. WooCommerce prints its own product and shop JSON-LD.
Core already gives: `/wp-sitemap.xml`, the canonical of single posts and pages, and a virtual
`robots.txt` (filter `robots_txt`; a real file in the web root wins). Settings -> Reading ->
"Discourage search engines" sets a sitewide noindex: check it is off.

## Ready mu-plugin

Tested on WordPress 7.2 with WooCommerce and no SEO plugin. Take only the sections the audit asks
for, fill in `RMX_HOME_DESCRIPTION`, and apply the "ask first" rule to sitemap exclusions and
canonical. `llms.txt` is read from `rankmaxxing-llms.txt` next to the plugin
(`gen_llms_txt.py > rankmaxxing-llms.txt`). Check each file with `php -l`.

```php
<?php
/**
 * Plugin Name: Rankmaxxing fixes
 * Description: SEO and AI search fixes. Delete this file to undo them all.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

// Indexing: keep cart, checkout, account and author archives out of the sitemap.
add_filter( 'wp_sitemaps_add_provider', function ( $provider, $name ) {
	return 'users' === $name ? false : $provider;
}, 10, 2 );

add_filter( 'wp_sitemaps_posts_query_args', function ( $args, $post_type ) {
	if ( 'page' === $post_type && function_exists( 'wc_get_page_id' ) ) {
		$hidden = array_map( 'wc_get_page_id', array( 'cart', 'checkout', 'myaccount' ) );
		$args['post__not_in'] = array_merge( $args['post__not_in'] ?? array(), array_filter( $hidden, fn( $id ) => $id > 0 ) );
	}
	return $args;
}, 10, 2 );

// Canonical address of the current view; '' when unknown.
function rmx_url(): string {
	if ( is_singular() ) {
		return (string) wp_get_canonical_url();
	}
	if ( is_paged() ) {
		return get_pagenum_link( (int) get_query_var( 'paged' ), false );
	}
	if ( is_front_page() ) {
		return home_url( '/' );
	}
	if ( is_home() ) {
		return (string) get_permalink( (int) get_option( 'page_for_posts' ) );
	}
	if ( function_exists( 'is_shop' ) && is_shop() ) {
		return (string) get_permalink( wc_get_page_id( 'shop' ) );
	}
	if ( is_category() || is_tag() || is_tax() ) {
		$link = get_term_link( get_queried_object() );
		return is_wp_error( $link ) ? '' : $link;
	}
	if ( is_author() ) {
		return get_author_posts_url( get_queried_object_id() );
	}
	return '';
}

// WordPress prints the canonical of single posts and pages itself; add it to the other views.
add_action( 'wp_head', function () {
	if ( ! is_singular() && rmx_url() ) {
		printf( "<link rel=\"canonical\" href=\"%s\">\n", esc_url( rmx_url() ) );
	}
}, 2 );


// On-page: meta description and Open Graph. Home text: the owner's words, nothing invented.
const RMX_HOME_DESCRIPTION = ''; // fill in with the owner's own words

function rmx_description(): string {
	if ( is_front_page() ) {
		return RMX_HOME_DESCRIPTION;
	}
	if ( is_singular() ) {
		$text = has_excerpt() ? get_the_excerpt() : get_post_field( 'post_content', get_queried_object_id() );
	} elseif ( is_category() || is_tag() || is_tax() ) {
		$text = term_description();
	} else {
		return '';
	}
	$text = trim( preg_replace( '/\s+/u', ' ', wp_strip_all_tags( strip_shortcodes( (string) $text ) ) ) );
	$text = html_entity_decode( $text, ENT_QUOTES, 'UTF-8' );
	return mb_strlen( $text ) > 155 ? preg_replace( '/\s+\S*$/u', '', mb_substr( $text, 0, 155 ) ) . '...' : $text;
}

add_action( 'wp_head', function () {
	if ( is_404() || is_search() || ! rmx_url() ) {
		return;
	}
	$description = rmx_description();
	if ( $description ) {
		printf( "<meta name=\"description\" content=\"%s\">\n", esc_attr( $description ) );
	}
	$tags = array(
		'og:type'        => is_singular( 'post' ) ? 'article' : 'website',
		'og:title'       => wp_get_document_title(),
		'og:description' => $description,
		'og:url'         => rmx_url(),
		'og:site_name'   => get_bloginfo( 'name' ),
		'og:image'       => is_singular() ? (string) get_the_post_thumbnail_url( null, 'full' ) : '',
	);
	foreach ( array_filter( $tags ) as $property => $content ) {
		printf( "<meta property=\"%s\" content=\"%s\">\n", esc_attr( $property ), esc_attr( $content ) );
	}
}, 3 );


// Structured data: only what the page shows. WooCommerce adds its own product and shop markup.
function rmx_json_ld( array $data ): void {
	printf(
		"<script type=\"application/ld+json\">%s</script>\n",
		wp_json_encode( array( '@context' => 'https://schema.org' ) + $data, JSON_HEX_TAG | JSON_UNESCAPED_UNICODE )
	);
}

add_action( 'wp_head', function () {
	$home = home_url( '/' );
	$name = html_entity_decode( get_bloginfo( 'name' ), ENT_QUOTES, 'UTF-8' );
	if ( is_front_page() ) {
		$logo = wp_get_attachment_image_url( (int) get_theme_mod( 'custom_logo' ), 'full' );
		rmx_json_ld( array_filter( array( '@type' => 'Organization', '@id' => $home . '#organization', 'name' => $name, 'url' => $home, 'logo' => $logo ) ) );
		rmx_json_ld( array( '@type' => 'WebSite', 'name' => $name, 'url' => $home ) );
		return;
	}
	if ( ! is_singular( array( 'post', 'page' ) ) || ( function_exists( 'is_cart' ) && ( is_cart() || is_checkout() || is_account_page() ) ) ) {
		return;
	}
	$id    = get_queried_object_id();
	$title = html_entity_decode( get_the_title( $id ), ENT_QUOTES, 'UTF-8' );
	$trail = array( array( $name, $home ) );
	foreach ( array_reverse( get_post_ancestors( $id ) ) as $parent ) {
		$trail[] = array( html_entity_decode( get_the_title( $parent ), ENT_QUOTES, 'UTF-8' ), get_permalink( $parent ) );
	}
	$trail[] = array( $title, get_permalink( $id ) );
	rmx_json_ld( array(
		'@type'           => 'BreadcrumbList',
		'itemListElement' => array_map(
			fn( $item, $index ) => array( '@type' => 'ListItem', 'position' => $index + 1, 'name' => $item[0], 'item' => $item[1] ),
			$trail,
			array_keys( $trail )
		),
	) );
	if ( is_singular( 'post' ) ) {
		rmx_json_ld( array_filter( array(
			'@type'         => 'BlogPosting',
			'headline'      => $title,
			'author'        => array( '@type' => 'Person', 'name' => get_the_author_meta( 'display_name', (int) get_post_field( 'post_author', $id ) ) ),
			'publisher'     => array( '@type' => 'Organization', 'name' => $name, 'url' => $home ),
			'datePublished' => get_the_date( 'c', $id ),
			'dateModified'  => get_the_modified_date( 'c', $id ),
			'image'         => get_the_post_thumbnail_url( $id, 'full' ),
			'url'           => get_permalink( $id ),
		) ) );
	}
}, 4 );


// Security headers that are safe to add and easy to take back. HSTS and CSP stay with the owner.
add_action( 'init', function () {
	header( 'X-Content-Type-Options: nosniff' );
	header( 'Referrer-Policy: strict-origin-when-cross-origin' );
	header( 'X-Frame-Options: SAMEORIGIN' );
	header_remove( 'X-Powered-By' );
} );


// Agent readiness: name the icon-only search button. The block prints the name from client state,
// so give the same state on the server.
add_filter( 'render_block_data', function ( $block ) {
	if ( 'core/search' === ( $block['blockName'] ?? '' ) && function_exists( 'wp_interactivity_state' ) ) {
		wp_interactivity_state( 'core/search', array( 'ariaLabel' => __( 'Search' ) ) );
	}
	return $block;
} );

// llms.txt, generated by gen_llms_txt.py and kept next to this file.
add_action( 'parse_request', function ( $wp ) {
	$file = __DIR__ . '/rankmaxxing-llms.txt';
	if ( 'llms.txt' === $wp->request && is_readable( $file ) ) {
		status_header( 200 );
		header( 'Content-Type: text/plain; charset=utf-8' );
		readfile( $file );
		exit;
	}
} );

// Markdown version of public posts and pages at ?format=markdown (its own URL, safe for caches).
function rmx_markdown( string $html ): string {
	$html = preg_replace_callback( '#<h([1-6])[^>]*>(.*?)</h\1>#is', fn( $m ) => "\n\n" . str_repeat( '#', (int) $m[1] ) . ' ' . $m[2] . "\n\n", $html );
	$html = preg_replace( '#<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>#is', '[$2]($1)', $html );
	$html = preg_replace( '#<li[^>]*>#i', "\n- ", $html );
	$html = preg_replace( '#</(p|ul|ol|blockquote|table|tr)>|<br\s*/?>#i', "\n\n", $html );
	$text = html_entity_decode( wp_strip_all_tags( $html ), ENT_QUOTES, 'UTF-8' );
	return trim( preg_replace( "/\n\s*\n+/", "\n\n", $text ) );
}

function rmx_has_markdown(): bool {
	return is_singular( array( 'post', 'page' ) ) && ! post_password_required()
		&& ! ( function_exists( 'is_cart' ) && ( is_cart() || is_checkout() || is_account_page() ) );
}

add_action( 'wp_head', function () {
	if ( rmx_has_markdown() ) {
		printf( "<link rel=\"alternate\" type=\"text/markdown\" href=\"%s\">\n", esc_url( add_query_arg( 'format', 'markdown', get_permalink() ) ) );
	}
}, 5 );

add_action( 'template_redirect', function () {
	if ( 'markdown' !== ( $_GET['format'] ?? '' ) || ! rmx_has_markdown() ) {
		return;
	}
	$post = get_queried_object();
	header( 'Content-Type: text/markdown; charset=utf-8' );
	header( 'X-Robots-Tag: noindex' );
	echo '# ' . html_entity_decode( get_the_title( $post ), ENT_QUOTES, 'UTF-8' ) . "\n\n";
	echo rmx_markdown( apply_filters( 'the_content', $post->post_content ) ) . "\n";
	exit;
} );
```

## Not covered by the plugin

- **noindex** (with a yes): `add_filter( 'wp_robots', fn( $r ) => is_author() ? wp_robots_no_robots( $r ) : $r );`
- **Redirects** (with a yes): `template_redirect` + `wp_safe_redirect( $url, 301 )` for the listed
  paths only, or the server configuration.
- **HSTS, CSP, server version, TLS**: web server or CDN.
- **Images**: `images.py wp-content/uploads --to webp` writes copies; point content at them with the
  media tools of the site, never by renaming originals. New uploads can be converted with the
  `image_editor_output_format` filter.

Verify: `php -l`, then load home, one post, one page, the shop and `/wp-admin/`, and read the debug
log. Clear page and CDN caches before re-auditing.
