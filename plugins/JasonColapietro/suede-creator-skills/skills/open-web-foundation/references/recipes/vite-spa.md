# Vite and client-rendered React recipes

A client-rendered build sends an empty root element. Public pages need HTML before JavaScript runs.

## Choose the smallest rendering change

Fixes `render.raw-content`, `seo.title`, `seo.description`, `seo.canonical`, `seo.h1`, `social.og`, `social.card`, `geo.entity`.

1. Few public routes: prerender them after the build with the script below.
2. Already on React Router 7: turn on framework mode and list public paths in `prerender`.
3. App behind a login: leave it client-rendered. Prerender the marketing pages only.

```jsx
// src/entry-server.jsx
import { renderToString } from "react-dom/server";
import App from "./App.jsx";
export const routes = {
  "/": { title: "Site name", description: "What the site offers." },
  "/about": { title: "About | Site name", description: "Who runs it." },
};
export const render = (path) => renderToString(<App path={path} />);
```

```js
// scripts/prerender.mjs
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { render, routes } from "../dist-ssr/entry-server.js";

const site = process.env.SITE_URL;
if (!site) throw new Error("set SITE_URL to the production origin");
const org = { "@context": "https://schema.org", "@type": "Organization", name: "Site name", url: new URL("/", site).href };
const esc = (s) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
const template = readFileSync("dist/index.html", "utf8");
for (const [path, { title, description }] of Object.entries(routes)) {
  const url = new URL(path, site).href;
  const head = `<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<link rel="canonical" href="${url}">
<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${url}"><meta property="og:image" content="${new URL("/og.png", site).href}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">${JSON.stringify(org).replace(/</g, "\\u003c")}</script>`;
  const html = template
    .replace(/<title>[\s\S]*?<\/title>/, () => head)
    .replace('<div id="root"></div>', () => `<div id="root">${render(path)}</div>`);
  const file = path === "/" ? "dist/index.html" : `dist${path}.html`;
  mkdirSync(file.slice(0, file.lastIndexOf("/")), { recursive: true });
  writeFileSync(file, html);
}
```

Build with `vite build && vite build --ssr src/entry-server.jsx --outDir dist-ssr && node scripts/prerender.mjs`. Switch the client entry from `createRoot(...).render()` to `hydrateRoot(root, <App path={location.pathname} />)`. The first client render must match the server markup, so read browser-only values in an effect.

## Real 404s

Fixes `render.not-found`.

Remove the blanket rewrite of `/*` to `/index.html`. Rewrite app routes only (for example `/app/*`), and add `public/404.html` for everything else. Turn on clean URLs at the host so `/about` serves `about.html`.

## Static files

Fixes `seo.robots-txt`, `seo.sitemap`, `social.image`.

Put `robots.txt` and `og.png` in `public/`. Write `dist/sitemap.xml` from the `routes` object in the prerender script. Response headers come from the host. See [hosting.md](hosting.md).
