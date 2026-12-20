---
name: brief-it
description: Turns what was just built, designed or changed into a short shareable HTML page in the project's own look - where to open it, real screenshots, what changed, status - published as a Claude artifact or saved as one self-contained HTML file. Use only when the user runs /brief-it.
disable-model-invocation: true
---

# brief-it

A brief-it is the message you would send a teammate after shipping something, as one page: what it is, where to open it, two to four screenshots, what changed, status. Nothing else.

`$SKILL` = this file's directory. `$SN` = `node "$SKILL/scripts/brief-it.mjs"` (Node 18+, zero dependencies; Node 22+ for selector, clip and click/hover steps in screenshots).

## 1. What was done

Take it from this session first, then git: `git log --oneline <base>..HEAD`, `git diff --stat <base>`, uncommitted changes. If the user named a topic, range or PR, use only that. Keep what someone else can see or use; skip refactors, tests and internals unless they are the change. One brief-it = one change. If the session holds several unrelated ones, ask which.

## 2. The project's look

Read it from the repo, never invent it:

- Colour tokens: CSS custom properties (`--background`, `--foreground`, `--primary`, `--muted`, `--border`, `--card`…), the Tailwind theme, a design-tokens file, `DESIGN.md`.
- Font: the family the app loads (Google Fonts URL → `font.import`; local font files → `font.files` + `font.name`).
- Logo: the app's own SVG or PNG mark (`brand.logo`, a path or inline `<svg>`).
- Theme: the one that predominates in the product (its default, its marketing, its screenshots). One theme only.
- Radius: the app's card radius.

Nothing found: leave `brand` out (sober neutral default). Never use another company's brand.

## 3. Screenshots

Two to four, real, from the running app (dev server, preview or staging), or files the user gives. Never mock a screen.

- Prefer test, seed or simulated data. If a screenshot shows real people's data (names, phones, emails, addresses) or secrets, recapture with test data, crop it out, or tell the user before publishing.
- Crop to what matters: `selector` (+ `padding`) or `clip`; the first shot may be the whole screen. Hover or click into a state with `actions`.
- Signing in: use only test credentials of the user's local or test environment; never type real passwords. If the page needs a real sign-in, ask the user for screenshots instead.

Write `jobs.json` next to the note (scratch folder, never the repo) and run `$SN capture jobs.json`:

```json
[{ "file": "s1.jpg", "url": "http://localhost:5173/orders/42", "w": 1440, "h": 900 },
 { "file": "s2.jpg", "url": "http://localhost:5173/orders", "selector": "#filters", "padding": 16,
   "actions": [{ "click": "#filters button" }, { "wait": 400 }] }]
```

`.jpg` files come out as JPEG (smaller). Other fields: `scale` (default 2), `scheme` (`light`/`dark`), `fullPage`, `clip` `{x,y,width,height}`, `wait` (ms or selector), actions `click`, `hover`, `type: [selector, text]`, `press`, `scroll`, `wait`. Session cookies are not shared: a signed-in page needs your own browser tools (save the PNG/JPEG and list it).

Look at every screenshot before using it.

## 4. Write the note

`note.json` in the same scratch folder:

```json
{
  "lang": "es",
  "project": "Portal",
  "date": "17 dic 2026",
  "title": "Auditoría de SOS",
  "summary": "Pantalla de solo lectura con todo lo que pasó en un SOS, exportable a PDF verificable.",
  "brand": { "theme": "light", "radius": "12px", "logo": "../web/static/logo.svg",
    "font": { "family": "Inter, system-ui, sans-serif", "import": "https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap" },
    "colors": { "bg": "#f6f5f1", "surface": "#ffffff", "ink": "#17181c", "muted": "#5f6470", "border": "#e4e2dc", "accent": "#0f766e", "accentInk": "#ffffff" } },
  "access": [{ "label": "Detalle del SOS", "where": "`/incidents/{id}` → botón **Auditoría**", "url": "https://portal.staging.example.com", "note": "Solo staff" }],
  "shots": [{ "src": "s1.jpg", "caption": "Resumen y mapa con las gateways que oyeron el SOS." }],
  "changes": ["Cronología con el autor de cada cambio de estado."],
  "status": [{ "label": "Entorno", "value": "staging" }, "Falta: probar con un SOS real"]
}
```

Rules (the build enforces the counts):

- Language: the user's request.
- `title`: the feature's name, 2 to 5 words. `summary`: one sentence, what it is and who it is for.
- `access` (≤4): every way in. Route or menu path, the shareable URL (staging, preview, production; never `localhost`, a tunnel or a URL with a token), and the role or flag needed.
- `shots` (≤4): each caption says what the screen shows, in one line. First shot = the main screen (shown wide).
- `changes` (≤6): one line each, concrete: a behaviour, a rule, a limit. Not a list of every feature.
- `status` (≤4): environment, flag, what is pending. No commit hashes, PR links or branch names.
- About 150 words in all. Plain words, no adjectives that sell (*powerful, seamless, beautiful*), no intro, no closing line, no emoji. `` `code` `` for routes and names, `**bold**` for UI labels, nothing else.

## 5. Build, look, deliver

1. `$SN build note.json [out.html]` → one self-contained HTML (images inlined), default `~/.brief-it/<slug>.html`; it prints `words` and `warnings`. Fix every warning.
2. Look at it once: screenshot the file at 1600, 900 and 400 px wide (your browser tools, or `$SN capture` with `file://` URLs, `fullPage: true`). The layout is responsive: from 1100 px the context (title, access, changes, status) sits left and the screenshots fill the rest; below, one column in reading order. Fix overlaps, empty space and wrapping, rebuild.
3. Deliver:
   - **Claude with artifacts** (a `claude-artifacts` server with a publish tool): call its `guide` with intent `other`, then publish the HTML file as a new artifact (publish-from-files tool if listed, else `publish_version` with the HTML), `title` = the note title, `icon` = `doc`. Give the user the link; it is private until they share it.
   - **Anywhere else** (Codex, no artifacts): give the user the file path; it opens offline and can be sent as is.
4. Delete the scratch folder (jobs, screenshots, note) unless the user wants to keep it.

## Never

Invent screens, numbers or status. Publish real personal data or secrets. Write more than the change needs.
