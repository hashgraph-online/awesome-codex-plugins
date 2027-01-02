# Badges and links

Every HypeDesk record says what link a live listing gives the product and what badge rules apply.
This guide is how to use those two fields honestly: what each link is worth, when a badge is worth
adding, and how to stay on the right side of search engines' spam rules.

## What each link type means

| `link.type` | What it means for the product |
| --- | --- |
| `dofollow` | A normal link. Search engines may count it as a vote for the product, and it counts toward the product's Domain Rating by Ahrefs. Worth most when the platform is relevant and trusted. |
| `nofollow` (also `ugc`, `sponsored`) | A hint not to count the link. It still sends visitors and makes the product findable; it rarely moves rankings. |
| `redirect` | The link goes through the platform's own redirect. Visitors arrive; search engines usually pass nothing. |
| `none` | No link at all, only a mention. Still useful for people who search the platform. |
| `conditional` | Dofollow only under a condition, named in `link.condition` (a badge, a paid plan, a number of votes). |

Listings and mentions on trusted pages also help AI assistants find and describe the product when
people ask them for tools: they read the same pages. That helps, but it is never a promise: don't
present it to the user as one.

The record's link type was read on a real listing (`link.evidence_url`). After the product's listing
goes live, read the `rel` on the real link yourself and record it as `link_seen` on the tracking entry.
If it differs from the record, report it with `report_launch_platform` (kind `link_changed`) so HypeDesk
re-checks the platform; with the user's agreement, `give_feedback` on the entry shares the outcome and
the link seen too.

## Badge rules in the records

| `badge` | What the platform asks |
| --- | --- |
| `none` | Nothing. |
| `for_listing` | A badge or link back on the product's site for any listing. |
| `for_free_listing` | A badge only for the free listing; paying removes it. |
| `for_dofollow` | Listed either way; the badge turns the link dofollow. |
| `for_queue_skip` | Listed either way; the badge gets an earlier slot. |

## Deciding with the user

A badge is a change to the user's site, so it is the user's decision, every time. Present it as a
choice with what each side costs: "free with their badge on your site, or without it for a fee, or skip",
naming the fee. The user's standing answer about badges is in `launch/kit.md`; ask again only when a
platform is worth an exception.

A badge is worth it when the platform is relevant to the product, has a real audience (quality score
and Domain Rating in the record), and the badge buys something real (the listing itself, a dofollow
link on a strong platform). It is rarely worth it for a weak or unrelated platform.

Where badges go: one "Featured on" or "As seen on" page, or the site's footer. Not on every page and
not in the middle of the content. Ask before touching the user's site, show the exact code, and keep
the platform's required markup (some check for it). Record `badge_added` (and `badge_placement`) in the entry's details, and
remove a badge only when the platform's rules allow it.

## Staying on the right side of search engines

Google's spam policies treat link schemes as spam, naming excessive link exchanges ("link to me and
I'll link to you"), links bought to pass ranking, and low-quality directory or bookmark links among
them. So keep it modest:

- **Few, relevant, quality platforms** beat many weak ones. Use the record's quality score and reason.
- **Badges only where they buy something real,** not a badge for every directory.
- **Never buy links or votes,** and never trade links with other makers to game rankings.
- A paid listing is fine when it buys a listing, visitors or a placement; say so if the user hopes it
  buys rankings, because that is not what it is for.
