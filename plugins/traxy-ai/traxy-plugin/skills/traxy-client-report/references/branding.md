# Branding

Two jobs: get the agency's identity onto the report accurately, and put it on **every page** so
the document looks like theirs when it's printed, forwarded, or read one page at a time.

---

## 1. Getting the brand from their website

An agency will usually rather give you a URL than a hex code. Take the URL, but treat what
you extract as a **proposal**, never as configuration.

Brand extraction is unreliable by nature: pages render color in compiled CSS or CSS-in-JS,
logos are sprites or background images, and the true brand color may only appear on a hover
state. A client deliverable branded from a bad guess is worse than one that is neutral. **Show
swatches, confirm, then write.**

### The tiers, in order

**Tier 1, available browser tools.** Navigate to the agency's site with a browser tool
actually exposed by the host. Use `assets/extract-brand.js` only if that tool permits
page JavaScript; respect its access and execution rules. Otherwise use the next tier.

**Tier 2: DevTools paste.** Ask the agency to open their site, press F12, paste
`assets/extract-brand.js` into the Console, and send you the JSON. No tooling, no permissions,
works everywhere. Reach for this the moment Tier 1 isn't available; it takes them 30 seconds
and it is more reliable than anything you can infer.

**Tier 3, headless.** `assets/extract-brand.mjs` wraps the same snippet for environments
with Playwright and permitted browser network access. If either is unavailable, use the
next tier; do not install dependencies or change network settings without authorization.

**Tier 4, just ask.** "What's your brand color, and can you send me your logo?" Always
works. Offer it immediately rather than after three failures.

### Reading the output

`colors` is ranked by a prominence weight that combines declared signals (`theme-color`,
`--brand-*` custom properties) with rendered area and role, a call-to-action background is
weighted far above a random div. Grays, near-whites, near-blacks and the browser's default
link blue are filtered out as page chrome rather than identity.

A color appearing under **several independent signals** is the confident pick. In testing, a
site's true primary surfaced at weight 160 across `theme-color`, `var(--brand-primary)` and
large-area background, while the next candidate sat at 96.

`taglineCandidates` carries the agency's own positioning line, ranked, a `.tagline` element
beats the hero `h1`, which beats the meta description. Take it to the masthead subhead, and
confirm it with the swatches. It is their line about themselves, so getting it wrong is more
noticeable than a color being slightly off.

`inlineSvgLogos` is the best possible result, an inline SVG can be dropped straight into the
report with nothing to download and no resolution loss. Prefer it over any URL.

### Then, always

1. **Show the swatches and the logo candidate**, and say which you'd pick and why.
2. **Run the contrast check** (`brand-config.md` §4) on anything headed for text.
3. Write only what they confirm. Record `branding.sourceWebsite` so a later run can re-check.

---

## 2. The repeating page footer

Every printed page carries the agency's mark, name, and the client/period, so a page that
gets separated from page one still says who produced it.

### The technique: and the one that doesn't work

Chrome's print engine **does not implement `@page` margin boxes** (`@bottom-center { content }`),
so the obvious CSS approach silently produces nothing. `position: fixed` is also unreliable:
tested in headless Chromium it rendered on pages 2 and 3 but **not page 1**.

What works, verified across a multi-page PDF including page one, is `display: table-footer-group`:

```html
<table class="sheet">
  <tfoot><tr><td>
    <div class="pfoot"> …logo, agency name, client, period… </div>
  </td></tr></tfoot>
  <tbody><tr><td>
    …the entire report body…
  </td></tr></tbody>
</table>
```

```css
table.sheet { width:100%; border-collapse:collapse }
table.sheet > tfoot { display: table-footer-group }   /* repeats on every printed page */
```

The browser repeats the `<tfoot>` at the bottom of each page. An inlined logo (`data:` URI or
inline SVG) renders in it on every page, confirmed, including page one.

Two things to keep right:

- **The whole body goes in the `<tbody>` cell.** Content outside the table won't get the footer.
- Keep the footer to one line, ~16px logo, 10px type. It is a mark of provenance, not a
  second masthead.

### What it carries

`{agency logo} {agency name} · {optional confidentiality note}` on the left,
`{client name} · {period}` on the right. Page numbers are deliberately omitted, Chrome's own
print dialog adds them if the agency wants them, and duplicating leads to two conflicting sets.

Controlled by `branding.pageFooter`; on by default. Turn it off for a one-page report, where it
is noise.
