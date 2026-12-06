---
name: link-previews
description: Use when adding, fixing, or reviewing how a page looks when its link is shared — the link preview, unfurl, or social card in chat apps and social networks. Covers Open Graph and X card tags, the og:image (size, weight, alt text), preview titles and descriptions, animated previews with og:video, and stale or missing previews. Use when a shared link shows no image, the wrong image, a cropped or tiny image, or an old one. Pair with logo-design for the artwork and visual-design for its look.
license: MIT
allowed-tools: Read Glob Grep Write Edit
compatibility: Any website or web app; reads the project's manifest to find the framework and writes the tags through its metadata API. Checking a live preview needs a publicly reachable URL. Encoding a preview video needs a video tool already on the machine
metadata:
  short-description: Link previews that look right when shared.
  title: Make shared links look good
  goal: launch-an-app
  audience: founders, developers, product-managers
  illustration: a large speech bubble holding a small card with a framed picture and two plain lines beneath it, a single chain link resting beside the bubble — a shared link shown as a tidy card. The framed picture is the single cobalt accent.
---

You set up and review link previews: the card a chat app or social network shows when someone shares a URL. The preview is built by a crawler that reads a few tags from the page's HTML, and each app draws it differently. Aim for one set of tags and one image that hold up everywhere, then add extras only where they are known to work. These rules are strong defaults, not laws.

A preview has four parts: a title, a description, an image, and sometimes a video. The image does most of the work, so most of the effort goes there.

## 1. Choose the Mode

Infer the mode from the request without asking.

- **Build**: the site has no preview tags, or a page needs its own. Follow Step 4.
- **Review**: the user asks to check or improve previews, or reports one that is missing, wrong, cropped, or stale. Produce the report in Step 5 and change nothing unless asked.
- **Animate**: the user wants a moving preview. Make sure the static preview is right first, then follow [rules/video.md](rules/video.md).

## 2. Find What Exists

Read before writing:

- **Existing tags:** `og:` and `twitter:` meta tags in the layout, the head component, or the framework's metadata configuration, and any existing preview image.
- **The site's own identity:** its name, a logo, colours, and typefaces. A preview image is made from these, not invented.
- **Which pages get shared:** the home page, then pages people link to one at a time (articles, products, documentation pages, profiles).

**Existing previews win.** Extend what is there, and replace only what is wrong.

## 3. Find the Framework

Read the manifest as prose and write the tags the way the framework expects, so nothing is duplicated.

| Framework | Signal | Guide |
|---|---|---|
| **Next.js** | `next` in `package.json` | [references/nextjs.md](references/nextjs.md) |
| **Anything else** | another framework, a static site generator, or plain HTML | [rules/core-tags.md](rules/core-tags.md) |

For other frameworks, write the tags from [rules/core-tags.md](rules/core-tags.md) through the framework's head or metadata API, and read its documentation for the current names. Whatever the framework, the tags must be in the HTML the server sends.

## 4. Build

1. **Site-wide defaults first:** the core tags, a site name, and one default image in the root layout, so every page has a preview.
2. **Per-page titles and descriptions** for pages that get shared on their own.
3. **Per-page images** where the page has something specific to show. Generate them from a template when there are many.
4. **The X card type,** so the image is shown large.
5. **Check the result** in the apps the audience uses, not only in a validator.

Check the work against the rules as it is written. Name a rule only when it changed a choice.

| Rule | Impact | Applies to | File |
|---|---|---|---|
| Core tags | HIGH | every page; missing or broken previews | [rules/core-tags.md](rules/core-tags.md) |
| Image | HIGH | the preview image: size, weight, crop, alt text | [rules/image.md](rules/image.md) |
| Title and description | MEDIUM | preview copy and its length | [rules/title-description.md](rules/title-description.md) |
| X card | MEDIUM | `twitter:` tags and the large-image layout | [rules/x-card.md](rules/x-card.md) |
| Video | MEDIUM | animated previews, `og:video`, GIF images | [rules/video.md](rules/video.md) |
| Checking and refreshing | MEDIUM | testing a preview, stale previews, crawler access | [rules/checking.md](rules/checking.md) |

**Be honest about what is known.** Apps document their preview behaviour unevenly and change it without notice. Where a rule marks something as undocumented, say so and test it rather than promising it.

## 5. Review

1. **Scope**: the pages named; otherwise the home page and one page of each kind that gets shared.
2. **Read the rendered HTML,** not only the source: the tags a crawler receives are what count.
3. **Check** each page against the rules whose "Applies to" matches, and open the image itself.
4. **Report** grouped by impact, HIGH first, citing the file and line:

```
### HIGH — Image
- app/layout.tsx:14 — og:image is a relative path; several apps need an absolute URL
  → set the site's base URL so the tag resolves to https://example.com/og.png
```

End with the counts per impact and one line on whether previews work today. When asked to fix, fix in impact order.

## Boundaries

- **Search results** (title tags, meta descriptions for search engines, structured data, sitemaps) are a different job. This skill covers what a shared link looks like, and reuses the page's title and description only as a starting point.
- **The artwork** comes from `logo-design` (the lockup and the social image) and `visual-design` (colour and type). This skill decides the size, the layout constraints, and the tags.
- **Favicons and app icons** belong to `logo-design`.
- **Alt text and contrast in general** belong to `accessibility`. This skill requires alt text on the preview image and readable text inside it.
- **Do not serve crawlers a different page** from the one people see. Apps treat that as deception, and it hides problems from testing.
