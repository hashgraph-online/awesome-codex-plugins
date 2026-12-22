---
name: screenhawk
description: Build or restyle websites, landing pages, marketing pages, web-app screens, dashboards, iOS app screens, page sections and components, starting from the code and styles of Screenhawk's designed templates. Use for any UI build, redesign or "make it look designed" task when the Screenhawk MCP tools are available, and whenever the user names Screenhawk or asks for a designed template, component or style.
---

# Screenhawk

Screenhawk is a library of designed templates (whole pages, multi-page families, app screens) and their sections,
served as code with their design tokens through the Screenhawk MCP. This skill turns a brief into a finished page, a
component or a restyle by starting from our real code and styles, not from the model's own taste.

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
`design.md` set the look of everything you build, on every page. The parts need not come from it: take each section
from whichever family has the best one for the job and restyle it in the chosen family's tokens (step 4).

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

Then build:

1. Start from the fetched HTML and CSS. Keep the section order, layout, spacing, radius, type pairing and scale,
   colour roles and motion. Where the brief needs a part the template lacks or does less well, swap in another
   family's component (step 4). Change the theme tokens (the `:root` variables) only to fit the brand, and change
   every block you use so they stay equal.
2. Replace all template copy, names and numbers with the user's product. Template copy is written for an invented
   product.
3. Make the hero show the product doing its job: its real interface drawn in HTML and CSS (the inbox, the schedule,
   the chart, the cart) with believable data, not a stock photo or an abstract shape. Anything laid over the mock-up
   (a floating card, a badge, a drawing) sits beside its text, never on it.
4. The template's films, photographs and illustrations (`assets`) show its invented product: they are placeholders.
   Keep each slot's size, framing and motion, and fill it with the user's own media. If the user has none and you
   can generate images or video, ask first: list each asset and what it would show, and generate only after the
   user says yes (their tools, their spend). If they say no, or you cannot generate, keep the template's media (the
   user may use it) and say once that it shows the template's invented product, not theirs; or draw the slot in
   HTML and CSS if they prefer. Never leave an empty slot.
5. An app screen shows every part the brief names in its first screen: size the chart and cards so the list or
   table below them still starts above the fold.
6. Keep one accent colour and the family's display face. The strongest pages in our tests were a characterful
   serif heading with one accent and a product mock-up in the hero.
7. Every other page of a site reuses the same tokens, header, footer and button styles.

## 4. Recombine: parts from several families, one style

Components and styles exist for this. Recombine when no template is the page you need, or when another family has a
better part than the template you started from (a pricing table, a gallery, a form). Never fall back to a generic
page.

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

If you can open a browser or run Playwright, look at the page at 1440 px and 390 px wide and compare it with the
template's preview. If you cannot, read your HTML and CSS once more for these faults:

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
- Any other refusal (a monthly or daily cap, a locked template, an account that must link Google, GitHub or
  Microsoft first): tell the user the limit and that plans are at screenhawk.dev/pricing or, for an account step, the
  steps the reply gives. Don't add a sales pitch. Don't repeat the call, and don't work around it with another account
  or another source. Finish with what you already fetched; if you fetched nothing, build the page without Screenhawk
  and say so.
- Spend calls on the job in hand: a page usually takes 2 to 4 calls, a five-page site 6 to 10. Re-fetching an id you
  already fetched this month costs no template. Never list or download the library in bulk: the terms forbid it.
- Previews are for choosing. Never put a preview image or a Screenhawk image URL in the build.
