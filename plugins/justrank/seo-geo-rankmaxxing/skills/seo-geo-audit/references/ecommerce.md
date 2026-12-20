# Ecommerce

- **Product structured data**: `Product` with name, image, description, brand, sku or gtin, and an
  `Offer` with price, `priceCurrency`, availability and url. Values match the visible page.
  Ratings only when real reviews are shown.
- **Product pages**: own description (not only the supplier's text), price, availability, delivery
  and return terms, several images with alt, related products, one URL per product.
- **Variants**: one canonical choice; variant URLs do not multiply the index.
- **Categories**: a unique title, `h1` and some real text; products linked with plain `a` elements.
- **Filters and sorting**: parameter combinations do not create endless indexable URLs
  (canonical to the category, `noindex`, or robots rules).
- **Pagination**: each page has its own URL and self canonical; products reachable without
  infinite scroll only.
- **Out of stock or removed**: keep the page with alternatives, or 404/410; redirect only to a real
  replacement.
- **Merchant Center feed**: ask whether one is connected. Required data include id, title,
  description, link, image link, availability, price and brand or gtin/mpn. Price and availability
  must match the page. Without access, mark "not checked".
- Cart, checkout and account pages are `noindex` and left out of the sitemap.
