# Chrome UX Report (CrUX) key

Free. Field data from real Chrome users: what Google uses for Core Web Vitals.

1. https://console.cloud.google.com: pick a project.
2. APIs and Services, Library: enable **Chrome UX Report API**.
3. Credentials, Create credentials, **API key**. Restrict it to the Chrome UX Report API.
4. `export CRUX_API_KEY=<key>`

```bash
python3 <skill>/scripts/crux.py https://example.com                          # whole site
python3 <skill>/scripts/crux.py https://example.com/pricing --form-factor PHONE
python3 <skill>/scripts/crux.py https://example.com --history --periods 25   # weekly series
```

- `found: false` means too few real visits. Try the whole site (`--origin`), and use PageSpeed
  Insights lab data from the `seo-geo-audit` skill for the single page.
- Values are the 75th percentile. Each period covers 28 days, so a fix shows fully after 4 weeks.
- Limit: 150 requests per minute per project.
