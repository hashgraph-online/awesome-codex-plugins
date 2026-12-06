---
title: Title and Description
impact: MEDIUM
tags: og-title, og-description, og-site-name, truncation, copy, length
---

**Rule**: Write a preview title that names the page in about 60 characters without the site name, and a description that makes sense in its first 80 characters. Put the site name in `og:site_name`.

**Evidence**: X's card documentation (last published copy) limited the title to 70 characters and the description to 200, and did not show the description in the large-image card on its mobile apps. Discord's documentation trims the title at 70 bytes and the description at 350. WhatsApp's documentation shows at most two lines of each and says 80 characters of description will suffice. Apple (TN3156) asks for a short, specific title with the site name in `og:site_name`, and Meta's best practices ask for a title without site branding. LinkedIn, Slack, and Telegram publish no figures.

### When Building

- **Write the preview title for someone who has not seen the page.** It appears beside a stranger's message, without the site around it.
- **Leave the site name out of `og:title`.** Apps show the site name or domain separately, so "Pricing | Example" wastes the space. The browser's `<title>` can keep its suffix.
- **Put the important words first.** Every app truncates, at different lengths.
- **Make the description add something** the title did not say: what the reader gets, in one or two plain sentences.
- **Front-load the description.** Some apps show two lines, and some none.
- **Count characters in the longest language** the site ships, and remember that some limits are in bytes, so non-Latin text is cut sooner.
- **Set `og:site_name`** once in the root layout.
- **Set `og:locale`** when the site is not in English, and per page on a translated site.

### When Auditing

- The site name repeated in every `og:title`
- Titles that only make sense on the site ("Home", "Overview", "Settings")
- A title over about 70 characters, or one whose meaning sits at the end
- A missing description, or the same description on every page
- A description that repeats the title or is stuffed with keywords
- A description copied from the search meta description when it reads badly in a chat

### Why This Matters

Where the image gets attention, the title decides whether the link is opened. It is read in the middle of a conversation, where a truncated or generic title looks like spam.

### Alternatives

A well-known brand sharing its home page can use the brand name as the title. A page shared mainly inside a team (a document, a dashboard) can favour precision over appeal. Where a page's search title already reads well out of context, reuse it.
