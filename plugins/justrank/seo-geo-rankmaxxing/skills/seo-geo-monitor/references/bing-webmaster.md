# Bing Webmaster Tools

Free. Worth connecting: the Bing index feeds Copilot and part of the answers of other assistants.

1. https://www.bing.com/webmasters: sign in and add the site. "Import from Google Search Console"
   is the fastest way, otherwise verify with a DNS record, a file or a meta tag.
2. Sitemaps: submit the sitemap.
3. Settings (top right), API access, API key, Generate. One key per user, it covers all of the
   user's sites.
4. `export BING_WEBMASTER_API_KEY=<key>`

```bash
python3 <skill>/scripts/bing.py sites
python3 <skill>/scripts/bing.py traffic --site https://example.com/    # clicks and impressions by date
python3 <skill>/scripts/bing.py queries --site https://example.com/
python3 <skill>/scripts/bing.py pages --site https://example.com/
python3 <skill>/scripts/bing.py crawl --site https://example.com/      # crawl errors by date
python3 <skill>/scripts/bing.py sitemaps --site https://example.com/
python3 <skill>/scripts/bing.py quota --site https://example.com/      # URL submission quota
```

- A newly verified site returns empty lists for a few days.
- The key goes into the address of the request: do not paste command output with full URLs or log
  them. Delete the key in the same settings screen if it leaks.
- The web interface has an AI performance report (how often pages are cited in Copilot answers).
  Ask the user to open it and add the numbers to the report.
