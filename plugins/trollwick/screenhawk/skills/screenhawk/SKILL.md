---
name: screenhawk
description: Build well-designed websites, landing pages, marketing sites, web-app screens, iOS app screens and page sections from Screenhawk's templates. Use for any UI design or build task, a new page or site, a redesign, or adding sections to an existing page, whenever the Screenhawk MCP is connected or the user names Screenhawk. Works only through the Screenhawk MCP; if it is not connected, says how to connect it instead of designing without it.
---

# Screenhawk

Screenhawk is a library of designed templates (whole pages, multi-page families, app screens) and their sections,
served as code with their design tokens through the Screenhawk MCP. This skill turns a brief into a finished page by
starting from the closest template's real code, not from the model's own taste.

## 0. The MCP must be connected

Look for the Screenhawk tools: `search_templates`, `get_template`, `search_components`, `get_component`,
`get_style`, `find_similar` (in Claude Code they show as `mcp__screenhawk__search_templates` and so on).

If they are not there, stop before designing anything. Tell the user that this skill works only with the Screenhawk
MCP, give them the line for their client from [references/connect.md](references/connect.md), and say that the first
call opens a sign-in in the browser (a Free account is enough to start). Do not build the page from general design
knowledge under this skill: wait until the tools are there, or until the user tells you to go ahead without
Screenhawk (then this skill no longer applies).

## 1. Read the brief

Decide four things before the first call:

- **Job**: one page, a multi-page site, app screens, or new sections on a page that already exists.
- **kind**: `website` (marketing pages), `web-app` (logged-in SaaS screens), or `ios-app`.
- **pageType** for each page, from the tool's list: `landing`, `pricing`, `about`, `contact`, `blog`, `docs`,
  `changelog`, `dashboard`, `settings`, `billing`, `profile`, `list`, `detail`, `search-results`, `inbox`, `chat`,
  `calendar`, `editor`, `notifications`, `onboarding`, `signup`, `login`, `product`, `cart`, `checkout`, `paywall`,
  `empty-state`, `error-page`, `404`, `legal`, `password-reset`. Two are easy to mix up: `product` is a software
  product's features page; a shop's product page (gallery, size picker, add to cart) is `detail` with shop words in
  the query, and a shop's catalogue is `list`.
- **The product's real job** in one line (what the user's customer does with it). The hero will show it.

## 2. Search, and look at the previews

`search_templates` with `query` written in the words such a page would contain (its sections and its subject, e.g.
"invoice dashboard with sidebar, metric cards, cash-flow chart, recent invoices table"), plus `pageType` and `kind`.
Keep `previews` on (the default): the reply carries up to 4 small images, and choosing by eye is the point of the
search. Ask for 5 to 8 hits.

Pick **one family** whose look suits the product and its audience, and say in a line why. A site, a set of app
screens or a group of new sections all come from that one family.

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

Then build:

1. Start from the fetched HTML and CSS. Keep the section order, layout, spacing, radius, type pairing and scale,
   colour roles and motion. Change the theme tokens (the `:root` variables) only to fit the brand, and change every
   block you use so they stay equal.
2. Replace all template copy, names and numbers with the user's product. Template copy is written for an invented
   product.
3. Make the hero show the product doing its job: its real interface drawn in HTML and CSS (the inbox, the schedule,
   the chart, the cart) with believable data, not a stock photo or an abstract shape. Anything laid over the mock-up
   (a floating card, a badge, a drawing) sits beside its text, never on it.
4. An app screen shows every part the brief names in its first screen: size the chart and cards so the list or
   table below them still starts above the fold.
5. Keep one accent colour and the family's display face. The strongest pages in our tests were a characterful
   serif heading with one accent and a product mock-up in the hero.
6. Every other page of a site reuses the same tokens, header, footer and button styles.

## 4. When no template is the page you need

Compose; never fall back to a generic page.

1. Choose the family by look (step 2), from the nearest page types of the right `kind`.
2. `get_template` with `family:<id>` (or `get_style`) for its tokens and `design.md`.
3. `search_components` for each part the page needs (a product page: media or card for the gallery, form for size
   and colour pickers and the buy button, tabs for details, testimonials or card for reviews), fetch the best of each
   with `get_component`, and rewrite them in the chosen family's tokens so they read as one design.
4. A part no search returns: build it from the family's own type, spacing, borders and radius, as plain HTML
   (for example `details`/`summary` for a question list).

## 5. Adding sections to a page that exists

1. Read the page first: its fonts, colour variables, radius, spacing, button and card styles.
2. `search_components` per section with `role` and the page's own look as `traits` (its background, text and
   accent hex, serif or sans headings, density). Fetch each section you add with `get_component`.
3. Rewrite the fetched code into the page's own variables and class style. The page wins: never bring a second
   palette, font, radius or background band into it, and style every link, divider and button you add as the page
   does (no browser-default blue links).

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

Close with one line naming the family and pages or components you started from, and what you changed.

## Plans, limits and refusals

Every refusal states the limit and what to do. Follow it; the numbers are on screenhawk.dev/pricing.

- **Free** gets the whole product (code, tokens, design.md) on the Free templates, a small set across websites, web
  apps and iOS apps. Other search hits come back `locked: true` with an `upgrade` link. Choose among the unlocked
  hits and never fetch a locked one (it is refused). If the best fit is locked, tell the user once, with the link from
  the reply, and build from the best unlocked family.
- **Pro and Team** open every template, with monthly and daily caps on distinct templates and components.
- A refusal that says how many seconds to wait (the per-minute burst, or the library being busy): wait that long and
  make the call once more.
- Any other refusal (a monthly or daily cap, a locked template, an account that must link Google, GitHub or
  Microsoft first): pass its text and link to the user as it is, do not repeat the call, and do not work around it
  with another account or another source. Finish with what you already fetched; if you fetched nothing, stop and say
  what the user can do.
- Spend calls on the job in hand: a page usually takes 2 to 4 calls, a five-page site 6 to 10. Re-fetching an id you
  already fetched this month costs no template. Never list or download the library in bulk: the terms forbid it.
- Previews are for choosing. Never put a preview image or a Screenhawk image URL in the build.
