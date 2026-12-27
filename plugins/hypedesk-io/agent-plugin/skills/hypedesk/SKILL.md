---
name: hypedesk
description: Find the best places to promote or launch a product and submit it to them, with HypeDesk's checked database over MCP. Use when someone wants to promote, launch or market a product, app, SaaS, AI tool or open-source project; find launch platforms, startup or AI directories, review sites, newsletters, subreddits or awesome lists; get listings, backlinks or first users; launch on Product Hunt or its alternatives; or track where a product was submitted, even if they don't mention HypeDesk.
license: CC-BY-4.0
metadata:
  author: HypeDesk
  homepage: https://hypedesk.io/
---

# Promote a product with HypeDesk

HypeDesk is a checked, daily-updated database of places to promote a product: launch platforms and
directories, review sites, maker communities, newsletters, subreddits and awesome lists on GitHub, plus
viral Shorts broken down into templates. It also tracks where each product was submitted.

## Connect

This plugin connects to HypeDesk's own MCP server, named `hypedesk`. The user signs in with their HypeDesk
account and needs nothing else: they open the MCP or connector settings of their client, choose hypedesk,
and finish signing in on the page that opens in the browser. The
[connection guide](https://hypedesk.io/connect) shows where that is in each client.

If the HypeDesk tools are missing or ask for a sign-in, help the user connect first. Never guess records.

## The workflow

1. **Access.** `get_launch_platforms_access` returns what the account includes and today's quota. Without full
   access only `whoami`, `get_launch_platforms_access` and `suggest_launch_platform` work: say so, share the
   information link it returns, and don't guess records. Part of every collection is open on
   [the HypeDesk website](https://hypedesk.io).
2. **Product.** Read the product's site and build the copy and assets once: `references/submission-kit.md`.
   `list_projects` shows saved projects; `add_project` saves a new one.
3. **Shortlist.** Search with filters (`search_launch_platforms`, `search_newsletters`, `search_subreddits`,
   `search_awesome_lists`), show the user the places that fit, and open only the ones they choose
   (`get_launch_platform`, `get_newsletter`, `get_subreddit`, `get_awesome_list`).
4. **Draft.** Follow each record's form: every required field, every limit. Mark anything unconfirmed as `[CHECK: …]`.
5. **Submit.** After the user approves the list: `references/submitting.md`.
6. **Track.** Record each place with `add_tracking` and `update_tracking`: `references/tracking.md`.

## Guides

Read the one the step needs. They are files in this skill's `references/` folder.

| Guide | For |
| --- | --- |
| `references/submission-kit.md` | copy, categories, logo and screenshots |
| `references/submitting.md` | approval, sign-ins and filling in forms |
| `references/launch-day.md` | voting launchpads such as Product Hunt |
| `references/communities.md` | Show HN, maker communities and subreddits |
| `references/newsletters.md` | pitching newsletters |
| `references/awesome-lists.md` | pull requests to awesome lists on GitHub |
| `references/review-sites.md` | G2, Capterra and similar sites |
| `references/short-form.md` | a short video from a viral pattern (`search_shorts`, `get_short`) |
| `references/badges-and-links.md` | what links and badges are worth |
| `references/tracking.md` | projects, entries, results and the weekly review |
| `references/new-places.md` | the weekly check for new places |
| `references/autopilot.md` | a daily run by rules the user approved once |

## Rules

- **The user approves submissions.** Show the list and wait for a clear yes before submitting anything.
  On autopilot, the rules they approved count as that yes.
- **The user does sign-ins, CAPTCHAs and payments.** Never type a password, get past a bot check or pay,
  whatever the autopilot budget.
- **The user posts in communities.** They post on Reddit and Show HN by hand.
- **True claims only,** from the product's site or the user. No fake reviews, no vote requests.
