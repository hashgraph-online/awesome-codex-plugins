---
name: site-building
description: Build a static website for Spaicely that is easy to find, share and use, with sitemap.xml, robots.txt, llms.txt, link previews for social media, structured data and icons. Use whenever you build or rework a site that will be hosted on Spaicely, also when you move an existing site (WordPress, Wix, Squarespace) to Spaicely.
---

# Building a site that people and machines can find

Spaicely hosts what you upload, as it is. Whatever a good site needs beyond its pages, you make yourself. This list is what we expect of every site; after each publish, `sites.versions` shows a report whose `hints` say what is still missing, each with a `fix`.

## Ask first

- **The domain.** Sitemaps, canonical links and link previews need full addresses such as `https://harpersbakery.co.uk/about/`. Use the domain connected to the site (`account.whoami`, `domains.status`). No domain yet? Ask which it will be, and use that.
- **Languages.** One language, or several in folders (`/`, `/en/`, `/de/`).
- **The facts.** Name, what the business does, address, phone, opening hours, social media accounts. They go into the pages and into the structured data. Never make up an address, opening hours or reviews.

## Files at the root

| File | What it is for |
| --- | --- |
| `index.html` | The home page. Every other page is a folder with its own `index.html` (`/about/index.html`), linked as `/about/`. |
| `404.html` | For addresses that do not exist, in the style and language of the site, with a link home. |
| `robots.txt` | Lets everyone in and names the sitemap. |
| `sitemap.xml` | Every page that should be found, by full URL. |
| `llms.txt` | A short summary of the site in Markdown for AIs, following https://llmstxt.org. |
| `favicon.ico`, `icon.svg`, `apple-touch-icon.png` | The icon in tabs, bookmarks and on phones (apple-touch-icon is 180x180). |
| `site.webmanifest` | Name, colours and icons (192 and 512 px) when someone adds the site to their home screen. |
| `og.jpg` | The picture for link previews, 1200x630, under 300 KB. A page can have its own. |

If `robots.txt`, `sitemap.xml` or `llms.txt` is missing, Spaicely makes a plain one from the pages when publishing (the sitemap only once a domain is connected) and `sites.versions` reports `made_robots_txt`, `made_sitemap` or `made_llms_txt`. That is a safety net: make them yourself, and your file always wins.

For parts many sites need (a cookie notice, forms that stay on the page, videos and maps that load only after a click) there are building blocks: `blocks.list` names them, `blocks.get` gives one with its files, an HTML snippet and notes. Use them instead of writing the same yourself. Pass a block's `deploy_files` along in `sites.deploy`: Spaicely fetches the files and the site gets its own copy on its own domain. Without MCP they are at https://spaicely.com/blocks/index.json.

`robots.txt`:

```
User-agent: *
Allow: /

Sitemap: https://harpersbakery.co.uk/sitemap.xml
```

`sitemap.xml`, with `lastmod` the date the page last really changed:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://harpersbakery.co.uk/</loc><lastmod>2026-10-26</lastmod></url>
  <url><loc>https://harpersbakery.co.uk/about/</loc><lastmod>2026-10-26</lastmod></url>
</urlset>
```

Leave out `404.html` and pages marked `noindex`. Update the sitemap whenever you add or remove a page.

`llms.txt`:

```markdown
# Harper's Bakery

> Bakery in York since 1952: bread, pastry and cakes to order. Open Tuesday to Saturday.

- [About us](https://harpersbakery.co.uk/about/): the family and how we bake
- [Cakes to order](https://harpersbakery.co.uk/cakes/): prices and how to order
- [Contact](https://harpersbakery.co.uk/contact/): address, opening hours, phone
```

## The head of every page

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Cakes to order | Harper's Bakery</title>
  <meta name="description" content="Birthday, wedding or just because: order your cake two days ahead. Collect in York.">
  <link rel="canonical" href="https://harpersbakery.co.uk/cakes/">

  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Harper's Bakery">
  <meta property="og:title" content="Cakes to order">
  <meta property="og:description" content="Order your cake two days ahead.">
  <meta property="og:url" content="https://harpersbakery.co.uk/cakes/">
  <meta property="og:image" content="https://harpersbakery.co.uk/og.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:locale" content="en_GB">
  <meta name="twitter:card" content="summary_large_image">

  <link rel="icon" href="/favicon.ico" sizes="32x32">
  <link rel="icon" href="/icon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="manifest" href="/site.webmanifest">
  <meta name="theme-color" content="#7a3e1d">
  <link rel="alternate" type="text/markdown" href="/llms.txt">
</head>
```

- Every page has its own title (about 50 to 60 characters, the subject first, the site name last) and its own description (about 120 to 160 characters, written for a person deciding whether to click).
- `canonical`, `og:url`, `og:image` and sitemap entries always use the full `https://` address on the customer's domain, with the same trailing slash as the links.
- A page that should not show up in search results (a thank-you page after a form) gets `<meta name="robots" content="noindex">` and stays out of the sitemap.

## Structured data

Describe the business in JSON-LD on the home page, so search engines can show the address, opening hours and logo. Pick the most precise type from https://schema.org (`Bakery`, `Restaurant`, `Dentist`, `LocalBusiness`, or `Organization` without a shop front), and add `WebSite`:

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Bakery",
      "@id": "https://harpersbakery.co.uk/#business",
      "name": "Harper's Bakery",
      "url": "https://harpersbakery.co.uk/",
      "logo": "https://harpersbakery.co.uk/icon-512.png",
      "image": "https://harpersbakery.co.uk/og.jpg",
      "telephone": "+44 1904 123456",
      "address": { "@type": "PostalAddress", "streetAddress": "7 Granary Lane", "postalCode": "YO1 8XN", "addressLocality": "York", "addressCountry": "GB" },
      "openingHoursSpecification": [
        { "@type": "OpeningHoursSpecification", "dayOfWeek": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "opens": "08:00", "closes": "17:00" }
      ],
      "sameAs": ["https://www.instagram.com/harpersbakery", "https://www.facebook.com/harpersbakery"]
    },
    { "@type": "WebSite", "@id": "https://harpersbakery.co.uk/#website", "url": "https://harpersbakery.co.uk/", "name": "Harper's Bakery", "inLanguage": "en" }
  ]
}
</script>
```

Blog posts get `Article` (with `datePublished` and `author`), products `Product` with `offers`, events `Event`. Only mark up what the visitor can also read on the page. The building block `faq` has FAQPage data in its snippet, and `hours` gives an opening-hours table that also says whether the place is open now; keep that table and `openingHoursSpecification` the same.

## Redirects

When the site comes from another platform, or an address changes, send the old addresses on in a file `_redirects` at the root. One line per redirect:

```
# old              new                                status (default 301)
/about-us.php      /about-us/
/blog/*            /news/
/shop              https://shop.example.com/          302
```

- A path ending in `/*` sends everything below it to the same target.
- The target is a path on the same site or a full https address.
- 301 for permanent (search engines then take over the new address), 302 or 307 for temporary.
- The CDN holds 50 rules per site and we use a few ourselves; redirects to the same target and status share a rule (about four per rule). What does not fit comes back as the hint redirect_no_room, so send old addresses to a handful of pages, or a whole folder with `/folder/*`. The redirect wins over a file at the same path.
- The file itself is not published. A line that is wrong shows up with its line number in the hints of the version.

Status **200** is a rewrite: the visitor keeps the address and gets the target file, but only where no file of that name exists. For clean addresses and for an app that runs on one page:

```
/app/*     /app/index.html   200
/*         /index.html       200
```

The target of a rewrite is always a path on the same site. A fallback for every address (`/*`) makes the whole site come through Spaicely instead of straight from the CDN storage, which is slightly slower on the first visit; use it only for a single-page app.

## Response headers

Security headers, caching and CORS go in a file `_headers` at the root: a path on a line of its own, its headers indented below.

```
/*
  X-Frame-Options: DENY
  Strict-Transport-Security: max-age=31536000
  Referrer-Policy: strict-origin-when-cross-origin
/fonts/*
  Access-Control-Allow-Origin: *
/assets/*
  Cache-Control: public, max-age=604800
```

**In a folder.** `_redirects` and `_headers` may also sit in any folder, as with `.htaccess`. Paths and targets then count from that folder: `/old /new` in `blog/_redirects` sends `/blog/old` to `/blog/new`, and `/*` in `blog/_headers` is that folder with everything below it. Such a file cannot touch an address outside its folder. The root goes first, a path a file higher up already has stays there, and the limits count for the whole site. Use it when a folder has its own rules, or when the person's role only reaches that folder.

- At most 20 paths and 15 headers per path; `/*` is the whole site.
- Headers that would break the answer (Set-Cookie, Content-Type, Content-Length, Location, ...) are refused, with the line in the hints of the version.
- Do not set a long Cache-Control on HTML: pages must stay fresh after a publish.

## Pages that go live later, and a list that keeps itself

A blog post, an announcement or a page for a launch can go along with a version now and come out by itself later. Put the time in the head of that page:

```html
<meta name="spaicely:publish-at" content="2026-11-20T09:00+01:00">
```

- Until that time the page is not online (visitors get the 404), and it is left out of every list, of feed.xml, of sitemap.xml and of llms.txt. At the time it comes out, within a minute or two, and those files are brought up to date along with it. No second publish is needed.
- Give the time with its offset (`+01:00`, `Z`). A time without one counts as Amsterdam time. A time we cannot read keeps the page back too, with a hint saying why.
- The hints of the version name each waiting page and its time; sites.versions gives `scheduled` in the report and `next_page_at`.
- A suggestion preview (`_preview/`) shows waiting pages already, so the person can read the post before it is out.

**A list of the pages in a folder.** On the overview page, write one example item between two markers. Spaicely repeats it for every page in that folder that is out, newest first, and removes the markers:

```html
<!-- spaicely:list blog/ limit=10 -->
<article>
  <a data-field="url"><h2 data-field="title">Example title</h2></a>
  <time data-field="date"></time>
  <p data-field="description">Example summary</p>
  <img data-field="image" alt="">
</article>
<!-- /spaicely:list -->
```

- The folder comes first (`/` for the whole site), then optionally `limit=` (default 20, at most 200) and `order=oldest`.
- Fields: `url` (the `href` on an `<a>`, else the text), `title` (og:title, else `<title>`), `description` (meta description, else og:description), `image` (og:image, as `src` with the title as alt), `date` (publish-at, else article:published_time, else the first `<time datetime>` on the page; written out in the language of the page, `data-format="%d-%m-%Y"` for your own). An element whose field is empty is left out, so a post without an image gets no empty `<img>`. Any `<a data-link>` in the item gets the address of the page.
- Left out of the list: the folder's own index.html, 404.html, pages with a list of their own, pages with `noindex`, and pages that wait.
- Style the item as part of the site; the example text in it is never shown.
- With a connected domain, the folder also gets an RSS feed at `blog/feed.xml` (50 newest), and the list page a `<link rel="alternate" type="application/rss+xml">` to it. A feed.xml of your own at that path wins.
- So never add a new post to the overview or sitemap by hand: put the page in the folder, with its title, description, og:image and, if it should wait, its publish-at.

## More than one language

- One folder per language, each page with `lang` set and the same structure.
- Every version of a page lists all versions, itself included, plus `x-default`:

```html
<link rel="alternate" hreflang="en" href="https://harpersbakery.co.uk/cakes/">
<link rel="alternate" hreflang="fr" href="https://harpersbakery.co.uk/fr/gateaux/">
<link rel="alternate" hreflang="x-default" href="https://harpersbakery.co.uk/cakes/">
```

- A visible language switch with links, never an automatic redirect on the browser language. The building block `language` does this, and offers the visitor's language once.
- `og:locale` per language; the sitemap lists every version.

## Fast, readable, usable

- Semantic HTML: `header`, `nav`, `main`, `footer`, one `h1` per page, headings in order.
- Every `img` has `alt` (empty, `alt=""`, for decoration) and `width` and `height`. Images below the first screen get `loading="lazy"`. Use WebP or AVIF and size photos to how they are shown, at most twice that for sharp screens.
- Little JavaScript; the site should work without it. No frameworks for a site of a few pages.
- A menu that folds behind a button on a phone: use the building block `nav`.
- Fonts on the site itself (`.woff2`, `font-display: swap`), not from Google Fonts' servers: loading them from Google sends the visitor's IP address to Google, for which a German court awarded damages in 2022.
- Enough contrast, visible focus, links that say where they go, a phone number as `tel:` link, an address with a link to a map.
- Spaicely already minifies HTML, CSS and JavaScript and recompresses JPEG and PNG on publish. It does not convert images to other formats.
- Browsers keep CSS, JavaScript, images and fonts for a day. When you change such a file, give it a new name (`style.v2.css`) and update the links, so visitors see the change at once. HTML is always fetched fresh.

## Forms

A static site can still take messages and signups. Spaicely handles them on `https://scripts.spaicely.com`; do not use a form service elsewhere.

1. **Choose the kind.** `contact` mails every message to one address; `signup` keeps a list (newsletter, waiting list) with double opt-in: the visitor gets a mail and is only on the list after clicking the link in it.
2. **Switch it on** with `scripts.enable`: `site_id`, `kind`, `name` (what the person calls it), and where it fits `locale` (language of the mails and of our pages), `subject`, `recipient`, `success_url` and, for signup, `confirmed_url`. Without `recipient` a contact form mails the person who set it up. Any other address first gets a mail to confirm; until then the form has status `waiting_for_recipient` and sends nothing, so tell the person to look in that inbox.
3. **Put the `html` from the answer in a page as it is**, then style it with the site's CSS. It looks like this:

```html
<form action="https://scripts.spaicely.com/f/k3v9q2x7m1c8b4n6r0td" method="post">
  <input type="text" name="_hp" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px">
  <label>Naam <input name="name" required></label>
  <label>E-mailadres <input type="email" name="email" required></label>
  <label>Bericht <textarea name="message" rows="6" required></textarea></label>
  <button type="submit">Versturen</button>
</form>
```

   Keep `action`, `method` and the hidden `_hp` field (it catches bots). You may add fields, such as `phone` or `subject`, with any name that does not start with `_`; they all end up in the mail. The field `email` becomes the reply address, so replying goes straight to the visitor. Keep a visible `label` for every field. If spam comes in anyway, set `captcha: true` with `scripts.configure`: the visitor's browser first solves a small puzzle from Spaicely (about a second, no cookie, no other party), and the `html` then ends with `<script src="https://scripts.spaicely.com/pow.js" defer></script>`; keep it in the page. A message with three links or more, a link in a name field, or text in another script still goes through, with [Possible spam] before the subject.
4. **Make the thank-you pages.** `success_url` (after sending) and `confirmed_url` (after confirming a signup) are pages on the site itself, full `https://` addresses on its own domain, with `noindex` and outside the sitemap. Without them the visitor sees a plain page of ours in the form's language with a link back.
5. **Or stay on the page** with the building block `forms` (`blocks.get`, `name: "forms"`): `forms.js` and `forms.css` in the site, `<script src="/forms.js" defer></script>` before `</body>`. It sends every form that posts to Spaicely without leaving the page and shows the texts you put on the form: `data-success`, `data-error`, `data-sending`, and `data-code` before a coupon code, in the language of the page. Or `data-success-url` for a thank-you page. A download with `delivery: "direct"` starts at once; a paid form or donation goes on to Stripe. Writing it yourself works too: post with `fetch` and `Accept: application/json`; the answer is `{"ok": true}`, or `{"ok": false, "error": ...}` with `origin_not_allowed`, `form_inactive`, `invalid`, `not_verified`, `rate_limited` or `failed`. Without JavaScript the plain form keeps working.

**A download in exchange for details** (a guide, white paper or price list): use `kind: "download"`.

- Put the file in the site under `_private/`, such as `_private/guide.pdf`, and publish it with the rest. Everything under `_private/` stays off the CDN, so it cannot be fetched from the site; only the form gives it.
- `scripts.enable` with `kind: "download"`, `file_path: "_private/guide.pdf"` and optionally `recipient`. What the visitor fills in goes to that recipient by mail, as with `contact`. The HTML has name, email and company; add fields if the person wants to know more.
- `delivery: "mail"` (the default) sends the download link to the address filled in, so the details are real; say on the thank-you page that the link is in the mail. `delivery: "direct"` starts the download at once; with `fetch` you get `{"ok": true, "download_url": ...}`, then set `location.href = answer.download_url`.
- A link works for 7 days (direct: an hour) and at most 5 times. While the file is not in the live version, the status is `waiting_for_file` and the form gives an error.

**A discount code in exchange for an email address**: use `kind: "coupon"`.

- One code for everyone: `coupon_code: "WELCOME10"`. A unique code per visitor: `coupon_codes: ["HARPER-001", ...]` (create them in the shop or till first; up to 1000 per call, add more later with `scripts.configure`, `clear_coupons: true` removes the codes not given out yet).
- The recipient gets by mail what the visitor filled in and which code they got, and a notice when 10 codes are left and when they ran out. Without codes the status is `waiting_for_codes`.
- `delivery: "mail"` (the default) sends the code to the address filled in. `delivery: "direct"` works only with codes everyone gets; with `fetch` you get `{"ok": true, "code": ...}` to show on the page.
- Codes with a period: `dated_codes: [{"code": "WEEK45", "valid_from": "2026-11-03", "valid_until": "2026-11-09", "shared": true}]`. With `shared: true` everyone who asks during that period gets the same code (a code per week or per campaign); without it each code goes out once and the mail says until when it is valid. Dates without a time are whole days in Dutch time. Order: first a shared code valid now, then the unique codes, then `coupon_code`.

**Paying for a download or code**: give a download or coupon form `price_cents` (including VAT, at least 50). The visitor pays through Stripe to the owner of the site, as in the web shop: Shop plan, a connected Stripe account and 2% commission. After paying, the link or code goes to the buyer by mail and the details to the recipient.

- The form then posts to `https://app.spaicely.com/forms/<form_id>/checkout`; use the new `html` from the answer. A plain form goes on to Stripe; with `fetch` (JSON) you get `{"url": ...}` to open.
- Keep the required checkbox `start_now`: the buyer wants it right away and so gives up the right of withdrawal for digital content. Without it the checkout refuses.
- While something is missing, the status says what: `waiting_for_plan`, `waiting_for_billing_details` or `waiting_for_stripe` (then give the person `connect_url`). `price_cents: 0` makes the form free again.
- The owner is the seller. Put the company details, the price incl. VAT and a page on delivery and withdrawal on the site, as for the web shop.

**Donations**: `kind: "donation"` works on every plan. The visitor picks an amount button or types an amount and pays through Stripe to the owner's own account (connected once, 2% commission). The donor gets a thank-you mail, the recipient a mail per donation.

- `donation_amounts` in cents for the buttons (default 10, 25 and 50 euros), `donation_min_cents` and `donation_max_cents` for the range, `goal_cents` for a goal and `ends_at` for the last day (after it the form takes nothing more). There is no withdrawal checkbox: nothing is delivered.
- The form posts `amount` (a button) or `amount_other` (typed), `name`, `email`, `message` and `show_name`. Only with `show_name` do name and message appear in the progress.
- For a progress bar: `fetch(progress_url)` gives `{"raised_cents", "donors", "goal_cents", "ends_at", "open", "donations": [{"name", "message", "at"}]}`, open to any origin and fresh within a minute. Show the bar as a percentage of `goal_cents`, and say clearly on the page what the money is for and that it goes to the owner also when the goal is not reached. The building block `donation` does this already: put the `progress_url` in `data-donation` and the texts in the language of the page.
- Not for investments, loans or rewards in money; that needs a licence. Gifts in return (a mention, a postcard) are fine.

**Polls**: `kind: "poll"` with `question` and `poll_options` (2 to 12 answers) asks visitors a question with buttons. One vote per browser; voting again changes the vote. `poll_multiple: true` allows more answers, `poll_results` sets who sees the results (`always`, `after_vote`, `after_end`, or `owner`: only in the dashboard and `scripts.list`), `ends_at` closes the poll.

- Put the `html` from the answer in the page and add the building block `poll` (`blocks.get poll`): it votes and shows the results as bars. Put the texts (`data-votes`, `data-thanks`, ...) in the language of the page.
- An answer you leave unchanged in `scripts.configure` keeps its votes.

Good to know:

- A form only accepts posts from the site's connected domain (and its www). On a preview or a local copy it answers `origin_not_allowed`; test it once the domain is live.
- Limits: 10 posts per visitor per 10 minutes, 100 per form per hour, and 3 signups per address per hour.
- Mail comes from `no-reply@spaicely.com` with the site name as sender.
- `scripts.list` shows the forms of a site with their status and the HTML again; `scripts.configure` changes texts, recipient or pages, or switches a form off with `enabled: false`.
- `scripts.subscribers` lists the confirmed signups, each with an `unsubscribe_url`. Every mail sent to the list must carry that link.
- Mention the form in the privacy page: what is collected, that Spaicely handles it, and how long it is kept.
- Sessions and a shopping cart need no server: keep them in the browser with `localStorage`.

## Web shop

On the Shop plan a site sells by itself. The buyer pays through Stripe Checkout, straight to the owner; Spaicely keeps 2% commission. No shop system is needed: the products are in one file.

1. **Link Stripe.** The account owner links their own Stripe account once. `shop.setup` gives the `connect_url` for that; send the person there. Until that is done the status is `waiting_for_stripe`.
2. **Products in `data/products.json`.** Prices in cents, including VAT. `id` is unique and does not change; `active: false` takes a product off sale without removing it. Without `shipping` Checkout asks no address (services, digital products). Spaicely reads only `id`, `name`, `price`, `image`, `active` and `variants`; every other key (description, colours, material, related products, categories) is the site's own, so put in whatever the pages need.

```json
{
  "products": [
    { "id": "mug-blue", "name": "Blue mug", "price": 1495, "image": "/img/mug-blue.jpg", "description": "Hand thrown, 300 ml" },
    { "id": "plate", "name": "Plate", "price": 2000 }
  ],
  "shipping": [
    { "id": "uk", "name": "Shipping in the UK", "price": 495, "countries": ["GB"] }
  ]
}
```

Sizes and colours are **variants**: each variant has its own `id`, and that is what the buyer buys; `options` describe it, and `price`, `image` or `name` only when they differ from the product (otherwise the name becomes "Shirt (M / blue)"). A product with variants is not bought by its own id. A large catalog goes in **parts**: `parts` in `data/products.json` lists more files, each `{ "products": [...] }` and at most 20 MB, and an id appears only once across all files. A shop sells up to 500 products (variants do not count). Pages then never load the whole catalog: `items_url` from `shop.setup` gives the name, price and stock of only the ids a page needs.

```json
{
  "parts": ["data/products/shirts.json", "data/products/mugs.json"],
  "shipping": [ { "id": "uk", "name": "...", "price": 495, "countries": ["GB"] } ]
}
```

```json
{ "products": [
  { "id": "shirt", "name": "Shirt", "price": 2500, "image": "/img/shirt.jpg", "material": "...", "related": ["mug-blue"],
    "variants": [
      { "id": "shirt-m-blue", "options": { "size": "M", "colour": "blue" } },
      { "id": "shirt-xl-blue", "options": { "size": "XL", "colour": "blue" }, "price": 2700 }
    ] }
] }
```

3. **Publish and switch on** with `shop.setup` (`site_id`, and where it fits `success_url`, `cancel_url` on the site's own domain, `notify_email`). The answer gives the status, what is still missing (`problems`), the `endpoint` and a `snippet`: a buy button as a plain form. **Try it first** with `test_mode: true`: the shop then works without Stripe. Checkout goes to a Spaicely test page where the tester picks whether the payment succeeds, is cancelled or fails; stock, order mails (subject TEST) and thank-you pages work for real, nothing is paid and test orders go after 7 days. Set `test_mode: false` for real orders.
4. **A cart**: use the building block `cart` (buttons with `data-cart-add`, a counter, the cart with a shipping choice and checkout; names, prices and stock through `items_url`, only for the ids on the page, and the counts update by themselves when someone else checks out or the owner changes stock; with `cart_hold` in `shop.setup` (`low` only when stock is low, or `always`) the cart holds the items for `cart_hold_minutes` as soon as they go in, and the block takes them out when the time is up; for a size or colour the button takes the variant's id from a select with `data-cart-from`). Or write it yourself: keep it in the browser (`localStorage`) and send it with `fetch`; the answer is `{"url": ...}` to go to Stripe, or `{"error": ..., "message": ...}` with a text for the visitor:

```html
<script>
  async function checkout(items, shipping) {
    const response = await fetch("https://app.spaicely.com/shop/SHOP_ID/checkout", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items, shipping })
    });
    const answer = await response.json();
    if (answer.url) location.href = answer.url; else alert(answer.message);
  }
  // checkout([{ id: "mug-blue", quantity: 2 }], "uk")
</script>
```

Good to know:

- Prices always come from the live `data/products.json`, never from the page. When you change a price, publish the pages that show it too.
- **Stock** is kept by Spaicely, not in the products file: `shop.stock` sets it per id (`set` with `quantity` and optionally `alert_at`, `add` for a delivery or a count), and the owner can do the same on the shop page or with a CSV. An id without stock never runs out. Checkout holds the items for 30 minutes; paying takes them off, an expired checkout gives them back. When something has run out, checkout refuses with `out_of_stock` and `available`; the `cart` block shows it. The owner gets a mail when an id comes down to `alert_at` and when it is sold out.
- **The owner changes products too**, on the shop's Products page: colours and sizes, pictures and videos, an old price, search texts, an Excel file down and up. That page writes to the same products file and keeps every key it does not know, so read the file with `sites.files.get` before you change it and leave alone what you do not recognise. Next to the keys above it uses `description`, `compare_price`, `category`, `vendor`, `tags`, `barcode`, `weight` (grams), `seo` (`title`, `description`), `media` (`[{type, src, srcset, width, height, poster, alt}]`, type `image`, `video` or `embed`) and `options` (`[{name, kind: "color", values: [{value, color, image}]}]`).
- **Pictures and videos of products**: `shop.media` with `add: [{source_url, alt}]` fetches them into `_media/`, outside the versions, and answers with an `entry` for `media`. A picture becomes WebP in three widths; a video must be MP4 or WebM. YouTube and Vimeo need no upload: `{"type": "embed", "src": url}`.
- **Purchase prices and supplier notes** go in `_private/shop.json` (`{"items": {"<id>": {"cost": 650, "supplier": "...", "supplier_code": "...", "note": "..."}}}`), never in the products file: visitors can read that one, and `_private/` never reaches the CDN.
- **An overview and product pages**: the building block `catalog` draws a grid with search, filter and sort, and a product page with gallery, video and colour and size pickers, from the products file. Use it with `cart`.
- Ordering only works from the site's connected domain (and www) or its address; up to 50 lines, 1 to 99 of each product.
- The owner gets a mail for every paid order with the products and the delivery address; `shop.orders` lists the orders. Spaicely mails the buyer an order confirmation on behalf of the shop, in the shop's language: what was bought, the total, the seller (name and address of the owner's account) and the pages in `terms_url` and `returns_url`. A seller must confirm an order with the terms and how to cancel, so make those pages and set them with `shop.setup`; `notes` lists `no_terms_url` or `no_returns_url` while they are missing. A shop that confirms orders itself sets `confirm_to_buyer: false`. Sent it? `shop.orders.ship` marks an order as sent, with carrier and tracking code, and mails the buyer on behalf of the shop; `shop.orders` filters on `to_ship`. The owner makes refunds in their Stripe dashboard: the order shows them and the share of the commission goes back. `invoice_buyers: true` has Stripe send the buyer an invoice in the seller's name, `promotion_codes: true` adds a field for discount codes from the owner's Stripe dashboard to checkout. The prompt `open_shop` walks through the whole setup.
- Make a thank-you page (`success_url`, `noindex`) and say on the privacy page that Stripe handles the payment.
- The owner is the seller. Make a page with the person about delivery, shipping costs, returns and the 14-day right of withdrawal for consumers (with the model form), plus the business details (name, address, registration and VAT number), and link it in the footer and at checkout. The owner refunds in their Stripe dashboard; Spaicely's commission is not returned then.

## Moving an existing site (WordPress and others)

A person who has a site elsewhere can have you rebuild it here: the same pages and addresses, as plain fast HTML, without plugins or updates. Only move a site the person owns or may move.

1. **Take stock.** Read the sitemap (`/wp-sitemap.xml`, `/sitemap_index.xml` or `/sitemap.xml`). On WordPress the REST API usually gives everything: `/wp-json/wp/v2/pages?per_page=100`, `/posts`, `/media` and `/categories` (page through with `&page=2`). Per page you get `link`, `title`, `content.rendered` and, with Yoast or Rank Math, `yoast_head_json` with the title and description for search engines. Is the API switched off, then read the pages themselves, or ask the person for an export (WordPress: Tools > Export, an XML file). Make a list of every address and show it to the person before you build.
2. **Rebuild, do not copy.** Take the text, headings, images and links from each page and write clean HTML in a theme in the style of the old site (or a new style, if the person wants one). Leave out shortcodes, page-builder markup, plugin scripts and tracking. Keep each page's title and description.
3. **Images.** Pass the files from `wp-content/uploads/` as `source_url` in `sites.deploy` (at most 20 per call); Spaicely fetches and shrinks them. Take the original, not a thumbnail, and keep the alt texts.
4. **Keep the addresses.** `/about-us/` becomes `about-us/index.html`, so links and search results keep working. What does change goes in `_redirects` with 301 (see Redirects). WordPress addresses that no longer exist (`/category/*`, `/tag/*`, `/author/*`, `/feed/`, `/?p=123`) go to the nearest page.
5. **What a plugin did.** Contact forms (Contact Form 7, WPForms, Gravity Forms) become a contact form, a newsletter becomes a signup form (see Forms). WooCommerce becomes a web shop on the Shop plan (see Web shop). A blog becomes a page per post plus an overview page. Comments, search and logins do not come along: say so, and keep existing comments as text if the person wants that.
6. **Show it before switching.** Publish, and let the person check the site at its own address (`https://<label>.spaicely.site`, once the hosting is paid). Go over it with the prompt `launch_check`.
7. **Then the domain.** `sites.domains.connect` reads the domain's current DNS records and takes over the ones the person keeps, mail (MX, SPF, DKIM) in particular, so mail keeps working. Only after the site works on its own domain can the old hosting be cancelled. The domain itself can move to Spaicely too, with `domains.transfer`, but it does not have to.

## Privacy and cookies

- A privacy page whenever the site collects anything: what, why, how long, who to ask. Business sites in the EU also show the company name, address, chamber of commerce and VAT number (in Germany and Austria on an `Impressum` page).
- No tracking without consent. Analytics, advertising pixels and embedded videos, maps and social media posts that set cookies may load only after the visitor agrees, and refusing must be as easy as accepting. Where you can, avoid the need: a video thumbnail that loads the player on click, a link to the map instead of an embed.

### Analytics and other tags

Ask first whether the person needs them. `sites.stats` already gives visitors, page views, sources, countries and devices per day without cookies, and the owner sees them as a chart in the dashboard; for most small sites that is enough. If they want Google Analytics, Google Tag Manager, a Meta, LinkedIn or TikTok pixel, Hotjar or Clarity, ask for the ID (`G-...`, `GTM-...`, the pixel number); never make one up.

Spaicely does not add anything to your pages. A static site has no shared template, so:

- A tag goes on **every** page, `404.html` included, in the same place. When you add a page later, copy it along.
- Every tag waits for consent: write it as `<script type="text/plain" data-consent>`. Browsers skip such a script; `consent.js` below turns it on once the visitor accepts. Leave out the `<noscript>` image or iframe that some snippets include: it would load without consent.
- With Google Tag Manager only the container waits for consent; tags inside it then load after it.

Google Analytics, in the `<head>` of every page:

```html
<script type="text/plain" data-consent async src="https://www.googletagmanager.com/gtag/js?id=G-XXXXXXXXXX"></script>
<script type="text/plain" data-consent>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-XXXXXXXXXX');
</script>
```

A Meta, LinkedIn or other pixel: its own snippet, with the opening `<script>` changed to `<script type="text/plain" data-consent>`.

Before `</body>` of every page, with texts in the language of the page:

```html
<script src="/consent.js" defer
  data-message="We use cookies to see how the site is used."
  data-accept="Accept" data-reject="Reject"
  data-privacy="/privacy/" data-privacy-label="Privacy"></script>
```

In the footer, so a visitor can change their mind: `<button type="button" data-consent-open>Cookie settings</button>`.

`consent.js` and `consent.css` are the building block `consent`; do not write them yourself. Get it with `blocks.get` (`name: "consent"`) and pass its `deploy_files` along in `sites.deploy`, or put `{ "path": "consent.js", "source_url": "https://spaicely.com/blocks/consent/v1/consent.js" }` in the file list, and `consent.css` likewise. Put `<link rel="stylesheet" href="/consent.css">` in the `<head>` of every page. The block keeps the choice in the visitor's browser, loads the waiting tags after Accept, loads nothing after Reject, and reloads the page when someone withdraws consent. Both buttons look equally important; change the colours with `--consent-bg` and `--consent-ink` in the site's CSS.

Name every tag on the privacy page: which service, what for, and that it loads only after consent. After publishing, `sites.versions` reports `tracking_without_consent` for a tracker that loads straight away, and `tag_missing_on_page` for a page that lacks a tag the other pages carry.

### Videos and maps

A plain YouTube or Google Maps iframe loads Google as soon as the page opens, without consent. Use the building block `embeds`: the video or map loads only when the visitor clicks its button, and until then nothing reaches YouTube, Vimeo, Google or OpenStreetMap. `data-embed` is `youtube`, `vimeo`, `map` (OpenStreetMap, with `data-lat`, `data-lon`, `data-zoom`) or `google-map` (with `data-query`). Set `data-title`, `data-button` and `data-note` (where it comes from) in the language of the page, and keep a plain link in the box for visitors without JavaScript. Do not use a YouTube thumbnail as the picture: that loads Google too; `data-poster` with a picture of the site's own is fine.

A video of your own needs no YouTube: put the MP4 in the site like any other file (at most 100 MB a file, and a whole version at most 500 MB) and show it with `<video controls preload="metadata" poster="/img/clip.jpg" width="1280" height="720">` with a `<source src="/video/clip.mp4" type="video/mp4">` inside. Send it by `source_url` or `sites.upload_url`, never as base64. Spaicely moves the index of an MP4 to the front when it publishes, so it starts playing before it has fully loaded and the visitor can skip ahead; nothing is encoded again, so keep it small yourself: H.264 at the size it is shown, a few minutes at most. It loads from the site's own domain, so it needs no consent. For long films a video platform is still the better place.

## After it is live

- Every paid site is also at an address of its own, `https://<label>.spaicely.site` (`address` in `account.whoami` and `sites.versions`; `address_live` says whether it works). It works once the hosting is paid and a version is live, also without a connected domain: useful to show the site before the domain is ready. Search engines get noindex there, so canonical links and the sitemap keep pointing at the site's own domain.
- Read the `hints` in `sites.versions` and fix what applies.
- Suggest that the person adds the domain to Google Search Console and Bing Webmaster Tools and submits the sitemap there. Both verify a domain with a TXT record, which you can set with `domains.dns.update`.
- After a big change, update `lastmod` in the sitemap for the pages that changed.

## More

- Uploading, publishing and rolling back, changing one block of a page, putting the site on its domain, DNS, mail forwarding, people and roles, the hosting plan: the skill `site-management`, https://spaicely.com/skills/en/site-management/SKILL.md.
- Every tool, parameter and HTTP endpoint: https://spaicely.com/developers/, and for AIs https://spaicely.com/llms-full.txt.
- A tool named there that is not in your list means your list is old: ask the person to reconnect the Spaicely connector, which loads the current one.
