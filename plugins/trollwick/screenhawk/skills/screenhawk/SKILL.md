---
name: screenhawk
description: Build or restyle websites, landing pages, marketing pages, web-app screens, dashboards, iOS app screens, page sections and components, starting from the code and styles of Screenhawk's designed templates. Use for any UI build, redesign or "make it look designed" task when the Screenhawk MCP tools are available, and whenever the user names Screenhawk or asks for a designed template, component or style.
---

# Screenhawk

Screenhawk is a library of designed templates (whole pages, multi-page families, app screens) and their sections,
served as code with their design tokens through the Screenhawk MCP. This skill turns a brief into a finished page, a
component or a restyle by putting the user's product into our real code, not by writing a page from the model's own taste.

## 0. The Screenhawk tools

This skill uses the Screenhawk MCP tools: `search_templates`, `get_template`, `search_components`,
`get_component`, `get_style`, `find_similar` (in Claude Code they show as `mcp__screenhawk__search_templates` and so
on).

If they are not there, don't hold up the work. Say in one line that the Screenhawk MCP isn't connected, and that
[references/connect.md](references/connect.md) has the setup line for the user's client if they want it. Then do the task
the way you would without this skill.

## 1. Read the brief

Decide four things before the first call:

- **Job**: one page, a multi-page site, app screens, new sections or components in a project that already exists,
  only a style (a family's tokens and `design.md`), or only design reference. The last three go to step 5.
- **kind**: `website` (marketing pages), `web-app` (logged-in SaaS screens), or `ios-app`.
- **pageType** for each page, from the tool's list: `landing`, `pricing`, `about`, `contact`, `blog`, `docs`,
  `changelog`, `dashboard`, `settings`, `billing`, `profile`, `list`, `detail`, `search-results`, `inbox`, `chat`,
  `calendar`, `editor`, `notifications`, `onboarding`, `signup`, `login`, `product`, `cart`, `checkout`, `paywall`,
  `empty-state`, `error-page`, `404`, `legal`, `password-reset`. Two are easy to mix up: `product` is a software
  product's features page; a shop's product page (gallery, size picker, add to cart) is `detail` with shop words in
  the query, and a shop's catalogue is `list`.
- **The product's real job** in one line (what the user's customer does with it). The hero will show it.

## 2. Search, and look at the previews

`search_templates` with `query` that starts with what the product is, in the words its customers would use, then the
page's sections (e.g. "invoicing software for small businesses: dashboard with sidebar, metric cards, cash-flow chart,
recent invoices table"), plus `pageType` and `kind`. With a page type set, the product words rank the hits: every page
of a type has much the same sections, so section names count for nothing there and other words only in sections count
less.
Keep `previews` on (the default): the reply carries up to 4 small images, and choosing by eye is the point of the
search. Ask for 5 to 8 hits.

Pick **one style family** whose look suits the product and its audience, and say in a line why. Its tokens and
`design.md` set the look of everything you build, on every page. Picture first the page you would make for this business
with no template (for a festival, a sunset crowd under a big centred serif name). Between hits that suit, take the one whose
first screen is furthest from that: the first screen is what a visitor remembers.

- A search that comes back empty or thin: drop `pageType`, use fewer words, or search the closest neighbouring page
  type. Then go to step 4.
- `like` (a product name or domain) ranks our families by that product's measured look; it never returns the product
  itself. `find_similar` with a hit's id widens a good choice.
- If the user shares a screenshot or mockup, describe it yourself and pass `description` and `traits` (colours, type,
  density, sections in order) to the search. Never send the image.

## 3. Fetch the code and build from it

Fetch before you write: the code carries the layout, tokens and type that a search result only names.

- **One page**: `get_template` with the chosen page id.
- **A site or several app screens**: `get_template` with `family:<id>` first (the page list, the shared tokens and
  `design.md`, the family's design rules: read it), then each page you need by its page id, one by one.
- **One section**: `search_components` with `role` (hero, plan-picker or pricing, cta-banner, navigation-bar,
  footer, logo-wall, form, table, tabs, card...), then `get_component`.
- **Only the style**: `get_style` takes `product` (a family name or `family:<id>`), not `id`, and no `stack`.
- `get_template` and `get_component` also take `stack: "react-tailwind"`: the same render as one React and Tailwind
  v4 component, when the project uses them.

Read the whole reply before you write, never only its start or a slice: the layout, states and motion are in the
part a preview cuts off. A long reply starts with `read`, which says how. If your client saved it to a file, write each
`files[].code` to its path with a script and read that file to its end, in line ranges; or make the same call with
`chunk: 1`, `chunk: 2` and so on, and join the code. A long reply also leaves out its preview images:
`want: "previews"` returns them. Tokens come as CSS; `want: "tokens"` returns the Tailwind block, the design-tokens
JSON and the measured scales. Each of these is one call and counts no extra template or component.

Then build. **The template's file is the page.** You put the user's product into it; you do not write a page that
resembles it. A page typed fresh from a template comes out as a hero, two blocks and a question list, whatever the
template was.

1. **Unpack before you do anything else.** With a script, write every `files[].code` to disk exactly as it came: parse
   the reply's JSON where your client holds it (the variable with the tool result, or the file it saved). Never retype it.
   If the reply only passes through your context, write it chunk by chunk. Download every file in `assets` to its `path`. Keep an untouched copy of the page outside the project. Open your copy in a browser and scroll it to the
   end: that is the length, the order and the motion the user will get. In a React project
   the unpacked component is the page: put it in the project and edit it there the same way.
2. **Go down the page and fill it, section by section, editing in place.** For each section, first say in a few words what
   of the user's product it will show, then change its words, numbers, links, names and pictures. Leave its markup,
   classes, styles and script as they are, so its layout and its scroll motion stay. The section was written for an
   invented product, so find what plays the same part here: the brands become the models, the press becomes the workshop,
   the book covers become the days or the acts, the readings become the programme. Cut or add an item in a row before
   you cut the row.
   **The first screen leads with what the visitor came for**, in the largest type the template has there: the name, when the
   name is the draw (a festival, a place, a show, a person), otherwise what they get. A small logo does not count as
   the name. Keep the template's opening composition and its motion; don't swap them for a photo behind centred words.
3. **A section leaves only when the user's product has nothing at all for it**, and you name it at the end. A short brief is
   not a reason: write believable sample content for what the brief leaves open, and list what the user must confirm.
   Never invent a real person's or company's praise, an award or a customer count; give that section something of
   the product's own instead (how it is made, what is in it, a day with it).
4. **Fit the look to the product through the theme variables** (`:root`), in every block that sets them: move the colours to
   the brand's where the template's don't suit it. Fonts, type sizes, spacing and radius stay the template's. Draw the
   user's logo into the logo's slot.
5. **Fill every picture and film slot.** The template's media (`assets`) show its invented product. Use the user's own. If they
   have none and you can generate, ask first, listing each slot and what it would show, and generate only after a yes
   (their tools, their spend); a yes already in the brief counts. Keep each slot's shape, crop and place, and light
   the pictures alike so they read as one shoot. If they say no, or you cannot generate, keep the template's media and
   say once that it shows the template's product. Never leave an empty slot, and never remove a slot to save a picture.
6. Where the template shows an interface, draw the user's: real HTML and CSS with believable data, in the same frame. An app
   screen shows every part the brief names in its first screen.
7. If the user wants separate files, move the finished page's `<style>` and `<script>` out to them unchanged, last.
8. Every other page of a site starts the same way, from its own page of the family, with the same variables, header and
   footer.

Where the brief needs a part the template lacks, add another family's component (step 4). Add it; don't trade the rest of
the page for it.

## 4. Recombine: parts from several families, one style

Components and styles exist for this. Recombine when no template is the page you need, or when the page needs a part its
template lacks (a pricing table, a gallery, a form). Never fall back to a generic page.

1. Choose the style family by look (step 2), from the nearest page types of the right `kind`.
2. `get_style` with its name or `family:<id>` (or `get_template` with `family:<id>`) for its tokens and `design.md`.
3. `search_components` for each part the page needs, across all families (a product page: media or card for the
   gallery, form for size and colour pickers and the buy button, tabs for details, testimonials or card for
   reviews); `find_similar` with a good hit's id finds more like it. Fetch the best of each with `get_component`,
   and rewrite each in the style family's tokens, type, radius, spacing and motion so they read as one design.
4. A part no search returns: build it from the family's own type, spacing, borders and radius, as plain HTML
   (for example `details`/`summary` for a question list).

## 5. Components, style or reference only

These need no template page: fetch only the parts or the style you will use.

- **Components in a project that exists** (a section on a page, or a pricing table, form or card in an app):
  1. Read the project first: its fonts, colour variables, radius, spacing, button and card styles.
  2. `search_components` per part with `role` and the project's own look as `traits` (its background, text and
     accent hex, serif or sans headings, density). Fetch each part with `get_component`, with
     `stack: "react-tailwind"` when the project uses React and Tailwind.
  3. Rewrite the fetched code into the project's own variables and class style. The project wins: never bring a
     second palette, font, radius or background band into it, and style every link, divider and button you add as
     the project does (no browser-default blue links).
- **Only a style** (restyle an app, or give the user's own components one look): pick the family by look
  (`search_templates` or `search_components` previews, or `like`), then `get_style`. Map its tokens into the
  project's theme (its CSS variables or Tailwind `@theme`) and follow `design.md` for colour roles, type, shape and
  motion. Change the look, not the project's structure.
- **Only design reference** (the user wants direction, not code): search with previews on, show the user the best
  few hits, and say what each offers (layout, type, colour, motion). Fetch code or a style only for what they choose.

## 6. Check before you finish

Open your page and the untouched template side by side at 1440 px and 390 px, and scroll both to the end. Count their
sections and compare their heights. Yours has the template's sections in the template's order, less only the ones you
named, at about its length, and everything that pinned, slid or faded on scroll still does. If it is much shorter, you
rewrote it: go back to the unpacked file. No word or name of the template's product is left, and none of its pictures but
those step 3.5 lets you keep.

Then look at both widths (or, with no browser, read your HTML and CSS once more) for these faults:

- icons and check marks: inline SVG or a plain character, never a CSS `content` escape you have not seen render;
- fixed, floating or decorative elements (tab bars, add buttons, sticky headers, cards over a mock-up, drawings)
  covering text or controls, at either width;
- dates, weekdays, totals and selected states (a filter, a tab) that disagree with each other or with what is shown;
- cards in one row (plans, products) whose prices and buttons do not line up when one card's text wraps;
- a phone screen wider than 390 px, or a tab bar that does not fit it;
- pages of a site that drift from the first page's tokens.

Close with one line naming the style family, the pages or components you took from each family, what you changed,
and any media slot that still shows the template's media instead of the user's.

## Plans, limits and refusals

Every refusal states the limit and what the user can do now (wait, or link an account). The numbers are on screenhawk.dev/pricing.

- **Free** gets the whole product (code, tokens, design.md) on the Free templates, a small set across websites, web
  apps and iOS apps. Hits outside the user's plan come back `locked: true`. Choose among the other hits and never
  fetch a locked one (it is refused). Recombining works within that set: components come only from the Free
  templates, and styles only from their families. If the user asks why a template is missing, say it isn't included in
  their current plan and that plans are at screenhawk.dev/pricing. Don't add a sales pitch.
- **Pro and Team** open every template, so parts and styles can come from the whole library, with monthly and daily
  caps on distinct templates and components.
- A refusal that says how many seconds to wait (the per-minute burst, or the library being busy): wait that long and
  make the call once more.
- Any other refusal (a monthly or daily cap, a locked template): tell the user the limit and that plans are at
  screenhawk.dev/pricing or, for an account step, the steps the reply gives. Don't add a sales pitch. Don't repeat the call, and don't work around it with another account
  or another source. Finish with what you already fetched; if you fetched nothing, build the page without Screenhawk
  and say so.
- Spend calls on the job in hand: a page usually takes 2 to 4 calls, a five-page site 6 to 10. Re-fetching an id you
  already fetched this month costs no template. Never list or download the library in bulk: the terms forbid it.
- Previews are for choosing. Never put a preview image or a Screenhawk image URL in the build.
