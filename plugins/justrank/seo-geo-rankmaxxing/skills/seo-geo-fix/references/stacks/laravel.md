# Laravel

- **Meta**: in the main Blade layout, `@yield`/`@stack('head')` for title, description, canonical
  and Open Graph; pages fill them with `@section` / `@push('head')`. `{{ }}` escapes attributes.
- **Canonical**: from the route (`url()->current()` drops the query string); keep parameters that
  change content, such as pagination. `APP_URL` and forced HTTPS must match the public address.
- **JSON-LD**: build the array in the controller or a view component and print it with
  `json_encode($data, JSON_HEX_TAG | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)` inside
  `<script type="application/ld+json">{!! ... !!}</script>`. `JSON_HEX_TAG` is what makes `{!! !!}`
  safe here. Write `@@context` if the literal JSON is in a Blade file.
- **Sitemap**: a route returning XML from the database, cached; or a scheduled command writing
  `public/sitemap.xml`. List only published, canonical, indexable URLs.
- **robots.txt**: `public/robots.txt`, with a `Sitemap:` line.
- **Redirects** (with a yes): `Route::permanentRedirect('/old', '/new')`.
- **Headers**: a middleware on the web group; the server removes its own version headers.
- **llms.txt and Markdown**: routes returning `response($text)->header('Content-Type', ...)`.
- **Inertia or SPA front ends**: without server side rendering the content is invisible to many
  crawlers. Enable SSR or render public pages with Blade, and tell the user the cost.

Verify with a feature test for the tags and `curl` on the pages.
