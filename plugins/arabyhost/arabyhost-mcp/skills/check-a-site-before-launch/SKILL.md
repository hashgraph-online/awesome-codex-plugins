---
name: check-a-site-before-launch
description: Go through what must be right before a website is announced, with a pass or fail for each point. Covers HTTPS, www, redirects, DNS, search engine visibility, email, leftovers from the build, errors, speed and backups. Use before a launch, after moving a site to a new host or domain, or when someone asks "is my site ready?". Uses the ArabyHost MCP server when it is connected, and works by hand on any host.
---

# Check a site before launch

Give a pass or a fail for every point, with the proof beside it. "Looks fine" is not a result.

## The address

- [ ] `https://` opens with a valid certificate, on the name with `www` and without it (`check_ssl`).
- [ ] The three other forms lead to the chosen one with a single 301. Check all four: http and https, with and without `www`.
- [ ] A made-up address answers 404, not 200 and not the home page.
- [ ] DNS points to this server only, with nothing left from the old host (`get_dns_records`).

## Search engines

- [ ] No `noindex` left from the build. Look in the page's source, in the `X-Robots-Tag` header, and in WordPress under **Settings > Reading**.
- [ ] `robots.txt` does not say `Disallow: /`.
- [ ] Every page has its own title and description, and its canonical link carries the real domain, not the staging one.
- [ ] The sitemap opens and lists the real addresses.
- [ ] After a move: the old addresses redirect to the matching new pages, not all to the home page.

## What visitors do

- [ ] Send the contact form and see the message arrive in a real inbox.
- [ ] In a shop: one full order on a phone, from the product to the confirmation email. Then cancel it.
- [ ] Open the site on a phone. No sideways scrolling, and the menu opens and closes.
- [ ] The privacy and refund pages exist if the site collects data or sells.

## Leftovers

- [ ] No "coming soon" plugin, and no folder still locked with a password (`list_protection`).
- [ ] No backup archives, database dumps, PHP information pages or setup folders in the web folder (`list_files`).
- [ ] The browser is refused the site's settings file and its version control folder.
- [ ] PHP errors are not shown to visitors, and debug mode is off.
- [ ] Sample posts, demo products and the default admin user are gone.
- [ ] No links to the staging address. Search the source for it.

## Behind it

- [ ] No new lines in the error log after clicking through the site (`read_error_log`).
- [ ] There is free disk space, and a backup exists from today (`get_usage`).
- [ ] SPF, DKIM and DMARC are in place, so order mail is not marked as spam (`check_email_setup`). A missing DMARC record is a fail, even when the other two pass. By hand: look up the TXT record of the name `_dmarc` under the domain with any DNS lookup page.
- [ ] The person knows where the domain is registered, and when it and the hosting renew.

## Report

List the failures first, the most harmful at the top, each with its fix. Offer to make the fixes, and change nothing before a yes. After fixing, check that point again.
