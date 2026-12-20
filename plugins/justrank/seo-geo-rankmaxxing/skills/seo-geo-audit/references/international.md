# International

- Each language or country version has its own URL; no switching by cookie or IP only.
- `hreflang` uses a language code (ISO 639-1), optionally with a region (ISO 3166-1 alpha-2):
  `en`, `en-GB`, `pt-BR`. `en-UK` and a region alone are wrong.
- Every version lists itself and all others, and the others link back.
- `x-default` points to the fallback or the language picker.
- hreflang targets answer 200, are indexable and are their own canonical. A translation never
  canonicalises to the original language.
- `html lang` matches each version; titles, descriptions, structured data, currency and alt text are
  translated too.
- A visible language switcher uses plain links. No forced redirect by location.
- The same set of hreflang links may live in the head, the sitemap or HTTP headers; pick one and keep
  it consistent. The script reads only the HTML head and body.
