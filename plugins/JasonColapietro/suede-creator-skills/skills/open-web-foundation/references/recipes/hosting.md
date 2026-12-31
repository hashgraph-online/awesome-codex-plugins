# Host header recipes

Fixes `sec.hsts`, `sec.csp`, `sec.framing`, `sec.nosniff`, `sec.referrer`, `perf.static-cache`, `perf.compression`, `render.https-redirect`, `render.not-found`.

Start HSTS at one day. Raise it to a year once every subdomain that matters serves HTTPS. Start the CSP in Report-Only and enforce it after the reports are clean.

## Vercel: `vercel.json`

```json
{
  "cleanUrls": true,
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "Strict-Transport-Security", "value": "max-age=86400" },
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
        { "key": "X-Frame-Options", "value": "SAMEORIGIN" }
      ]
    },
    { "source": "/assets/(.*)", "headers": [{ "key": "Cache-Control", "value": "public, max-age=31536000, immutable" }] }
  ]
}
```

## Netlify and Cloudflare Pages: `_headers`

```text
/*
  Strict-Transport-Security: max-age=86400
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: SAMEORIGIN
/assets/*
  Cache-Control: public, max-age=31536000, immutable
```

## nginx

```nginx
add_header Strict-Transport-Security "max-age=86400" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header X-Frame-Options "SAMEORIGIN" always;
error_page 404 /404.html;
location / { try_files $uri $uri.html $uri/index.html =404; }
```

An `add_header` inside a `location` block drops every inherited one, so repeat the set there. Use the immutable cache rule only on paths whose filenames change with their content.
