# Search Console: verify, submit the sitemap, connect

All three steps use the owner's own Google account. Never ask for their password; they click the
sign-in and consent screens themselves.

## 1. Verify the domain

1. Open https://search.google.com/search-console and add a property.
2. Prefer a **Domain** property (covers all subdomains and both protocols). It is verified with a
   TXT record in DNS: copy the value Google shows, add it at the DNS host, then press Verify.
   DNS changes can take a while.
3. If DNS is not available, use a **URL prefix** property and verify with an HTML file or a meta
   tag, which you can add in the site's code. Keep it there after verification.

## 2. Submit the sitemap

1. Check the sitemap first: it returns 200, is XML, lists the blog posts with final `https` URLs,
   and `robots.txt` points to it.
2. In Search Console, **Sitemaps**, enter its address and submit.
3. "Couldn't fetch" right after submitting can be temporary; check again later before changing code.

Submitting a sitemap does not promise indexing or positions.

## 3. Connect Search Console in the JustRank panel

In the JustRank panel, open the site and connect Google Search Console with the account that owns
the property, then pick the matching property. This gives JustRank the real queries of the site.
The panel's own wording is the source of truth if it differs.

Reading the data yourself (queries, URL inspection, regressions) is the job of the
`seo-geo-monitor` skill.
